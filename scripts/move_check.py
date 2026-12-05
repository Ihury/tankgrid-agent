"""Movimentos que falham: quantas vezes o tanque pede um movimento e fica
no lugar, e por quê (aliado, inimigo, forma, muro/torre).

    python scripts/move_check.py [N partidas] [A] [B]

Só instrumenta: joga pelo adaptador oficial e compara a posição antes e
depois de cada passo.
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
    while not game.done:
        acts, plan = {}, {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
                if t.team == a_team:
                    c["decisoes"] += 1
                    move, shoot = acts[t.id][0], acts[t.id][1]
                    if move:
                        dx, dy = DIRS[move]
                        dest = (t.x + dx, t.y + dy)
                        inside = 0 <= dest[0] < game.W and 0 <= dest[1] < game.H
                        tid = int(game.tank_at[dest[1], dest[0]]) if inside else -1
                        if not inside:
                            why = "borda"
                        elif tid >= 0:
                            why = "aliado" if game.tanks[tid].team == t.team else "inimigo"
                        elif game.walls[dest[1], dest[0]] or game.tower_at[dest[1], dest[0]] >= 0:
                            why = "muro/torre"
                        elif game.shape_at[dest[1], dest[0]] >= 0:
                            why = "forma"
                        else:
                            why = "livre"
                        plan[t.id] = ((t.x, t.y), dest, why, bool(shoot),
                                      t.reload <= 1)
        game.step(acts)
        for tid, (pos, dest, why, shoot, ready) in plan.items():
            t = game.tanks[tid]
            c["movimentos"] += 1
            if not t.alive:
                continue
            if (t.x, t.y) == pos:
                c["falhou"] += 1
                c["falhou:" + why] += 1
                if why == "livre":
                    tid2 = int(game.tank_at[dest[1], dest[0]])
                    if tid2 >= 0:
                        now = "aliado chegou antes" if game.tanks[tid2].team == t.team else "inimigo chegou antes"
                    elif game.shape_at[dest[1], dest[0]] >= 0:
                        now = "forma entrou"
                    else:
                        now = "nada lá depois"
                    c["  livre → " + now] += 1
                    if shoot and ready:
                        c["  livre → " + now + " (atirando)"] += 1
                if shoot and ready:
                    c["falhou atirando"] += 1
    s = game.summary()
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    a = sys.argv[2] if len(sys.argv) > 2 else "nos"
    b = sys.argv[3] if len(sys.argv) > 3 else "nos"
    with mp.get_context("spawn").Pool(4) as pool:
        res = pool.map(play, [(a, b, 1200000 + i) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot["partidas"]
    print(f"{a} x {b}, {g} partidas")
    for k, v in sorted(tot.items()):
        print(f"  {k:22s} {v / g:8.1f} por partida")
    print(f"  movimentos que falham: {100 * tot['falhou'] / tot['movimentos']:.1f}%")


if __name__ == "__main__":
    main()
