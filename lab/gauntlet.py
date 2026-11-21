"""Bateria fixa de adversários para acompanhar os estágios do treino.

    python -m lab.gauntlet runs/ppo1 --n 30 --every 2 [--watch]

Avalia cada snapshot (`<run>/snapshots/iter_*.pt`) contra as referências e
grava uma linha por snapshot em `<run>/gauntlet.jsonl`. Com `--watch`,
fica esperando snapshots novos enquanto o treino roda.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from lab.arena import get_pool, run_matches

OPPONENTS = ("random", "heuristic", "script:teacher", "script:rush",
             "script:brawler")


def evaluate(snapshot, n, mode, opponents=OPPONENTS, pool=None):
    row = {"snapshot": str(snapshot), "mode": mode, "n": n}
    for opp in opponents:
        s = run_matches(f"ckpt:{snapshot}@{mode}", opp,
                        n if opp != "random" else max(6, n // 4),
                        seed0=4242, pool=pool)
        row[f"win/{opp}"] = s.win + 0.5 * s.draw
        row[f"margin/{opp}"] = s.margin
        row[f"steps/{opp}"] = s.steps
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--mode", default="sample")
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args(argv)
    run = Path(args.run)
    out = run / "gauntlet.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            done.add(json.loads(line)["snapshot"])
    pool = get_pool(args.procs)
    while True:
        snaps = sorted((run / "snapshots").glob("iter_*.pt"))
        todo = [s for i, s in enumerate(snaps)
                if (i % args.every == 0 or i == len(snaps) - 1)
                and str(s) not in done]
        for snap in todo:
            row = evaluate(snap, args.n, args.mode, pool=pool)
            row["iter"] = int(snap.stem.split("_")[1])
            with open(out, "a") as f:
                f.write(json.dumps(row) + "\n")
            done.add(str(snap))
            print(f"{snap.name}: " + " ".join(
                f"{k[4:]}={100 * v:.0f}%" for k, v in row.items()
                if k.startswith("win/")), flush=True)
        if not args.watch:
            break
        time.sleep(30)


if __name__ == "__main__":
    main()
