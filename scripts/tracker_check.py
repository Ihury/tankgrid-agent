"""O rastreador de tiros do agente acerta para onde os tiros vão?

    python scripts/tracker_check.py [adversário] [partidas]

Compara, passo a passo, as casas que o `BulletTracker` (só observação)
marca como perigosas com as casas que os tiros inimigos realmente vão
cruzar no próximo passo (estado verdadeiro do jogo), entre as 9 casas que
o tanque pode ocupar (a atual e as 8 vizinhas).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main():
    from agent import Agent
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.agents import PolicyBot
    from tankgrid.classes import DIRS
    from lab.arena import make_player
    opp = sys.argv[1] if len(sys.argv) > 1 else "script:teacher"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    agent = Agent("checkpoints/variants/dodge_hard.pt", device="cpu")
    tp = fp = fn = 0
    for g in range(n):
        seed = 830000 + g
        me = seed % 2
        game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
        for t in game.tanks:
            t.auto = True
        pol = PolicyBot(agent, view_size=15)
        pol.reset(seed + 1)
        bot = make_player(opp, seed=seed + 1)
        if hasattr(bot, "reset"):
            bot.reset(seed + 2)
        W, H = game.W, game.H
        cx = (lambda x: W - 1 - x) if me == 1 else (lambda x: x)
        while not game.done:
            truth = set()
            for b in game.bullets:
                if b.team == me:
                    continue
                dx, dy = DIRS[b.dir]
                for k in range(1, min(2, b.cells_left) + 1):
                    x, y = b.x + k * dx, b.y + k * dy
                    if not (0 <= x < W and 0 <= y < H) or game.walls[y, x]:
                        break
                    j = game.tower_at[y, x]
                    if j >= 0 and game.towers[j].owner != b.team:
                        break
                    if game.shape_at[y, x] >= 0 and not b.pierce:
                        break
                    truth.add((cx(x), y))
            acts = {}
            for t in game.tanks:
                if not t.alive:
                    continue
                if t.team != me:
                    acts[t.id] = bot.act(game, t)
                    continue
                acts[t.id] = pol.act(game, t)
                guess = {(cx(t.x) + wx - 7, t.y + wy - 7)
                         for wx, wy in agent.tracker.danger}
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        c = (cx(t.x) + dx, t.y + dy)
                        a, b_ = c in truth, c in guess
                        tp += a and b_
                        fn += a and not b_
                        fp += b_ and not a
            game.step(acts)
    print(f"{n} partidas x {opp}: casas perigosas reais ao alcance do "
          f"tanque {tp + fn}; rastreador marcou {tp} delas "
          f"({tp / max(1, tp + fn):.1%}); alarmes falsos {fp} "
          f"({fp / max(1, tp + fp):.1%} do que marcou)")


if __name__ == "__main__":
    main()
