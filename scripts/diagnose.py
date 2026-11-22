"""Onde o agente perde o duelo: esquiva, mira e classe.

    python scripts/diagnose.py [adversário] [partidas] [pesos]

Para os dois times, com o estado verdadeiro do jogo (só para diagnóstico):

- **dano sofrido por origem**: tiro que já estava no ar quando o tanque
  decidiu (dava para ver), tiro disparado no mesmo passo (não dava), tiro
  de torre, e o resto (invasor, base, contato);
- **tiros no ar evitáveis**: quando o tiro já estava no ar, havia alguma
  casa livre entre as 9 (ficar + 8 vizinhas) fora do caminho de todos os
  tiros inimigos?
- **oportunidades de tiro**: com a arma pronta, havia alguma mira em que
  um dos canos da classe tinha linha livre até um tanque inimigo? O tanque
  usou uma dessas miras? Separado por classe e por distância (até 2 casas
  o acerto é imediato).
"""
import json
import multiprocessing as mp
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def play(job):
    opp, seed, weights = job
    import torch
    torch.set_num_threads(1)
    from agent import Agent
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.agents import PolicyBot
    from tankgrid.classes import (DIRS, bullet_range, perpendicular,
                                  rotate_dir)
    from lab.arena import make_player
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    pol = PolicyBot(Agent(weights, device="cpu"), view_size=15)
    pol.reset(seed + 1)
    bot = make_player(opp, seed=seed + 1)
    if hasattr(bot, "reset"):
        bot.reset(seed + 2)
    side = lambda team: "nos" if team == me else "eles"
    W, H = game.W, game.H

    dmg = {s: defaultdict(float) for s in ("nos", "eles")}     # dano sofrido
    shots = {s: defaultdict(lambda: defaultdict(float))
             for s in ("nos", "eles")}                         # por classe
    cls_stats = {s: defaultdict(lambda: defaultdict(float))
                 for s in ("nos", "eles")}
    ctx = {"phase": "", "pre": set(), "safe": {}, "acts": {}}

    dmg_tank, bullet_phase, shoot_phase = (game._damage_tank,
                                           game._bullet_phase,
                                           game._shoot_phase)

    def spy_tank(tank, amount, owner, team):
        if tank.alive and tank.hp > 0:
            d = dmg[side(tank.team)]
            if ctx["phase"] != "bullets":
                d["outros"] += amount
            else:
                b = sys._getframe(1).f_locals.get("b")
                if owner is None or owner < 0:
                    d["torre"] += amount
                elif id(b) not in ctx["pre"]:
                    d["tiro_novo"] += amount
                elif ctx["safe"].get(tank.id, False):
                    d["no_ar_evitavel"] += amount
                else:
                    d["no_ar_sem_saida"] += amount
        dmg_tank(tank, amount, owner, team)

    def spy_bullets():
        ctx["phase"] = "bullets"
        bullet_phase()
        ctx["phase"] = ""

    def line_hit(tank, aim):
        """Menor distância a um tanque inimigo na linha de algum cano."""
        klass = tank.klass
        reach = bullet_range(klass, tank.points)
        best = None
        for rot, lateral, _ in klass.barrels:
            d = rotate_dir(aim, rot)
            dx, dy = DIRS[d]
            x, y = tank.x, tank.y
            if lateral:
                px, py = perpendicular(d)
                lx, ly = x + lateral * px, y + lateral * py
                if 0 <= lx < W and 0 <= ly < H and not game.solid[ly, lx]:
                    x, y = lx, ly
            for k in range(1, reach + 1):
                x, y = x + dx, y + dy
                if not (0 <= x < W and 0 <= y < H) or game.walls[y, x]:
                    break
                j = game.tower_at[y, x]
                if j >= 0:
                    if game.towers[j].owner != tank.team:
                        break
                    continue
                if game.shape_at[y, x] >= 0:
                    if not klass.pierce:
                        break
                    continue
                t = game.tank_at[y, x]
                if t >= 0 and game.tanks[t].team != tank.team:
                    best = k if best is None else min(best, k)
                    break
        return best

    def spy_shoot(acts):
        for tank in game.tanks:
            klass = tank.klass
            if (not tank.alive or not klass.barrels or tank.reload > 1
                    or tank.burst_left > 0):
                continue
            hits = {aim: line_hit(tank, aim) for aim in range(1, 9)}
            hits = {a: k for a, k in hits.items() if k is not None}
            if not hits:
                continue
            row = shots[side(tank.team)][klass.label]
            chosen = acts[tank.id][1]
            near = any(k <= 2 for k in hits.values())
            row["oport"] += 1
            row["usou"] += chosen in hits
            if near:
                row["oport_perto"] += 1
                row["usou_perto"] += hits.get(chosen, 99) <= 2
        shoot_phase(acts)

    game._damage_tank = spy_tank
    game._bullet_phase = spy_bullets
    game._shoot_phase = spy_shoot

    while not game.done:
        ctx["pre"] = {id(b) for b in game.bullets}
        danger = (set(), set())
        for b in game.bullets:
            dx, dy = DIRS[b.dir]
            for k in range(1, min(2, b.cells_left) + 1):
                x, y = b.x + k * dx, b.y + k * dy
                if not (0 <= x < W and 0 <= y < H) or game.walls[y, x]:
                    break
                danger[1 - b.team].add((x, y))
        ctx["safe"] = {}
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            cells = [(t.x, t.y)] + [
                (t.x + dx, t.y + dy) for dx, dy in DIRS[1:]
                if game.is_free(t.x + dx, t.y + dy)]
            ctx["safe"][t.id] = any(c not in danger[t.team] for c in cells)
            acts[t.id] = (pol if t.team == me else bot).act(game, t)
        game.step(acts)
    s = game.summary()
    for t in game.tanks:
        row = cls_stats[side(t.team)][t.klass.label]
        row["n"] += 1
        row["dano"] += t.damage_dealt
        row["abates"] += t.kills
        row["mortes"] += t.deaths
    plain = lambda d: {k: dict(v) for k, v in d.items()}
    return {"seed": seed, "won": s["winner"] == me,
            "margin": s["score"][me] - s["score"][1 - me],
            "dmg": {k: dict(v) for k, v in dmg.items()},
            "shots": {k: plain(v) for k, v in shots.items()},
            "cls": {k: plain(v) for k, v in cls_stats.items()}}


