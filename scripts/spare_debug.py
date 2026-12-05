"""Depuração da regra `spare`: compara a vida de torre estimada pelo agente
com a real e confere se as torres dadas como condenadas caem mesmo.

    python scripts/spare_debug.py [N partidas] [opções cfg, ex.: spare=0]
"""
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    opts, seed = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(f"cfg:{opts}:checkpoints/policy.pt", seed + 1),
            1 - a_team: make("nos", seed + 2)}
    agent = bots[a_team].agent
    c = Counter()
    open_cond = {}      # torre → passo em que foi condenada
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
        # estado do agente depois das decisões do passo
        for k, tw in enumerate(game.towers):
            if tw.owner == a_team:
                continue
            c["torre-passos alheios"] += 1
            err = agent._tw_hp[k] - tw.hp
            c["erro>+0.5 (estimativa alta)"] += err > 0.5
            c["erro<-0.5 (estimativa baixa)"] += err < -0.5
            c["estimativa<=0"] += agent._tw_hp[k] <= 0
            flying = sum(d for _, j, d in agent._pend if j == k)
            cond = flying > 0 and flying >= agent._tw_hp[k] + agent.spare - 1e-6
            if cond:
                c["torre-passos condenada"] += 1
                if k not in open_cond:
                    open_cond[k] = game.step_count
                    c["condenações"] += 1
        owners = [tw.owner for tw in game.towers]
        game.step(acts)
        for k, tw in enumerate(game.towers):
            if k in open_cond:
                if tw.owner == a_team and owners[k] != a_team:
                    c["condenações que caíram"] += 1
                    c["  passos até cair"] += game.step_count - open_cond[k]
                    del open_cond[k]
                elif game.step_count - open_cond[k] > 12:
                    c["condenações falsas (12 passos sem cair)"] += 1
                    del open_cond[k]
            if tw.owner == a_team and owners[k] != a_team:
                c["capturas"] += 1
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    opts = sys.argv[2] if len(sys.argv) > 2 else "spare=0"
    with mp.get_context("spawn").Pool(4) as pool:
        res = pool.map(play, [(opts, 1200000 + i) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot["partidas"]
    print(f"{opts}, {g} partidas")
    for k, v in sorted(tot.items()):
        print(f"  {k:42s} {v / g:8.1f} por partida")


if __name__ == "__main__":
    main()
