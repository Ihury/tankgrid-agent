"""Confrontos diretos entre checkpoints (ou qualquer jogador).

    python -m lab.h2h 60 A B [C D ...]     # pares consecutivos
"""
import sys

from lab.arena import get_pool, run_matches

if __name__ == "__main__":
    n = int(sys.argv[1])
    specs = sys.argv[2:]
    pool = get_pool(4)
    for a, b in zip(specs[0::2], specs[1::2]):
        print(run_matches(a, b, n, seed0=7700, pool=pool), flush=True)
