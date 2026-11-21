"""Crítico centralizado e utilitários de checkpoint (treino)."""
from __future__ import annotations

import torch
import torch.nn as nn

from agent import build_net
from lab.featurize import G_DIM


class Critic(nn.Module):
    """MLP sobre o estado global: um valor por tanque do time `(B, 3)`.

    A recompensa de cada tanque mistura a do time (placar, torres, vitória)
    com a individual (XP, dano, abates, mortes), então cada um tem o seu
    retorno esperado — mesmo morto, pois vai renascer."""

    def __init__(self, hidden: int = 256, n_out: int = 3):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(G_DIM, hidden), nn.ReLU(),
            nn.Linear(hidden, hidden), nn.ReLU(),
            nn.Linear(hidden, n_out))

    def forward(self, g):
        return self.net(g)


def init_weights(net, pi_gain: float = 0.01):
    for m in net.modules():
        if isinstance(m, (nn.Conv2d, nn.Linear)):
            nn.init.orthogonal_(m.weight, gain=2 ** 0.5)
            nn.init.zeros_(m.bias)
    if hasattr(net, "pi"):
        nn.init.orthogonal_(net.pi.weight, gain=pi_gain)


def load_actor(path, device="cpu"):
    payload = torch.load(path, map_location=device, weights_only=True)
    net = build_net(payload.get("arch")).to(device)
    net.load_state_dict(payload["model"])
    net.eval()
    return net


def export_policy(path, actor, arch, meta=None, temperature=1.0):
    """Grava o `policy.pt` no formato que `agent.Agent` carrega."""
    payload = {"model": {k: v.detach().cpu() for k, v in
                         actor.state_dict().items()},
               "arch": dict(arch), "play": {"temperature": float(temperature)},
               "obs_shape": (41, 15, 15), "n_actions": 81,
               "algorithm": "dagger+ppo-league"}
    if meta:
        payload["meta"] = meta
    torch.save(payload, path)
