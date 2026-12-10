"""Partidas contra agentes de outros times, no contrato oficial do torneio.

    python scripts/vs_teams.py [--out=arquivo.json] [--seed=900000] \
        N A B [A2 B2 ...]

`--seed` troca a primeira semente (as partidas usam seed, seed+1, ...): serve
para confirmar um resultado em partidas que não foram usadas na escolha.

Cada jogador é:

- `nos`: o nosso agente (`agent.py` + `checkpoints/policy.pt`), ou
  `nos:<pesos>` para outro arquivo de pesos;
- uma pasta com `agent.py` e `policy.pt` (o conteúdo de um
  `gbc063_submission.zip` extraído);
- qualquer bot de `lab.arena.make_player` (`heuristic`, `random`...).

Agentes jogam pelo adaptador oficial `tankgrid.agents.PolicyBot`, que é
como o torneio os chama (amostra ou argmax conforme `on_policy`). Metade
das partidas de cada lado do mapa.
"""
import importlib.util
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def make(spec, seed):
    from tankgrid.agents import PolicyBot
    from lab.arena import make_player
    if spec == "nos" or spec.startswith("nos:"):
        from agent import Agent
        weights = spec[4:] or "checkpoints/policy.pt"
        bot = PolicyBot(Agent(str(ROOT / weights), device="cpu"),
                        view_size=15)
    elif spec.startswith("cfg:"):
        # cfg:<opção=valor,...>:<pesos> — o nosso agente com opções de jogo
        # trocadas (aim_tower, aim_hunt, aim_step).
        from agent import Agent
        _, opts, weights = spec.split(":", 2)
        agent = Agent(str(ROOT / (weights or "checkpoints/policy.pt")),
                      device="cpu")
        for item in opts.split(","):
            key, value = item.split("=")
            if not hasattr(agent, key):
                raise ValueError(key)
            setattr(agent, key, type(getattr(agent, key))(float(value)))
        bot = PolicyBot(agent, view_size=15)
    elif spec.startswith("aim") or spec.startswith("tac"):
        # aim<modo>:<pesos> ou tac<t><h><c>:<pesos> — regras de mira
        # (lab.tower_aim): t = torre, h = caçar tanques, c = tiro à
        # queima-roupa primeiro. Ex.: tac110:checkpoints/policy.pt
        from lab.tower_aim import TowerAimAgent
        head, _, weights = spec.partition(":")
        if head.startswith("aim"):
            kw = {"tower": int(head[3:] or 3)}
        else:
            # 4º dígito opcional: folga (em logits) para trocar o movimento
            kw = {"tower": int(head[3]), "hunt": int(head[4]),
                  "close": int(head[5]),
                  "step": float(head[6:] or 0)}
        bot = PolicyBot(TowerAimAgent(
            str(ROOT / (weights or "checkpoints/policy.pt")), device="cpu",
            **kw), view_size=15)
    elif Path(spec).is_dir():
        folder = Path(spec).resolve()
        name = "team_" + "".join(c if c.isalnum() else "_"
                                 for c in folder.name)
        mod_spec = importlib.util.spec_from_file_location(
            name, folder / "agent.py")
        module = importlib.util.module_from_spec(mod_spec)
        # entregas com módulos irmãos (import features, model...) precisam da
        # própria pasta no caminho só enquanto o agent.py é carregado
        sys.path.insert(0, str(folder))
        try:
            mod_spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(folder))
        bot = PolicyBot(module.Agent(str(folder / "policy.pt"), device="cpu"),
                        view_size=15)
    else:
        bot = make_player(spec, seed=seed)
    if hasattr(bot, "reset"):
        bot.reset(seed)
    return bot


def play(job):
    spec_a, spec_b, seed = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    a_team = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a_team: make(spec_a, seed + 1), 1 - a_team: make(spec_b, seed + 2)}
    spent, calls = 0.0, 0
    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                t0 = time.perf_counter()
                acts[t.id] = bots[t.team].act(game, t)
                if t.team == a_team:
                    spent += time.perf_counter() - t0
                    calls += 1
        game.step(acts)
    s = game.summary()
    return {"seed": seed,
            "win": 1.0 if s["winner"] == a_team else
            0.5 if s["winner"] == -1 else 0.0,
            "margin": s["score"][a_team] - s["score"][1 - a_team],
            "score": [s["score"][a_team], s["score"][1 - a_team]],
            "steps": s["step"], "reason": s["win_reason"],
            "kills": s["kills"][a_team], "deaths": s["kills"][1 - a_team],
            "ms": 1000 * spent / max(1, calls)}


def main():
    args = sys.argv[1:]
    out_name = "vs_teams.json"
    if args[0].startswith("--out="):
        out_name = args.pop(0)[6:]
    seed0 = 900000
    if args[0].startswith("--seed="):
        seed0 = int(args.pop(0)[7:])
    n = int(args[0])
    specs = args[1:]
    out = []
    mean = lambda xs: sum(xs) / max(1, len(xs))
    with mp.get_context("spawn").Pool(
            int(os.environ.get("VS_PROCS", 8))) as pool:
        for a, b in zip(specs[0::2], specs[1::2]):
            res = pool.map(play, [(a, b, seed0 + i) for i in range(n)])
            row = {"a": a, "b": b, "n": n, "seed": seed0,
                   "win": mean([r["win"] == 1 for r in res]),
                   "draw": mean([r["win"] == 0.5 for r in res]),
                   "margin": mean([r["margin"] for r in res]),
                   "worst": min(r["margin"] for r in res),
                   "score_a": mean([r["score"][0] for r in res]),
                   "score_b": mean([r["score"][1] for r in res]),
                   "steps": mean([r["steps"] for r in res]),
                   "by_towers": mean([r["reason"] == "torres" for r in res]),
                   "kills": mean([r["kills"] for r in res]),
                   "deaths": mean([r["deaths"] for r in res]),
                   "ms": mean([r["ms"] for r in res])}
            out.append(row)
            name = lambda s: Path(s).name if Path(s).is_dir() else s
            print(f"{name(a)} x {name(b)}: V {row['win']:.1%} E "
                  f"{row['draw']:.1%} | saldo {row['margin']:+.0f} (pior "
                  f"{row['worst']:+.0f}) | placar {row['score_a']:.0f} a "
                  f"{row['score_b']:.0f} | passos {row['steps']:.0f} | "
                  f"torres {row['by_towers']:.0%} | K/M {row['kills']:.1f}/"
                  f"{row['deaths']:.1f} | {row['ms']:.2f} ms/ação | n {n}",
                  flush=True)
    path = ROOT / "media" / out_name
    old = json.loads(path.read_text()) if path.exists() else []
    path.write_text(json.dumps(old + out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
