"""Confere o zip da submissão contra o contrato, fora do repositório.

    python zip_check.py <pasta com o zip extraído> <pasta arena do professor>

Usa o motor do professor (não o do nosso repositório), carrega o agente só
da pasta extraída e joga partidas pelo adaptador oficial (PolicyBot).
Confere: tipo e faixa de cada ação, tempo por ação, e, com um gancho de
auditoria do Python, se o agente abre arquivo fora da própria pasta, abre
rede ou cria subprocesso.
"""
import importlib.util
import resource
import sys
import time
from pathlib import Path

folder = Path(sys.argv[1]).resolve()
arena = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(arena))

import numpy as np
import torch
from tankgrid import TankGridConfig, TankGridGame
from tankgrid.agents import PolicyBot, make_bot
import tankgrid

assert Path(tankgrid.__file__).resolve().is_relative_to(arena), tankgrid.__file__

events = {"fora": [], "rede": [], "proc": [], "escrita": []}
site = Path(torch.__file__).resolve().parents[1]
armed = False


def hook(event, args):
    if not armed:
        return
    if event == "open":
        path, mode = args[0], args[1]
        if isinstance(path, int):
            return
        p = Path(str(path)).resolve()
        if mode and any(c in str(mode) for c in "wax+"):
            events["escrita"].append(str(p))
        if not (p.is_relative_to(folder) or p.is_relative_to(site)
                or str(p).startswith(sys.base_prefix)):
            events["fora"].append(str(p))
    elif event.startswith("socket."):
        events["rede"].append(event)
    elif event in ("subprocess.Popen", "os.system", "os.exec", "os.fork",
                   "os.posix_spawn"):
        events["proc"].append(event)


sys.addaudithook(hook)

spec = importlib.util.spec_from_file_location("team_agent", folder / "agent.py")
module = importlib.util.module_from_spec(spec)
armed = True
spec.loader.exec_module(module)
t0 = time.perf_counter()
agent = module.Agent(str(folder / "policy.pt"), device="cpu")
load_s = time.perf_counter() - t0

bad, times = [], []
raw_act = agent.act


def checked(obs, *a, **k):
    assert isinstance(obs, np.ndarray) and obs.shape == (41, 15, 15)
    t = time.perf_counter()
    out = raw_act(obs, *a, **k)
    times.append(time.perf_counter() - t)
    if isinstance(out, bool) or not isinstance(out, (int, np.integer)) \
            or not 0 <= int(out) <= 80:
        bad.append(repr(out))
    return out


agent.act = checked
results = []
for i, opp in enumerate(["heuristic"] * 6 + ["random"] * 6):
    seed = 7000 + i
    side = i % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    ours = PolicyBot(agent, view_size=15)
    ours.reset(seed)
    bots = {side: ours, 1 - side: make_bot(opp, seed=seed)}
    while not game.done:
        acts = {t.id: bots[t.team].act(game, t) for t in game.tanks if t.alive}
        game.step(acts)
    s = game.summary()
    results.append((opp, "azul" if side == 0 else "vermelho",
                    s["score"][side], s["score"][1 - side],
                    s["winner"] == side))
armed = False

for r in results:
    print("%-10s lado %-8s %5d a %-5d %s" % (r[0], r[1], r[2], r[3],
                                            "vitória" if r[4] else "NÃO VENCEU"))
ts = np.array(times) * 1000
print(f"vitórias: {sum(r[4] for r in results)}/{len(results)}")
print(f"ações: {len(ts)} | inválidas: {len(bad)} {bad[:3]}")
print(f"tempo por ação: média {ts.mean():.2f} ms, p99 {np.percentile(ts, 99):.2f} ms, "
      f"máximo {ts.max():.1f} ms | carregar pesos {load_s:.2f} s")
print(f"memória máxima do processo: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20:.0f} MB")
for k, v in events.items():
    print(f"{k}: {len(v)} {sorted(set(v))[:5]}")
