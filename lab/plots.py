"""Gráficos da progressão do treino a partir de `metrics.jsonl`.

    python -m lab.plots runs/bc1 runs/ppo1 --out media/treino.png
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

INK, MUTED, GRID = "#1f2430", "#6b7280", "#e5e7eb"
PALETTE = ["#2563eb", "#dc2626", "#059669", "#d97706", "#7c3aed", "#0891b2",
           "#be185d", "#4b5563"]


def load(run):
    rows = []
    path = Path(run) / "metrics.jsonl"
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def smooth(y, k):
    y = np.asarray(y, float)
    if len(y) < 3 or k <= 1:
        return y
    k = min(k, len(y))
    out = np.empty_like(y)
    c = np.cumsum(np.insert(y, 0, 0.0))
    for i in range(len(y)):
        a = max(0, i - k + 1)
        out[i] = (c[i + 1] - c[a]) / (i + 1 - a)
    return out


def series(rows, key):
    xs, ys = [], []
    for r in rows:
        if key in r:
            xs.append(r["cum_samples"] / 1e6)
            ys.append(r[key])
    return np.asarray(xs), np.asarray(ys)


def style(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=11, color=INK, weight="bold")
    ax.set_ylabel(ylabel, fontsize=9, color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="media/treino.png")
    ap.add_argument("--smooth", type=int, default=15)
    args = ap.parse_args(argv)

    rows, bounds, offset = [], [], 0
    for run in args.runs:
        rs = load(run)
        for r in rs:
            offset += r["samples"]
            r["cum_samples"] = offset
        rows += rs
        bounds.append((offset / 1e6, Path(run).name))

    fig, axes = plt.subplots(3, 2, figsize=(13, 11), dpi=130)
    fig.patch.set_facecolor("white")
    k = args.smooth

    ax = axes[0, 0]
    keys = sorted({key for r in rows for key in r if key.startswith("win/")})
    for i, key in enumerate(keys):
        x, y = series(rows, key)
        ax.plot(x, 100 * smooth(y, k), color=PALETTE[i % len(PALETTE)],
                linewidth=1.8, label=key[4:])
    ax.axhline(50, color=MUTED, linewidth=0.8, linestyle=":")
    ax.set_ylim(-2, 102)
    ax.legend(fontsize=7.5, frameon=False, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.16))
    style(ax, "Vitórias no treino, por adversário", "% de vitórias")

    ax = axes[0, 1]
    keys = sorted({key for r in rows for key in r
                   if key.startswith("margin/")})
    for i, key in enumerate(keys):
        x, y = series(rows, key)
        ax.plot(x, smooth(y, k), color=PALETTE[i % len(PALETTE)],
                linewidth=1.8, label=key[7:])
    ax.axhline(0, color=MUTED, linewidth=0.8, linestyle=":")
    ax.legend(fontsize=7.5, frameon=False, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.16))
    style(ax, "Saldo de placar no treino", "pontos (nós − eles)")

    ax = axes[1, 0]
    x, y = series(rows, "entropy")
    ax.plot(x, smooth(y, k), color=PALETTE[0], linewidth=1.8)
    style(ax, "Entropia da política", "nats (máx. 4,39)")

    ax = axes[1, 1]
    x, y = series(rows, "ev")
    ax.plot(x, smooth(y, k), color=PALETTE[2], linewidth=1.8)
    ax.set_ylim(-0.2, 1.02)
    style(ax, "Crítico: variância explicada", "EV")

    ax = axes[2, 0]
    x, y = series(rows, "ep_steps")
    ax.plot(x, smooth(y, k), color=PALETTE[3], linewidth=1.8,
            label="duração (passos)")
    ax2 = ax.twinx()
    x, y = series(rows, "ep_level")
    ax2.plot(x, smooth(y, k), color=PALETTE[4], linewidth=1.8)
    ax2.set_ylabel("nível médio (roxo)", fontsize=9, color=MUTED)
    ax2.tick_params(colors=MUTED, labelsize=8)
    for side in ("top",):
        ax2.spines[side].set_visible(False)
    style(ax, "Duração das partidas e nível dos tanques", "passos (laranja)")

    ax = axes[2, 1]
    x, y = series(rows, "agree")
    if len(x):
        ax.plot(x, 100 * smooth(y, k), color=PALETTE[5], linewidth=1.8,
                label="concordância com o professor (%)")
    x, y = series(rows, "kl")
    ax3 = ax.twinx()
    ax3.plot(x, smooth(y, k), color=PALETTE[1], linewidth=1.2, alpha=0.7)
    ax3.set_ylabel("KL por atualização (vermelho)", fontsize=9, color=MUTED)
    ax3.tick_params(colors=MUTED, labelsize=8)
    ax3.spines["top"].set_visible(False)
    style(ax, "Imitação e tamanho do passo", "% concordância (ciano)")

    for ax in axes.ravel():
        ax.set_xlabel("amostras de treino (milhões)", fontsize=9,
                      color=MUTED)
        for xb, name in bounds[:-1]:
            ax.axvline(xb, color=MUTED, linewidth=0.8, linestyle="--")
    fig.suptitle("TankGrid — progressão do treino ("
                 + " → ".join(n for _, n in bounds) + ")",
                 fontsize=13, color=INK, weight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
