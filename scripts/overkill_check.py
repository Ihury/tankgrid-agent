"""Tiros desperdiçados em torre que já ia cair: bala nossa que estava a
caminho de uma torre alheia e, quando chegou, a torre já era nossa (a bala
atravessa a torre do próprio time).

    python scripts/overkill_check.py [N partidas] [A] [B]

Só instrumenta o motor (acompanha cada bala do time A desde o disparo).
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
    live = {}       # id(bala) → (bala, torre-alvo ou None, passo do disparo)

    def target(b):
        dx, dy = DIRS[b.dir]
        x, y = b.x, b.y
        for _ in range(b.cells_left):
            x, y = x + dx, y + dy
            if not (0 <= x < game.W and 0 <= y < game.H) or game.walls[y, x]:
                return None
            k = int(game.tower_at[y, x])
            if k >= 0 and game.towers[k].owner != b.team:
                return k
        return None

    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
                if t.team == a_team and acts[t.id][1] and t.reload <= 1:
                    c["disparos (arma pronta)"] += 1
                    # havia tanque inimigo em alguma das 8 linhas, a até 8 casas?
                    hit = False
                    for d in range(1, 9):
                        dx, dy = DIRS[d]
                        x, y = t.x, t.y
                        for _ in range(8):
                            x, y = x + dx, y + dy
                            if not (0 <= x < game.W and 0 <= y < game.H) \
                                    or game.solid[y, x] or game.shape_at[y, x] >= 0:
                                break
                            o = int(game.tank_at[y, x])
                            if o >= 0:
                                hit = hit or game.tanks[o].team != t.team
                                break
                    c["  desses, com tanque inimigo em linha"] += hit
        owners = [tw.owner for tw in game.towers]
        game.step(acts)
        now = {id(b) for b in game.bullets}
        for key in [k for k in live if k not in now]:
            b, k, born = live.pop(key)
            if k is not None:
                c["balas rumo a torre"] += 1
                if owners[k] == a_team:     # já era nossa antes deste passo
                    c["balas que chegaram com a torre já nossa"] += 1
                    c["  voo dessas balas (passos)"] += game.step_count - born
        for b in game.bullets:
            if id(b) not in live and b.team == a_team and b.owner >= 0:
                live[id(b)] = (b, target(b), game.step_count)
        for k, tw in enumerate(game.towers):
            if tw.owner == a_team and owners[k] != a_team:
                c["capturas"] += 1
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
