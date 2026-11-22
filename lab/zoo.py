"""Robustez: um checkpoint contra um zoológico de adversários.

    python -m lab.zoo runs/ppo2/snapshots/iter_00390.pt greedy 40
"""
import json
import sys

from lab.arena import get_pool, run_matches

ZOO = ("random", "idle", "heuristic", "heuristic:farm=1", "heuristic:farm=3",
       "heuristic:farm=10", "heuristic:farm=6,retreat=0.65",
       "script:teacher", "script:rush", "script:brawler", "script:stack",
       "script:farm6", "script:farm9", "script:coward", "script:noisy",
       "script:saldo0", "ckpt:runs/bc1/snapshots/iter_00120.pt@greedy",
       "ckpt:runs/ppo1/snapshots/iter_00070.pt@greedy")

if __name__ == "__main__":
    ckpt, mode, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    pool = get_pool(procs)
    rows = []
    for opp in ZOO:
        s = run_matches(f"ckpt:{ckpt}@{mode}", opp, n, seed0=31000, pool=pool)
        print(s, flush=True)
        rows.append({"opp": opp, "n": n, "win": s.win, "draw": s.draw,
                     "margin": s.margin, "steps": s.steps})
    out = ckpt.replace("/", "_").replace(".pt", "") + f"_{mode}_zoo.json"
    with open("media/" + out, "w") as f:
        json.dump({"ckpt": ckpt, "mode": mode, "rows": rows}, f, indent=1)
