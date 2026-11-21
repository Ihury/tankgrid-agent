"""Gráficos de avaliação: bateria de referências e escada de Elo.

    python -m lab.report gauntlet runs/bc1 runs/ppo1 --out media/gauntlet.png
    python -m lab.report ladder media/ladder.json --out media/ladder.png
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from lab.plots import GRID, INK, MUTED, PALETTE, style  # noqa: E402


def gauntlet(runs, out):
    rows, bounds, offset = [], [], 0.0
    for run in runs:
        run = Path(run)
        samples = {}
        total = 0
        for line in (run / "metrics.jsonl").read_text().splitlines():
            r = json.loads(line)
            total += r["samples"]
            samples[r["iter"]] = total
        path = run / "gauntlet.jsonl"
        if path.exists():
            for line in path.read_text().splitlines():
                r = json.loads(line)
                r["x"] = (offset + samples.get(r["iter"], total)) / 1e6
                rows.append(r)
        offset += total
        bounds.append((offset / 1e6, run.name))
    rows.sort(key=lambda r: r["x"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), dpi=130)
    keys = sorted({k for r in rows for k in r if k.startswith("win/")})
    for i, key in enumerate(keys):
        xs = [r["x"] for r in rows if key in r]
        axes[0].plot(xs, [100 * r[key] for r in rows if key in r],
                     marker="o", markersize=3, linewidth=1.8,
                     color=PALETTE[i % len(PALETTE)], label=key[4:])
        mk = "margin/" + key[4:]
        axes[1].plot(xs, [r[mk] for r in rows if mk in r], marker="o",
                     markersize=3, linewidth=1.8,
                     color=PALETTE[i % len(PALETTE)], label=key[4:])
    axes[0].axhline(50, color=MUTED, linewidth=0.8, linestyle=":")
    axes[0].set_ylim(-2, 102)
    axes[0].legend(fontsize=8, frameon=False, ncol=5, loc="upper center",
                   bbox_to_anchor=(0.5, -0.16))
    style(axes[0], "Bateria fixa: vitórias por adversário", "% de vitórias")
    axes[1].axhline(0, color=MUTED, linewidth=0.8, linestyle=":")
    style(axes[1], "Bateria fixa: saldo de placar", "pontos (nós − eles)")
    for ax in axes:
        ax.set_xlabel("amostras de treino (milhões)", fontsize=9,
                      color=MUTED)
        for xb, name in bounds[:-1]:
            ax.axvline(xb, color=MUTED, linewidth=0.8, linestyle="--")
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    print(out)


def ladder(path, out, labels=None):
    res = json.loads(Path(path).read_text())
    specs, elo = res["specs"], np.asarray(res["elo"])
    labels = labels or {}
    names = [labels.get(s, s.replace("ckpt:", "").replace(
        "/snapshots/", " ").replace(".pt", "").replace("runs/", ""))
        for s in specs]
    order = np.argsort(elo)
    fig, ax = plt.subplots(figsize=(9, 0.36 * len(specs) + 1.4), dpi=130)
    colors = [PALETTE[0] if specs[i].startswith("ckpt:") else MUTED
              for i in order]
    ax.barh(range(len(order)), elo[order] - elo.min() + 30, color=colors,
            left=elo.min() - 30, height=0.68)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([names[i] for i in order], fontsize=8.5, color=INK)
    for row, i in enumerate(order):
        ax.text(elo[i] + 8, row, f"{elo[i]:.0f}", va="center", fontsize=8.5,
                color=INK)
    style(ax, "Escada de Elo: referências (cinza) e estágios do treino "
              "(azul)", "")
    ax.set_xlabel("Elo (Bradley–Terry, média 1000)", fontsize=9, color=MUTED)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    print(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=("gauntlet", "ladder"))
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.kind == "gauntlet":
        gauntlet(args.paths, args.out or "media/gauntlet.png")
    else:
        ladder(args.paths[0], args.out or "media/ladder.png")


if __name__ == "__main__":
    main()
