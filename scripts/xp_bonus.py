"""Quanto vale ter mais XP no começo? (diagnóstico, não é jogada do agente)

    python scripts/xp_bonus.py N bônus[,bônus...] [passo] [A] [B]

Joga A × B (padrão: o agente final contra ele mesmo) e, no passo indicado
(padrão 20), dá `bônus` de XP a cada tanque do time A, direto no motor. O
saldo mostra quanto renderia farmar esse tanto a mais no caminho — é o teto
do ganho de qualquer melhoria de farm na largada.
"""
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    spec_a, spec_b, seed, bonus, when = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from vs_teams import make
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {me: make(spec_a, seed + 1), 1 - me: make(spec_b, seed + 2)}
    while not game.done:
        if game.step_count == when and bonus:
            for t in game.tanks:
                if t.team == me:
                    game.give_xp(t, bonus)
        game.step({t.id: bots[t.team].act(game, t)
                   for t in game.tanks if t.alive})
    s = game.summary()
    return (s["winner"] == me, s["score"][me] - s["score"][1 - me])


def main():
    n = int(sys.argv[1])
    bonuses = [float(b) for b in sys.argv[2].split(",")]
    when = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    a = sys.argv[4] if len(sys.argv) > 4 else "nos"
    b = sys.argv[5] if len(sys.argv) > 5 else "nos"
    with mp.get_context("spawn").Pool(8) as pool:
        for bonus in bonuses:
            res = pool.map(play, [(a, b, 850000 + i, bonus, when)
                                  for i in range(n)])
            print(f"{a} x {b}: +{bonus:g} XP por tanque no passo {when}: "
                  f"V {sum(r[0] for r in res) / n:.1%} | saldo "
                  f"{sum(r[1] for r in res) / n:+.0f} | n {n}", flush=True)


if __name__ == "__main__":
    main()
