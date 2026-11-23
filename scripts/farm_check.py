"""O agente farma (atira nas formas) no caminho até as torres?

    python scripts/farm_check.py [--n=60] A B [A2 B2 ...]

`A` é um agente nosso (`nos`, `nos:<pesos>` ou `cfg:<opções>:<pesos>`, como
em `scripts/vs_teams.py`); `B` é qualquer adversário. Para cada fase da
partida mostra, dos passos em que um tanque nosso estava com a arma pronta:

- em quantos havia forma na linha de alguma das 8 miras (a partir da casa de
  destino do movimento, que é de onde o tiro sai) e, desses, quantos tiros
  foram na forma;
- para onde foi o tiro (torre, tanque, forma, nada, não atirou);
- XP ganho por tanque na fase, por origem (formas, torres, abates), dos dois
  times, e o nível médio no fim da fase.

O que cada mira acerta sai da observação (`agent.AimView`); o XP sai do
motor, espiado sem alteração.
"""
import json
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
PHASES = ((0, 20), (20, 40), (40, 80), (80, 150), (150, 300))


def phase_of(step):
    for k, (a, b) in enumerate(PHASES):
        if a <= step < b:
            return k
    return None


def play(job):
    spec_a, spec_b, seed = job
    import torch
    torch.set_num_threads(1)
    from agent import AimView, BARRELS
    from tankgrid import TankGridConfig, TankGridGame
    from vs_teams import make
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    pol, bot = make(spec_a, seed + 1), make(spec_b, seed + 2)
    n = len(PHASES)
    out = {"ready": [0] * n, "line": [0] * n, "used": [0] * n,
           "near": [0] * n,
           "aim": [dict.fromkeys(("torre", "tanque", "forma", "nada",
                                  "sem tiro"), 0) for _ in range(n)],
           "xp": {s: [dict.fromkeys(("forma", "torre", "outro"), 0.0)
                      for _ in range(n)] for s in ("nos", "eles")},
           "level": {s: [0.0] * n for s in ("nos", "eles")}}
    ctx = {"src": "outro"}
    give_xp, dmg_shape, dmg_tower = (game.give_xp, game._damage_shape,
                                     game._damage_tower)

    def spy_xp(tank, amount):
        k = phase_of(game.step_count)
        if k is not None:
            side = "nos" if tank.team == me else "eles"
            out["xp"][side][k][ctx["src"]] += amount
        return give_xp(tank, amount)

    def spy_shape(*a, **kw):
        ctx["src"] = "forma"
        try:
            return dmg_shape(*a, **kw)
        finally:
            ctx["src"] = "outro"

    def spy_tower(*a, **kw):
        ctx["src"] = "torre"
        try:
            return dmg_tower(*a, **kw)
        finally:
            ctx["src"] = "outro"

    game.give_xp, game._damage_shape, game._damage_tower = (
        spy_xp, spy_shape, spy_tower)
    while not game.done and game.step_count < PHASES[-1][1]:
        k = phase_of(game.step_count)
        acts = {}
        for t in game.tanks:
            if not t.alive:
                continue
            if t.team != me:
                acts[t.id] = bot.act(game, t)
                continue
            acts[t.id] = pol.act(game, t)
            if k is None or t.reload > 1:
                continue
            obs = pol._builder.observe(t.id)
            view = AimView(obs)
            if not BARRELS[view.cls]:
                continue
            # a ação no referencial canônico (o do agente)
            action = getattr(pol.agent, "last_action", None)
            if action is None:
                continue
            move, shoot = divmod(action, 9)
            pos = view.after_move(move)
            hits = {a: view.hits(pos, a) for a in range(1, 9)}
            out["ready"][k] += 1
            has_line = any(h[2] and not h[0] and not h[1]
                           for h in hits.values())
            out["line"][k] += has_line
            if not shoot:
                kind = "sem tiro"
            else:
                tower, tank, shape = hits[shoot]
                kind = "torre" if tower else "tanque" if tank else \
                    "forma" if shape else "nada"
            out["aim"][k][kind] += 1
            if has_line and kind == "forma":
                out["used"][k] += 1
            if not any(any(h) for h in hits.values()):
                # nada na linha: há forma a até 3 casas?
                r = 7
                near = (obs[1, r - 3:r + 4, r - 3:r + 4] > 0).any()
                out["near"][k] += bool(near)
        game.step(acts)
        k2 = phase_of(game.step_count - 1)
        if k2 is not None and game.step_count == PHASES[k2][1]:
            for side, team in (("nos", me), ("eles", 1 - me)):
                tanks = [t for t in game.tanks if t.team == team]
                out["level"][side][k2] = sum(t.level for t in tanks) / 3
    return out


def main():
    args = sys.argv[1:]
    n = 60
    if args and args[0].startswith("--n="):
        n = int(args.pop(0)[4:])
    rows = []
    with mp.get_context("spawn").Pool(8) as pool:
        for a, b in zip(args[0::2], args[1::2]):
            res = pool.map(play, [(a, b, 840000 + i) for i in range(n)])
            print(f"\n{a} x {b} ({n} partidas)")
            print("passos   arma pronta | forma na linha, usou | tiro foi "
                  "em: torre tanque forma nada sem-tiro | nada na linha e "
                  "forma a 3 casas | XP/tanque nós (forma torre outro) | "
                  "eles | nível nós/eles")
            row = {"a": a, "b": b, "n": n, "phases": []}
            for k, (p0, p1) in enumerate(PHASES):
                tot = lambda key: sum(r[key][k] for r in res)
                ready = max(1, tot("ready"))
                aim = {c: sum(r["aim"][k][c] for r in res) / ready
                       for c in res[0]["aim"][k]}
                xp = {s: {c: sum(r["xp"][s][k][c] for r in res) / (3 * n)
                          for c in ("forma", "torre", "outro")}
                      for s in ("nos", "eles")}
                lv = {s: sum(r["level"][s][k] for r in res) / n
                      for s in ("nos", "eles")}
                line = tot("line")
                item = {"steps": [p0, p1], "ready": tot("ready") / n,
                        "line": line / ready,
                        "used": tot("used") / max(1, line),
                        "near": tot("near") / ready, "aim": aim, "xp": xp,
                        "level": lv}
                row["phases"].append(item)
                print(f"{p0:3d}-{p1:3d}  {item['ready']:6.1f}      | "
                      f"{item['line']:4.0%}, {item['used']:4.0%}        | "
                      + " ".join(f"{aim[c]:4.0%}" for c in aim)
                      + f" | {item['near']:4.0%} | "
                      + " ".join(f"{xp['nos'][c]:5.1f}" for c in xp["nos"])
                      + " | "
                      + " ".join(f"{xp['eles'][c]:5.1f}" for c in xp["eles"])
                      + f" | {lv['nos']:.1f}/{lv['eles']:.1f}", flush=True)
            rows.append(row)
    path = ROOT / "media" / "farm_check.json"
    old = json.loads(path.read_text()) if path.exists() else []
    path.write_text(json.dumps(old + rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
