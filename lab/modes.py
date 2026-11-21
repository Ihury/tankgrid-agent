"""Compara modos de jogo (amostrar, argmax, temperatura) de um checkpoint.

    python -m lab.modes runs/bc1/policy.pt script:teacher 40
"""
import sys

from lab.arena import get_pool, run_matches

if __name__ == "__main__":
    ckpt, opp, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    modes = sys.argv[4:] or ["sample", "T=0.7", "T=0.4", "greedy"]
    pool = get_pool(4)
    for mode in modes:
        print(run_matches(f"ckpt:{ckpt}@{mode}", opp, n, pool=pool),
              flush=True)
