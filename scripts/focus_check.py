"""Concentração de fogo: com que frequência um tanque com a arma pronta
pode escolher entre duas torres que não são nossas, e qual ele escolhe.

    python scripts/focus_check.py [N partidas] [A] [B]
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
    from vs_teams import make
    from agent import AimView, BARRELS, N_SPATIAL
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    bot = bots[a_team]
    c = Counter()
    while not game.done:
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            acts[t.id] = bots[t.team].act(game, t)
            if t.team != a_team:
                continue
            obs = bot._builder.observe(t.id)
            if float(obs[N_SPATIAL + 2, 0, 0]) < 0.5:
                continue
            view = AimView(obs)
            if not BARRELS[view.cls]:
                continue
            c["decisões com arma pronta"] += 1
            move, shoot = divmod(int(bot.agent.last_action), 9)
            pos = view.after_move(move)
            by_aim = {a: {k for k, _ in view.tower_shots(pos, a)}
                      for a in range(1, 9)}
            every = set().union(*by_aim.values())
            if not every:
                continue
            c["  com torre alheia em linha"] += 1
            chosen = by_aim.get(shoot, set()) if shoot else set()
            c["    atirou em torre"] += bool(chosen)
            if len(every) < 2:
                continue
            c["  com duas ou mais torres alheias em linha"] += 1
            if not chosen:
                continue
            hp = {k: game.towers[k].hp for k in every}
            low = min(hp.values())
            mine = min(hp[k] for k in chosen)
            c["    escolheu a de menor vida (ou empate)"] += mine <= low + 1e-6
            c["    diferença de vida quando não (soma)"] += mine - low
            foe = {k for k in every if game.towers[k].owner == 1 - a_team}
            if foe and len(foe) < len(every):
                c["    havia do adversário e neutra"] += 1
                c["      atirou na do adversário"] += bool(chosen & foe)
        game.step(acts)
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    a = sys.argv[2] if len(sys.argv) > 2 else "nos"
    b = sys.argv[3] if len(sys.argv) > 3 else "nos"
    with mp.get_context("spawn").Pool(6) as pool:
        res = pool.map(play, [(a, b, 1200000 + i) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot["partidas"]
    print(f"{a} x {b}, {g} partidas")
    for k, v in sorted(tot.items()):
        print(f"  {k:46s} {v / g:8.1f} por partida")


if __name__ == "__main__":
    main()
