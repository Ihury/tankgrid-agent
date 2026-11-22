"""Bots programados com acesso ao estado do jogo (só para TREINO).

Servem a dois papéis: professor da fase de imitação (DAgger) e adversários
variados da liga de self-play. Nada daqui entra na submissão — o agente do
torneio só enxerga a observação.

`ScriptBot` avalia, para cada um dos 9 movimentos possíveis, a casa de
destino: valor do melhor tiro a partir dali (traçado de raio por cano,
respeitando a classe do tanque), perigo (linhas de tiro inimigas, balas a
caminho, torres e invasores) e progresso rumo ao objetivo do modo atual
(recuar, lutar, evitar, tomar torre, farmar).
"""
from __future__ import annotations

import numpy as np

from tankgrid.classes import (DIRS, bullet_damage, bullet_range, perpendicular,
                              reload_interval, rotate_dir)
from tankgrid.game import (INVADER, SHAPE_XP, TOWER_RANGE, TankGridGame, Tank,
                           chebyshev, quantize_dir)

W, H = 48, 30


def _misalign(dx: int, dy: int) -> int:
    ax, ay = abs(dx), abs(dy)
    return min(ax, ay, abs(ax - ay))


DEFAULTS = dict(
    tower_level=3,      # nível a partir do qual o tanque vai às torres
    late=0.25,          # fração do jogo após a qual todos vão às torres
    retreat_hp=0.35,    # recua abaixo desta fração de vida
    heal_to=0.85,       # fica na base até recuperar esta fração
    desired=3,          # distância preferida de combate
    engage=0.8,         # luta se força própria ≥ engage × força inimiga
    w_tower=5.0,        # valor de cada ponto de dano em torre
    w_tank=7.0,         # valor de cada ponto de dano em tanque
    w_danger=3.0,       # peso do perigo ao lutar
    lane=1.0,           # força da atração para a faixa da "sua" torre
    hunt=9,             # raio para considerar inimigos
    noise=0.0,          # prob. de ação aleatória
    spread=1,           # 1: cada tanque prefere a torre do seu slot
    ring=4,             # distância preferida de uma torre neutra
    hold_back=0,        # > 0: com 2 torres, não toma a 3ª antes deste passo
                        # (evita encerrar a partida cedo; aumenta o saldo)
    hold_lead=-1,       # ≥ 0: só segura se o inimigo não tem torre e a
                        # vantagem no placar é ≥ este valor
    group=0.0,          # > 0: o time anda junto e ataca a mesma torre
    focus=0,            # 1: o time inteiro atira no mesmo inimigo
    defend=0,           # 1: sem torre para tomar, fica perto das próprias
)


