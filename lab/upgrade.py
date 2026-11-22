"""Amplia uma rede treinada para receber a direção dos tiros e a classe
dos inimigos, sem mudar o que ela joga.

    python -m lab.upgrade stages/08_destilado_2.pt runs/aug/base.pt

Os canais novos entram na primeira convolução com pesos zero, então a rede
ampliada devolve exatamente os mesmos logits da original; a esquiva, que no
agente final era aplicada por fora (`play.dodge`), passa a ser aplicada
dentro da rede (`arch["dodge"]`). O treino seguinte aprende a usar os
canais novos a partir daí.
"""
from __future__ import annotations

import sys

import torch

from agent import MAX_COST, N_CLASS_ATTRS, N_DIR_PLANES, build_net


def upgrade(src: str, dst: str, per_bullet: float = 1000.0) -> None:
    payload = torch.load(src, map_location="cpu", weights_only=True)
    arch = dict(payload["arch"], aug=1, dodge=per_bullet * MAX_COST)
    state = dict(payload["model"])
    w = state["stem.weight"]
    pad = torch.zeros(w.shape[0], N_DIR_PLANES + N_CLASS_ATTRS, *w.shape[2:],
                      dtype=w.dtype)
    state["stem.weight"] = torch.cat([w, pad], dim=1)
    build_net(arch).load_state_dict(state)      # confere as formas
    play = {k: v for k, v in (payload.get("play") or {}).items()
            if k != "dodge"}
    out = dict(payload, model=state, arch=arch, play=play,
               obs_shape=(41, 15, 15))
    out["meta"] = dict(payload.get("meta") or {}, upgraded_from=src)
    torch.save(out, dst)


if __name__ == "__main__":
    upgrade(sys.argv[1], sys.argv[2])
    print("gravado", sys.argv[2])
