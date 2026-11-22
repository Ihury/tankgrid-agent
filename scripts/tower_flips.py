"""Por que partidas contra adversários fracos acabam cedo por torres?

    python scripts/tower_flips.py [adversário] [partidas]

Registra cada troca de dono de torre (passo, torre, de quem para quem e se
o tiro veio de um tanque ou de uma torre) em partidas do candidato.
"""
import json
import multiprocessing as mp
import sys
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
    flips = []
    orig = game._damage_tower

    def spy(tower, amount, owner, team):
        before = tower.owner
        orig(tower, amount, owner, team)
        if tower.owner != before:
            who = lambda o: "nós" if o == me else "eles" if o >= 0 else "neutra"
            flips.append((game.step_count, tower.index, who(before),
                          who(tower.owner),
                          "torre" if owner is None or owner < 0 else "tanque"))
    game._damage_tower = spy
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = (pol if t.team == me else bot).act(game, t)
        game.step(acts)
    s = game.summary()
    return {"seed": seed, "margin": s["score"][me] - s["score"][1 - me],
            "steps": s["step"], "reason": s["win_reason"],
            "won": s["winner"] == me, "flips": flips}


if __name__ == "__main__":
    opp = sys.argv[1] if len(sys.argv) > 1 else "heuristic"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    weights = sys.argv[3] if len(sys.argv) > 3 else "checkpoints/policy.pt"
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(opp, 700000 + i, weights) for i in range(n)])
    early = [r for r in res if r["reason"] == "torres"]
    full = [r for r in res if r["reason"] != "torres"]
    mean = lambda xs: sum(xs) / max(1, len(xs))
    print(f"{opp}: {n} partidas | vitórias {mean([r['won'] for r in res]):.0%} "
          f"| saldo {mean([r['margin'] for r in res]):+.0f}")
    print(f"  até o fim do tempo: {len(full)} (saldo {mean([r['margin'] for r in full]):+.0f})")
    print(f"  encerradas por torres: {len(early)} (saldo {mean([r['margin'] for r in early]):+.0f}, "
          f"passo {mean([r['steps'] for r in early]):.0f})")
    kinds = {}
    for r in res:
        for step, idx, a, b, src in r["flips"]:
            key = f"{a}→{b} por {src}" + (" (antes de 700)" if step < 700 else " (depois de 700)")
            kinds[key] = kinds.get(key, 0) + 1
    for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]):
        print(f"  {v:4d}  {k}")
    for r in early[:6]:
        print("  ex.:", r["seed"], r["margin"], r["steps"], r["flips"])
    Path(ROOT / "media" / f"tower_flips_{opp.replace(':', '_')}.json").write_text(json.dumps(res))