class ScriptBot:
    name = "script"

    def __init__(self, seed=None, **params):
        self.rng = np.random.default_rng(seed)
        self.p = dict(DEFAULTS)
        unknown = set(params) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"parâmetros desconhecidos: {unknown}")
        self.p.update(params)
        self._game = None
        self._version = -2

    def reset(self, seed=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self._game = None
        self._version = -2

    # ------------------------------------------------------------------ #
    def _sync(self, game: TankGridGame) -> None:
        if self._game is not game:
            self._game = game
            self._walls = game.walls.tolist()
            self._tower_at = game.tower_at.tolist()
            self._solid = game.solid.tolist()
            self._dist_base = [d.tolist() for d in game.dist_to_base]
            self._dist_tower = [d.tolist() for d in game.dist_to_tower]
            self._base = [b.tolist() for b in game.base]
            self._version = -2
        if self._version != game.version:
            self._version = game.version
            self._shape_at = game.shape_at.tolist()
            self._tank_at = game.tank_at.tolist()
            # Casas que as balas inimigas vão cruzar (por time alvo).
            self._bullet_cells = ({}, {})
            for b in game.bullets:
                dx, dy = DIRS[b.dir]
                cells = self._bullet_cells[1 - b.team]
                for k in range(1, min(4, b.cells_left) + 1):
                    x, y = b.x + k * dx, b.y + k * dy
                    if not (0 <= x < W and 0 <= y < H) or self._walls[y][x]:
                        break
                    w = b.damage * (1.0 if k <= 2 else 0.35)
                    cells[(x, y)] = cells.get((x, y), 0.0) + w

    def _team(self, game, team):
        """Centro do time, torre-alvo comum e inimigo em foco (por passo)."""
        key = (game.version, team)
        if getattr(self, "_team_key", None) == key:
            return self._team_ctx
        allies = [t for t in game.tanks if t.alive and t.team == team]
        ctx = {"centroid": None, "tower": None, "focus": None}
        if allies:
            ctx["centroid"] = (round(sum(t.x for t in allies) / len(allies)),
                               round(sum(t.y for t in allies) / len(allies)))
            cands = [t for t in game.towers if t.owner != team]
            if cands:
                ctx["tower"] = min(cands, key=lambda t: (sum(
                    self._dist_tower[t.index][a.y][a.x] for a in allies)
                    - (4 if t.owner < 0 else 0), t.index))
            seen = [e for e in game.tanks if e.alive and e.team != team
                    and any(chebyshev(a.x, a.y, e.x, e.y) <= 9
                            for a in allies)]
            if seen:
                ctx["focus"] = min(seen, key=lambda e: (e.hp, e.id))
        self._team_key, self._team_ctx = key, ctx
        return ctx

    def _free(self, x, y) -> bool:
        return (0 <= x < W and 0 <= y < H and not self._solid[y][x]
                and self._shape_at[y][x] < 0 and self._tank_at[y][x] < 0)

    # ------------------------------------------------------------------ #
    def _ray(self, game, tank, sx, sy, d, reach, dmg, pierce, tower_w):
        """Valor de uma bala que parte de (sx, sy) na direção `d`."""
        dx, dy = DIRS[d]
        x, y = sx, sy
        value = 0.0
        team = tank.team
        for k in range(1, reach + 1):
            x += dx
            y += dy
            if not (0 <= x < W and 0 <= y < H) or self._walls[y][x]:
                break
            t = self._tower_at[y][x]
            if t >= 0:
                tower = game.towers[t]
                if tower.owner == team:
                    continue
                if self._holding_back(game, team):
                    return value - 80.0
                v = tower_w * min(dmg, tower.hp)
                if dmg >= tower.hp:
                    v += 60.0
                return value + v
            s = self._shape_at[y][x]
            if s >= 0:
                shape = game.shapes[s]
                xp = SHAPE_XP[shape.kind]
                if dmg >= shape.hp:
                    v = xp + 1.0
                else:
                    v = xp * dmg / (shape.hp + 1e-6) * 0.8
                if shape.kind == INVADER and chebyshev(
                        tank.x, tank.y, x, y) <= 4:
                    v += 12.0
                # Formas longe podem sair da linha antes de a bala chegar.
                v *= 1.0 if k <= 2 else 0.9 if k <= 4 else 0.75
                value += v
                if not pierce:
                    return value
                continue
            e = self._tank_at[y][x]
            if e >= 0 and game.tanks[e].team != team:
                enemy = game.tanks[e]
                p_hit = 0.75 if k <= 2 else 0.5 if k <= 4 else \
                    0.35 if k <= 6 else 0.22
                v = self.p["w_tank"] * min(dmg, enemy.hp)
                if dmg >= enemy.hp:
                    v += 30.0 + 0.2 * enemy.xp
                return value + v * p_hit
        return value

    def _best_shot(self, game, tank, px, py, reach, dmg, tower_w):
        """Melhor direção de tiro a partir de (px, py): (valor, direção)."""
        klass = tank.klass
        best_v, best_d = 0.0, 0
        for aim in range(1, 9):
            v = 0.0
            for rot, lateral, mult in klass.barrels:
                d = rotate_dir(aim, rot)
                sx, sy = px, py
                if lateral:
                    qx, qy = perpendicular(d)
                    lx, ly = sx + lateral * qx, sy + lateral * qy
                    if 0 <= lx < W and 0 <= ly < H and not self._solid[ly][lx]:
                        sx, sy = lx, ly
                v += self._ray(game, tank, sx, sy, d, reach, dmg * mult,
                               klass.pierce, tower_w)
            if v > best_v:
                best_v, best_d = v, aim
        return best_v, best_d

    def _line_clear(self, ax, ay, bx, by) -> bool:
        """Linha reta (alinhada) de a até b sem muro nem forma no meio."""
        dx = (bx > ax) - (bx < ax)
        dy = (by > ay) - (by < ay)
        x, y = ax + dx, ay + dy
        while (x, y) != (bx, by):
            if self._walls[y][x] or self._shape_at[y][x] >= 0:
                return False
            x += dx
            y += dy
        return True

    def _danger(self, game, tank, px, py, enemies, w_danger) -> float:
        team = tank.team
        danger = self._bullet_cells[team].get((px, py), 0.0) * 8.0
        if self._base[1 - team][py][px]:
            danger += 40.0
        for e in enemies:
            ed = max(abs(e.x - px), abs(e.y - py))
            eklass = e.klass
            if not eklass.barrels:
                if ed <= 4:
                    danger += 5.0 * (5 - ed)
                continue
            if ed > bullet_range(eklass, e.points) or ed == 0:
                continue
            if _misalign(e.x - px, e.y - py) == 0 and self._line_clear(
                    e.x, e.y, px, py):
                edmg = bullet_damage(eklass, e.points) * max(
                    m for _, _, m in eklass.barrels)
                near = 1.4 if ed <= 2 else 1.0 if ed <= 4 else 0.6
                ready = 1.0 if e.reload <= 1 else 0.5
                danger += w_danger * edmg * near * ready
        for tower in game.towers:
            if tower.owner == 1 - team and tower.distance(px, py) <= \
                    TOWER_RANGE:
                danger += 2.5
        return danger

    # ------------------------------------------------------------------ #
    def _holding_back(self, game, team) -> bool:
        hb = self.p["hold_back"]
        if not hb or game.step_count >= hb or sum(
                t.owner == team for t in game.towers) < 2:
            return False
        lead = self.p["hold_lead"]
        if lead < 0:
            return True
        return all(t.owner != 1 - team for t in game.towers) and \
            game.score[team] - game.score[1 - team] >= lead

    def _target_tower(self, game, tank):
        team = tank.team
        cands = [t for t in game.towers if t.owner != team]
        if not cands or self._holding_back(game, team):
            return None
        if self.p["group"] > 0:
            return self._team(game, team)["tower"]
        def cost(t):
            c = self._dist_tower[t.index][tank.y][tank.x]
            if self.p["spread"] and t.index == tank.slot:
                c -= 12
            if t.owner < 0:
                c -= 3          # neutras primeiro: não revidam
            return c
        return min(cands, key=cost)

    def _pick_shape(self, game, tank, radius=12):
        best, best_c = None, 1e9
        x0, x1 = max(0, tank.x - radius), min(W, tank.x + radius + 1)
        y0, y1 = max(0, tank.y - radius), min(H, tank.y + radius + 1)
        lane_y = (5.5, 14.5, 23.5)[tank.slot] if tank.slot < 3 else tank.y
        for y in range(y0, y1):
            row = self._shape_at[y]
            for x in range(x0, x1):
                s = row[x]
                if s < 0:
                    continue
                shape = game.shapes[s]
                if not shape.alive or shape.kind == INVADER:
                    continue
                dx, dy = x - tank.x, y - tank.y
                c = max(abs(dx), abs(dy)) + 1.5 * _misalign(dx, dy)
                c -= 0.15 * SHAPE_XP[shape.kind]
                c += 0.12 * self.p["lane"] * abs(y - lane_y)
                if c < best_c:
                    best, best_c = shape, c
        return best

    # ------------------------------------------------------------------ #
    def act(self, game: TankGridGame, tank: Tank):
        move, shoot, _, _ = self.act_full(game, tank)
        return (move, shoot, 0)

    @staticmethod
    def _onehot(move, shoot):
        scores = [-1e9] * 9
        scores[move] = 0.0
        return move, shoot, scores, [shoot] * 9

    def act_full(self, game: TankGridGame, tank: Tank):
        """Ação e, para a imitação com rótulos suaves, a nota de cada um
        dos 9 movimentos e o melhor tiro associado a cada um."""
        if not tank.alive:
            return self._onehot(0, 0)
        p = self.p
        if p["noise"] and self.rng.random() < p["noise"]:
            return self._onehot(int(self.rng.integers(9)),
                                int(self.rng.integers(9)))
        self._sync(game)
        team = tank.team
        klass = tank.klass
        if not klass.barrels:
            m, s, _ = self._smasher(game, tank)
            return self._onehot(m, s)
        reach = bullet_range(klass, tank.points)
        dmg = bullet_damage(klass, tank.points)
        hp_frac = tank.hp / tank.max_hp
        enemies = [e for e in game.tanks if e.alive and e.team != team]
        near = [e for e in enemies
                if chebyshev(tank.x, tank.y, e.x, e.y) <= p["hunt"]]
        ctx = self._team(game, team) if (p["group"] > 0 or p["focus"]) \
            else None
        focus = ctx["focus"] if (ctx and p["focus"]) else None
        if focus is not None and focus not in near and chebyshev(
                tank.x, tank.y, focus.x, focus.y) <= p["hunt"] + 5:
            near.append(focus)
        centroid = ctx["centroid"] if (ctx and p["group"] > 0) else None
        own_towers = [t for t in game.towers if t.owner == team] \
            if p["defend"] else []
        dist_base = self._dist_base[team]
        d_base = dist_base[tank.y][tank.x]
        owners = [t.owner for t in game.towers]
        urgent = all(o == 1 - team for o in owners) and \
            game.hold[1 - team] > 40

        # ---- modo ----
        retreat_hp = p["retreat_hp"] * (0.5 if urgent else 1.0)
        target_tower = None
        target_enemy = None
        target_shape = None
        w_danger = p["w_danger"]
        tower_w = 1.0
        if hp_frac < retreat_hp or (hp_frac < p["heal_to"] and d_base <= 3
                                    and not urgent and not near):
            mode = "retreat"
            w_danger = 8.0
        elif near and not urgent:
            target_enemy = min(near, key=lambda e: (
                chebyshev(tank.x, tank.y, e.x, e.y) + 4.0 * e.hp / e.max_hp))
            if focus is not None and focus in near:
                target_enemy = focus
            mine = self._power(tank)
            for a in game.tanks:
                if a.alive and a.team == team and a.id != tank.id and \
                        chebyshev(a.x, a.y, target_enemy.x,
                                  target_enemy.y) <= 9:
                    mine += self._power(a)
            for t in game.towers:
                if t.owner == team and t.distance(
                        target_enemy.x, target_enemy.y) <= TOWER_RANGE:
                    mine += 4.0
            theirs = sum(self._power(e) for e in near)
            if mine >= p["engage"] * theirs:
                mode = "fight"
            else:
                mode = "avoid"
                w_danger = 8.0
        else:
            late = game.step_count > p["late"] * game.config.max_steps
            if tank.level >= p["tower_level"] or late or urgent:
                target_tower = self._target_tower(game, tank)
            if target_tower is not None:
                mode = "tower"
            else:
                mode = "farm"
        if mode in ("tower", "fight") or urgent:
            tower_w = p["w_tower"]
        elif tank.level >= p["tower_level"]:
            tower_w = 0.6 * p["w_tower"]
        if mode == "farm" or (mode == "tower" and False):
            target_shape = self._pick_shape(game, tank)

        ready = tank.reload <= 1 and tank.burst_left == 0
        best_score, best_move, best_shoot = -1e18, 0, 0
        scores = [-1e9] * 9
        shots = [0] * 9
        fallback = 0
        if near:
            e = min(near, key=lambda e: chebyshev(tank.x, tank.y, e.x, e.y))
        for move in range(9):
            dx, dy = DIRS[move]
            px, py = tank.x + dx, tank.y + dy
            if move:
                if not self._free(px, py):
                    continue
                if klass.speed > 1 and self._free(px + dx, py + dy):
                    px, py = px + dx, py + dy
            sv, sd = self._best_shot(game, tank, px, py, reach, dmg, tower_w)
            score = sv * (1.0 if ready else 0.45)
            score -= self._danger(game, tank, px, py, enemies, w_danger)
            if mode == "retreat":
                score -= 6.0 * dist_base[py][px]
            elif mode == "fight":
                ex, ey = target_enemy.x, target_enemy.y
                dist = max(abs(ex - px), abs(ey - py))
                score -= 2.5 * _misalign(ex - px, ey - py)
                score -= 1.2 * abs(dist - p["desired"])
            elif mode == "avoid":
                dmin = min(max(abs(e.x - px), abs(e.y - py)) for e in near)
                score += 3.0 * dmin - 1.0 * dist_base[py][px]
            elif mode == "tower":
                k = target_tower.index
                ring = p["ring"] if target_tower.owner < 0 else min(reach, 7)
                dt = self._dist_tower[k][py][px]
                score -= 3.0 * abs(dt - ring) if dt > ring else \
                    1.0 * (ring - dt)
            elif target_shape is not None:
                sx, sy = target_shape.x, target_shape.y
                dist = max(abs(sx - px), abs(sy - py))
                score -= 1.5 * _misalign(sx - px, sy - py)
                score -= 0.6 * abs(dist - 2)
            else:
                # Nada para farmar por perto: avança para o centro.
                score -= 2.0 * self._dist_tower[min(tank.slot, 2)][py][px]
            if centroid is not None and mode != "retreat":
                score -= p["group"] * max(0, max(
                    abs(px - centroid[0]), abs(py - centroid[1])) - 3)
            if own_towers and mode == "farm":
                score -= 1.5 * max(0, min(
                    self._dist_tower[t.index][py][px]
                    for t in own_towers) - 6)
            if move == 0:
                score -= 0.3            # leve preferência por se mexer
            score += 0.05 * self.rng.random()
            if sv <= 0:
                # Sem alvo na linha: atira rumo ao inimigo mais próximo.
                sd = quantize_dir(e.x - px, e.y - py) if near else 0
            scores[move] = score
            shots[move] = sd
            if score > best_score:
                best_score, best_move, best_shoot = score, move, sd
        return best_move, best_shoot, scores, shots

    @staticmethod
    def _power(t: Tank) -> float:
        klass = t.klass
        if not klass.barrels:
            return t.hp * 0.5
        dps = bullet_damage(klass, t.points) * sum(
            m for _, _, m in klass.barrels[:2]) * klass.burst / \
            reload_interval(klass, t.points)
        return max(0.0, t.hp) * dps

    def _smasher(self, game, tank):
        """Esmagador: encosta no alvo mais próximo e investe."""
        team = tank.team
        best, best_d = None, 99
        for e in game.tanks:
            if e.alive and e.team != team:
                d = chebyshev(tank.x, tank.y, e.x, e.y)
                if d < best_d and d <= 10:
                    best, best_d = (e.x, e.y), d
        if best is None:
            tower = self._target_tower(game, tank)
            if tower is not None:
                best = min(tower.cells, key=lambda c: chebyshev(
                    c[0], c[1], tank.x, tank.y))
                best_d = chebyshev(tank.x, tank.y, *best)
                if best_d > 4:
                    dist = self._dist_tower[tower.index]
                    move, val = 0, dist[tank.y][tank.x]
                    for d in range(1, 9):
                        dx, dy = DIRS[d]
                        nx, ny = tank.x + dx, tank.y + dy
                        if self._free(nx, ny) and dist[ny][nx] < val:
                            move, val = d, dist[ny][nx]
                    return (move, 0, 0)
        if best is None:
            return (int(self.rng.integers(9)), 0, 0)
        d = quantize_dir(best[0] - tank.x, best[1] - tank.y)
        return (d, d if 1 < best_d <= 4 else 0, 0)


PRESETS = {
    "teacher": {},
    "rush": dict(tower_level=1, late=0.0),
    "farm6": dict(tower_level=6, late=0.4),
    "farm9": dict(tower_level=9, late=0.5),
    "brawler": dict(engage=0.4, desired=2, retreat_hp=0.25, hunt=12),
    "coward": dict(engage=1.6, retreat_hp=0.55),
    "stack": dict(spread=0),
    "noisy": dict(noise=0.15),
    "saldo": dict(hold_back=700),
    # Estilos de time que a política não enfrenta no self-play.
    "deathball": dict(group=1.5, focus=1, spread=0),
    "rushball": dict(group=1.5, focus=1, spread=0, tower_level=1, late=0.0),
    "lateball": dict(group=1.5, focus=1, spread=0, tower_level=7,
                     late=0.35),
    "hunter": dict(group=1.5, focus=1, hunt=14, engage=0.4, desired=2,
                   tower_level=9, late=0.45),
    "turtle": dict(defend=1, engage=1.0, tower_level=2, retreat_hp=0.45),
    "focus": dict(focus=1),
    "saldo0": dict(hold_back=700, hold_lead=0),
    "saldo60": dict(hold_back=700, hold_lead=60),
}


def make_script_bot(spec: str, seed=None):
    """`teacher`, `rush`... ou `teacher,tower_level=4,engage=1.0`."""
    parts = spec.split(",")
    params = {}
    for part in parts:
        if "=" in part:
            k, v = part.split("=")
            params[k] = type(DEFAULTS[k])(float(v))
        else:
            params.update(PRESETS[part])
    return ScriptBot(seed=seed, **params)
