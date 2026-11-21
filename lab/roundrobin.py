"""Todos contra todos entre uma lista de jogadores; imprime tabela e Elo."""
from __future__ import annotations

import itertools
import json
import sys

import numpy as np

from lab.arena import run_matches


def elo_from_results(names, wins, games, iters=200):
    """Elo por máxima verossimilhança (Bradley–Terry), ancorado em média 1000."""
    n = len(names)
    # Prior fraco (1 empate virtual por par) evita Elo infinito em 0%/100%.
    wins = wins + 0.5 * (games > 0)
    games = games + 1.0 * (games > 0)
    r = np.zeros(n)
    for _ in range(iters):
        for i in range(n):
            num, den = 0.0, 0.0
            for j in range(n):
                if i == j or games[i, j] == 0:
                    continue
                e = 1.0 / (1.0 + 10 ** ((r[j] - r[i]) / 400))
                num += wins[i, j] - games[i, j] * e
                den += games[i, j] * e * (1 - e) * (np.log(10) / 400)
            if den > 0:
                r[i] += np.clip(num / den, -50, 50)
        r -= r.mean()
    return r + 1000


def round_robin(specs, n=100, seed0=5000, verbose=True):
    k = len(specs)
    wins = np.zeros((k, k))
    games = np.zeros((k, k))
    margin = np.zeros((k, k))
    for i, j in itertools.combinations(range(k), 2):
        s = run_matches(specs[i], specs[j], n, seed0=seed0)
        wins[i, j] = n * (s.win + 0.5 * s.draw)
        wins[j, i] = n - wins[i, j]
        games[i, j] = games[j, i] = n
        margin[i, j], margin[j, i] = s.margin, -s.margin
        if verbose:
            print(s, flush=True)
    elo = elo_from_results(specs, wins, games)
    return {"specs": list(specs), "wins": wins.tolist(),
            "games": games.tolist(), "margin": margin.tolist(),
            "elo": elo.tolist()}


def print_table(res):
    specs, elo = res["specs"], res["elo"]
    wins, games = np.array(res["wins"]), np.array(res["games"])
    order = np.argsort(elo)[::-1]
    print(f"\n{'jogador':42s} {'Elo':>6s}  " + " ".join(
        f"{i:>4d}" for i in range(len(order))))
    for rank, i in enumerate(order):
        row = " ".join(
            "   -" if i == j else f"{100 * wins[i, j] / max(1, games[i, j]):4.0f}"
            for j in order)
        print(f"{rank:2d} {specs[i][-39:]:39s} {elo[i]:6.0f}  {row}")


if __name__ == "__main__":
    n = int(sys.argv[1])
    specs = sys.argv[2:]
    out = None
    if specs and specs[0].startswith("--out="):
        out = specs[0][6:]
        specs = specs[1:]
    res = round_robin(specs, n)
    print_table(res)
    if out:
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
