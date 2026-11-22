"""O que o agente final faz dentro da partida: pontaria, esquiva e classes.

    python scripts/skills.py [adversário] [partidas] [pesos]

Instrumenta o motor do professor (sem alterá-lo) e mede, para os dois times:

- tiros disparados por tanques e onde terminaram (tanque inimigo, forma,
  torre ou nada);
- "ameaças": tiros que, em algum passo, estavam com linha livre até um
  tanque inimigo dentro do alcance restante; e quantas viraram acerto. A
  parte que não virou acerto é o que o alvo evitou (andando ou por acaso);
- dano causado, abates e mortes por classe final de cada tanque.

As classes e os atributos são sorteados pelo jogo (upgrade automático do
torneio), então cada semente dá uma composição diferente aos dois times.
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
    from tankgrid.classes import DIRS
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
    st = {s: defaultdict(float) for s in ("nos", "eles")}
    in_bullets = [False]
    threatened = set()          # id() dos tiros que já ameaçaram um tanque
    keep = []                   # mantém os objetos vivos (id estável)

    fire, dmg_tank = game._fire, game._damage_tank
    dmg_shape, dmg_tower = game._damage_shape, game._damage_tower
    bullet_phase = game._bullet_phase

    def spy_fire(tank, aim):
        before = len(game.bullets)
        fire(tank, aim)
        st[side(tank.team)]["tiros"] += len(game.bullets) - before

    def spy_tank(tank, amount, owner, team):
        if in_bullets[0] and owner is not None and owner >= 0 \
                and tank.alive and tank.hp > 0:
            st[side(team)]["acerto_tanque"] += 1
        dmg_tank(tank, amount, owner, team)

    def spy_shape(shape, amount, owner):
        if in_bullets[0] and owner is not None and owner >= 0 and shape.alive:
            st[side(game.tanks[owner].team)]["acerto_forma"] += 1
        dmg_shape(shape, amount, owner)

    def spy_tower(tower, amount, owner, team):
        if in_bullets[0] and owner is not None and owner >= 0 \
                and tower.owner != team:
            st[side(team)]["acerto_torre"] += 1
        dmg_tower(tower, amount, owner, team)

    def spy_bullets():
        for b in game.bullets:
            if b.owner < 0 or id(b) in threatened:
                continue
            dx, dy = DIRS[b.dir]
            x, y = b.x, b.y
            for _ in range(b.cells_left):
                x, y = x + dx, y + dy
                if not (0 <= x < game.W and 0 <= y < game.H) \
                        or game.walls[y, x]:
                    break
                k = game.tower_at[y, x]
                if k >= 0:
                    if game.towers[k].owner != b.team:
                        break
                    continue
                if game.shape_at[y, x] >= 0:
                    if not b.pierce:
                        break
                    continue
                t = game.tank_at[y, x]
                if t >= 0 and game.tanks[t].team != b.team:
                    threatened.add(id(b))
                    keep.append(b)
                    st[side(b.team)]["ameacas"] += 1
                    break
        in_bullets[0] = True
        bullet_phase()
        in_bullets[0] = False

    game._fire, game._damage_tank = spy_fire, spy_tank
    game._damage_shape, game._damage_tower = spy_shape, spy_tower
    game._bullet_phase = spy_bullets

    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = (pol if t.team == me else bot).act(game, t)
        game.step(acts)
    s = game.summary()
    tanks = [{"side": side(t.team), "cls": t.klass.label, "level": t.level,
              "damage": t.damage_dealt, "kills": t.kills, "deaths": t.deaths}
             for t in game.tanks]
    return {"seed": seed, "won": s["winner"] == me,
            "margin": s["score"][me] - s["score"][1 - me],
            "stats": {k: dict(v) for k, v in st.items()}, "tanks": tanks}


def main():
    opp = sys.argv[1] if len(sys.argv) > 1 else "heuristic"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    weights = sys.argv[3] if len(sys.argv) > 3 else "checkpoints/policy.pt"
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(opp, 800000 + i, weights) for i in range(n)])
    mean = lambda xs: sum(xs) / max(1, len(xs))
    print(f"== nós x {opp}: {n} partidas | vitórias "
          f"{mean([r['won'] for r in res]):.0%} | saldo "
          f"{mean([r['margin'] for r in res]):+.0f}")
    out = {"opp": opp, "n": n, "sides": {}, "classes": {}}
    for sd in ("nos", "eles"):
        tot = defaultdict(float)
        for r in res:
            for k, v in r["stats"][sd].items():
                tot[k] += v
        tk = [t for r in res for t in r["tanks"] if t["side"] == sd]
        row = {
            "tiros": tot["tiros"] / n,
            "em_tanque": tot["acerto_tanque"] / max(1, tot["tiros"]),
            "em_forma": tot["acerto_forma"] / max(1, tot["tiros"]),
            "em_torre": tot["acerto_torre"] / max(1, tot["tiros"]),
            "ameacas": tot["ameacas"] / n,
            "ameaca_vira_acerto": tot["acerto_tanque"] / max(1, tot["ameacas"]),
            "dano": sum(t["damage"] for t in tk) / n,
            "abates": sum(t["kills"] for t in tk) / n,
            "mortes": sum(t["deaths"] for t in tk) / n,
            "nivel_final": mean([t["level"] for t in tk]),
        }
        out["sides"][sd] = row
        print(f"  {sd:4s}: {row['tiros']:5.0f} tiros/partida | em tanque "
              f"{row['em_tanque']:.1%}, forma {row['em_forma']:.1%}, torre "
              f"{row['em_torre']:.1%} | ameaças {row['ameacas']:.0f}, viram "
              f"acerto {row['ameaca_vira_acerto']:.1%} | dano "
              f"{row['dano']:.0f} | abates {row['abates']:.1f} | mortes "
              f"{row['mortes']:.1f} | nível final {row['nivel_final']:.1f}")
    by = defaultdict(list)
    for r in res:
        for t in r["tanks"]:
            if t["side"] == "nos":
                by[t["cls"]].append(t)
    print("  nossos tanques por classe final:")
    for cls, tk in sorted(by.items(), key=lambda kv: -len(kv[1])):
        row = {"n": len(tk), "dano": mean([t["damage"] for t in tk]),
               "abates": mean([t["kills"] for t in tk]),
               "mortes": mean([t["deaths"] for t in tk])}
        out["classes"][cls] = row
        print(f"    {cls:13s} n {row['n']:3d} | dano {row['dano']:5.1f} | "
              f"abates {row['abates']:.2f} | mortes {row['mortes']:.2f}")
    name = opp.replace(":", "_").replace("/", "_").replace(".", "_")
    (ROOT / "media" / f"skills_{name}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
