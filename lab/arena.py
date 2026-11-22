"""Arena de avaliação: roda partidas entre dois "jogadores" quaisquer.

Um jogador é qualquer objeto com `act(game, tank) -> (move, shoot, upgrade)`
(bots com acesso ao estado, como os do professor) — políticas treinadas
entram via `tankgrid.agents.PolicyBot`, que só enxerga a observação.

`play_match` roda uma partida; `run_matches` paraleliza em processos e
devolve estatísticas agregadas (vitórias, placar, duração).
"""
from __future__ import annotations

import multiprocessing as mp
from dataclasses import dataclass

import numpy as np

from tankgrid import TankGridConfig, TankGridGame


def make_player(spec, seed=None):
    """Cria um jogador a partir de uma especificação serializável.

    - "heuristic" | "random" | "idle": bots do professor;
    - "heuristic:farm=4,retreat=0.5,noise=0.0": heurístico com parâmetros;
    - "script:<nome>": bots de `lab.bots`;
    - "ckpt:<caminho>[@greedy|@sample|@T=0.5]": política treinada (agent.Agent).
    """
    from tankgrid.agents import HeuristicBot, PolicyBot, make_bot
    spec = str(spec)
    if spec in ("heuristic", "random", "idle"):
        return make_bot(spec, seed=seed)
    kind, _, rest = spec.partition(":")
    if kind == "heuristic":
        kw = {}
        names = {"farm": "farm_until_level", "retreat": "retreat_hp",
                 "noise": "noise"}
        for item in rest.split(","):
            k, v = item.split("=")
            kw[names[k]] = float(v) if k != "farm" else int(v)
        return HeuristicBot(seed=seed, **kw)
    if kind == "script":
        from lab.bots import make_script_bot
        return make_script_bot(rest, seed=seed)
    if kind == "ckpt":
        from agent import Agent
        path, _, mode = rest.partition("@")
        agent = Agent(path, device="cpu")
        if mode:
            agent.configure(mode)
        return PolicyBot(agent, view_size=15, greedy=None)
    if kind == "ens":
        # ens:a.pt+b.pt+c.pt — média dos logits de várias redes, argmax
        import numpy as np
        import torch
        from lab.nets import load_actor

        class Ensemble:
            on_policy = True

            def __init__(self, paths):
                torch.set_num_threads(1)
                self.nets = [load_actor(p) for p in paths]

            def reset(self, seed=None):
                pass

            @torch.no_grad()
            def act(self, obs, greedy=True):
                x = torch.as_tensor(np.asarray(obs, np.float32))[None]
                lp = sum(torch.log_softmax(n(x).float(), 1)
                         for n in self.nets)
                return int(lp.argmax(1).item())
        return PolicyBot(Ensemble(rest.split("+")), view_size=15)
    if kind == "search":
        # search:<ckpt>|<state.pt>|K|H[|device]
        from lab.search import SearchBot
        parts = rest.split("|")
        return SearchBot(parts[0], parts[1], int(parts[2]), int(parts[3]),
                         parts[4] if len(parts) > 4 else "cpu")
    raise ValueError(f"jogador desconhecido: {spec!r}")


def play_match(blue, red, seed: int, max_steps: int = 800, on_step=None):
    """Roda uma partida; `blue`/`red` são jogadores já construídos."""
    cfg = TankGridConfig(seed=seed, max_steps=max_steps)
    game = TankGridGame(cfg, seed=seed)
    for tank in game.tanks:
        tank.auto = True
    players = (blue, red)
    for k, p in enumerate(players):
        if hasattr(p, "reset"):
            p.reset(seed + 1 + k)
    while not game.done:
        actions = {}
        for tank in game.tanks:
            if tank.alive:
                actions[tank.id] = players[tank.team].act(game, tank)
        game.step(actions)
        if on_step is not None:
            on_step(game)
    return game.summary()


def _worker(job):
    spec_a, spec_b, seed, swap = job
    import torch
    torch.set_num_threads(1)
    a = make_player(spec_a, seed=seed * 7 + 1)
    b = make_player(spec_b, seed=seed * 7 + 2)
    s = play_match(b, a, seed) if swap else play_match(a, b, seed)
    me = 1 if swap else 0
    win = 1.0 if s["winner"] == me else 0.5 if s["winner"] == -1 else 0.0
    return {"win": win, "margin": s["score"][me] - s["score"][1 - me],
            "steps": s["step"], "reason": s["win_reason"],
            "kills": s["kills"][me], "deaths": s["kills"][1 - me],
            "level": float(np.mean(s["levels"][me]))}


@dataclass
class MatchStats:
    a: str
    b: str
    n: int
    win: float
    draw: float
    loss: float
    margin: float
    steps: float
    by_towers: float
    kills: float
    deaths: float
    level: float

    def __str__(self):
        return (f"{self.a} x {self.b}: V {100 * self.win:5.1f}% "
                f"E {100 * self.draw:4.1f}% D {100 * self.loss:5.1f}% | "
                f"saldo {self.margin:+7.1f} | passos {self.steps:5.0f} | "
                f"torres {100 * self.by_towers:4.0f}% | K/D "
                f"{self.kills:.1f}/{self.deaths:.1f} | nv {self.level:.1f}")


_POOL = None


def get_pool(procs=None):
    global _POOL
    if _POOL is None:
        ctx = mp.get_context("spawn")
        _POOL = ctx.Pool(procs or max(1, mp.cpu_count() - 2))
    return _POOL


def run_matches(spec_a, spec_b, n=100, seed0=1000, pool=None) -> MatchStats:
    """`n` partidas de A contra B, metade de cada lado do mapa."""
    jobs = [(spec_a, spec_b, seed0 + i, i % 2 == 1) for i in range(n)]
    pool = pool or get_pool()
    res = pool.map(_worker, jobs, chunksize=max(1, n // 40))
    w = np.array([r["win"] for r in res])
    return MatchStats(
        a=str(spec_a), b=str(spec_b), n=n,
        win=float((w == 1).mean()), draw=float((w == 0.5).mean()),
        loss=float((w == 0).mean()),
        margin=float(np.mean([r["margin"] for r in res])),
        steps=float(np.mean([r["steps"] for r in res])),
        by_towers=float(np.mean([r["reason"] == "torres" for r in res])),
        kills=float(np.mean([r["kills"] for r in res])),
        deaths=float(np.mean([r["deaths"] for r in res])),
        level=float(np.mean([r["level"] for r in res])))


if __name__ == "__main__":
    import sys
    a, b = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    print(run_matches(a, b, n))
