"""Worker de rollout: K partidas em paralelo dentro de um processo.

Cada partida tem um confronto sorteado da liga: a política atual contra si
mesma (os dois times geram dados), contra uma versão passada (rede
congelada) ou contra um bot programado. O worker devolve amostras por
tanque já com vantagem (GAE) e retorno calculados com o crítico
centralizado.
"""
from __future__ import annotations

import numpy as np
import torch

from tankgrid import TankGridConfig, TankGridGame
from tankgrid.classes import MIRROR_DIR
from tankgrid.observations import ObservationBuilder, decode_action, \
    encode_action

from agent import BulletTracker, augment, split_obs
from lab.featurize import G_DIM, global_state, opponent_kind

REWARD_DEFAULTS = dict(score=0.005, win=5.0, capture=0.2, xp=0.002,
                       death=0.1, damage=0.0)
# Recompensa individual de cada tanque (crédito por tanque) e "espírito de
# equipe": fração da média do time que entra no lugar da parte individual.
# `xp_early`: peso extra do XP ganho antes do passo `EARLY_STEPS` (farmar no
# caminho até as torres).
IND_DEFAULTS = dict(xp=0.0, kill=0.0, death=0.0, dealt=0.0, taken=0.0,
                    spirit=0.3, xp_early=0.0)
EARLY_STEPS = 150


def tank_stats(game):
    return [(t.xp, t.kills, t.deaths, t.damage_dealt, t.hp, t.alive)
            for t in game.tanks]


def individual_rewards(game, prev, w):
    """Recompensa individual de cada tanque no passo (lista por id)."""
    out = []
    for t, (xp, kills, deaths, dealt, hp, alive) in zip(game.tanks, prev):
        died = t.deaths - deaths
        if died:
            gain, taken = 0.0, max(0.0, hp)
        else:
            gain = max(0.0, t.xp - xp)
            taken = max(0.0, hp - t.hp) if (alive and t.alive) else 0.0
        w_xp = w["xp"] + (w.get("xp_early", 0.0)
                          if game.step_count <= EARLY_STEPS else 0.0)
        out.append(w_xp * gain + w["kill"] * (t.kills - kills)
                   - w["death"] * died + w["dealt"] * (t.damage_dealt - dealt)
                   - w["taken"] * taken)
    return out


def team_reward(events, game, w) -> float:
    """Recompensa do time 0 (a do time 1 é o oposto): soma zero."""
    a, b = events[0], events[1]
    r = w["score"] * (a["score"] - b["score"])
    r += w["capture"] * ((a["captures"] - a["towers_lost"])
                         - (b["captures"] - b["towers_lost"]))
    r += w["xp"] * (a["xp"] - b["xp"])
    r += w["death"] * (b["deaths"] - a["deaths"])
    r += w["damage"] * (a["damage"] - b["damage"])
    if game.done:
        if game.winner == 0:
            r += w["win"]
        elif game.winner == 1:
            r -= w["win"]
    return float(r)


class Env:
    def __init__(self, rng):
        self.rng = rng
        self.game = TankGridGame(TankGridConfig())
        self.builder = ObservationBuilder(self.game, 15)
        self.ctrl = ["L", "L"]
        self.bots = [None, None]
        self.opp = "self"
        self.opp_kind = 0
        self.teacher = None
        self.trackers = None    # rastreadores de tiros, um por time

    def observe(self, tank):
        obs = self.builder.observe(tank.id)
        if self.trackers is None:
            return obs
        return augment(obs, self.trackers[tank.team])

    def reset(self, league, teacher_spec, make_player):
        specs, probs = league
        self.opp = specs[int(self.rng.choice(len(specs), p=probs))]
        self.opp_kind = opponent_kind(self.opp)
        seed = int(self.rng.integers(1 << 30))
        self.game.reset(seed)
        if self.trackers is not None:
            for tracker in self.trackers:
                tracker.reset()
        for tank in self.game.tanks:
            tank.auto = True
        self.prev = tank_stats(self.game)
        self.bots = [None, None]
        if self.opp == "self":
            self.ctrl = ["L", "L"]
        else:
            side = int(self.rng.integers(2))
            self.ctrl = ["L", "L"]
            if self.opp.startswith("ckpt:"):
                self.ctrl[1 - side] = "N"
            else:
                self.ctrl[1 - side] = "B"
                bot = make_player(self.opp, seed=seed + 1)
                if hasattr(bot, "reset"):
                    bot.reset(seed + 1)
                self.bots[1 - side] = bot
        if teacher_spec:
            if self.teacher is None or self.teacher_spec != teacher_spec:
                self.teacher = make_player(teacher_spec, seed=seed + 2)
                self.teacher_spec = teacher_spec
            self.teacher.reset(seed + 2)
        else:
            self.teacher = None


