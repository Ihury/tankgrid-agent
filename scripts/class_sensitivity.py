"""O agente muda de comportamento conforme a classe do inimigo?

    python scripts/class_sensitivity.py [adversário] [partidas]

Teste contrafactual: coleta observações reais em que há tanque inimigo na
janela, troca só a classe desses inimigos (canal 6) por cada uma das
classes possíveis e vê se a ação escolhida pela rede muda. Como todo o
resto da observação fica igual, qualquer mudança vem da classe do inimigo.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DIRS = ((0, 0), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1),
        (1, 1))


def collect(opp, n_games):
    from agent import Agent
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.agents import PolicyBot
    from lab.arena import make_player
    agent = Agent("checkpoints/policy.pt", device="cpu")
    out = []
    for g in range(n_games):
        seed = 820000 + g
        me = seed % 2
        game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
        for t in game.tanks:
            t.auto = True
        pol = PolicyBot(agent, view_size=15)
        pol.reset(seed + 1)
        bot = make_player(opp, seed=seed + 1)
        if hasattr(bot, "reset"):
            bot.reset(seed + 2)
        while not game.done:
            acts = {}
            for t in game.tanks:
                if not t.alive:
                    continue
                acts[t.id] = (pol if t.team == me else bot).act(game, t)
                if t.team == me and game.step_count % 3 == 0:
                    obs = pol._builder.observe(t.id)
                    if (obs[4] > 0).any():
                        out.append(obs.copy())
            game.step(acts)
    return agent, np.stack(out)


def main():
    from tankgrid.classes import CLASSES
    opp = sys.argv[1] if len(sys.argv) > 1 else "script:teacher"
    n_games = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    agent, obs = collect(opp, n_games)
    net = agent.net
    enemy = obs[:, 4] > 0
    # inimigo mais próximo (em casas) para medir aproximar/recuar
    r = 7
    ii, jj = np.meshgrid(np.arange(15) - r, np.arange(15) - r, indexing="ij")
    cheb = np.maximum(np.abs(ii), np.abs(jj)).astype(np.float32)
    dist = np.where(enemy, cheb[None], 99.0).reshape(len(obs), -1)
    nearest = dist.argmin(1)
    ey, ex = nearest // 15 - r, nearest % 15 - r
    d0 = dist.min(1)

    def act(batch):
        with torch.no_grad():
            return net(torch.from_numpy(batch)).argmax(1).numpy()

    base = act(obs)
    rows, actions = {}, {}
    for j, klass in enumerate(CLASSES):
        if j in (0, 13):        # Básico e Esmagador: fora do jogo tardio
            continue
        alt = obs.copy()
        alt[:, 6][enemy] = (j + 1) / 14.0
        a = act(alt)
        actions[klass.label] = a
        move, shoot = a // 9, a % 9
        mx = np.array([DIRS[m][0] for m in move])
        my = np.array([DIRS[m][1] for m in move])
        d1 = np.maximum(np.abs(ex - mx), np.abs(ey - my))
        rows[klass.label] = {
            "aproxima": float((d1 < d0).mean()),
            "recua": float((d1 > d0).mean()),
            "atira": float((shoot > 0).mean()),
            "muda_vs_real": float((a != base).mean())}
    labels = list(actions)
    stack = np.stack([actions[k] for k in labels])
    any_change = float((stack != stack[0]).any(0).mean())
    move_change = float(((stack // 9) != (stack[0] // 9)).any(0).mean())
    shoot_change = float(((stack % 9) != (stack[0] % 9)).any(0).mean())
    close = d0 <= 4
    any_close = float((stack[:, close] != stack[0, close]).any(0).mean())
    print(f"{len(obs)} observações com inimigo na janela (x {opp})")
    print(f"a ação depende da classe do inimigo em {any_change:.1%} delas "
          f"(movimento {move_change:.1%}, tiro {shoot_change:.1%}); com o "
          f"inimigo a até 4 casas: {any_close:.1%}")
    for k, row in rows.items():
        print(f"  inimigo {k:13s} aproxima {row['aproxima']:.1%} | recua "
              f"{row['recua']:.1%} | atira {row['atira']:.1%}")
    name = opp.replace(":", "_").replace("/", "_").replace(".", "_")
    (ROOT / "media" / f"class_sensitivity_{name}.json").write_text(json.dumps(
        {"opp": opp, "n_obs": len(obs), "depende": any_change,
         "depende_movimento": move_change, "depende_tiro": shoot_change,
         "depende_perto": any_close, "classes": rows},
        ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
