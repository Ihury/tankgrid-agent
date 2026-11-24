"""Ciclo de melhoria por população: variar → juntar → destilar.

    python -m lab.evolve --base runs/dist1/snapshots/iter_0012.pt --rounds 6

Cada rodada parte da melhor rede até agora (a base):

1. **Variar**: quatro treinos curtos de PPO a partir da base, cada um com
   outra recompensa/entropia/semente. Sozinhos eles não superam a base — o
   que importa é que erram em lugares diferentes.
2. **Juntar**: o conjunto {base + variações} soma as log-probabilidades e
   joga o argmax.
3. **Destilar**: uma rede só aprende a imitar o conjunto (`lab.distill`).
4. **Aceitar** a rede destilada como nova base se vencer a base atual em
   pelo menos 55% de 300 partidas; senão a base fica e a rodada seguinte
   tenta de novo com outras sementes.

Tudo é registrado em `runs/evo/log.jsonl`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

PY = sys.executable
BOTS = ("heuristic,heuristic:farm=3,random,script:teacher,script:rush,"
        "script:brawler,script:farm6,script:farm9,script:stack,script:noisy,"
        "script:coward,script:saldo0,script:turtle,script:hunter")
COMMON = ["--T", "128", "--workers", "8", "--envs-per-worker", "30",
          "--worker-device", "mps", "--c-ppo", "1", "--c-bc", "0",
          "--epochs", "2", "--minibatch", "4096", "--target-kl", "0.02",
          "--sync", "0", "--offpolicy", "1", "--critic-warmup", "10",
          "--p-self", "0.35", "--p-past", "0.30", "--bots", BOTS,
          "--snapshot-every", "35", "--save-every", "35"]
BRANCHES = (
    ("plano", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.002",
               "--ent-final", "0.002"]),
    ("individual", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.002",
                    "--ent-final", "0.002",
                    "--reward", "xp=0,death=0,score=0.01,capture=0.3",
                    "--ind", "xp=0.002,kill=0.1,death=0.1,dealt=0.01,"
                             "taken=0.01,spirit=0.7"]),
    ("afiado", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.0005",
                "--ent-final", "0.0005", "--init-temperature", "0.6"]),
    ("explorador", ["--lr", "1.5e-4", "--lr-final", "1.5e-4", "--ent",
                    "0.006", "--ent-final", "0.006", "--gamma", "0.99"]),
    # Estilos (análise de 22/11: a partida se decide na corrida de nível
    # dos primeiros 200 passos e em quem mantém mais tiros nas torres).
    # caçador: prêmio individual por abate e dano causado.
    ("cacador", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.003",
                 "--ent-final", "0.003",
                 "--ind", "xp=0.001,kill=0.5,death=0.15,dealt=0.03,"
                          "taken=0.0,spirit=0.5"]),
    # largada: prêmio individual por experiência (subir de nível cedo).
    ("largada", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.003",
                 "--ent-final", "0.003",
                 "--ind", "xp=0.01,kill=0.1,death=0.2,dealt=0.0,"
                          "taken=0.0,spirit=0.5"]),
    # farm: prêmio individual pelo XP ganho antes do passo 150 (farmar no
    # caminho até as torres).
    ("farm", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.003",
              "--ent-final", "0.003",
              "--ind", "xp=0.002,xp_early=0.03,kill=0.0,death=0.1,dealt=0.0,"
                       "taken=0.0,spirit=0.5"]),
    # xptime: XP do time com peso 5× na recompensa de soma zero.
    ("xptime", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.003",
                "--ent-final", "0.003", "--reward", "xp=0.01"]),
    # defensor: pune morrer e levar dano.
    ("defensor", ["--lr", "1e-4", "--lr-final", "1e-4", "--ent", "0.003",
                  "--ent-final", "0.003",
                  "--ind", "xp=0.002,kill=0.05,death=0.5,dealt=0.0,"
                           "taken=0.03,spirit=0.5"]),
)
DEFAULT_BRANCHES = "plano,individual,afiado,explorador"
FIXED = ["runs/ppo2/snapshots/iter_00390.pt",
         "runs/ppo4/snapshots/iter_00120.pt",
         "runs/ppo1/snapshots/iter_00070.pt"]


def matches(pairs, n):
    """Roda `lab.fastarena` num processo à parte e devolve os resultados."""
    cmd = [PY, "-m", "lab.fastarena", "--json", str(n)]
    for a, b in pairs:
        cmd += [a, b]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    return [json.loads(line[5:]) for line in out.splitlines()
            if line.startswith("JSON ")]


def matches_rule(pairs, n, rule):
    """Como `matches`, mas pelo adaptador oficial (`scripts/vs_teams.py`),
    com a regra de mira ligada nos dois lados. Checkpoints crus viram
    `cfg:temperature=0,<regra>:<arquivo>`."""
    def spec(s):
        return f"cfg:temperature=0,{rule}:{s[5:]}" if s.startswith("ckpt:") \
            else s
    out = Path("media/evo_rule.json")
    before = len(json.loads(out.read_text())) if out.exists() else 0
    cmd = [PY, "scripts/vs_teams.py", "--out=evo_rule.json", str(n)]
    for a, b in pairs:
        cmd += [spec(a), spec(b)]
    subprocess.run(cmd, capture_output=True, text=True)
    rows = json.loads(out.read_text())[before:] if out.exists() else []
    return rows if len(rows) == len(pairs) else []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", required=True)
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--first", type=int, default=2)
    ap.add_argument("--iters", type=int, default=70)
    ap.add_argument("--accept", type=float, default=0.55)
    ap.add_argument("--branches", default=DEFAULT_BRANCHES,
                    help="variações da rodada, por nome, separadas por "
                         "vírgula")
    ap.add_argument("--rule", default="",
                    help="regra de mira dentro do treino, da destilação e "
                         "das medições, ex.: aim_tower=1,aim_hunt=1,"
                         "aim_step=8")
    ap.add_argument("--games", type=int, default=300,
                    help="partidas da medição de aceitação")
    ap.add_argument("--league", default="",
                    help="redes a mais na liga de adversários de todos os "
                         "ramos, por vírgula")
    ap.add_argument("--workers", type=int, default=8,
                    help="processos de coleta por ramo (as redes com "
                         "memória pedem menos, para caber na RAM)")
    ap.add_argument("--mix", default="",
                    help="redes de outra linhagem que entram só no "
                         "conjunto destilado, por vírgula")
    ap.add_argument("--ref", default="",
                    help="com --rule: adversário de referência medido a "
                         "cada rodada contra a destilada (ex.: nos, o "
                         "agente final); não entra na aceitação")
    args = ap.parse_args(argv)
    rule_opt = ["--rule", args.rule] if args.rule else []
    known = dict(BRANCHES)
    branches = [(name, known[name]) for name in args.branches.split(",")]
    root = Path("runs/evo")
    root.mkdir(parents=True, exist_ok=True)
    log = open(root / "log.jsonl", "a")
    base = args.base
    bases = [base]
    for r in range(args.first, args.first + args.rounds):
        t0 = time.time()
        members, branch_rows = [base], []
        league = [p for p in args.league.split(",") if p]
        extra = ",".join(FIXED + league + bases[-3:])
        for i, (name, opts) in enumerate(branches):
            run = root / f"r{r}_{name}"
            final = run / "snapshots" / f"iter_{args.iters:05d}.pt"
            if not final.exists():
                subprocess.run(["rm", "-rf", str(run)])
                with open(f"logs/evo_r{r}_{name}.log", "w") as f:
                    subprocess.run(
                        [PY, "train.py", "--run", str(run), "--init", base,
                         "--iters", str(args.iters), "--seed",
                         str(10 * r + i), "--extra-ckpts", extra]
                        + COMMON + ["--workers", str(args.workers)]
                        + opts + rule_opt, stdout=f,
                        stderr=subprocess.STDOUT)
            if final.exists():
                members.append(str(final))
        pairs = [(f"ckpt:{m}", f"ckpt:{base}") for m in members[1:]]
        res = matches_rule(pairs, 100, args.rule) if args.rule \
            else matches(pairs, 200)
        for m, s in zip(members[1:], res):
            branch_rows.append({"member": m, "win": s["win"],
                                "margin": s["margin"]})
        ens = "ens:" + "+".join(members)
        dist_run = root / f"r{r}_dist"
        dist = dist_run / "snapshots" / "iter_0012.pt"
        if not dist.exists():
            subprocess.run(["rm", "-rf", str(dist_run)])
            with open(f"logs/evo_r{r}_dist.log", "w") as f:
                subprocess.run(
                    [PY, "-m", "lab.distill", "--run", str(dist_run),
                     "--init", base, "--teacher",
                     ",".join(members
                              + [p for p in args.mix.split(",") if p]),
                     "--iters", "12", "--samples", "250000"] + rule_opt,
                    stdout=f, stderr=subprocess.STDOUT)
        ref_row = None
        if args.rule:
            # (o conjunto não é medido: `vs_teams` não monta conjuntos)
            pairs = [(f"ckpt:{dist}", f"ckpt:{base}"),
                     (f"ckpt:{dist}", "script:teacher"),
                     (f"ckpt:{dist}", "script:brawler")]
            if args.ref:
                pairs.append((f"ckpt:{dist}", args.ref))
            res = matches_rule(pairs, args.games, args.rule)
            if args.ref and res:
                ref_row = res.pop()
            res = res[:1] + res     # a posição do conjunto repete a 1ª
        else:
            res = matches(
                [(ens, f"ckpt:{base}"), (f"ckpt:{dist}", f"ckpt:{base}"),
                 (f"ckpt:{dist}", "script:teacher"),
                 (f"ckpt:{dist}", "script:brawler"),
                 (f"ckpt:{dist}", "heuristic")], 300)
        accepted = len(res) >= 2 and res[1]["win"] + 0.5 * res[1]["draw"] \
            >= args.accept
        row = {"round": r, "base": base, "branches": branch_rows,
               "ensemble_vs_base": res[0] if res else None,
               "dist": str(dist), "dist_vs_base": res[1] if len(res) > 1
               else None,
               "dist_vs_teacher": res[2] if len(res) > 2 else None,
               "dist_vs_brawler": res[3] if len(res) > 3 else None,
               "dist_vs_heuristic": res[4] if len(res) > 4 else None,
               "dist_vs_ref": ref_row,
               "accepted": accepted, "minutes": (time.time() - t0) / 60}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(f"rodada {r}: variações "
              + " ".join(f"{100 * b['win']:.0f}%" for b in branch_rows)
              + (f" | conjunto {100 * res[0]['win']:.1f}% | destilada "
                 f"{100 * res[1]['win']:.1f}% × base"
                 if len(res) > 1 else " | avaliação falhou")
              + (f" | {100 * ref_row['win']:.1f}% × {args.ref}"
                 if ref_row else "")
              + (" | ACEITA" if accepted else " | rejeitada")
              + f" | {row['minutes']:.0f} min", flush=True)
        if accepted:
            base = str(dist)
            bases.append(base)


if __name__ == "__main__":
    main()