def make_rule(spec):
    """Regra de mira do `agent.Agent` aplicada às ações amostradas no treino
    (`aim_tower=1,aim_hunt=1,aim_step=8`). A rede é treinada com a ação que
    ela amostrou; o jogo recebe a ação já corrigida pela regra, como na
    partida de verdade."""
    if not spec:
        return None
    from types import SimpleNamespace
    from agent import Agent
    opts = dict(aim_tower=0, aim_hunt=0, aim_step=0.0, aim_farm=0)
    for item in spec.split(","):
        k, v = item.split("=")
        opts[k] = type(opts[k])(float(v))
    ns = SimpleNamespace(**opts)

    def apply(obs, logits, actions):
        out = np.array(actions, copy=True)
        logits = logits.float()
        for i in range(len(out)):
            try:
                out[i] = Agent._aim(ns, obs[i], logits[i], int(out[i]))
            except Exception:
                pass
        return out
    return apply


def sample_actions(logits: torch.Tensor, gen) -> tuple:
    logp_all = torch.log_softmax(logits, dim=-1)
    a = torch.multinomial(logp_all.exp(), 1, generator=gen).squeeze(1)
    return a, logp_all.gather(1, a[:, None]).squeeze(1)


class RolloutWorker:
    def __init__(self, wid: int, n_envs: int, seed: int, device="cpu"):
        torch.set_num_threads(1)
        self.dev = torch.device(device)
        from lab.arena import make_player
        self.make_player = make_player
        self.wid = wid
        self.rng = np.random.default_rng(seed)
        self.gen = torch.Generator().manual_seed(seed)
        self.envs = [Env(self.rng) for _ in range(n_envs)]
        self.actor = None
        self.critic = None
        self.version = None
        self.opp_nets = {}
        self.started = False

    def load(self, path, version):
        if version == self.version:
            return
        from agent import build_net
        from lab.nets import Critic
        payload = torch.load(path, map_location="cpu", weights_only=True)
        if self.actor is None:
            self.actor = build_net(payload["arch"]).eval().to(self.dev)
            if self.actor.aug:  # observação ampliada para todas as redes
                for e in self.envs:
                    e.trackers = [BulletTracker(mem=self.actor.mem),
                                  BulletTracker(mem=self.actor.mem)]
            self.critic = Critic(payload.get("critic_hidden", 256)).eval()
        self.actor.load_state_dict(payload["model"])
        self.critic.load_state_dict(payload["critic"])
        self.version = version

    def opp_net(self, spec):
        net = self.opp_nets.get(spec)
        if net is None:
            from lab.nets import load_actor
            if len(self.opp_nets) > 24:
                self.opp_nets.pop(next(iter(self.opp_nets)))
            net = load_actor(spec[5:], self.dev)
            self.opp_nets[spec] = net
        return net

    @torch.no_grad()
    def rollout(self, T, league, hp):
        envs, K = self.envs, len(self.envs)
        gamma, lam = hp["gamma"], hp["lam"]
        beta = hp.get("beta", 0.0)
        teacher_spec = hp.get("teacher")
        w = hp["reward"]
        wi = hp.get("ind") or IND_DEFAULTS
        use_ind = any(wi.get(k) for k in ("xp", "xp_early", "kill", "death", "dealt",
                                      "taken"))
        spirit = wi["spirit"]
        rule = make_rule(hp.get("rule"))
        opp_temp = float(hp.get("opp_temp", 1.0))
        if not self.started or hp.get("reset_envs"):
            for e in envs:
                e.reset(league, teacher_spec, self.make_player)
            self.started = True
        rew = np.zeros((T, K, 2, 3), np.float32)
        val = np.zeros((T + 1, K, 2, 3), np.float32)
        done = np.zeros((T, K), bool)
        S, C, A, LP, TE, IDX, GS = [], [], [], [], [], [], []
        TSC, TSH = [], []
        results = []
        for t in range(T):
            L_obs, L_meta, L_teach = [], [], []
            L_tsc, L_tsh = [], []
            N_obs, N_meta = {}, {}
            acts = [dict() for _ in range(K)]
            g_idx, g_vec = [], []
            for k, e in enumerate(envs):
                g = e.game
                for team in (0, 1):
                    if e.ctrl[team] == "L":
                        g_idx.append((k, team))
                        g_vec.append(global_state(g, team, e.opp_kind))
                for tank in g.tanks:
                    if not tank.alive:
                        continue
                    c = e.ctrl[tank.team]
                    if c == "L":
                        L_obs.append(e.observe(tank))
                        L_meta.append((k, tank.team, tank.id,
                                       len(g_idx) - 1 - (
                                           1 if (tank.team == 0 and
                                                 e.ctrl[1] == "L") else 0)))
                        if e.teacher is not None:
                            m, s, sc9, sh9 = e.teacher.act_full(g, tank)
                            L_teach.append(encode_action(m, s, tank.team))
                            if tank.team == 1:   # referencial canônico
                                sc9 = [sc9[MIRROR_DIR[i]] for i in range(9)]
                                sh9 = [MIRROR_DIR[sh9[MIRROR_DIR[i]]]
                                       for i in range(9)]
                            L_tsc.append(sc9)
                            L_tsh.append(sh9)
                    elif c == "N":
                        N_obs.setdefault(e.opp, []).append(e.observe(tank))
                        N_meta.setdefault(e.opp, []).append((k, tank))
                    else:
                        acts[k][tank.id] = e.bots[tank.team].act(g, tank)
            gs = np.stack(g_vec)
            v = self.critic(torch.from_numpy(gs)).numpy()
            for (k, team), vv in zip(g_idx, v):
                val[t, k, team] = vv
            if L_obs:
                x = np.stack(L_obs)
                lg = self.actor(torch.from_numpy(x).to(self.dev)).cpu()
                a, logp = sample_actions(lg, self.gen)
                a = a.numpy()
                teach = np.asarray(L_teach, np.int16) if L_teach else \
                    np.full(len(a), -1, np.int16)
                execd = a
                if beta > 0 and L_teach:
                    use = self.rng.random(len(a)) < beta
                    execd = np.where(use, teach, a)
                played = rule(x, lg, execd) if rule else execd
                for i, (k, team, tid, gi) in enumerate(L_meta):
                    acts[k][tid] = decode_action(int(played[i]), team)
                    IDX.append((t, k, team, tid % 3))
                    GS.append(gs[gi])
                spatial, scalars = split_obs(x)
                S.append(spatial.astype(np.float16))
                C.append(scalars.copy())
                A.append(execd.astype(np.int16))
                LP.append(logp.numpy())
                TE.append(teach)
                if L_tsc:
                    TSC.append(np.clip(np.asarray(L_tsc, np.float32),
                                       -1e4, 1e4))
                    TSH.append(np.asarray(L_tsh, np.int8))
            for spec, obs in N_obs.items():
                xo = np.stack(obs)
                lg = self.opp_net(spec)(torch.from_numpy(xo).to(
                    self.dev)).cpu()
                if opp_temp <= 1e-6:    # como no torneio: argmax
                    a = lg.float().argmax(dim=1)
                elif opp_temp != 1.0:
                    a, _ = sample_actions(lg.float() / opp_temp, self.gen)
                else:
                    a, _ = sample_actions(lg, self.gen)
                if rule:
                    a = torch.from_numpy(rule(xo, lg, a.numpy()))
                for (k, tank), ai in zip(N_meta[spec], a.tolist()):
                    acts[k][tank.id] = decode_action(ai, tank.team)
            for k, e in enumerate(envs):
                g = e.game
                ev = g.step(acts[k])
                r0 = team_reward(ev, g, w)
                rew[t, k, 0] = r0
                rew[t, k, 1] = -r0
                if use_ind:
                    ri = individual_rewards(g, e.prev, wi)
                    e.prev = tank_stats(g)
                    m0, m1 = sum(ri[:3]) / 3.0, sum(ri[3:]) / 3.0
                    for i in range(3):
                        rew[t, k, 0, i] += (1 - spirit) * ri[i] \
                            + spirit * m0 - m1
                        rew[t, k, 1, i] += (1 - spirit) * ri[3 + i] \
                            + spirit * m1 - m0
                if g.done:
                    done[t, k] = True
                    s = g.summary()
                    for team in (0, 1):
                        if e.ctrl[team] != "L" or (e.opp == "self"
                                                   and team == 1):
                            continue
                        win = 1.0 if s["winner"] == team else \
                            0.5 if s["winner"] == -1 else 0.0
                        results.append({
                            "opp": e.opp, "win": win,
                            "margin": s["score"][team] - s["score"][1 - team],
                            "steps": s["step"], "reason": s["win_reason"],
                            "level": float(np.mean(s["levels"][team])),
                            "kills": s["kills"][team],
                            "deaths": s["kills"][1 - team]})
                    e.reset(league, teacher_spec, self.make_player)
        g_idx, g_vec = [], []
        for k, e in enumerate(envs):
            for team in (0, 1):
                if e.ctrl[team] == "L":
                    g_idx.append((k, team))
                    g_vec.append(global_state(e.game, team, e.opp_kind))
        v = self.critic(torch.from_numpy(np.stack(g_vec))).numpy()
        for (k, team), vv in zip(g_idx, v):
            val[T, k, team] = vv
        adv = np.zeros((T, K, 2, 3), np.float32)
        last = np.zeros((K, 2, 3), np.float32)
        for t in range(T - 1, -1, -1):
            nonterm = (~done[t]).astype(np.float32)[:, None, None]
            delta = rew[t] + gamma * val[t + 1] * nonterm - val[t]
            last = delta + gamma * lam * nonterm * last
            adv[t] = last
        idx = np.asarray(IDX, np.int64)
        ti, ki, mi, si = idx[:, 0], idx[:, 1], idx[:, 2], idx[:, 3]
        a_s = adv[ti, ki, mi, si]
        v_s = val[ti, ki, mi, si]
        n = len(idx)
        tsc = np.concatenate(TSC) if TSC else np.zeros((n, 9), np.float32)
        tsh = np.concatenate(TSH) if TSH else np.zeros((n, 9), np.int8)
        return {
            "tsc": tsc, "tsh": tsh, "slot": si.astype(np.int8),
            "spatial": np.concatenate(S), "scalars": np.concatenate(C),
            "gstate": np.stack(GS).astype(np.float32),
            "action": np.concatenate(A), "logp": np.concatenate(LP),
            "teach": np.concatenate(TE), "adv": a_s, "ret": a_s + v_s,
            "val": v_s, "results": results, "world_steps": T * K,
        }


