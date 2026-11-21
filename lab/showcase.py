"""Vídeo da evolução: cada estágio joga a mesma partida (mesma semente,
mesmo adversário) e os trechos são concatenados em um único MP4.

    python -m lab.showcase --red script:teacher --seed 5 \
        --out media/evolucao_vs_professor.mp4 stages/*.pt
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from lab.replay import record


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stages", nargs="+")
    ap.add_argument("--red", default="heuristic")
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default="media/evolucao.mp4")
    ap.add_argument("--stride", type=int, default=3)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--mode", default="")
    ap.add_argument("--scale", type=float, default=0.75)
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        clips = []
        for i, stage in enumerate(args.stages):
            spec = stage if ":" in stage else f"ckpt:{stage}"
            if args.mode and spec.startswith("ckpt:"):
                spec += f"@{args.mode}"
            label = Path(stage.split(":")[-1]).stem
            clip = Path(tmp) / f"{i:03d}.mp4"
            s = record(spec, args.red, args.seed, clip, fps=args.fps,
                       stride=args.stride, scale=args.scale,
                       labels=(label, args.red))
            w = {0: "vitória", 1: "derrota", -1: "empate"}[s["winner"]]
            print(f"{label}: {w} ({s['win_reason']}) {s['score']} em "
                  f"{s['step']} passos", flush=True)
            clips.append(clip)
        listing = Path(tmp) / "list.txt"
        listing.write_text("".join(f"file '{c}'\n" for c in clips))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat",
                        "-safe", "0", "-i", str(listing), "-c", "copy",
                        str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
