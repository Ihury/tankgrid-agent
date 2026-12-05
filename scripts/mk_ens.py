"""Monta um `policy.pt` com várias redes (conjunto com pesos).

    python scripts/mk_ens.py saida.pt rede1.pt*2 rede2.pt rede3.pt*0.5

Cada membro é `caminho[*peso]`. As redes precisam ter a mesma arquitetura.
As opções de jogo gravadas são as do agente final (regra de mira e regras
da 3ª torre); `scripts/vs_teams.py` pode trocá-las com `cfg:`.
"""
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
PLAY = {"temperature": 0.0, "aim_tower": 1, "aim_hunt": 1, "aim_step": 8.0,
        "hold_early": 15.0, "hold_keep": 200.0}


def main():
    out, members = sys.argv[1], sys.argv[2:]
    half = "--half" in members
    members = [m for m in members if m != "--half"]
    paths, weights = [], []
    for m in members:
        path, _, w = m.partition("*")
        paths.append(path)
        weights.append(float(w or 1.0))
    payloads = [torch.load(ROOT / p, map_location="cpu", weights_only=True)
                for p in paths]
    arch = dict(payloads[0]["arch"])
    for p in payloads:
        if dict(p["arch"]) != arch:
            raise SystemExit("membros com arquiteturas diferentes")
    models = [{k: (v.half() if half and v.is_floating_point() else v)
               for k, v in p["model"].items()} for p in payloads]
    torch.save({"model": models[0], "members": models,
                "member_weights": weights, "arch": arch, "play": dict(PLAY),
                "obs_shape": (41, 15, 15), "n_actions": 81,
                "algorithm": "dagger+ppo-league+ensemble",
                "meta": {"sources": paths, "weights": weights}}, out)
    print(out, len(models), "redes, pesos", weights)


if __name__ == "__main__":
    main()
