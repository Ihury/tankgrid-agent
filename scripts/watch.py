"""Assiste a uma partida numa janela, entre dois jogadores quaisquer.

    python scripts/watch.py                      # agente final × ele mesmo
    python scripts/watch.py --seed 7 --fps 2     # outra partida, mais devagar
    python scripts/watch.py --red heuristic
    python scripts/watch.py --replay replays/assistir_s3.npz

A partida é jogada inteira antes, sem janela, e gravada como replay em
`replays/`; a janela reproduz o replay, então a velocidade não depende do
tempo de decisão da rede. Na janela: ↑ e ↓ mudam a velocidade (de 1 a 40
passos por segundo), espaço pausa, → avança um passo com a partida
pausada, R recomeça, Esc fecha; no fim ela fica parada no último quadro.

`--blue` e `--red` aceitam as especificações de `lab.arena.make_player`
(`heuristic`, `random`, `script:teacher`, `ckpt:<pesos>` ...). O padrão dos
dois lados é o agente final, `ckpt:checkpoints/policy.pt`, que joga com as
opções gravadas no próprio arquivo.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FINAL = "ckpt:checkpoints/policy.pt"


def simulate(blue_spec, red_spec, seed, out):
    import torch
    torch.set_num_threads(1)
    from lab.arena import make_player
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.replay import Recorder
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for tank in game.tanks:
        tank.auto = True
    players = [make_player(blue_spec, seed=seed * 7 + 1),
               make_player(red_spec, seed=seed * 7 + 2)]
    for team, player in enumerate(players):
        if hasattr(player, "reset"):
            player.reset(seed + 1 + team)
    recorder = Recorder(game)
    while not game.done:
        game.step({t.id: players[t.team].act(game, t)
                   for t in game.tanks if t.alive})
    out.parent.mkdir(parents=True, exist_ok=True)
    recorder.save(out)
    s = game.summary()
    print(f"semente {seed}: azul {s['score'][0]} × {s['score'][1]} vermelho"
          f" | {s['step']} passos | fim: {s['win_reason']} | {out}")
    return s


SPEEDS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 40)     # passos por segundo


def show(path, fps, title):
    import pygame
    from tankgrid.renderer import TankGridRenderer
    from tankgrid.replay import replay_game
    renderer = TankGridRenderer()
    pygame.init()
    screen = pygame.display.set_mode((renderer.width, renderer.height))
    clock = pygame.time.Clock()
    speed = min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - fps))
    paused = False
    try:
        while True:                 # cada volta é a partida do começo
            frames = replay_game(path)
            game, ended, restart, wait = next(frames), False, False, 0.0
            while not restart:
                step = False
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return
                    if event.type != pygame.KEYDOWN:
                        continue
                    if event.key == pygame.K_ESCAPE:
                        return
                    if event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_UP:
                        speed = min(speed + 1, len(SPEEDS) - 1)
                    elif event.key == pygame.K_DOWN:
                        speed = max(speed - 1, 0)
                    elif event.key == pygame.K_RIGHT:
                        paused, step = True, True
                    elif event.key == pygame.K_r:
                        restart = True
                wait += clock.tick(60) / 1000.0
                if not paused and wait >= 1.0 / SPEEDS[speed]:
                    step = True
                if step and not ended:
                    wait = 0.0
                    following = next(frames, None)
                    if following is None:
                        ended, paused = True, True
                    else:
                        game = following
                state = "fim" if ended else "pausado" if paused \
                    else f"{SPEEDS[speed]} passos/s"
                pygame.display.set_caption(
                    f"{title} — {state} | ↑↓ velocidade · espaço pausa ·"
                    " → um passo · R recomeça · Esc sai")
                renderer.draw(game)
                screen.blit(renderer.surface, (0, 0))
                pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blue", default=FINAL)
    ap.add_argument("--red", default=FINAL)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--fps", type=int, default=4,
                    help="passos por segundo no início (↑↓ mudam na janela)")
    ap.add_argument("--replay", help="só reproduz um replay já gravado")
    ap.add_argument("--no-window", action="store_true",
                    help="só joga e grava o replay")
    args = ap.parse_args()
    if args.replay:
        path, title = Path(args.replay), f"replay {Path(args.replay).name}"
    else:
        path = ROOT / "replays" / f"assistir_s{args.seed}.npz"
        simulate(args.blue, args.red, args.seed, path)
        name = lambda spec: "agente final" if spec == FINAL else spec
        title = (f"TankGrid — azul: {name(args.blue)} × vermelho:"
                 f" {name(args.red)} (semente {args.seed})")
    if not args.no_window:
        show(path, args.fps, title)
