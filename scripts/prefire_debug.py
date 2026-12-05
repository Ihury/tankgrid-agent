"""Tiro antecipado na torre nossa que vai cair: teto (oráculo que conhece o
passo da queda) e o que a regra `prefire` do agente faz.

    python scripts/prefire_debug.py [N partidas] [opções cfg do time A]
"""
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    opts, seed = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.classes import DIRS
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    spec = f"cfg:{opts}:checkpoints/policy.pt" if opts else "nos"
    bots = {a_team: make(spec, seed + 1), 1 - a_team: make("nos", seed + 2)}
    agent = bots[a_team].agent
    c = Counter()
    flips = {0: [], 1: [], 2: []}       # passos em que perdemos cada torre
    chances = []    # (passo, torre, chegada, atirou nela?, regra?, alvo que tinha)
    hp_log = []
    grid = Counter()
    real = game._damage_tower

    def spy(tower, amount, owner, team):
        before = tower.owner
        real(tower, amount, owner, team)
        if before == a_team and tower.owner != a_team:
            flips[game.towers.index(tower)].append(game.step_count)

    game._damage_tower = spy

    def scan(tank, d):
        """O que a bala do cano principal encontra: ('own', k, dist),
        ('foe', k, dist), ('tank',), ('shape',) ou None."""
        dx, dy = DIRS[d]
        x, y = tank.x, tank.y
        first_own = None
        for k in range(1, 9 + 2 * tank.points[4] + 14):
            x, y = x + dx, y + dy
            if not (0 <= x < game.W and 0 <= y < game.H) or game.walls[y, x]:
                break
            j = int(game.tower_at[y, x])
            if j >= 0:
                if game.towers[j].owner == a_team:
                    if first_own is None:
                        first_own = ("own", j, k)
                    continue
                return first_own or ("foe", j, k)
            if game.shape_at[y, x] >= 0:
                return first_own or ("shape",)
            o = int(game.tank_at[y, x])
            if o >= 0 and game.tanks[o].team != a_team:
                return first_own or ("tank",)
        return first_own

    while not game.done:
        acts = {}
        marks = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
                if t.team == a_team:
                    marks[t.id] = bool(getattr(agent, "prefire_last", False))
        hp_now = [tw.hp for tw in game.towers]
        hp_log.append(hp_now)
        own_now = [tw.owner == a_team for tw in game.towers]
        s = game.step_count
        ready = {t.id: t.alive and t.reload <= 1 and t.burst_left == 0
                 for t in game.tanks if t.team == a_team}
        game.step(acts)
        # depois do movimento: de onde o tiro saiu de fato
        for t in game.tanks:
            if t.team != a_team or not ready.get(t.id):
                continue
            shoot = acts[t.id][1]
            c["tanque-passos com arma pronta"] += 1
            # (a posição já é a de depois do movimento; a torre pode ter
            #  mudado de dono neste passo, então olha pelo histórico)
            best = None
            for d in range(1, 9):
                hit = scan(t, d)
                if hit and hit[0] == "own":
                    if best is None or hit[2] < best[2]:
                        best = hit + (d,)
            if best is None:
                continue
            _, k, dist, d = best
            if not own_now[k]:
                continue            # virou nossa neste passo
            past = hp_log[max(0, len(hp_log) - 4)][k]
            chances.append((s, k, s + (dist + 1) // 2 - 1, shoot == d,
                            marks.get(t.id, False), hp_now[k],
                            past > hp_now[k] + 1e-6, (dist + 1) // 2))
    for s, k, land, shot, rule, hp, hit, fly in chances:
        nxt = [f for f in flips[k] if f >= s]
        good = bool(nxt) and nxt[0] <= land
        for H in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 99.0):
            for need_hit in (0, 1):
                if hp <= H * fly and (hit or not need_hit):
                    grid[(H, need_hit, "n")] += 1
                    grid[(H, need_hit, "ok")] += good
        if good:
            c["oráculo: tiros que chegariam depois da queda"] += 1
            c["  desses, o agente atirou na torre"] += shot
        if shot:
            c["tiros através de torre nossa"] += 1
            c["  chegaram depois da queda (valeram)"] += good
        if rule:
            c["regra prefire acionada (arma pronta)"] += 1
            c["  acertou o tempo"] += good
            if nxt and not good:
                c["  cedo demais (soma de passos de erro)"] += nxt[0] - land
    for (H, need_hit, what), v in grid.items():
        c[f"gatilho vida<={H:g}×voo{' e apanhando' if need_hit else ''}: {what}"] += v
    c["torres perdidas"] += sum(len(v) for v in flips.values())
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    opts = sys.argv[2] if len(sys.argv) > 2 else ""
    with mp.get_context("spawn").Pool(2) as pool:
        res = pool.map(play, [(opts, 1200000 + i) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot["partidas"]
    print(f"{opts or 'nos'}, {g} partidas")
    for k, v in sorted(tot.items()):
        print(f"  {k:48s} {v / g:8.1f} por partida")


if __name__ == "__main__":
    main()
