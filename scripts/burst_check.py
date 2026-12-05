"""Rajada do Caçador: o segundo tiro sai um passo depois, na mesma direção,
da casa em que o tanque estiver. Quantos primeiros e segundos tiros acertam
torre, e o que o tanque fez entre um e outro.

    python scripts/burst_check.py [N partidas] [A] [B]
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
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    c = Counter()
    live = []          # (bala, rótulo, id do tanque)
    first = {}         # tanque -> (posição no 1º tiro, bala do 1º tiro)
    pairs = []         # (bala 1, bala 2, andou?)
    r_fire = game._fire

    def fire(tank, d):
        n0 = len(game.bullets)
        burst = tank.burst_left > 0
        r_fire(tank, d)
        if not (both or tank.team == a_team) or tank.klass.burst < 2:
            return
        b = game.bullets[n0]
        if burst:
            pos, b1 = first.pop(tank.id, (None, None))
            if b1 is not None:
                pairs.append((b1, b, pos != (tank.x, tank.y)))
        else:
            first[tank.id] = ((tank.x, tank.y), b)
        live.append(b)

    game._fire = fire
    end, tower_of, seen = {}, {}, set()
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
        game.step(acts)
        for b in [b for b in live if not b.alive]:
            k = int(game.tower_at[b.y, b.x]) \
                if 0 <= b.x < game.W and 0 <= b.y < game.H else -1
            end[id(b)] = k >= 0
            tower_of[id(b)] = k
            live.remove(b)
        # 2º tiro que errou: a torre do 1º já era nossa quando ele acabou?
        for b1, b2, moved in pairs:
            if id(b2) in end and id(b2) not in seen and id(b1) in end:
                seen.add(id(b2))
                if end[id(b1)] and not end[id(b2)]:
                    ours = game.towers[tower_of[id(b1)]].owner == b2.team
                    c["2º errou: torre já nossa" if ours
                      else "2º errou: torre ainda alheia"] += 1
    keep = live  # mantém as referências (ids únicos)
    for b1, b2, moved in pairs:
        if id(b1) not in end or id(b2) not in end:
            continue
        h1, h2 = end[id(b1)], end[id(b2)]
        c["rajadas"] += 1
        c["andou entre os tiros"] += moved
        c[f"1º {'torre' if h1 else 'fora'} / 2º {'torre' if h2 else 'fora'}"
          f" / {'andou' if moved else 'parado'}"] += 1
    c["partidas"] += 1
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
    g = tot.pop("partidas")
    print(f"{a} x {b}, {g} partidas (por partida)")
    for k, v in sorted(tot.items()):
        print(f"  {k:44s} {v / g:8.1f}")


if __name__ == "__main__":
    main()
