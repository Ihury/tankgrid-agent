"""Destino das balas do time A: torre, tanque, forma ou nada.

    python scripts/shots_check.py [N partidas] [A] [B]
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
    state = {"bullets": False}
    r_tower, r_tank, r_shape = game._damage_tower, game._damage_tank, \
        game._damage_shape
    r_phase = game._bullet_phase

    def tower(tw, amount, owner, team):
        if state["bullets"] and team == a_team and owner is not None \
                and owner >= 0 and tw.owner != a_team:
            c["balas em torre"] += 1
            c["dano em torre"] += min(amount, tw.hp)
        r_tower(tw, amount, owner, team)

    def tank(tk, amount, owner, team):
        if state["bullets"] and team == a_team and owner is not None \
                and owner >= 0 and tk.alive and tk.hp > 0:
            c["balas em tanque"] += 1
            c["dano em tanque"] += min(amount, tk.hp)
        r_tank(tk, amount, owner, team)

    def shape(sh, amount, owner):
        if state["bullets"] and owner is not None and owner >= 0 \
                and game.tanks[owner].team == a_team:
            c["balas em forma"] += 1
        r_shape(sh, amount, owner)

    def phase():
        state["bullets"] = True
        r_phase()
        state["bullets"] = False

    game._damage_tower, game._damage_tank = tower, tank
    game._damage_shape, game._bullet_phase = shape, phase
    seen = set()
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
        old = {id(b) for b in game.bullets}
        n_before = sum(1 for b in game.bullets)
        real_fire = game._fire
        fired = []

        def fire(tank_, d):
            n0 = len(game.bullets)
            real_fire(tank_, d)
            if tank_.team == a_team:
                fired.append(len(game.bullets) - n0)

        game._fire = fire
        game.step(acts)
        game._fire = real_fire
        c["balas disparadas"] += sum(fired)
        c["disparos"] += len(fired)
    s = game.summary()
    c["saldo"] += s["score"][a_team] - s["score"][1 - a_team]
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
        print(f"  {k:30s} {v / g:8.1f} por partida")
    hit = tot["balas em torre"] + tot["balas em tanque"] + tot["balas em forma"]
    print(f"  balas sem alvo: {(tot['balas disparadas'] - hit) / g:.1f} por partida")


if __name__ == "__main__":
    main()
