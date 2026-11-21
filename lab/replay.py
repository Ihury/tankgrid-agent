"""Grava uma partida em vídeo (MP4) ou GIF, sem abrir janela.

    python -m lab.replay --blue ckpt:runs/ppo1/policy.pt --red heuristic \
        --seed 3 --out media/ppo_vs_heuristic.mp4

`--blue`/`--red` aceitam as mesmas especificações de `lab.arena.make_player`.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import imageio.v2 as imageio  # noqa: E402
import numpy as np  # noqa: E402
import pygame  # noqa: E402

from lab.arena import make_player, play_match  # noqa: E402
from tankgrid.renderer import TankGridRenderer  # noqa: E402


def record(blue_spec, red_spec, seed, out, fps=15, stride=1, scale=1.0,
           labels=None, max_steps=800):
    renderer = TankGridRenderer()
    font = pygame.font.SysFont("dejavusans,ubuntu,arial", 13, bold=True)
    blue = make_player(blue_spec, seed=seed * 7 + 1)
    red = make_player(red_spec, seed=seed * 7 + 2)
    labels = labels or (blue_spec, red_spec)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    writer = None
    if out.suffix == ".mp4":
        writer = imageio.get_writer(out, fps=fps, codec="libx264",
                                    quality=7, macro_block_size=2)

    def grab(game):
        renderer.draw(game)
        surf = renderer.surface
        for team, text in enumerate(labels):
            img = font.render(str(text)[-44:], True, (238, 241, 246))
            x = 110 if team == 0 else renderer.width - 110 - img.get_width()
            surf.blit(img, (x, 10))
        frame = np.ascontiguousarray(
            pygame.surfarray.array3d(surf).transpose(1, 0, 2))
        if scale != 1.0:
            h, w = frame.shape[:2]
            small = pygame.transform.smoothscale(
                surf, (int(w * scale) // 2 * 2, int(h * scale) // 2 * 2))
            frame = np.ascontiguousarray(
                pygame.surfarray.array3d(small).transpose(1, 0, 2))
        if writer is not None:
            writer.append_data(frame)
        else:
            frames.append(frame)

    def on_step(game):
        if game.step_count % stride == 0 or game.done:
            grab(game)
            if game.done:           # segura o quadro final ~1,5 s
                for _ in range(int(fps * 1.5)):
                    grab(game)

    summary = play_match(blue, red, seed, max_steps=max_steps,
                         on_step=on_step)
    if writer is not None:
        writer.close()
    else:
        imageio.mimsave(out, frames, duration=1.0 / fps, loop=0)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--blue", required=True)
    ap.add_argument("--red", default="heuristic")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="media/replay.mp4")
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--stride", type=int, default=1,
                    help="grava 1 a cada N passos")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--blue-label", default=None)
    ap.add_argument("--red-label", default=None)
    args = ap.parse_args(argv)
    s = record(args.blue, args.red, args.seed, args.out, args.fps,
               args.stride, args.scale,
               (args.blue_label or args.blue, args.red_label or args.red))
    w = {0: "azul", 1: "vermelho", -1: "empate"}[s["winner"]]
    print(f"{args.out}: {w} ({s['win_reason']}) placar {s['score']} "
          f"passos {s['step']} níveis {s['levels']}")


if __name__ == "__main__":
    main()
