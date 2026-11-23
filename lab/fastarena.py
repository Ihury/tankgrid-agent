"""Arena rápida: muitas partidas simultâneas com inferência em lote na GPU.

    python -m lab.fastarena 200 A B [A2 B2 ...]

Jogadores: `ckpt:<arquivo>` (uma rede, argmax), `ens:a.pt+b.pt+...`
(conjunto, argmax da soma das log-probabilidades) ou qualquer bot de
`lab.arena.make_player` (`heuristic`, `script:teacher`...). Redes jogam
sempre em modo guloso, que é como o agente final joga. Metade das partidas
de cada lado do mapa.
"""
from __future__ import annotations

import multiprocessing as mp
import sys

import numpy as np
import torch


def _load_side(spec, dev):
    from lab.nets import load_actor
    if spec.startswith("ckpt:"):
        return [load_actor(spec[5:].split("@")[0], dev)]
    if spec.startswith("ens:"):
        return [load_actor(p, dev) for p in spec[4:].split("+")]
    return None


@torch.no_grad()
def _choose(nets, x):
    from agent import split_obs
    net0 = nets[0]
    spatial, scalars = split_obs(x)
    prep = net0.prepare(spatial, scalars)
    total = 0
    for net in nets:
        logits = net.finish(net.pi(net.trunk(*prep)), scalars)
        total = total + (torch.log_softmax(logits.float(), dim=-1)
                         if len(nets) > 1 else logits.float())
    return total.argmax(dim=1).cpu().tolist()


def _play(job):
    spec_a, spec_b, seeds, device = job
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder, decode_action
    from agent import BulletTracker, augment
    from lab.arena import make_player
    dev = torch.device(device)
    sides = (_load_side(spec_a, dev), _load_side(spec_b, dev))
    # Redes com observação ampliada recebem a direção dos tiros (e a
    # esquiva embutida); cada time de cada partida tem o seu rastreador.
    aug = [side is not None and any(net.aug for net in side)
           for side in sides]
    mem = [side is not None and any(net.mem for net in side)
           for side in sides]
    specs = (spec_a, spec_b)

    class Env:
        pass
    envs = []
    for i, seed in enumerate(seeds):
        e = Env()
        e.game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
        for tank in e.game.tanks:
            tank.auto = True
        e.builder = ObservationBuilder(e.game, 15)
        e.a_team = seed % 2             # time do jogador A nesta partida
        e.trackers = [BulletTracker(mem=m) if a else None
                      for a, m in zip(aug, mem)]
        e.bots = [None, None]
        for k in (0, 1):
            if sides[k] is None:
                bot = make_player(specs[k], seed=seed * 7 + 1 + k)
                if hasattr(bot, "reset"):
                    bot.reset(seed + 1 + k)
                e.bots[k] = bot
        envs.append(e)
    results = []
    active = list(envs)
    while active:
        obs = ([], [])
        meta = ([], [])
        acts = {id(e): {} for e in active}
        for e in active:
            g = e.game
            for tank in g.tanks:
                if not tank.alive:
                    continue
                k = 0 if tank.team == e.a_team else 1
                if sides[k] is None:
                    acts[id(e)][tank.id] = e.bots[k].act(g, tank)
                else:
                    o = e.builder.observe(tank.id)
                    obs[k].append(augment(o, e.trackers[k]) if aug[k] else o)
                    meta[k].append((e, tank))
        for k in (0, 1):
            if obs[k]:
                x = torch.from_numpy(np.stack(obs[k])).to(dev)
                for (e, tank), a in zip(meta[k], _choose(sides[k], x)):
                    acts[id(e)][tank.id] = decode_action(a, tank.team)
        still = []
        for e in active:
            e.game.step(acts[id(e)])
            if e.game.done:
                s = e.game.summary()
                me = e.a_team
                results.append({
                    "win": 1.0 if s["winner"] == me else
                    0.5 if s["winner"] == -1 else 0.0,
                    "margin": s["score"][me] - s["score"][1 - me],
                    "steps": s["step"], "reason": s["win_reason"],
                    "kills": s["kills"][me], "deaths": s["kills"][1 - me]})
            else:
                still.append(e)
        active = still
    return results


_POOL = None


def fast_matches(spec_a, spec_b, n=200, seed0=90000, procs=4, device="mps"):
    global _POOL
    if _POOL is None:
        _POOL = mp.get_context("spawn").Pool(procs)
    seeds = [seed0 + i for i in range(n)]
    chunks = [seeds[i::procs] for i in range(procs)]
    res = [r for out in _POOL.map(_play, [(spec_a, spec_b, c, device)
                                          for c in chunks if c]) for r in out]
    w = np.array([r["win"] for r in res])
    return {"a": spec_a, "b": spec_b, "n": len(res),
            "win": float((w == 1).mean()), "draw": float((w == 0.5).mean()),
            "margin": float(np.mean([r["margin"] for r in res])),
            "steps": float(np.mean([r["steps"] for r in res])),
            "by_towers": float(np.mean([r["reason"] == "torres"
                                        for r in res])),
            "kills": float(np.mean([r["kills"] for r in res])),
            "deaths": float(np.mean([r["deaths"] for r in res]))}


def fmt(s):
    return (f"{s['a']} x {s['b']}: V {100 * s['win']:5.1f}% E "
            f"{100 * s['draw']:4.1f}% | saldo {s['margin']:+7.1f} | passos "
            f"{s['steps']:5.0f} | torres {100 * s['by_towers']:3.0f}% | K/D "
            f"{s['kills']:.1f}/{s['deaths']:.1f} | n {s['n']}")


if __name__ == "__main__":
    import json
    args = sys.argv[1:]
    as_json = args[0] == "--json"
    if as_json:
        args = args[1:]
    n = int(args[0])
    specs = args[1:]
    for a, b in zip(specs[0::2], specs[1::2]):
        res = fast_matches(a, b, n)
        print("JSON " + json.dumps(res) if as_json else fmt(res), flush=True)
