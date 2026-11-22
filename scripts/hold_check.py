"""A regra de mira respeita a regra da 3ª torre?

    python scripts/hold_check.py [pesos] [partidas] [adversário]

Joga o agente completo pelo adaptador oficial e espia `_damage_tower` do
motor (sem alterá-lo). Enquanto seguramos a 3ª torre (2 nossas, a outra
neutra, nenhuma do adversário, placar à frente, antes do passo 700), nenhum
tiro nosso pode feri-la. Um tiro disparado antes de a regra ligar ainda
pode estar no ar, então só conta como violação o dano que acontece depois
de `GRACE` passos seguidos com a regra ligada (um tiro voa no máximo 15).
"""
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
GRACE = 16


def play(job):
    weights, opp, seed = job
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
    agent = Agent(str(ROOT / weights), device="cpu")
    pol = PolicyBot(agent, view_size=15)
    pol.reset(seed + 1)
    bot = make_player(opp, seed=seed + 2)
    if hasattr(bot, "reset"):
        bot.reset(seed + 2)
    state = {"streak": 0, "held": None}
    out = {"hold_steps": 0, "violations": 0, "late_hits": 0, "changed": 0,
           "decisions": 0}
    original = game._damage_tower

    def spy(tower, amount, owner, team):
        if team == me and state["held"] == tower.index \
                and tower.owner < 0:
            if state["streak"] > GRACE:
                out["violations"] += 1
            else:
                out["late_hits"] += 1
        return original(tower, amount, owner, team)

    game._damage_tower = spy
    index_of = {id(t): k for k, t in enumerate(game.towers)}
    for t in game.towers:
        if not hasattr(t, "index"):
            t.index = index_of[id(t)]
    score = lambda: game.summary()["score"]
    while not game.done:
        owners = [t.owner for t in game.towers]
        sc = score()
        active = owners.count(me) == 2 and owners.count(-1) == 1 \
            and sc[me] >= sc[1 - me] and game.step_count < 700
        state["streak"] = state["streak"] + 1 if active else 0
        state["held"] = owners.index(-1) if active else None
        out["hold_steps"] += active
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            if t.team == me:
                acts[t.id] = pol.act(game, t)
                out["decisions"] += 1
            else:
                acts[t.id] = bot.act(game, t)
        game.step(acts)
    return out


def main():
    weights = sys.argv[1] if len(sys.argv) > 1 else "checkpoints/policy.pt"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    opp = sys.argv[3] if len(sys.argv) > 3 else "heuristic"
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(weights, opp, 830000 + i) for i in range(n)])
    total = {k: sum(r[k] for r in res) for k in res[0]}
    print(f"{weights} x {opp}, {n} partidas: {total['hold_steps']} passos "
          f"segurando a 3ª torre, {total['decisions']} decisões | tiros "
          f"nossos na torre segurada depois de {GRACE} passos de regra "
          f"ligada: {total['violations']} | tiros que já estavam no ar: "
          f"{total['late_hits']}")


if __name__ == "__main__":
    main()
