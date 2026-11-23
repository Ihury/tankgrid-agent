"""Confere a memória do time (`agent.TeamMemory`) contra o jogo.

    python scripts/mem_check.py [partidas] [adversário]

Joga com a rede do agente final ampliada com a memória (pesos novos em
zero) e mede, usando o estado verdadeiro só para conferir:

- se os logits são idênticos aos da rede original (a ampliação não muda o
  jogo antes do treino);
- plano t-1: dos tanques inimigos que estavam na janela de algum tanque
  nosso no passo anterior e caem na janela atual, quantos aparecem no
  plano, e quantas marcas do plano não correspondem a um inimigo de t-1;
- visão larga: dos inimigos vivos, quantos têm rastro (> 0,2) na casa
  certa do plano, contra quantos estão na janela do próprio tanque;
- tempo por ação com e sem a memória.
"""
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def main():
    from agent import (Agent, MEM_COARSE, N_AUG_CHANNELS, VIEW_SIZE)
    from lab.upgrade import upgrade
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder, decode_action
    from vs_teams import make
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    opp = sys.argv[2] if len(sys.argv) > 2 else "nos:stages/10_final_mira.pt"
    tmp = ROOT / "runs" / "mem" / "policy10_mem.pt"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    upgrade(str(ROOT / "stages/10_final_mira.pt"), str(tmp), mem=True)
    r = VIEW_SIZE // 2
    diff = 0.0
    differ = 0
    hit = miss = ghost = 0
    wide_ok = wide_all = in_view = 0
    spent = {"mem": 0.0, "ref": 0.0}
    calls = 0
    for seed in range(n):
        game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
        for t in game.tanks:
            t.auto = True
        me = seed % 2
        new = Agent(str(tmp))
        ref = Agent(str(ROOT / "stages/10_final_mira.pt"))
        new.reset(seed), ref.reset(seed)
        bot = make(opp, seed + 2)
        builder = ObservationBuilder(game, 15)
        prev_foes, prev_seen = [], set()
        while not game.done:
            acts = {}
            foes = [(f.x if me == 0 else game.W - 1 - f.x, f.y)
                    for f in game.tanks if f.alive and f.team != me]
            seen = set()
            for t in game.tanks:
                if not t.alive:
                    continue
                if t.team != me:
                    acts[t.id] = bot.act(game, t)
                    continue
                obs = builder.observe(t.id)
                t0 = time.perf_counter()
                a = new.act(obs)
                t1 = time.perf_counter()
                b = ref.act(obs)
                t2 = time.perf_counter()
                spent["mem"] += t1 - t0
                spent["ref"] += t2 - t1
                calls += 1
                diff = max(diff, float((new.scores_last - ref.scores_last)
                                       .abs().max()))
                differ += a != b
                acts[t.id] = decode_action(a, t.team)
                x = t.x if me == 0 else game.W - 1 - t.x
                mem = new.obs_last[N_AUG_CHANNELS:]
                # plano t-1
                marks = {(int(wx), int(wy))
                         for wy, wx in zip(*np.nonzero(mem[0] > 0))}
                want = {(fx - x + r, fy - t.y + r) for fx, fy in prev_seen
                        if abs(fx - x) <= r and abs(fy - t.y) <= r}
                hit += len(want & marks)
                miss += len(want - marks)
                ghost += len(marks - want)
                # visão larga
                for fx, fy in foes:
                    cx = (fx - x + 52) // MEM_COARSE[0]
                    cy = (fy - t.y + 30) // MEM_COARSE[1]
                    wide_all += 1
                    wide_ok += mem[3, cy, cx] > 0.2
                    in_view += abs(fx - x) <= r and abs(fy - t.y) <= r
                for fx, fy in foes:
                    if abs(fx - x) <= r and abs(fy - t.y) <= r:
                        seen.add((fx, fy))
            prev_seen = seen
            game.step(acts)
    print(f"{n} partidas contra {opp}, {calls} ações")
    print(f"maior diferença de logits para a rede original: {diff:.2e}; "
          f"ações diferentes: {differ}")
    print(f"plano t-1: {hit} de {hit + miss} inimigos vistos em t-1 "
          f"marcados; {ghost} marcas sem inimigo")
    print(f"visão larga: rastro na casa certa para {wide_ok / wide_all:.1%} "
          f"dos inimigos vivos; na janela do tanque: {in_view / wide_all:.1%}")
    print(f"tempo por ação: {1000 * spent['mem'] / calls:.2f} ms com "
          f"memória, {1000 * spent['ref'] / calls:.2f} ms sem")


if __name__ == "__main__":
    main()
