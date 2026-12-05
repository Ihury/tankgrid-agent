"""De onde vem o dano e as mortes dos tanques do time A.

    python scripts/damage_check.py [N partidas] [A] [B]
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
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    c = Counter()
    last = {}           # tanque → fonte do último dano
    real = game._damage_tank

    def spy(tank, amount, owner, team):
        if tank.alive and tank.hp > 0:
            if owner is None:
                src = "invasor/base"
            elif owner < 0:
                src = "torre"
            else:
                src = "tanque"
            side = "A" if tank.team == a_team else "B"
            c[f"dano em {side}: {src}"] += amount
            last[tank.id] = src
        real(tank, amount, owner, team)

    game._damage_tank = spy
    while not game.done:
        acts = {}
        alive = {t.id: t.alive for t in game.tanks}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
            else:
                c[f"tanque-passos morto {'A' if t.team == a_team else 'B'}"] += 1
        lv = {t.id: t.level for t in game.tanks}
        game.step(acts)
        for t in game.tanks:
            if alive[t.id] and not t.alive:
                side = "A" if t.team == a_team else "B"
                c[f"mortes {side}: {last.get(t.id, '?')}"] += 1
                c[f"mortes {side}"] += 1
                c[f"níveis perdidos {side}"] += lv[t.id] - t.level
                near = min(tw.distance(t.x, t.y) for tw in game.towers)
                c[f"mortes {side} a até 6 casas de torre"] += near <= 6
    for t in game.tanks:
        c[f"nível final {'A' if t.team == a_team else 'B'}"] += t.level / 3
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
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
        print(f"  {k:42s} {v / g:8.1f} por partida")


if __name__ == "__main__":
    main()
