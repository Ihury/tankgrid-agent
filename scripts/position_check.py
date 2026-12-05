"""Onde o tanque está em relação às torres, passo a passo, e quanto demora
para voltar a ter uma torre alheia na linha depois que a torre em que ele
batia vira nossa.

    python scripts/position_check.py [N partidas] [A] [B] [procs]

Usa a mesma leitura da observação que a regra de mira (`agent.AimView`).
"""
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def play(job):
    spec_a, spec_b, seed, both = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder
    from agent import AimView, BARRELS
    from vs_teams import make
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    watch = ObservationBuilder(game, view_size=15)
    c = Counter()
    wait = {}       # tanque -> passos sem linha desde a captura
    last = {}       # tanque -> torres alheias na linha no passo anterior
    while not game.done:
        acts = {}
        owners = [tw.owner for tw in game.towers]
        for t in game.tanks:
            if not t.alive:
                wait.pop(t.id, None)
                last.pop(t.id, None)
                continue
            acts[t.id] = bots[t.team].act(game, t)
            if not (both or t.team == a_team):
                continue
            view = AimView(watch.observe(t.id))
            if not BARRELS[view.cls]:
                continue
            pos = (view.x, view.y)
            foe = set()
            for aim in range(1, 9):
                foe.update(k for k, _ in view.tower_shots(pos, aim))
            own = [k for k in range(3) if view.owner[k] == 1]
            mine = set()
            for aim in range(1, 9):
                mine.update(k for k, _ in view.own_shots(pos, aim, own))
            c["tanque-passos"] += 1
            if len(own) == 3:
                c["A todas as torres nossas"] += 1
            elif foe:
                c["B torre alheia na linha"] += 1
                c["B2 duas ou mais na linha"] += len(foe) > 1
                c["B3 alheia e nossa na linha"] += bool(mine)
            elif mine:
                c["C só torre nossa na linha"] += 1
            else:
                near = min(tw.distance(t.x, t.y) for tw in game.towers)
                c["D sem linha, a até 8 casas de uma torre" if near <= 8
                  else "E sem linha, longe"] += 1
            # atraso depois da captura da torre em que ele batia
            if t.id in wait:
                if foe or len(own) == 3:
                    n = wait.pop(t.id)
                    c["trocas de alvo"] += 1
                    c["passos de atraso"] += n
                    c[f"atraso {min(n, 6)}{'+' if n >= 6 else ''}"] += 1
                else:
                    wait[t.id] += 1
            last[t.id] = (foe, bool(mine))
        game.step(acts)
        for t in game.tanks:
            if t.id in last and t.alive and t.id not in wait:
                foe, _ = last[t.id]
                if any(game.towers[k].owner == t.team
                       and owners[k] != t.team for k in foe):
                    wait[t.id] = 0
                    c["capturas com o tanque na linha"] += 1
    c["partidas"] += 1
    return c


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    a = sys.argv[2] if len(sys.argv) > 2 else "nos"
    b = sys.argv[3] if len(sys.argv) > 3 else "nos"
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    with mp.get_context("spawn").Pool(procs) as pool:
        res = pool.map(play, [(a, b, 1200000 + i, a == b) for i in range(n)])
    tot = Counter()
    for r in res:
        tot.update(r)
    g = tot.pop("partidas") * (2 if a == b else 1)
    print(f"{a} x {b}: por partida de um time")
    steps = tot["tanque-passos"]
    for k, v in sorted(tot.items()):
        print(f"  {k:44s} {v / g:8.1f}  {v / steps:6.1%}")
    print(f"  atraso médio: {tot['passos de atraso'] / max(1, tot['trocas de alvo']):.2f} passos")


if __name__ == "__main__":
    main()
