"""Como o adversário toma a torre que deixamos neutra (reservada)?

    python scripts/hold_guard_diag.py [adversário] [partidas] [pesos]

Enquanto temos 2 torres e a 3ª está neutra, registra cada dano que o
adversário causa na torre reservada: passo, distância do atirador à torre,
e onde estavam os nossos tanques (distância à torre e ao atirador).
"""
import json
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def cheb(ax, ay, bx, by):
    return max(abs(ax - bx), abs(ay - by))


def play(job):
    opp, seed, weights = job
    import torch
    torch.set_num_threads(1)
    from agent import Agent
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.agents import PolicyBot
    from lab.arena import make_player
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    agent = Agent(weights, device="cpu")
    import os
    for item in filter(None, os.environ.get("AGENT_OPTS", "").split(",")):
        key, value = item.split("=")
        setattr(agent, key, type(getattr(agent, key))(float(value)))
    pol = PolicyBot(agent, view_size=15)
    pol.reset(seed + 1)
    bot = make_player(opp, seed=seed + 1)
    if hasattr(bot, "reset"):
        bot.reset(seed + 2)
    hits, flips = [], []
    hold_steps, our_dist, alive_sum = 0, [], 0
    orig = game._damage_tower

    def spy(tower, amount, owner, team):
        before, hp = tower.owner, tower.hp
        orig(tower, amount, owner, team)
        if tower.owner != before:
            flips.append((game.step_count, tower.index,
                          "nós" if before == me else "eles" if before >= 0
                          else "neutra",
                          "nós" if tower.owner == me else "eles"))
        owners = [before if t is tower else t.owner for t in game.towers]
        if before < 0 and team == 1 - me and owners.count(me) == 2:
            cx, cy = tower.center
            src = game.tanks[owner] if owner is not None and owner >= 0 \
                else None
            ours = [t for t in game.tanks if t.team == me and t.alive]
            hits.append({
                "step": game.step_count, "hp": hp, "amount": amount,
                "src_d": cheb(src.x, src.y, cx, cy) if src else None,
                "ours_alive": len(ours),
                "ours_to_tower": sorted(
                    cheb(t.x, t.y, cx, cy) for t in ours),
                "ours_to_src": sorted(
                    cheb(t.x, t.y, src.x, src.y) for t in ours)
                if src else [],
                "captured": tower.owner != before})
    game._damage_tower = spy
    start2 = None
    while not game.done:
        owners = [t.owner for t in game.towers]
        if owners.count(me) == 2 and owners.count(-1) == 1:
            if start2 is None:
                start2 = game.step_count
            hold_steps += 1
            tw = game.towers[owners.index(-1)]
            cx, cy = tw.center
            ours = [t for t in game.tanks if t.team == me and t.alive]
            alive_sum += len(ours)
            our_dist.extend(cheb(t.x, t.y, cx, cy) for t in ours)
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = (pol if t.team == me else bot).act(game, t)
        game.step(acts)
    s = game.summary()
    return {"seed": seed, "margin": s["score"][me] - s["score"][1 - me],
            "steps": s["step"], "reason": s["win_reason"], "me": me,
            "start2": start2, "hold_steps": hold_steps,
            "our_dist": our_dist, "alive_sum": alive_sum,
            "hits": hits, "flips": flips}


if __name__ == "__main__":
    opp = sys.argv[1] if len(sys.argv) > 1 else "heuristic"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    weights = sys.argv[3] if len(sys.argv) > 3 else "checkpoints/policy.pt"
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(opp, 700000 + i, weights) for i in range(n)])
    import numpy as np
    mean = lambda xs: float(np.mean(xs)) if len(xs) else float("nan")
    q = lambda xs: [round(float(v), 1) for v in np.percentile(
        xs, [10, 25, 50, 75, 90])] if len(xs) else []
    early = [r for r in res if r["reason"] == "torres"]
    print(f"{opp}: {n} partidas | saldo {mean([r['margin'] for r in res]):+.0f}"
          f" | por torres {len(early)}")
    print("  passo em que ficamos com 2 torres + 1 neutra (p10..p90):",
          q([r["start2"] for r in res if r["start2"] is not None]))
    print("  passos nesse estado por partida:", q([r["hold_steps"] for r in res]))
    caps = [h for r in res for h in r["hits"] if h["captured"]]
    print(f"  torre reservada tomada pelo adversário: {len(caps)} vezes"
          f" em {len({r['seed'] for r in res if any(h['captured'] for h in r['hits'])})} partidas;"
          f" passo (p10..p90): {q([h['step'] for h in caps])}")
    hits = [h for r in res for h in r["hits"]]
    print(f"  danos na torre reservada: {len(hits)}; distância do atirador"
          f" à torre: {q([h['src_d'] for h in hits if h['src_d'] is not None])}")
    d = [x for r in res for x in r["our_dist"]]
    print("  nossos tanques, distância à torre reservada (todo o estado):", q(d))
    print("  ... no momento de cada dano: o mais perto da torre:",
          q([h["ours_to_tower"][0] for h in hits if h["ours_to_tower"]]),
          "| o mais perto do atirador:",
          q([h["ours_to_src"][0] for h in hits if h["ours_to_src"]]))
    far = [h for h in hits if not h["ours_to_src"] or h["ours_to_src"][0] > 9]
    print(f"  danos com nenhum tanque nosso a até 9 casas do atirador:"
          f" {len(far)} de {len(hits)} ({len(far) / max(1, len(hits)):.0%})")
    # duração do ataque: do primeiro dano até a captura
    spans = []
    for r in res:
        first = None
        for h in r["hits"]:
            if first is None:
                first = h["step"]
            if h["captured"]:
                spans.append(h["step"] - first)
                first = None
    print("  passos do primeiro dano até a captura:", q(spans))
    kinds = {}
    for r in res:
        for step, idx, x, y in r["flips"]:
            if step > 60:
                key = f"{x}→{y}" + (" (≥700)" if step >= 700 else "")
                kinds[key] = kinds.get(key, 0) + 1
    print("  trocas de dono depois do passo 60:", kinds)
    for r in early[:4]:
        print("  ex.:", r["seed"], r["margin"], r["steps"],
              [f for f in r["flips"] if f[0] > 60])
    out = ROOT / "media" / f"hold_guard_diag_{opp.replace(':', '_')}.json"
    out.write_text(json.dumps(res))
