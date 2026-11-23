"""Por que um tanque fica sem linha de tiro para uma torre que não é nossa?

    python scripts/line_check.py [--n=60] A B

`A` é um agente nosso (como em `scripts/vs_teams.py`). Dos passos em que um
tanque de A está com a arma pronta, separa os que não têm mira com linha
para torre alheia (a partir da casa de destino do movimento) por causa:

- todas nossas: não há torre alheia no mapa;
- segurando: a única torre alheia é a neutra que a regra da 3ª torre proíbe;
- longe: a torre alheia mais próxima está além do alcance (voltando da base
  se renasceu há menos de 40 passos, senão trocando de torre);
- bloqueada: a linha existe, mas há forma ou tanque inimigo no caminho;
- a 1 passo: uma casa vizinha daria linha;
- desalinhado: no alcance, mas precisa de 2 ou mais passos.

Mostra também em que o tiro foi (tanque, forma, nada) em cada caso. Usa o
estado verdadeiro do jogo só para medir.
"""
import json
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
CAUSES = ("todas nossas", "segurando", "voltando da base", "trocando de torre",
          "bloqueada", "a 1 passo", "desalinhado")
PHASES = ((0, 100), (100, 300), (300, 800))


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
    hold_until = int((pol.agent.net.hold_until if hasattr(
        pol.agent.net, "hold_until") else 0) or 0)
    born = {t.id: 0 for t in game.tanks}
    out = [{"ready": 0, "line": 0, "cause": Counter(), "shot": Counter()}
           for _ in PHASES]
    while not game.done:
        k = next(i for i, (a, b) in enumerate(PHASES)
                 if a <= game.step_count < b)
        acts = {}
        alive = {t.id: t.alive for t in game.tanks}
        for t in game.tanks:
            if not t.alive:
                continue
            if t.team != me:
                acts[t.id] = bot.act(game, t)
                continue
            acts[t.id] = pol.act(game, t)
            if t.reload > 1:
                continue
            obs = pol._builder.observe(t.id)
            view = AimView(obs)
            action = getattr(pol.agent, "last_action", None)
            if action is None or not BARRELS[view.cls]:
                continue
            move, shoot = divmod(action, 9)
            pos = view.after_move(move)
            o = out[k]
            o["ready"] += 1
            if any(view.hits(pos, a)[0] for a in range(1, 9)):
                o["line"] += 1
                continue
            others = [tw for tw in game.towers if tw.owner != me]
            mine = 3 - len(others)
            if not others:
                cause = "todas nossas"
            elif mine == 2 and others[0].owner < 0 \
                    and game.step_count < hold_until:
                cause = "segurando"
            else:
                d = min(tw.distance(t.x, t.y) for tw in others)
                clear = obs.copy()
                clear[[1, 2, 4]] = 0
                ghost = AimView(clear)
                if d > view.reach:
                    cause = "voltando da base" if \
                        game.step_count - born[t.id] < 40 \
                        else "trocando de torre"
                elif any(ghost.hits(pos, a)[0] for a in range(1, 9)):
                    cause = "bloqueada"
                elif any(view.hits(view.after_move(m), a)[0]
                         for m in range(1, 9) for a in range(1, 9)):
                    cause = "a 1 passo"
                else:
                    cause = "desalinhado"
            o["cause"][cause] += 1
            hit = view.hits(pos, shoot) if shoot else (False, 0, 0.0)
            kind = "tanque" if hit[1] else "forma" if hit[2] else \
                "nada" if shoot else "sem tiro"
            o["shot"][cause + "|" + kind] += 1
        game.step(acts)
        for t in game.tanks:
            if t.alive and not alive[t.id]:
                born[t.id] = game.step_count
    return [{"ready": o["ready"], "line": o["line"],
             "cause": dict(o["cause"]), "shot": dict(o["shot"])}
            for o in out]


def main():
    args = sys.argv[1:]
    n = 60
    if args and args[0].startswith("--n="):
        n = int(args.pop(0)[4:])
    a, b = args[0], args[1]
    with mp.get_context("spawn").Pool(8) as pool:
        res = pool.map(play, [(a, b, 900000 + i) for i in range(n)])
    print(f"{a} x {b} ({n} partidas)")
    rows = []
    for k, (p0, p1) in enumerate(PHASES):
        ready = sum(r[k]["ready"] for r in res)
        line = sum(r[k]["line"] for r in res)
        cause, shot = Counter(), Counter()
        for r in res:
            cause.update(r[k]["cause"])
            shot.update(r[k]["shot"])
        print(f"passos {p0}-{p1}: arma pronta {ready / n:.0f}/partida | com "
              f"linha para torre alheia {line / max(1, ready):.1%}")
        for c in CAUSES:
            if not cause[c]:
                continue
            kinds = {kd: shot[c + "|" + kd] / cause[c]
                     for kd in ("tanque", "forma", "nada", "sem tiro")}
            print(f"   {c:18s} {cause[c] / max(1, ready):5.1%} dos tiros | "
                  + ", ".join(f"{kd} {v:.0%}" for kd, v in kinds.items()))
        rows.append({"steps": [p0, p1], "ready": ready / n,
                     "line": line / max(1, ready),
                     "cause": {c: cause[c] / max(1, ready) for c in CAUSES}})
    path = ROOT / "media" / "line_check.json"
    old = json.loads(path.read_text()) if path.exists() else []
    path.write_text(json.dumps(old + [{"a": a, "b": b, "n": n,
                                       "phases": rows}],
                               ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
