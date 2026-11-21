"""Escada de Elo: estágios do treino contra referências e entre si.

    python -m lab.ladder --out media/ladder.json --n 60 \
        heuristic script:teacher ckpt:runs/bc1/snapshots/iter_00050.pt ...

Cada estágio joga `n` partidas contra cada referência (âncoras) e contra os
estágios vizinhos; o Elo sai por máxima verossimilhança (Bradley–Terry).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from lab.arena import run_matches
from lab.roundrobin import elo_from_results


def ladder(anchors, stages, n=60, neighbors=2, seed0=9000, verbose=True):
    specs = list(anchors) + list(stages)
    k = len(specs)
    wins, games = np.zeros((k, k)), np.zeros((k, k))
    margin = np.zeros((k, k))
    pairs = set()
    for i in range(len(anchors)):
        for j in range(i + 1, k):
            pairs.add((i, j))
    for a in range(len(stages)):
        for d in range(1, neighbors + 1):
            if a + d < len(stages):
                pairs.add((len(anchors) + a, len(anchors) + a + d))
    for i, j in sorted(pairs):
        s = run_matches(specs[i], specs[j], n, seed0=seed0)
        wins[i, j] = n * (s.win + 0.5 * s.draw)
        wins[j, i] = n - wins[i, j]
        games[i, j] = games[j, i] = n
        margin[i, j], margin[j, i] = s.margin, -s.margin
        if verbose:
            print(s, flush=True)
    elo = elo_from_results(specs, wins, games)
    return {"specs": specs, "anchors": list(anchors), "stages": list(stages),
            "wins": wins.tolist(), "games": games.tolist(),
            "margin": margin.tolist(), "elo": elo.tolist()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--neighbors", type=int, default=2)
    ap.add_argument("--out", default="media/ladder.json")
    args = ap.parse_args(argv)
    anchors = [s for s in args.specs if not s.startswith("ckpt:")]
    stages = [s for s in args.specs if s.startswith("ckpt:")]
    res = ladder(anchors, stages, args.n, args.neighbors)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, indent=1))
    order = np.argsort(res["elo"])[::-1]
    for i in order:
        print(f"{res['elo'][i]:7.0f}  {res['specs'][i]}")


if __name__ == "__main__":
    main()
