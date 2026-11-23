"""Amplia uma rede treinada com entradas novas, sem mudar o que ela joga.

    python -m lab.upgrade stages/08_destilado_2.pt runs/aug/base.pt
    python -m lab.upgrade --mem stages/10_final_mira.pt runs/mem/base.pt

Sem opção: a rede passa a receber a direção dos tiros e a classe dos
inimigos, e a esquiva, que era aplicada por fora (`play.dodge`), passa a
ser aplicada dentro da rede (`arch["dodge"]`). Com `--mem`: uma rede já
ampliada passa a receber também os planos da memória do time
(`agent.TeamMemory`).

Os canais novos entram na primeira convolução com pesos zero, então a rede
ampliada devolve exatamente os mesmos logits da original. O treino
seguinte aprende a usar os canais novos a partir daí.
"""
from __future__ import annotations

import sys

import torch

from agent import MAX_COST, N_CLASS_ATTRS, N_DIR_PLANES, N_MEM, build_net


def pad_stem(state: dict, extra: int) -> dict:
    state = dict(state)
    w = state["stem.weight"]
    pad = torch.zeros(w.shape[0], extra, *w.shape[2:], dtype=w.dtype)
    state["stem.weight"] = torch.cat([w, pad], dim=1)
    return state


def upgrade(src: str, dst: str, per_bullet: float = 1000.0,
            mem: bool = False) -> None:
    payload = torch.load(src, map_location="cpu", weights_only=True)
    play = dict(payload.get("play") or {})
    if mem:
        if not payload["arch"].get("aug") or payload["arch"].get("mem"):
            raise ValueError("--mem parte de uma rede ampliada sem memória")
        arch = dict(payload["arch"], mem=1)
        state = pad_stem(payload["model"], N_MEM)
    else:
        arch = dict(payload["arch"], aug=1, dodge=per_bullet * MAX_COST)
        state = pad_stem(payload["model"], N_DIR_PLANES + N_CLASS_ATTRS)
        play.pop("dodge", None)
    build_net(arch).load_state_dict(state)      # confere as formas
    out = dict(payload, model=state, arch=arch, play=play,
               obs_shape=(41, 15, 15))
    out["meta"] = dict(payload.get("meta") or {}, upgraded_from=src)
    torch.save(out, dst)


if __name__ == "__main__":
    args = sys.argv[1:]
    with_mem = bool(args) and args[0] == "--mem"
    if with_mem:
        args.pop(0)
    upgrade(args[0], args[1], mem=with_mem)
    print("gravado", args[1])
