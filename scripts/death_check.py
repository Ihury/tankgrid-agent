"""Como os tanques morrem: dava para escapar?

    python scripts/death_check.py [--n=60] A B

Para cada morte (dos dois times) olha os 40 passos anteriores: quanto tempo
o tanque passou ferido antes de morrer, se nesse tempo se afastou do
inimigo mais próximo ou continuou no lugar, em que atirou, quantos inimigos
o feriram e se a morte foi uma rajada (da vida acima de 50% a zero em até 3
passos). Usa o estado verdadeiro do jogo só para medir.
"""
import json
import multiprocessing as mp
import statistics
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
BACK = 40


def cheb(ax, ay, bx, by):
    return max(abs(ax - bx), abs(ay - by))


def play(job):
    spec_a, spec_b, seed = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from vs_teams import make
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {me: make(spec_a, seed + 1), 1 - me: make(spec_b, seed + 2)}
    hist = {t.id: deque(maxlen=BACK) for t in game.tanks}
    hurt = {t.id: deque(maxlen=BACK) for t in game.tanks}
    dmg_tank = game._damage_tank

    def spy(tank, amount, owner, team):
        hurt[tank.id].append((game.step_count, owner, amount))
        return dmg_tank(tank, amount, owner, team)

    game._damage_tank = spy
    deaths = []
    low_time = {"nos": 0, "eles": 0}     # passos-tanque com vida < 50%
    alive_time = {"nos": 0, "eles": 0}
    while not game.done:
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            acts[t.id] = bots[t.team].act(game, t)
            foes = [f for f in game.tanks if f.alive and f.team != t.team]
            near = min((cheb(t.x, t.y, f.x, f.y) for f in foes), default=99)
            base_x = t.x if t.team == 0 else game.W - 1 - t.x
            frac = t.hp / t.max_hp
            hist[t.id].append((game.step_count, frac, near, base_x,
                               acts[t.id][0] != 0))
            side = "nos" if t.team == me else "eles"
            alive_time[side] += 1
            low_time[side] += frac < 0.5
        before = {t.id: t.deaths for t in game.tanks}
        game.step(acts)
        for t in game.tanks:
            if t.deaths == before[t.id]:
                continue
            h = list(hist[t.id])
            hist[t.id].clear()
            # passos seguidos (até a morte) com a vida abaixo de 50% e 30%
            low50 = low30 = 0
            for row in reversed(h):
                if row[1] >= 0.5:
                    break
                low50 += 1
            for row in reversed(h):
                if row[1] >= 0.3:
                    break
                low30 += 1
            seg = h[-low50:] if low50 else h[-1:]
            d_near = seg[-1][2] - seg[0][2]
            d_base = seg[-1][3] - seg[0][3]
            recent = [x for x in hurt[t.id]
                      if x[0] >= game.step_count - 10]
            deaths.append({
                "side": "nos" if t.team == me else "eles",
                "step": game.step_count, "low50": low50, "low30": low30,
                "burst": low50 <= 3, "d_near": d_near, "d_base": d_base,
                "near_at_death": h[-1][2] if h else 99,
                "moved": sum(r[4] for r in seg) / max(1, len(seg)),
                "attackers": len({x[1] for x in recent if x[1] is not None}),
                "level": t.level})
            hurt[t.id].clear()
    return {"deaths": deaths, "low": low_time, "alive": alive_time}


def main():
    args = sys.argv[1:]
    n = 60
    if args and args[0].startswith("--n="):
        n = int(args.pop(0)[4:])
    a, b = args[0], args[1]
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(a, b, 900000 + i) for i in range(n)])
    print(f"{a} x {b} ({n} partidas)")
    for side in ("nos", "eles"):
        ds = [d for r in res for d in r["deaths"] if d["side"] == side]
        if not ds:
            continue
        med = lambda k: statistics.median(d[k] for d in ds)
        mean = lambda k: sum(d[k] for d in ds) / len(ds)
        low = sum(r["low"][side] for r in res) / max(
            1, sum(r["alive"][side] for r in res))
        slow = [d for d in ds if not d["burst"]]
        print(f"[{side}] {len(ds) / n:.1f} mortes/partida | rajada (≤3 "
              f"passos abaixo de 50%): {mean('burst'):.0%} | passos ferido "
              f"antes de morrer: mediana {med('low50'):.0f} (<50%), "
              f"{med('low30'):.0f} (<30%) | atacantes nos últimos 10 "
              f"passos: {mean('attackers'):.1f} | inimigo mais próximo ao "
              f"morrer: {mean('near_at_death'):.1f} casas | tempo vivo com "
              f"vida < 50%: {low:.1%}")
        if slow:
            m = lambda k: sum(d[k] for d in slow) / len(slow)
            print(f"   mortes lentas ({len(slow) / len(ds):.0%}): enquanto "
                  f"ferido, distância ao inimigo mudou {m('d_near'):+.1f} "
                  f"casas, distância à base {m('d_base'):+.1f}, andou em "
                  f"{m('moved'):.0%} dos passos; recuou para a base (≥3 "
                  f"casas) em "
                  f"{sum(d['d_base'] <= -3 for d in slow) / len(slow):.0%}")
    path = ROOT / "media" / "death_check.json"
    old = json.loads(path.read_text()) if path.exists() else []
    path.write_text(json.dumps(old + [{"a": a, "b": b, "n": n,
                                       "games": res}], ensure_ascii=False))


if __name__ == "__main__":
    main()
