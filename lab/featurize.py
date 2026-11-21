"""Estado global para o crítico centralizado (só no treino).

O ator do torneio enxerga apenas a janela 15 × 15; o crítico, que só existe
durante o treino, recebe um resumo do estado completo (os 6 tanques, as 3
torres e o placar) no referencial canônico do time.
"""
from __future__ import annotations

import numpy as np

from tankgrid.classes import N_CLASSES

TANK_F = 9 + N_CLASSES + 5
N_OPP = 5
G_DIM = 6 + 3 * 4 + 6 * TANK_F + N_OPP


def opponent_kind(spec: str) -> int:
    """Categoria do adversário (só o crítico vê): reduz a variância do
    valor, que depende de contra quem se joga."""
    if spec == "self":
        return 0
    if spec.startswith("ckpt:"):
        return 1
    if spec.startswith("heuristic"):
        return 2
    if spec.startswith("script:"):
        return 3
    return 4


def global_state(game, team: int, opp_kind: int = 0) -> np.ndarray:
    out = np.zeros(G_DIM, np.float32)
    W, H = game.W, game.H
    own, opp = game.score[team], game.score[1 - team]
    out[0] = game.step_count / max(1, game.config.max_steps)
    out[1] = own / 800.0
    out[2] = opp / 800.0
    out[3] = np.tanh((own - opp) / 200.0)
    out[4] = game.hold[team] / 100.0
    out[5] = game.hold[1 - team] / 100.0
    i = 6
    for tower in game.towers:
        if tower.owner < 0:
            out[i + 2] = 1.0
        elif tower.owner == team:
            out[i] = 1.0
        else:
            out[i + 1] = 1.0
        out[i + 3] = tower.hp / 15.0
        i += 4
    tanks = game.tanks
    ordered = [t for t in tanks if t.team == team] + \
        [t for t in tanks if t.team != team]
    for t in ordered:
        x = t.x if team == 0 else W - 1 - t.x
        mh = t.max_hp
        out[i] = 1.0 if t.alive else 0.0
        out[i + 1] = 0.0 if t.alive else t.respawn / 8.0
        out[i + 2] = x / (W - 1)
        out[i + 3] = t.y / (H - 1)
        out[i + 4] = max(0.0, t.hp) / mh if t.alive else 0.0
        out[i + 5] = mh / 26.0
        out[i + 6] = t.level / 15.0
        out[i + 7] = min(1.5, t.xp / 238.0)
        out[i + 8] = 1.0 if t.reload <= 1 else 0.0
        out[i + 9 + t.cls] = 1.0
        p = i + 9 + N_CLASSES
        for a in range(5):
            out[p + a] = t.points[a] / 5.0
        i += TANK_F
    out[i + opp_kind] = 1.0
    return out
