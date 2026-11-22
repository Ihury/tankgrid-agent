"""Experimento: regra de mira nas torres por cima da rede.

A rede escolhe a ação (movimento + mira). Se a mira escolhida não acerta
uma torre que não é nossa e outra mira acertaria (a partir da casa de
destino do movimento), troca só a mira. Tudo sai da observação: posição,
classe, alcance (atributos), dono das torres, e o que está na janela.

Modos:
    1  troca sempre que houver linha para torre;
    2  mantém a mira da rede quando ela acerta um tanque inimigo;
    3  como o 2, e mantém também tiros em formas enquanto nível < 15;
    4  como o 3, mas tiros em tanque só são mantidos a até 3 casas.
"""
from __future__ import annotations

import numpy as np
import torch

from agent import (DIRS, LEFT_WALLS, MAP_H, MAP_W, N_SPATIAL, TOWER_CORNERS,
                   Agent)

# (rotação em passos de 45°, deslocamento lateral) de cada cano
BARRELS = (
    ((0, 0),), ((0, -1), (0, 1)), ((0, 0),), ((0, 0),), ((0, 0), (4, 0)),
    ((0, 0), (1, 0), (-1, 0)), ((0, 0), (2, 0), (4, 0), (6, 0)),
    ((0, -1), (0, 1), (4, -1), (4, 1)), ((0, 0),), ((0, 0),), ((0, 0),),
    ((0, -1), (0, 1)), ((0, 0), (3, 0), (5, 0)), ())
RANGE_BONUS = (0, 0, 6, 0, 0, 0, 0, 0, 12, 6, 0, 0, 0, 0)
PIERCE = 10
FAST = 12

WALLS = np.zeros((MAP_H, MAP_W), dtype=bool)
for _x0, _y0, _x1, _y1 in LEFT_WALLS:
    WALLS[_y0:_y1 + 1, _x0:_x1 + 1] = True
    WALLS[_y0:_y1 + 1, MAP_W - 1 - _x1:MAP_W - _x0] = True
TOWER_AT = np.full((MAP_H, MAP_W), -1, np.int64)
for _k, (_cx, _cy) in enumerate(TOWER_CORNERS):
    TOWER_AT[_cy:_cy + 2, _cx:_cx + 2] = _k


def rot(d, k):
    return (d - 1 + k) % 8 + 1


class TowerAim:
    """Lê uma observação e responde o que cada mira acerta."""

    def __init__(self, obs: np.ndarray):
        sc = obs[N_SPATIAL:N_SPATIAL + 25, 0, 0]
        self.obs = obs
        self.cls = int(np.clip(round(float(sc[5]) * 14) - 1, 0, 13))
        self.level = int(round(float(sc[1]) * 15))
        self.x = int(round(float(sc[8]) * (MAP_W - 1)))
        self.y = int(round(float(sc[9]) * (MAP_H - 1)))
        self.owner = [int(round(float(v))) for v in sc[10:13]]
        self.reach = 8 + 2 * int(round(float(sc[24]) * 5)) \
            + RANGE_BONUS[self.cls]

    def window(self, channel, x, y):
        wx, wy = x - self.x + 7, y - self.y + 7
        if 0 <= wx < 15 and 0 <= wy < 15:
            return float(self.obs[channel, wy, wx])
        return 0.0

    def free(self, x, y):
        if not (0 <= x < MAP_W and 0 <= y < MAP_H) or WALLS[y, x] \
                or TOWER_AT[y, x] >= 0:
            return False
        return not any(self.window(c, x, y) > 0 for c in (1, 2, 3, 4))

    def after_move(self, move):
        x, y = self.x, self.y
        if move:
            dx, dy = DIRS[move]
            for _ in range(2 if self.cls == FAST else 1):
                if not self.free(x + dx, y + dy):
                    break
                x, y = x + dx, y + dy
        return x, y

    def hits(self, pos, aim):
        """(torre, tanque a que distância ou 0, forma) para essa mira."""
        tower, tank, shape = False, 0, False
        for r, lateral in BARRELS[self.cls]:
            d = rot(aim, r)
            dx, dy = DIRS[d]
            x, y = pos
            if lateral:
                px, py = DIRS[rot(d, 2)]
                lx, ly = x + lateral * px, y + lateral * py
                if 0 <= lx < MAP_W and 0 <= ly < MAP_H \
                        and not WALLS[ly, lx] and TOWER_AT[ly, lx] < 0:
                    x, y = lx, ly
            for k in range(1, self.reach + 1):
                x, y = x + dx, y + dy
                if not (0 <= x < MAP_W and 0 <= y < MAP_H) or WALLS[y, x]:
                    break
                j = TOWER_AT[y, x]
                if j >= 0:
                    if self.owner[j] != 1:
                        tower = True
                        break
                    continue
                if self.window(1, x, y) > 0 or self.window(2, x, y) > 0:
                    shape = True
                    if self.cls != PIERCE:
                        break
                    continue
                if self.window(4, x, y) > 0:
                    tank = k if not tank else min(tank, k)
                    break
        return tower, tank, shape


