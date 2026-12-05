"""Aproveitamento por classe: dano em torre por tanque-passo, comparado ao
máximo da classe (dano da bala × canos da frente ÷ recarga).

    python scripts/class_check.py [N partidas] [A] [B]

Conta os tanques dos dois times quando A e B são o mesmo agente.
"""
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    spec_a, spec_b, seed, both = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.classes import bullet_damage, reload_interval
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    c = Counter()
    state = {"bullets": False}
    r_tower, r_phase, r_fire = game._damage_tower, game._bullet_phase, game._fire
    count = lambda team: both or team == a_team

    def tower(tw, amount, owner, team):
        if owner is not None and owner >= 0 and tw.owner != team and count(team):
            key = game.tanks[owner].klass.key
            c[(key, "dano em torre")] += min(amount, tw.hp)
            if state["bullets"]:
                c[(key, "balas em torre")] += 1
        r_tower(tw, amount, owner, team)

    def phase():
        state["bullets"] = True
        r_phase()
        state["bullets"] = False

    def fire(tank, d):
        n0 = len(game.bullets)
        r_fire(tank, d)
        if count(tank.team):
            c[(tank.klass.key, "disparos")] += 1
            c[(tank.klass.key, "balas")] += len(game.bullets) - n0

    game._damage_tower, game._bullet_phase, game._fire = tower, phase, fire
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
                if count(t.team):
                    k = t.klass
                    c[(k.key, "tanque-passos")] += 1
                    front = sum(m for rot, _, m in k.barrels if rot == 0)
                    c[(k.key, "teto de dano")] += bullet_damage(k, t.points) \
                        * front * k.burst / reload_interval(k, t.points)
                    foe = any(tw.owner != t.team for tw in game.towers)
                    c[(k.key, "passos com torre alheia")] += foe
        game.step(acts)
    for t in game.tanks:
        if count(t.team):
            c[(t.klass.key, "tanques no fim")] += 1
    c[("", "partidas")] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    a = sys.argv[2] if len(sys.argv) > 2 else "nos"
    b = sys.argv[3] if len(sys.argv) > 3 else "nos"
    with mp.get_context("spawn").Pool(12) as pool:
        res = pool.map(play, [(a, b, 1200000 + i, a == b) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot[("", "partidas")]
    print(f"{a} x {b}, {g} partidas")
    keys = sorted({k for k, _ in tot if k}, key=lambda k: -tot[(k, "tanque-passos")])
    print(f"{'classe':14s} {'t-passos':>9s} {'no fim':>6s} {'disp/p':>7s} {'dano/p':>7s} {'teto':>6s} {'uso':>5s} {'balas torre/disp':>16s}")
    for k in keys:
        steps = tot[(k, "tanque-passos")]
        dmg = tot[(k, "dano em torre")] / steps
        cap = tot[(k, "teto de dano")] / steps
        print(f"{k:14s} {steps / g:9.0f} {tot[(k, 'tanques no fim')] / g:6.2f} "
              f"{tot[(k, 'disparos')] / steps:7.2f} {dmg:7.2f} {cap:6.2f} "
              f"{dmg / cap:5.0%} {tot[(k, 'balas em torre')] / max(1, tot[(k, 'disparos')]):16.2f}")


if __name__ == "__main__":
    main()
