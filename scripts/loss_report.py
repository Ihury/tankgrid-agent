"""Lê as fichas de `scripts/loss_check.py` e compara vitórias com derrotas.

    python scripts/loss_report.py media/s14_fichas_x13.json
"""
import json
import sys

import numpy as np

# dano em torre por tanque-passo de cada classe (scripts/class_check.py)
CLASS_DPS = {"Quádruplo": 0.56, "Duplo-flanco": 0.92, "Caçador": 0.90,
             "Básico": 0.21, "Artilheiro": 1.28, "Tri-Ângulo": 0.57,
             "Destruidor": 0.91, "Assassino": 0.75, "Flanco": 0.40,
             "Triplo": 0.60, "Atirador": 0.47, "Metralhadora": 0.51,
             "Duplo": 0.48, "Esmagador": 0.0}


def pct(x):
    return f"{100 * x:.1f}%"


def main():
    rows = json.load(open(sys.argv[1]))
    n = len(rows)
    win = np.array([r["win"] == 1 for r in rows])
    margin = np.array([r["margin"] for r in rows], float)
    print(f"{n} partidas: A vence {pct(win.mean())}, saldo médio "
          f"{margin.mean():+.0f}; derrotas {int((~win).sum())}")
    print(f"saldo nas vitórias {margin[win].mean():+.0f}, nas derrotas "
          f"{margin[~win].mean():+.0f}")

    def by(name, mask):
        mask = np.asarray(mask, bool)
        if mask.sum() and (~mask).sum():
            print(f"  {name}: {pct(win[mask].mean())} em {int(mask.sum())}"
                  f" | caso contrário {pct(win[~mask].mean())} em "
                  f"{int((~mask).sum())}")

    print("\nLado do mapa")
    by("A é o time 0 (esquerda)", [r["a_team"] == 0 for r in rows])

    print("\nSorteio de classes (classe final de cada tanque)")
    cls = np.array([[sum(CLASS_DPS.get(c, 0.5) for c in r["classes"][s])
                     for s in (0, 1)] for r in rows])
    diff = cls[:, 0] - cls[:, 1]
    print(f"  força das classes (soma do dano em torre por passo): A "
          f"{cls[:, 0].mean():.2f}, B {cls[:, 1].mean():.2f}")
    by("A com classes melhores", diff > 0.15)
    by("A com classes piores", diff < -0.15)
    print(f"  correlação da diferença com o saldo: "
          f"{np.corrcoef(diff, margin)[0, 1]:+.2f}")
    for c in ("Artilheiro", "Caçador", "Destruidor", "Duplo-flanco",
              "Assassino", "Quádruplo", "Tri-Ângulo"):
        k = np.array([r["classes"][0].count(c) - r["classes"][1].count(c)
                      for r in rows])
        print(f"  {c:13s} A tem mais: {pct(win[k > 0].mean())} em "
              f"{int((k > 0).sum()):3d} | B tem mais: "
              f"{pct(win[k < 0].mean())} em {int((k < 0).sum()):3d}")

    print("\nQuem chega antes aos níveis (passo médio dos 3 tanques)")
    for key in ("lvl5", "lvl10"):
        t = np.array([[np.mean([e[1] for e in r[key][s]] + [800] *
                               (3 - len(r[key][s]))) for s in (0, 1)]
                      for r in rows])
        print(f"  {key}: vitórias A {t[win, 0].mean():.0f} x B "
              f"{t[win, 1].mean():.0f} | derrotas A {t[~win, 0].mean():.0f}"
              f" x B {t[~win, 1].mean():.0f}")
        by(f"A chega antes ao {key}", t[:, 0] < t[:, 1])

    print("\nPlacar ao longo da partida")
    for step in (50, 100, 150, 200, 300, 400, 600):
        i = step // 50 - 1
        lead = np.array([r["score50"][i][0] - r["score50"][i][1]
                         if len(r["score50"]) > i else r["margin"]
                         for r in rows])
        lv = np.array([r["levels50"][i][0] - r["levels50"][i][1]
                       if len(r["levels50"]) > i else 0 for r in rows])
        print(f"  passo {step}: A na frente em {pct((lead > 0).mean())};"
              f" quem está na frente vence {pct(np.mean((lead > 0) == win))}"
              f"; quem tem mais níveis vence "
              f"{pct(np.mean(((lv > 0) == win)[lv != 0]))}"
              f" (corr. níveis x saldo {np.corrcoef(lv, margin)[0, 1]:+.2f})")
    lead100 = np.array([r["score50"][1][0] - r["score50"][1][1] for r in rows])
    print(f"  derrotas em que A liderava no passo 100: "
          f"{pct(np.mean(lead100[~win] > 0))}; vitórias em que A perdia no"
          f" passo 100: {pct(np.mean(lead100[win] < 0))}")

    print("\nMortes por trecho de 100 passos (A / B)")
    d = np.array([r["deaths100"] for r in rows], float)
    for name, m in (("vitórias", win), ("derrotas", ~win)):
        a = " ".join(f"{x:.1f}" for x in d[m, 0].mean(0))
        b = " ".join(f"{x:.1f}" for x in d[m, 1].mean(0))
        print(f"  {name}: A {a} | B {b}")
    early = d[:, 0, :2].sum(1) - d[:, 1, :2].sum(1)
    by("A morre menos nos 200 primeiros passos", early < 0)
    by("A morre mais nos 200 primeiros passos", early > 0)

    print("\nTorres")
    ts = np.array([r["tower_steps"] for r in rows], float)
    for name, m in (("vitórias", win), ("derrotas", ~win)):
        print(f"  {name}: passos de A com 0/1/2/3 torres "
              f"{ts[m, 0].mean(0).round(0).tolist()}, trocas de dono "
              f"{np.mean([r['flips'] for r, k in zip(rows, m) if k]):.0f}")
    first = np.array([r["first_capture"] for r in rows])
    by("A captura a primeira torre", first == 0)
    three = np.array([any(t[0] == 3 for t in r["towers50"][:4])
                      for r in rows])
    by("A tem as 3 torres em algum marco até o passo 200", three)

    print("\nQuanto o sorteio e o começo explicam (regressão logística)")
    feats = {"classes": diff, "lado": np.array([r["a_team"] for r in rows],
                                               float),
             "mortes até 200": early}
    x = np.column_stack([(v - v.mean()) / (v.std() + 1e-9)
                         for v in feats.values()])
    x = np.column_stack([x, np.ones(n)])
    w = np.zeros(x.shape[1])
    y = win.astype(float)
    for _ in range(3000):
        p = 1 / (1 + np.exp(-x @ w))
        w += 0.05 * x.T @ (y - p) / n
    p = 1 / (1 + np.exp(-x @ w))
    print("  pesos (variáveis padronizadas):",
          {k: round(float(v), 2) for k, v in zip(feats, w)})
    print(f"  acerto do modelo: {pct(np.mean((p > 0.5) == win))} (chutar "
          f"sempre o mais comum: {pct(max(win.mean(), 1 - win.mean()))})")
    worst = sorted(rows, key=lambda r: r["margin"])[:8]
    print("\nPiores derrotas:", [(r["seed"], r["margin"]) for r in worst])


if __name__ == "__main__":
    main()
