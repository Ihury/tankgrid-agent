"""Gera os dados do painel (`dashboard/data.js`) a partir dos treinos.

    python -m lab.dashboard

Lê `runs/*/metrics.jsonl`, `runs/*/gauntlet.jsonl`, `logs/pipeline.log` e
`dashboard/notes.json` (texto mantido à mão: decisões, resultados, vídeos,
pendências) e grava um único arquivo que a página `dashboard/index.html`
carrega. A página é estática: abre direto do disco ou publicada.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Linhagem do agente principal (os ramos descartados ficam em notes.json).
MAIN_RUNS = (("bc1", "Imitação"), ("ppo1", "PPO 1"), ("ppo2", "PPO 2"),
             ("ppo5", "PPO 5"))
OPPONENTS = (("heuristic", "Heurístico"), ("script:teacher", "Professor"),
             ("script:rush", "Rush"), ("script:brawler", "Brawler"),
             ("random", "Aleatório"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def group_win(row: dict, prefix: str):
    vals = [v for k, v in row.items()
            if k.startswith("win/") and k[4:].startswith(prefix)]
    return mean(vals)


def build() -> dict:
    phases, gauntlet, training = [], [], []
    offset = 0.0
    seconds = 0.0
    games = 0
    for run, label in MAIN_RUNS:
        rows = read_jsonl(ROOT / "runs" / run / "metrics.jsonl")
        if not rows:
            continue
        x0 = offset
        cum = {}
        prev_t = 0.0
        for r in rows:
            offset += r["samples"]
            cum[r["iter"]] = offset
            games += r.get("games", 0)
            dt = r["time"] - prev_t
            seconds += dt if 0 < dt < 600 else 15.0
            prev_t = r["time"]
            r["_x"] = offset / 1e6
        phases.append({"run": run, "label": label, "x0": x0 / 1e6,
                       "x1": offset / 1e6, "iters": rows[-1]["iter"],
                       "samples": (offset - x0) / 1e6})
        window = 12
        step = max(1, len(rows) // 150)
        for i in range(window - 1, len(rows), step):
            chunk = rows[i - window + 1:i + 1]
            training.append({
                "x": round(chunk[-1]["_x"], 3), "run": run,
                "entropy": round(mean([c.get("entropy") for c in chunk]), 3),
                "self": mean([c.get("win/self") for c in chunk]),
                "past": mean([c.get("win/past") for c in chunk]),
                "scripts": mean([group_win(c, "script:") for c in chunk]),
                "steps": mean([c.get("ep_steps") for c in chunk]),
                "level": mean([c.get("ep_level") for c in chunk]),
                "agree": mean([c.get("agree") for c in chunk]),
            })
        for g in read_jsonl(ROOT / "runs" / run / "gauntlet.jsonl"):
            x = cum.get(g["iter"])
            if x is None:
                continue
            gauntlet.append({
                "x": round(x / 1e6, 3), "run": run, "iter": g["iter"],
                "n": g.get("n", 24), "mode": g.get("mode", "sample"),
                "win": {k: g.get(f"win/{k}") for k, _ in OPPONENTS},
                "margin": {k: g.get(f"margin/{k}") for k, _ in OPPONENTS}})
    gauntlet.sort(key=lambda g: g["x"])
    for t in training:
        for k, v in list(t.items()):
            if isinstance(v, float):
                t[k] = round(v, 4)

    exploiters = []
    for path in sorted((ROOT / "runs").glob("exp*/metrics.jsonl")):
        rows = read_jsonl(path)
        if rows:
            last = rows[-12:]
            exploiters.append({
                "run": path.parent.name, "iters": rows[-1]["iter"],
                "win_first": mean([r.get("win/past") for r in rows[:12]]),
                "win_last": mean([r.get("win/past") for r in last])})
            seconds += rows[-1]["time"]

    running = subprocess.run(["pgrep", "-fl", "run runs/"],
                             capture_output=True, text=True).stdout
    active, kind = None, None
    for line in running.splitlines():
        if "--run runs/" in line and ("train.py" in line
                                      or "lab.expert" in line):
            active = line.split("--run runs/")[1].split()[0]
            kind = "expert" if "lab.expert" in line else "ppo"
    status = {"running": bool(active), "run": active, "kind": kind}
    if active:
        rows = read_jsonl(ROOT / "runs" / active / "metrics.jsonl")
        status["iter"] = rows[-1]["iter"] if rows else 0
        if rows and kind == "ppo":
            status["sps"] = round(mean([r["sps"] for r in rows[-10:]]))
    expert = []
    for path in sorted((ROOT / "runs").glob("ex[0-9]*/metrics.jsonl")):
        for r in read_jsonl(path):
            expert.append({"run": path.parent.name, **{
                k: r[k] for k in ("iter", "labels", "games", "changed",
                                  "gain_mean", "agree_before", "agree_after",
                                  "t_gen")}})
    try:
        batt = subprocess.run(["pmset", "-g", "batt"], capture_output=True,
                              text=True).stdout
        status["battery"] = batt.split("\t")[1].split(";")[0]
    except Exception:
        pass
    log = ROOT / "logs" / "pipeline.log"
    status["pipeline"] = log.read_text().splitlines()[-6:] if log.exists() \
        else []

    notes = json.loads((ROOT / "dashboard" / "notes.json").read_text())
    zoo = None
    zoos = sorted((ROOT / "media").glob("*_zoo.json"),
                  key=lambda f: f.stat().st_mtime)
    if zoos:
        zoo = json.loads(zoos[-1].read_text())
    ladder = None
    ladder_path = ROOT / "media" / "ladder.json"
    if ladder_path.exists():
        res = json.loads(ladder_path.read_text())
        ladder = sorted(({"spec": s, "elo": round(e)} for s, e in
                         zip(res["specs"], res["elo"])),
                        key=lambda r: -r["elo"])
    evo = []
    for r in read_jsonl(ROOT / "runs" / "evo" / "log.jsonl"):
        d = r.get("dist_vs_base") or {}
        e = r.get("ensemble_vs_base") or {}
        t = r.get("dist_vs_teacher") or {}
        evo.append({"round": r["round"], "accepted": r["accepted"],
                    "branches": [b["win"] for b in r["branches"]],
                    "ensemble": e.get("win"), "dist": d.get("win"),
                    "dist_margin": d.get("margin"), "n": d.get("n"),
                    "teacher": t.get("win"), "minutes": r["minutes"]})
    running_evo = subprocess.run(["pgrep", "-f", "lab.evolve"],
                                 capture_output=True, text=True).stdout
    if running_evo.strip():
        rounds = [int(d.name[1:].split("_")[0])
                  for d in (ROOT / "runs" / "evo").glob("r*_plano")]
        status.update(running=True, kind="evo", run="evo",
                      iter=max(rounds, default=len(evo) + 2))
    return {
        "evo": evo,
        "updated": time.strftime("%d/%m/%Y %H:%M"),
        "status": status,
        "totals": {"samples": round(offset / 1e6, 1), "games": games,
                   "hours": round(seconds / 3600, 1)},
        "phases": phases, "gauntlet": gauntlet, "training": training,
        "opponents": [{"key": k, "label": lab} for k, lab in OPPONENTS],
        "exploiters": exploiters, "ladder": ladder, "zoo": zoo,
        "expert": expert, **notes,
    }


def main() -> None:
    data = build()
    out = ROOT / "dashboard" / "data.js"
    out.write_text("window.DASH = " + json.dumps(data, ensure_ascii=False)
                   + ";\n")
    media = ROOT / "dashboard" / "media"
    media.mkdir(exist_ok=True)
    for video in data.get("videos", []):
        src = ROOT / "media" / video["file"]
        dst = media / video["file"]
        if src.exists() and (not dst.exists()
                             or dst.stat().st_mtime < src.stat().st_mtime):
            dst.write_bytes(src.read_bytes())
    print(f"{out} ({out.stat().st_size / 1024:.0f} KB) | "
          f"{data['totals']} | status {data['status'].get('run')} "
          f"it {data['status'].get('iter')}")


if __name__ == "__main__":
    main()
