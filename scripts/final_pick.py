"""Comparação final entre as redes candidatas, com sementes novas.

    python scripts/final_pick.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CAND = {"dist1": "runs/dist1/snapshots/iter_0012.pt",
        "r2": "runs/evo/r2_dist/snapshots/iter_0012.pt"}
PANEL = ["script:teacher", "script:brawler", "script:rush", "script:saldo0",
         "script:turtle", "script:deathball", "script:farm9", "heuristic",
         "heuristic:farm=3", "random",
         "ckpt:runs/ppo2/snapshots/iter_00390.pt",
         "ckpt:runs/ppo4/snapshots/iter_00120.pt",
         "ckpt:runs/ppo1/snapshots/iter_00070.pt",
         "ckpt:runs/ppo2/snapshots/iter_00150.pt"]

if __name__ == "__main__":
    from lab.fastarena import fast_matches, fmt
    out = []
    r = fast_matches("ckpt:" + CAND["r2"], "ckpt:" + CAND["dist1"], 800,
                     seed0=510000)
    print(fmt(r), flush=True)
    out.append(r)
    for opp in PANEL:
        for name, path in CAND.items():
            r = fast_matches("ckpt:" + path, opp, 200, seed0=520000)
            r["cand"] = name
            print(name, fmt(r), flush=True)
            out.append(r)
    Path("media/final_pick.json").write_text(json.dumps(out, indent=1))
