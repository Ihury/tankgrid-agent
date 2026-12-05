"""Treino do agente TankGrid: imitação (DAgger) + PPO com liga de self-play.

Substitui o REINFORCE sem baseline do template. O laço de treino está em
`lab/learner.py`; este arquivo é a linha de comando.

    # 1) imitação do professor programado (o aluno joga, o professor rotula)
    python train.py --run runs/bc --iters 60 --teacher script:teacher \
        --c-ppo 0 --c-bc 1 --beta 0.5 --beta-final 0 --p-self 0 --p-past 0

    # 2) PPO em liga, partindo da imitação (kickstarting com c_bc → 0)
    python train.py --run runs/ppo --init runs/bc/policy.pt --iters 2000 \
        --teacher script:teacher --c-bc 0.5 --c-bc-final 0

Qualquer campo de `lab.learner.Config` vira uma opção `--campo`.
O `policy.pt` final (formato de `agent.Agent`) fica em `<run>/policy.pt`.
"""
from __future__ import annotations

import argparse
from dataclasses import fields

from lab.learner import Config, Learner


def parse_args(argv=None) -> Config:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in fields(Config):
        if f.name in ("reward", "ind"):
            continue
        default = f.default
        parser.add_argument("--" + f.name.replace("_", "-"),
                            type=type(default), default=default)
    parser.add_argument("--reward", default="",
                        help="ex.: xp=0.001,win=5 (sobrescreve pesos)")
    parser.add_argument("--ind", default="",
                        help="recompensa individual, ex.: "
                             "xp=0.004,kill=0.3,death=0.3,spirit=0.3")
    args = vars(parser.parse_args(argv))
    reward = args.pop("reward")
    ind = args.pop("ind")
    cfg = Config(**args)
    for item in ind.split(","):
        if item:
            k, v = item.split("=")
            if k not in cfg.ind:
                raise SystemExit(f"peso individual desconhecido: {k}")
            cfg.ind[k] = float(v)
    if reward:
        for item in reward.split(","):
            k, v = item.split("=")
            if k not in cfg.reward:
                raise SystemExit(f"peso de recompensa desconhecido: {k}")
            cfg.reward[k] = float(v)
    return cfg


def main(argv=None) -> None:
    cfg = parse_args(argv)
    learner = Learner(cfg)
    try:
        learner.train()
    except KeyboardInterrupt:
        print("interrompido; estado salvo no último checkpoint")
        learner.close()


def _no_large_cache():
    """No macOS, o malloc guarda os blocos grandes já liberados (cache de
    alocações grandes) em vez de devolver ao sistema. O aprendiz recebe ~1 GB
    por iteração dos workers pelo pipe, em buffers que crescem aos poucos, e
    em poucos minutos acumula mais de 10 GB de memória liberada que o sistema
    passa a comprimir e a mandar para o swap. `MallocLargeCache=0` desliga
    esse cache; a variável só vale se já estiver no ambiente quando o
    processo nasce, por isso o programa se reexecuta uma vez. Os workers
    herdam o ambiente."""
    import os
    import sys
    if sys.platform == "darwin" and "MallocLargeCache" not in os.environ:
        os.environ["MallocLargeCache"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)


if __name__ == "__main__":
    _no_large_cache()
    main()