def main():
    opp = sys.argv[1] if len(sys.argv) > 1 else "script:teacher"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    weights = sys.argv[3] if len(sys.argv) > 3 else "checkpoints/policy.pt"
    tag = sys.argv[4] if len(sys.argv) > 4 else ""
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(opp, 810000 + i, weights) for i in range(n)])
    mean = lambda xs: sum(xs) / max(1, len(xs))
    print(f"== nós ({weights}) x {opp}: {n} partidas | vitórias "
          f"{mean([r['won'] for r in res]):.0%} | saldo "
          f"{mean([r['margin'] for r in res]):+.0f}")
    out = {"opp": opp, "n": n, "weights": weights,
           "win": mean([r["won"] for r in res]),
           "margin": mean([r["margin"] for r in res]), "sides": {}}
    for sd in ("nos", "eles"):
        d = defaultdict(float)
        for r in res:
            for k, v in r["dmg"][sd].items():
                d[k] += v / n
        tot = sum(d.values())
        print(f"  {sd}: dano sofrido {tot:5.0f}/partida | tiro novo "
              f"{d['tiro_novo']:.0f} | no ar evitável "
              f"{d['no_ar_evitavel']:.0f} | no ar sem saída "
              f"{d['no_ar_sem_saida']:.0f} | torre {d['torre']:.0f} | "
              f"outros {d['outros']:.0f}")
        classes = {}
        for r in res:
            for cls, row in r["cls"][sd].items():
                c = classes.setdefault(cls, defaultdict(float))
                for k, v in row.items():
                    c[k] += v
            for cls, row in r["shots"][sd].items():
                c = classes.setdefault(cls, defaultdict(float))
                for k, v in row.items():
                    c[k] += v
        rows = {}
        for cls, c in sorted(classes.items(), key=lambda kv: -kv[1]["n"]):
            if c["n"] < 1:
                continue
            row = {"n": int(c["n"]), "dano": c["dano"] / c["n"],
                   "abates": c["abates"] / c["n"],
                   "mortes": c["mortes"] / c["n"],
                   "oport": c["oport"] / c["n"],
                   "usou": c["usou"] / max(1, c["oport"]),
                   "oport_perto": c["oport_perto"] / c["n"],
                   "usou_perto": c["usou_perto"] / max(1, c["oport_perto"])}
            rows[cls] = row
            print(f"    {cls:13s} n {row['n']:3d} | dano {row['dano']:5.1f} "
                  f"| K/M {row['abates']:.2f}/{row['mortes']:.2f} | "
                  f"oportunidades {row['oport']:5.0f}, usou "
                  f"{row['usou']:.0%} | até 2 casas {row['oport_perto']:4.0f}"
                  f", usou {row['usou_perto']:.0%}")
        out["sides"][sd] = {"dano_sofrido": dict(d), "classes": rows}
    name = (tag or opp).replace(":", "_").replace("/", "_").replace(".", "_")
    (ROOT / "media" / f"diagnose_{name}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
