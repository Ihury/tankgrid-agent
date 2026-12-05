"""Ficha de cada partida de A contra B, para entender as derrotas.

    python scripts/loss_check.py saida.json SEED N A B

Joga as mesmas partidas de `scripts/vs_teams.py` (mesmas sementes, mesmos
lados) e grava, por partida: resultado, placar a cada 50 passos, torres de
cada time a cada 50 passos, classes sorteadas e passo em que cada tanque
chegou aos níveis 5 e 10, mortes por trecho de 100 passos, dano em torre e
em tanque por time, quem capturou a primeira torre e quantas trocas de
dono as torres tiveram.
"""
import json
import multiprocessing as mp
import os
import sys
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
    a = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a: make(spec_a, seed + 1), 1 - a: make(spec_b, seed + 2)}
    side = lambda team: 0 if team == a else 1      # 0 = A, 1 = B
    rec = {"seed": seed, "a_team": a, "score50": [], "towers50": [],
           "levels50": [], "deaths100": [[0] * 8, [0] * 8],
           "lvl5": [[], []], "lvl10": [[], []], "flips": [],
           "tower_steps": [[0, 0, 0, 0], [0, 0, 0, 0]],
           "tower_dmg": [0.0, 0.0], "alive_steps": [0, 0]}
    seen = {t.id: (1, t.cls) for t in game.tanks}
    owners = [tw.owner for tw in game.towers]
    was_alive = {t.id: True for t in game.tanks}
    tower_hp = [tw.hp for tw in game.towers]
    while not game.done:
        acts = {t.id: bots[t.team].act(game, t)
                for t in game.tanks if t.alive}
        game.step(acts)
        step = game.step_count
        for t in game.tanks:
            s = side(t.team)
            if t.alive:
                rec["alive_steps"][s] += 1
            if was_alive[t.id] and not t.alive:
                rec["deaths100"][s][min(7, (step - 1) // 100)] += 1
            was_alive[t.id] = t.alive
            lvl, cls = seen[t.id]
            if t.cls != cls:
                key = "lvl5" if t.level < 10 and lvl < 10 and not any(
                    e[0] == t.id for e in rec["lvl5"][s]) else "lvl10"
                rec[key][s].append([t.id, step, t.klass.label])
            seen[t.id] = (t.level, t.cls)
        now = [tw.owner for tw in game.towers]
        for k, (o, n) in enumerate(zip(owners, now)):
            if o != n:
                rec["flips"].append([step, k, side(n) if n >= 0 else -1,
                                     side(o) if o >= 0 else -1])
        owners = now
        for s in (0, 1):
            team = a if s == 0 else 1 - a
            rec["tower_steps"][s][sum(o == team for o in now)] += 1
        if step % 50 == 0 or game.done:
            sc = game.score
            rec["score50"].append([sc[a], sc[1 - a]])
            rec["towers50"].append([sum(o == a for o in now),
                                    sum(o == 1 - a for o in now)])
            rec["levels50"].append([
                sum(t.level for t in game.tanks if t.team == a),
                sum(t.level for t in game.tanks if t.team == 1 - a)])
    rec["first_capture"] = rec["flips"][0][2] if rec["flips"] else -1
    rec["flips"] = len(rec["flips"])        # só a contagem vai para o arquivo
    del rec["tower_dmg"]
    s = game.summary()
    rec.update(win=1.0 if s["winner"] == a else 0.5 if s["winner"] == -1
               else 0.0, margin=s["score"][a] - s["score"][1 - a],
               score=[s["score"][a], s["score"][1 - a]], steps=s["step"],
               reason=s["win_reason"],
               kills=[s["kills"][a], s["kills"][1 - a]],
               classes=[s["classes"][a], s["classes"][1 - a]],
               levels=[s["levels"][a], s["levels"][1 - a]],
               dmg=[sum(t.damage_dealt for t in game.tanks if t.team == a),
                    sum(t.damage_dealt for t in game.tanks
                        if t.team == 1 - a)])
    return rec


def main():
    out, seed0, n, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), \
        sys.argv[4], sys.argv[5]
    with mp.get_context("spawn").Pool(
            int(os.environ.get("VS_PROCS", 8))) as pool:
        rows = pool.map(play, [(a, b, seed0 + i) for i in range(n)])
    (ROOT / "media" / out).write_text(json.dumps(rows, separators=(",", ":")))
    wins = sum(r["win"] == 1 for r in rows)
    print(f"{a} x {b}: {wins}/{n} = {wins / n:.1%}, saldo "
          f"{sum(r['margin'] for r in rows) / n:+.0f}")


if __name__ == "__main__":
    main()
