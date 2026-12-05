"""Versões agressivas do nosso agente, para servir de adversário.

    python scripts/vs_teams.py 200 nos opp/matador1

Cada pasta `opp/matadorN` tem um `agent.py` de três linhas que chama
`make(N)` e um `policy.pt` (o agente final). O agente é o mesmo, com a
mira trocada depois da decisão da rede:

- nível 1: se alguma mira acerta um tanque inimigo a partir da casa de
  destino, atira nele (o mais perto), mesmo com torre na linha;
- nível 2: além disso, troca o movimento por um que ponha um tanque
  inimigo na linha de tiro;
- nível 3: além disso, com inimigo à vista e sem linha possível, anda na
  direção dele (persegue) em vez de seguir a rede.

Nenhum movimento ou mira proibido pela regra da 3ª torre é escolhido.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import agent as base  # noqa: E402


def make(level: int):
    class Agent(base.Agent):
        kill_level = level

        def _aim(self, obs, logits, action):
            move, _ = divmod(action, 9)
            view = base.AimView(obs)
            if not base.BARRELS[view.cls]:
                return super()._aim(obs, logits, action)
            table = logits.view(9, 9)
            moves = [move] if self.kill_level == 1 else \
                [move] + [m for m in range(9) if m != move]
            best = None
            for m in moves:
                if float(table[m].max()) <= -9000.0:
                    continue
                pos = view.after_move(m)
                for aim in range(1, 9):
                    if float(table[m, aim]) <= -9000.0:
                        continue
                    dist = view.hits(pos, aim)[1]
                    if dist:
                        key = (m != move, dist, -float(table[m, aim]))
                        if best is None or key < best[0]:
                            best = (key, m * 9 + aim)
            if best:
                return best[1]
            if self.kill_level >= 3:
                # persegue o inimigo visível mais perto
                half = base.VIEW_SIZE // 2
                ys, xs = np.nonzero(obs[4] > 0)
                if len(xs):
                    foes = [(int(x) - half + view.x, int(y) - half + view.y)
                            for x, y in zip(xs, ys)]
                    cand = None
                    for m in range(9):
                        if float(table[m].max()) <= -9000.0:
                            continue
                        px, py = view.after_move(m)
                        if m and (px, py) == (view.x, view.y):
                            continue
                        score = min(
                            (min(abs(fx - px), abs(fy - py),
                                 abs(abs(fx - px) - abs(fy - py))),
                             max(abs(fx - px), abs(fy - py)))
                            for fx, fy in foes)
                        key = (score, -float(table[m].max()))
                        if cand is None or key < cand[0]:
                            cand = (key, m)
                    if cand:
                        m = cand[1]
                        return m * 9 + int(table[m].argmax())
            return super()._aim(obs, logits, action)

    return Agent


ARTILHEIRO = 11


def _class_shot(view, obs, pos, aim, classes):
    """Distância do primeiro tanque inimigo de uma das `classes` que essa
    mira acerta a partir de `pos` (0 se não acerta nenhum)."""
    best = 0
    for r, lateral in base.BARRELS[view.cls]:
        d = (aim - 1 + r) % 8 + 1
        dx, dy = base.DIRS[d]
        x, y = pos
        if lateral:
            px, py = base.DIRS[(d + 1) % 8 + 1]
            lx, ly = x + lateral * px, y + lateral * py
            if 0 <= lx < base.MAP_W and 0 <= ly < base.MAP_H \
                    and not base.AIM_WALLS[ly, lx] \
                    and base.AIM_TOWER_AT[ly, lx] < 0:
                x, y = lx, ly
        for k in range(1, view.reach + 1):
            x, y = x + dx, y + dy
            if not (0 <= x < base.MAP_W and 0 <= y < base.MAP_H) \
                    or base.AIM_WALLS[y, x]:
                break
            j = base.AIM_TOWER_AT[y, x]
            if j >= 0:
                if view.owner[j] != 1:
                    break
                continue
            if view.shape_rate(x, y) > 0:
                if view.cls != base.PIERCE_CLASS:
                    break
                continue
            if view.window(4, x, y) > 0:
                cls = int(round(view.window(6, x, y) * 14)) - 1
                if cls in classes:
                    best = k if not best else min(best, k)
                break
    return best


def make_anti(level: int, classes=(ARTILHEIRO,)):
    """Caça seletiva: o agente final, mas com um inimigo de `classes`
    (padrão: Artilheiro) na linha de tiro, atira nele em vez da torre.
    Nível 2: também troca o movimento para pôr esse inimigo na linha."""
    classes = set(classes)

    class Agent(base.Agent):
        def _aim(self, obs, logits, action):
            move, _ = divmod(action, 9)
            view = base.AimView(obs)
            if base.BARRELS[view.cls] and view.cls not in classes:
                table = logits.view(9, 9)
                moves = [move] if level == 1 else \
                    [move] + [m for m in range(9) if m != move]
                best = None
                for m in moves:
                    if float(table[m].max()) <= -9000.0:
                        continue
                    pos = view.after_move(m)
                    for aim in range(1, 9):
                        if float(table[m, aim]) <= -9000.0:
                            continue
                        dist = _class_shot(view, obs, pos, aim, classes)
                        if dist:
                            key = (m != move, dist, -float(table[m, aim]))
                            if best is None or key < best[0]:
                                best = (key, m * 9 + aim)
                if best:
                    return best[1]
            return super()._aim(obs, logits, action)

    return Agent


def make_evita(penalty: float, radius: int = 8, classes=(ARTILHEIRO,)):
    """Evita o Artilheiro inimigo: o agente final, com um desconto de
    `penalty` logits em todo movimento que termina numa casa alinhada (8
    direções, até `radius` casas, sem muro nem torre no caminho) com um
    inimigo de `classes` à vista. Não se aplica se o tanque é dessa classe."""
    classes = set(classes)

    class Agent(base.Agent):
        def _claims_mask(self, obs, logits):
            logits = super()._claims_mask(obs, logits)
            view = base.AimView(obs)
            if view.cls in classes:
                return logits
            half = base.VIEW_SIZE // 2
            ys, xs = np.nonzero(obs[4] > 0)
            foes = []
            for x, y in zip(xs, ys):
                if int(round(float(obs[6, y, x]) * 14)) - 1 in classes:
                    foes.append((int(x) - half + view.x,
                                 int(y) - half + view.y))
            if not foes:
                return logits
            table = logits.clone().view(9, 9)
            for m in range(9):
                px, py = view.after_move(m)
                for fx, fy in foes:
                    dx, dy = px - fx, py - fy
                    dist = max(abs(dx), abs(dy))
                    if dist == 0 or dist > radius or not (
                            dx == 0 or dy == 0 or abs(dx) == abs(dy)):
                        continue
                    sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
                    x, y, clear = fx, fy, True
                    for _ in range(dist - 1):
                        x, y = x + sx, y + sy
                        j = base.AIM_TOWER_AT[y, x]
                        if base.AIM_WALLS[y, x] or (
                                j >= 0 and view.owner[j] != -1):
                            clear = False
                            break
                    if clear:
                        table[m] -= penalty
                        break
            return table.view_as(logits)

    return Agent