def to_shm(out, state):
    """Copia os vetores do resultado para uma memória compartilhada (criada
    uma vez e reaproveitada a cada coleta) e devolve o resto com o índice.
    Pelo pipe, ~250 MB por coleta passavam por pickle no worker e por um
    buffer que cresce aos poucos no aprendiz; assim o aprendiz lê direto."""
    from multiprocessing import shared_memory
    arrays = {k: np.ascontiguousarray(v) for k, v in out.items()
              if isinstance(v, np.ndarray)}
    total = sum((a.nbytes + 63) // 64 * 64 for a in arrays.values())
    shm = state.get("shm")
    if shm is None or shm.size < total:
        if shm is not None:
            shm.close()
            shm.unlink()
        shm = shared_memory.SharedMemory(
            create=True, size=int(total * 1.3) + (1 << 20))
        state["shm"] = shm
    index, off = {}, 0
    for key, a in arrays.items():
        view = np.ndarray(a.shape, dtype=a.dtype, buffer=shm.buf, offset=off)
        view[...] = a
        del view
        index[key] = (a.dtype.str, a.shape, off)
        off += (a.nbytes + 63) // 64 * 64
    meta = {k: v for k, v in out.items() if k not in arrays}
    meta["shm"] = (shm.name, index)
    return meta


def worker_main(conn, wid, n_envs, seed, device="cpu"):
    # Prioridade menor que a do aprendiz: a atualização da rede depende de
    # um núcleo rápido livre para alimentar a GPU.
    try:
        import os
        os.nice(10)
    except OSError:
        pass
    worker = RolloutWorker(wid, n_envs, seed, device)
    state = {}
    try:
        while True:
            cmd = conn.recv()
            if cmd[0] == "rollout":
                _, path, version, T, league, hp = cmd
                worker.load(path, version)
                conn.send(to_shm(worker.rollout(T, league, hp), state))
            elif cmd[0] == "close":
                break
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        conn.close()
        shm = state.get("shm")
        if shm is not None:
            try:
                shm.close()
                shm.unlink()
            except Exception:
                pass