class TowerAimAgent(Agent):
    """Regras de mira por cima da rede.

    `tower`: 0 desliga; 1 troca sempre para a torre; 2 mantém tiro em
    tanque; 3 mantém também tiro em forma enquanto nível < 15; 4 como o 3,
    mas tiro em tanque só é mantido a até 3 casas.
    `hunt`: quando o tiro não vai em torre nem em tanque e há tanque inimigo
    na linha de alguma mira, atira nele. 1: só troca tiros que não acertam
    nada (ou formas no nível 15); 2: troca também tiros em formas.
    `close`: 1 = tanque inimigo a até 2 casas na linha (acerto no mesmo
    passo) tem prioridade sobre a torre.
    `step`: se da casa de destino nenhuma mira acerta torre, aceita outro
    movimento cujo melhor logit fique a até `step` do escolhido e que dê
    linha para torre (0 desliga). A esquiva já está nos logits (−1000 por
    tiro), então a troca nunca entra num tiro a mais.
    """

    def __init__(self, weights_path, device="cpu", mode=3, tower=None,
                 hunt=0, close=0, step=0.0):
        super().__init__(weights_path, device)
        self.tower = int(mode if tower is None else tower)
        self.hunt = int(hunt)
        self.close = int(close)
        self.step = float(step)
        self.stats = {"torre": 0, "tanque": 0, "perto": 0, "passo": 0,
                      "acoes": 0}

    @torch.no_grad()
    def act(self, obs, greedy=None):
        try:
            obs = np.asarray(obs, dtype=np.float32)
            logits = self.scores(obs)
            action = int(logits.argmax().item())
        except Exception:
            return 0
        try:
            return self.adjust(obs, logits, action)
        except Exception:
            return action

    def adjust(self, obs, logits, action):
        self.stats["acoes"] += 1
        move, shoot = divmod(action, 9)
        view = TowerAim(obs)
        if not BARRELS[view.cls]:
            return action
        pos = view.after_move(move)
        cur = view.hits(pos, shoot) if shoot else (False, 0, False)
        # nunca fura a máscara da 3ª torre (-1e4)
        opts = {aim: view.hits(pos, aim) for aim in range(1, 9)
                if float(logits[move * 9 + aim]) > -5000.0}
        value = lambda aim: float(logits[move * 9 + aim])

        if self.close:
            if 0 < cur[1] <= 2:
                return action
            near = [a for a, h in opts.items() if 0 < h[1] <= 2]
            if near:
                self.stats["perto"] += 1
                return move * 9 + max(near, key=value)
        if self.tower and not cur[0]:
            keep = (self.tower >= 2 and cur[1]
                    and (self.tower < 4 or cur[1] <= 3)) or \
                   (self.tower >= 3 and cur[2] and view.level < 15)
            towers = [a for a, h in opts.items() if h[0]]
            if towers and not keep:
                self.stats["torre"] += 1
                return move * 9 + max(towers, key=value)
            if self.step > 0 and not towers and not keep \
                    and any(o != 1 for o in view.owner):
                table = logits.view(9, 9)
                floor = float(table[move].max()) - self.step
                best = None
                for m in range(9):
                    top = float(table[m].max())
                    if m == move or top < floor or \
                            (best and top <= best[0]):
                        continue
                    alt = view.after_move(m)
                    if alt == pos:
                        continue
                    aims = [a for a in range(1, 9)
                            if float(table[m, a]) > -5000.0
                            and view.hits(alt, a)[0]]
                    if aims:
                        best = (top, m, max(
                            aims, key=lambda a: float(table[m, a])))
                if best:
                    self.stats["passo"] += 1
                    return best[1] * 9 + best[2]
        if self.hunt and not cur[0] and not cur[1]:
            if cur[2] and self.hunt < 2 and view.level < 15:
                return action
            tanks = [a for a, h in opts.items() if h[1]]
            if tanks:
                self.stats["tanque"] += 1
                return move * 9 + min(tanks, key=lambda a: (opts[a][1],
                                                            -value(a)))
        return action
