"""Quadros de uma partida de A contra B (as mesmas de `vs_teams.py`).

    python scripts/loss_frames.py PASTA SEED A B [passo1,passo2,...|mp4]

Grava um PNG por passo pedido (padrão: a cada 50) com o placar, as torres
de cada time e a classe/nível de cada tanque escritos no topo. Com `mp4`,
grava a partida inteira em vídeo (PASTA/partida_SEED.mp4).
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def main():
    import imageio.v2 as imageio
    import numpy as np
    import pygame
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.renderer import TankGridRenderer
    from vs_teams import make
    out, seed, spec_a, spec_b = Path(sys.argv[1]), int(sys.argv[2]), \
        sys.argv[3], sys.argv[4]
    arg = sys.argv[5] if len(sys.argv) > 5 else ""
    video = arg == "mp4"
    steps = set(range(50, 801, 50)) if not arg or video else \
        {int(s) for s in arg.split(",")}
    out.mkdir(parents=True, exist_ok=True)
    a = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {a: make(spec_a, seed + 1), 1 - a: make(spec_b, seed + 2)}
    renderer = TankGridRenderer()
    font = pygame.font.SysFont("dejavusans,ubuntu,arial", 13, bold=True)
    writer = imageio.get_writer(out / f"partida_{seed}.mp4", fps=15,
                                codec="libx264", quality=7,
                                macro_block_size=2) if video else None

    def frame():
        renderer.draw(game)
        surf = renderer.surface
        for team in (0, 1):
            who = "A" if team == a else "B"
            tanks = " ".join(
                f"{t.klass.label[:5]}{t.level}{'' if t.alive else '+'}"
                for t in game.tanks if t.team == team)
            img = font.render(f"{who}: {tanks}", True, (238, 241, 246))
            x = 110 if team == 0 else renderer.width - 110 - img.get_width()
            surf.blit(img, (x, 10))
        for t in game.tanks:        # classe ao lado de cada tanque vivo
            if t.alive:
                cx, cy = renderer._cell_center(t.x, t.y)
                img = font.render(t.klass.label[:4], True, (20, 20, 20))
                surf.blit(img, (cx + 9, cy - 20))
        return np.ascontiguousarray(
            pygame.surfarray.array3d(surf).transpose(1, 0, 2))

    while not game.done:
        acts = {t.id: bots[t.team].act(game, t)
                for t in game.tanks if t.alive}
        game.step(acts)
        if writer is not None:
            writer.append_data(frame())
        elif game.step_count in steps or game.done:
            imageio.imwrite(out / f"s{seed}_p{game.step_count:03d}.png",
                            frame())
    if writer is not None:
        writer.close()
    s = game.summary()
    print(seed, "A é o time", a, "(azul)" if a == 0 else "(vermelho)",
          "placar A/B", s["score"][a], s["score"][1 - a], s["classes"])


if __name__ == "__main__":
    main()
