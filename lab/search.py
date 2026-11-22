"""Busca à frente com o simulador (só no treino) para melhorar a política.

Para um tanque num estado, pega as K ações que a rede mais gosta e simula
cada uma: o tanque faz a ação candidata, todos os outros (e ele mesmo, daí
em diante) seguem a rede em modo guloso por H passos; o retorno é a soma
descontada da recompensa do time mais o valor do crítico no fim. As
simulações partem de cópias do mesmo jogo (mesmo estado do gerador
aleatório), então a comparação entre ações é pareada e tem pouco ruído —
justamente o que falta ao gradiente de política.

É a ideia de *expert iteration* (AlphaZero): a busca é o especialista, a
rede é destilada para imitá-lo. `SearchBot` joga direto com a busca (para
medir o quanto ela melhora a rede); `lab/expert.py` gera rótulos e treina.
"""
from __future__ import annotations

import copy

import numpy as np
import torch

from tankgrid.observations import ObservationBuilder, decode_action

from lab.featurize import global_state
from lab.worker import REWARD_DEFAULTS, team_reward


def clone_game(game):
    """Cópia independente do jogo (partes estáticas compartilhadas)."""
    memo = {id(x): x for x in (game.walls, game.tower_at, game.solid,
                               game.base, game.dist_to_tower,
                               game.dist_to_base, game._free_cells,
                               game.config)}
    return copy.deepcopy(game, memo)


class Searcher:
    def __init__(self, actor, critic, k=5, horizon=32, gamma=0.995,
                 reward=None, device="cpu", opponent=None, scenarios=1,
                 seed=0):
        """`scenarios > 1` tira a clarividência da busca: cada ação é
        simulada em vários futuros, cada um com outro estado do gerador
        aleatório do jogo e com o adversário *amostrando* da política dele
        em vez de seguir o argmax. O retorno é a média dos cenários."""
        self.actor, self.critic = actor, critic
        self.opponent = opponent or actor      # rede do outro time
        self.k, self.h, self.gamma = int(k), int(horizon), float(gamma)
        self.reward = reward or REWARD_DEFAULTS
        self.dev = torch.device(device)
        self.scenarios = int(scenarios)
        self.rng = np.random.default_rng(seed)
        self.gen = torch.Generator().manual_seed(seed)

    @torch.no_grad()
    def _greedy(self, games, builders, sample=False):
        """Ações de todos os tanques vivos em cada jogo: argmax para o
        nosso time; para o adversário, argmax ou amostra (`sample`)."""
        obs, meta = [[], []], [[], []]
        for gi, (g, b) in enumerate(zip(games, builders)):
            if g.done:
                continue
            for t in g.tanks:
                if t.alive:
                    obs[t.team == self.team_me].append(b.observe(t.id))
                    meta[t.team == self.team_me].append((gi, t))
        acts = [dict() for _ in games]
        logits_of = {}
        for mine, net in ((1, self.actor), (0, self.opponent)):
            if not obs[mine]:
                continue
            x = torch.from_numpy(np.stack(obs[mine])).to(self.dev)
            out = net(x).float().cpu()
            if mine or not sample:
                choice = out.argmax(dim=1)
            else:
                choice = torch.multinomial(torch.softmax(out, dim=1), 1,
                                           generator=self.gen).squeeze(1)
            for (gi, t), row, c in zip(meta[mine], out, choice.tolist()):
                acts[gi][t.id] = decode_action(c, t.team)
                logits_of[(gi, t.id)] = row
        return acts, logits_of

    @torch.no_grad()
    def evaluate(self, game, tank):
        """Devolve `(candidatas[K], retornos[K], obs)` para `tank`."""
        self.team_me = tank.team
        builder = ObservationBuilder(game, 15)
        base_acts, logits_of = self._greedy([game], [builder])
        logits = logits_of[(0, tank.id)]
        k = min(self.k, int((logits > -1e3).sum()))
        cands = torch.topk(logits, k).indices.tolist()
        n_s = self.scenarios
        sample = n_s > 1
        games, owner = [], []
        for _ in range(n_s):
            seed = int(self.rng.integers(1 << 30))
            for ci in range(len(cands)):
                g = clone_game(game)
                if sample:              # mesmo futuro para todas as ações
                    g.rng = np.random.default_rng(seed)
                games.append(g)
                owner.append(ci)
        builders = [ObservationBuilder(g, 15) for g in games]
        ret = np.zeros(len(games))
        disc = np.ones(len(games))
        sign = 1.0 if tank.team == 0 else -1.0
        for step in range(self.h):
            acts, _ = self._greedy(games, builders, sample)
            if step == 0:
                for i, ci in enumerate(owner):
                    if not sample:
                        acts[i] = dict(base_acts[0])
                    acts[i][tank.id] = decode_action(int(cands[ci]),
                                                     tank.team)
            alive = False
            for i, g in enumerate(games):
                if g.done:
                    continue
                ev = g.step(acts[i])
                ret[i] += disc[i] * sign * team_reward(ev, g, self.reward)
                disc[i] *= self.gamma
                alive = alive or not g.done
            if not alive:
                break
        leaf = [i for i, g in enumerate(games) if not g.done]
        if leaf:
            gs = np.stack([global_state(games[i], tank.team, 0)
                           for i in leaf])
            v = self.critic(torch.from_numpy(gs)).float().numpy()
            v = v.mean(axis=1) if v.ndim == 2 else v
            for i, vv in zip(leaf, v):
                ret[i] += disc[i] * float(vv)
        ret = ret.reshape(n_s, len(cands)).mean(axis=0)
        return cands, ret, builder.observe(tank.id)


def bullet_planes(game, tank, view=15):
    """Para onde as balas inimigas vão (estado real, referencial do
    tanque): plano 0 = casas atingidas no próximo passo, plano 1 = no
    seguinte. É a informação que uma memória de 1 quadro daria à rede."""
    from tankgrid.classes import DIRS
    r = view // 2
    out = np.zeros((2, view, view), np.float32)
    W, H = game.W, game.H
    for b in game.bullets:
        if b.team == tank.team:
            continue
        dx, dy = DIRS[b.dir]
        for k in range(1, min(4, b.cells_left) + 1):
            x, y = b.x + k * dx, b.y + k * dy
            if not (0 <= x < W and 0 <= y < H) or game.walls[y, x]:
                break
            j = (x - tank.x) if tank.team == 0 else (tank.x - x)
            i = y - tank.y
            if -r <= i <= r and -r <= j <= r:
                out[0 if k <= 2 else 1, i + r, j + r] = 1.0
    return out


class SearchBot:
    """Joga escolhendo, a cada passo, a ação de maior retorno simulado."""

    name = "search"

    def __init__(self, ckpt, state, k=5, horizon=32, device="cpu"):
        from lab.nets import load_actor, load_critic
        torch.set_num_threads(1)
        actor = load_actor(ckpt, device)
        st = torch.load(state, map_location="cpu", weights_only=False)
        critic = load_critic(st, "cpu")
        self.searcher = Searcher(actor, critic, k, horizon, device=device)
        self.changed = 0
        self.total = 0

    def reset(self, seed=None):
        pass

    def act(self, game, tank):
        if not tank.alive:
            return (0, 0, 0)
        cands, ret, _ = self.searcher.evaluate(game, tank)
        best = int(np.argmax(ret))
        self.total += 1
        self.changed += best != 0
        return decode_action(int(cands[best]), tank.team)
