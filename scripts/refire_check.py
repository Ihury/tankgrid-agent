"""Depois que o adversário toma uma torre nossa, quanto tempo levamos para
voltar a acertá-la? (Uma bala nossa atravessa a torre enquanto ela é nossa;
se chegar logo depois da troca de dono, já conta dano.)

    python scripts/refire_check.py [N partidas] [A] [B]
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
    from tankgrid.classes import DIRS
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    c = Counter()
    lost_at = {}        # torre → passo em que o adversário a tomou
    won_at = {}         # torre → passo em que nós a tomamos
    real = game._damage_tower

    def spy(tower, amount, owner, team):
        k = game.towers.index(tower)
        if team == a_team and tower.owner != a_team and k in lost_at:
            d = game.step_count - lost_at.pop(k)
            c["retomadas: 1º acerto"] += 1
            c["  atraso do 1º acerto (soma de passos)"] += d
            c[f"  1º acerto {min(d, 6)}{'+' if d >= 6 else ''} passos depois"] += 1
        before = tower.owner
        real(tower, amount, owner, team)
        if before == a_team and tower.owner != a_team:
            lost_at[k] = game.step_count

    game._damage_tower = spy

    def lined(tank, k):
        """O tanque tem linha (8 direções, sem muro) até a torre k?"""
        for d in range(1, 9):
            dx, dy = DIRS[d]
            x, y = tank.x, tank.y
            for _ in range(20):
                x, y = x + dx, y + dy
                if not (0 <= x < game.W and 0 <= y < game.H) or game.walls[y, x]:
                    break
                if game.tower_at[y, x] == k:
                    return True
                if game.tower_at[y, x] >= 0:
                    break
        return False

    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
        owners = [tw.owner for tw in game.towers]
        hp = [tw.hp for tw in game.towers]
        mine = [t for t in game.tanks if t.alive and t.team == a_team]
        lines = [sum(lined(t, k) for t in mine) for k in range(3)]
        game.step(acts)
        for k, tw in enumerate(game.towers):
            if owners[k] == a_team and tw.owner != a_team:
                c["torres perdidas"] += 1
                c["  tanques nossos com linha na hora da perda"] += lines[k]
                c[f"  perdas com {lines[k]} tanques em linha"] += 1
                if k in won_at:
                    c["  passos que a torre ficou nossa (soma)"] += \
                        game.step_count - 1 - won_at.pop(k)
            if owners[k] != a_team and tw.owner == a_team:
                won_at[k] = game.step_count - 1
                c["torres tomadas"] += 1
                lost_at.pop(k, None)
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
