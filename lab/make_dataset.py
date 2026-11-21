"""Gera um conjunto fixo de amostras rotuladas pelo professor (para
comparar arquiteturas offline, sem depender do laço de treino)."""
from __future__ import annotations

import multiprocessing as mp
import sys

import numpy as np
import torch


def gen(args):
    wid, steps = args
    from agent import build_net
    from lab.nets import Critic, init_weights
    from lab.worker import REWARD_DEFAULTS, RolloutWorker
    arch = dict(width=16, hidden=64, blocks=1)
    w = RolloutWorker(wid, 16, 777 + wid)
    w.actor = build_net(arch).eval()
    w.critic = Critic().eval()
    w.version = 1
    hp = {"gamma": 0.995, "lam": 0.95, "reward": REWARD_DEFAULTS,
          "teacher": "script:teacher", "beta": 0.85}
    league = (["self", "heuristic", "script:teacher", "script:rush",
               "script:brawler", "script:noisy"],
              [0.2, 0.15, 0.25, 0.15, 0.15, 0.1])
    out = w.rollout(steps, league, hp)
    return {k: out[k] for k in ("spatial", "scalars", "teach", "tsc", "tsh")}


if __name__ == "__main__":
    path, procs, steps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with mp.get_context("spawn").Pool(procs) as pool:
        outs = pool.map(gen, [(i, steps) for i in range(procs)])
    data = {k: np.concatenate([o[k] for o in outs]) for k in outs[0]}
    np.savez(path, **data)
    print({k: v.shape for k, v in data.items()})
