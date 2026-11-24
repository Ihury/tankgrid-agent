"""Grava uma rede com pesos aleatórios, para treinar do zero.

    python -m lab.fresh --seed 1 runs/memab/a_init.pt
    python -m lab.upgrade --mem runs/memab/a_init.pt runs/memab/b_init.pt

O `train.py` sem `--init` só cria a rede básica (41 canais). Este arquivo
cria o ponto de partida aleatório de uma rede com as entradas novas
(`aug = 1`, esquiva dentro da rede); `lab.upgrade --mem` acrescenta os
canais da memória com peso zero. Assim os dois braços de uma comparação
"com memória × sem memória" começam jogando exatamente igual.
"""
from __future__ import annotations

import argparse

import torch

from agent import MAX_COST, build_net
from lab.nets import init_weights


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--width", type=int, default=32)
    ap.add_argument("--hidden", type=int, default=512)
    ap.add_argument("--blocks", type=int, default=1)
    args = ap.parse_args(argv)
    torch.manual_seed(args.seed)
    arch = dict(width=args.width, hidden=args.hidden, blocks=args.blocks,
                aug=1, dodge=1000.0 * MAX_COST)
    net = build_net(arch)
    init_weights(net)
    torch.save({"model": net.state_dict(), "arch": arch,
                "play": {"temperature": 1.0}, "obs_shape": (41, 15, 15),
                "n_actions": 81, "algorithm": "dagger+ppo-league",
                "meta": {"fresh_seed": args.seed}}, args.out)
    print("gravado", args.out)


if __name__ == "__main__":
    main()
