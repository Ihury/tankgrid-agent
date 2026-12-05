"""Torre atrás de uma forma: com que frequência o tanque, com a arma pronta
e sem torre alheia em linha, tem uma torre alheia tapada só por formas, e
o que ele faz nessa hora.

    python scripts/blocked_check.py [N partidas] [A] [B]
"""
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    spec_a, spec_b, seed = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from vs_teams import make
    from agent import (AimView, BARRELS, N_SPATIAL, DIRS, MAP_W, MAP_H,
                       AIM_WALLS, AIM_TOWER_AT)
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    bot = bots[a_team]
    c = Counter()
    flips = {0: [], 1: [], 2: []}       # passos em que perdemos cada torre
    idle = []                           # (passo, torre, chegada, vida)
    real = game._damage_tower

    def spy(tower, amount, owner, team):
        before = tower.owner
        real(tower, amount, owner, team)
        if before == a_team and tower.owner != a_team:
            flips[game.towers.index(tower)].append(game.step_count)

    game._damage_tower = spy

    def blocked(view, pos, aim):
        """Nº de formas entre o tanque e uma torre alheia nessa mira (cano
        principal), ou 0 se não há torre atrás de formas."""
        dx, dy = DIRS[aim]
        x, y = pos
        shapes = 0
        for k in range(1, view.reach + 1):
            x, y = x + dx, y + dy
            if not (0 <= x < MAP_W and 0 <= y < MAP_H) or AIM_WALLS[y, x]:
                return 0
            j = AIM_TOWER_AT[y, x]
            if j >= 0:
                if view.owner[j] != 1:
                    return shapes
                continue
            if view.shape_rate(x, y) > 0:
                shapes += 1
            elif view.window(4, x, y) > 0:
                return 0
        return 0

    while not game.done:
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            acts[t.id] = bots[t.team].act(game, t)
            if t.team != a_team:
                continue
            obs = bot._builder.observe(t.id)
            if float(obs[N_SPATIAL + 2, 0, 0]) < 0.5:
                continue
            view = AimView(obs)
            if not BARRELS[view.cls]:
                continue
            c["decisões com arma pronta"] += 1
            move, shoot = divmod(int(bot.agent.last_action), 9)
            pos = view.after_move(move)
            if any(view.hits(pos, a)[0] for a in range(1, 9)):
                c["  com torre alheia em linha"] += 1
                continue
            c["  sem torre alheia em linha"] += 1
            hit = view.hits(pos, shoot) if shoot else (False, 0, 0.0)
            c["    atirou em tanque"] += bool(hit[1])
            c["    atirou em forma"] += bool(hit[2] and not hit[1])
            c["    atirou em nada"] += bool(shoot and not hit[1] and not hit[2])
            c["    não atirou"] += not shoot
            if not hit[1]:
                # tiro perdido (forma, nada ou nenhum): passaria por torre nossa?
                own = [k for k in range(3) if view.owner[k] == 1]
                best = None
                for a in range(1, 9):
                    for k, dist in view.own_shots(pos, a, own):
                        if best is None or dist < best[1]:
                            best = (k, dist)
                if best is not None:
                    c["    tiro perdido com torre nossa em linha"] += 1
                    idle.append((game.step_count, best[0],
                                 game.step_count + (best[1] + 1) // 2 - 1,
                                 game.towers[best[0]].hp))
            tapped = {a: blocked(view, pos, a) for a in range(1, 9)}
            tapped = {a: n for a, n in tapped.items() if n}
            if not tapped:
                continue
            c["    com torre alheia atrás de formas"] += 1
            c["      atrás de uma forma só"] += min(tapped.values()) == 1
            c["      atirou nessa direção"] += shoot in tapped
        game.step(acts)
    for s_, k, land, hp in idle:
        nxt = [f for f in flips[k] if f >= s_]
        good = bool(nxt) and nxt[0] <= land
        c["    desses, chegaria depois da queda (oráculo)"] += good
        for H in (2, 3, 4, 6, 99):
            if hp <= H * (land - s_ + 1):
                c[f"      gatilho vida<={H}×voo: n"] += 1
                c[f"      gatilho vida<={H}×voo: certos"] += good
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    a = sys.argv[2] if len(sys.argv) > 2 else "nos"
    b = sys.argv[3] if len(sys.argv) > 3 else "nos"
    with mp.get_context("spawn").Pool(2) as pool:
        res = pool.map(play, [(a, b, 1200000 + i) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot["partidas"]
    print(f"{a} x {b}, {g} partidas")
    for k, v in sorted(tot.items()):
        print(f"  {k:46s} {v / g:8.1f} por partida")


if __name__ == "__main__":
    main()
