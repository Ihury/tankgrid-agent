"""Aprendiz: DAgger (imitação) e PPO com liga de self-play.

Um laço só serve às duas fases. Os workers jogam com a política atual e
devolvem amostras com vantagem (GAE) e, se houver professor, o rótulo da
ação dele em cada estado visitado. A perda é

    L = c_ppo · L_clip + c_bc · CE(professor) − c_ent · H + L_valor

Na imitação `c_ppo = 0` (DAgger: o aluno age, o professor rotula); no PPO
`c_bc` decai até zero (kickstarting) e a liga sorteia adversários entre
bots programados, a própria política e versões passadas (PFSP).

Por padrão a coleta é síncrona (`sync=1`): os workers só jogam com os pesos
já atualizados. Com `sync=0` coleta e otimização rodam em paralelo (o lote
i+1 sai com os pesos anteriores), o que serve bem à imitação mas dobra a
divergência efetiva entre a política que coletou e a que é atualizada.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from agent import build_net
from lab.nets import Critic, export_policy, init_weights
from lab.worker import IND_DEFAULTS, REWARD_DEFAULTS, worker_main


@dataclass
class Config:
    run: str = "runs/dev"
    iters: int = 100
    workers: int = 10
    envs_per_worker: int = 12
    T: int = 128
    seed: int = 1
    device: str = "mps"
    worker_device: str = "cpu"  # "mps": inferência dos workers na GPU
    cpu_workers: int = 0        # os últimos N workers inferem na CPU
    # rede
    width: int = 48
    hidden: int = 384
    blocks: int = 1
    init: str = ""              # checkpoint para continuar/partir
    init_temperature: float = 1.0   # < 1: afia a política inicial
    hold_until: int = -1        # ≥ 0: liga/desliga "segurar a 3ª torre"
    # otimização
    lr: float = 3e-4
    lr_final: float = 1e-4
    critic_lr: float = 1e-3
    epochs: int = 2
    minibatch: int = 4096
    clip: float = 0.2
    gamma: float = 0.995
    lam: float = 0.95
    ent: float = 0.01
    ent_final: float = 0.003
    max_grad: float = 1.0
    target_kl: float = 0.03
    # imitação
    teacher: str = ""           # ex.: script:teacher
    c_ppo: float = 1.0
    c_bc: float = 0.0
    c_bc_final: float = -1.0    # < 0: igual a c_bc
    bc_tau: float = 1.5         # temperatura dos rótulos suaves (0: duros)
    beta: float = 0.0           # prob. de executar a ação do professor
    beta_final: float = -1.0    # < 0: igual a beta
    # liga
    bots: str = "heuristic,script:teacher,script:rush,script:brawler," \
                "script:farm6,script:noisy"
    p_self: float = 0.35
    p_past: float = 0.30
    snapshot_every: int = 10
    past_per_worker: int = 2
    own_snapshots: int = 1      # 0: exploradores não enfrentam a si mesmos
    max_snapshots: int = 40
    extra_ckpts: str = ""       # checkpoints externos fixos na liga
    reward: dict = field(default_factory=lambda: dict(REWARD_DEFAULTS))
    ind: dict = field(default_factory=lambda: dict(IND_DEFAULTS))
    save_every: int = 10
    temperature: float = 1.0
    sync: int = 1               # 1: coleta só depois de atualizar (sem
                                # defasagem de política); 0: em paralelo
    offpolicy: int = 0          # com sync=0: corrige a defasagem (ver update)
    iw_clip: float = 2.0        # teto do peso de importância
    critic_warmup: int = 0      # iterações iniciais só de crítico
    amp: int = 1                # float16 no ator (MPS): ~1,8× mais rápido
    rule: str = ""              # regra de mira aplicada no treino, ex.:
                                # aim_tower=1,aim_hunt=1,aim_step=8
    opp_temp: float = 1.0       # temperatura das redes congeladas da liga;
                                # 0 = ação mais provável, como no torneio


def linear(a, b, frac):
    return a + (b - a) * min(1.0, max(0.0, frac))


class Learner:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.run = Path(cfg.run)
        (self.run / "snapshots").mkdir(parents=True, exist_ok=True)
        torch.manual_seed(cfg.seed)
        self.dev = torch.device(cfg.device)
        self.arch = dict(width=cfg.width, hidden=cfg.hidden,
                         blocks=cfg.blocks)
        self.it0 = 0
        self.snapshots: list[str] = []
        state = None
        resume = self.run / "state.pt"
        resumed = None
        if resume.exists() and not cfg.init:
            resumed = torch.load(resume, map_location="cpu",
                                 weights_only=False)
            self.arch = dict(resumed["arch"])
        elif cfg.init:
            state = torch.load(cfg.init, map_location="cpu",
                               weights_only=True)
            self.arch = dict(state["arch"])
        if cfg.hold_until >= 0:
            self.arch["hold_until"] = cfg.hold_until
        self.actor = build_net(self.arch)
        self.critic = Critic()
        if resumed is not None:
            self.actor.load_state_dict(resumed["model"])
            self.critic.load_state_dict(resumed["critic"])
        elif state is None:
            init_weights(self.actor)
            init_weights(self.critic, pi_gain=1.0)
        else:
            self.actor.load_state_dict(state["model"])
            try:
                self.critic.load_state_dict(state["critic"])
            except (KeyError, RuntimeError):
                init_weights(self.critic, pi_gain=1.0)
                print("crítico reiniciado (use --critic-warmup)")
        if state is not None and cfg.init_temperature != 1.0:
            # Equivale a jogar a política inicial com temperatura T: os
            # logits são divididos por T (a imitação com rótulos suaves
            # deixa a política mais aleatória do que o ideal para jogar).
            with torch.no_grad():
                self.actor.pi.weight.div_(cfg.init_temperature)
                self.actor.pi.bias.div_(cfg.init_temperature)
        self.actor.to(self.dev)
        self.critic.to(self.dev)
        self.opt = torch.optim.Adam(self.actor.parameters(), lr=cfg.lr,
                                    eps=1e-5)
        self.copt = torch.optim.Adam(self.critic.parameters(),
                                     lr=cfg.critic_lr, eps=1e-5)
        if resumed is not None:
            self.opt.load_state_dict(resumed["opt"])
            self.copt.load_state_dict(resumed["copt"])
            self.it0 = resumed["iter"]
            self.snapshots = resumed["snapshots"]
            print(f"retomando {resume} na iteração {self.it0}")
        import glob
        self.extra = []
        for pattern in cfg.extra_ckpts.split(","):
            if pattern:
                self.extra += sorted(glob.glob(pattern))
        self.rng = np.random.default_rng(cfg.seed)
        self.stats = defaultdict(lambda: deque(maxlen=300))
        self.total_samples = 0
        self.total_games = 0
        self.log_file = open(self.run / "metrics.jsonl", "a")
        (self.run / "config.json").write_text(json.dumps(asdict(cfg),
                                                         indent=1))
        ctx = mp.get_context("spawn")
        self.conns, self.procs = [], []
        self._shm = {}   # memória compartilhada de cada worker (ver collect)
        for w in range(cfg.workers):
            parent, child = ctx.Pipe()
            p = ctx.Process(target=worker_main, daemon=True, args=(
                child, w, cfg.envs_per_worker, cfg.seed * 1000 + w,
                "cpu" if w >= cfg.workers - cfg.cpu_workers
                else cfg.worker_device))
            p.start()
            child.close()
            self.conns.append(parent)
            self.procs.append(p)

    # ------------------------------------------------------------------ #
    def save_latest(self, it) -> str:
        path = self.run / "latest.pt"
        tmp = self.run / "latest.tmp"
        torch.save({
            "model": {k: v.cpu() for k, v in self.actor.state_dict().items()},
            "critic": {k: v.cpu() for k, v in
                       self.critic.state_dict().items()},
            "arch": self.arch, "iter": it}, tmp)
        tmp.replace(path)
        return str(path)

    def league(self, rng):
        """Confrontos de um worker: a própria política, bots programados e
        até `past_per_worker` versões passadas sorteadas por PFSP (limitar
        as redes distintas por worker mantém a inferência em lotes)."""
        cfg = self.cfg
        bots = [b for b in cfg.bots.split(",") if b]
        # Externos primeiro, os próprios por último: os "mais recentes"
        # abaixo são as últimas versões desta política.
        past = [f"ckpt:{p}" for p in self.extra]
        if cfg.own_snapshots:
            past += [f"ckpt:{p}" for p in self.snapshots]
        specs, probs = ["self"], [cfg.p_self]
        p_past = cfg.p_past if past else 0.0
        p_bots = max(0.0, 1.0 - cfg.p_self - p_past) if bots else 0.0

        def pfsp(names):
            w = []
            for n in names:
                h = self.stats[n]
                wr = float(np.mean(h)) if len(h) >= 5 else 0.5
                w.append((1.0 - wr + 0.1) ** 2)
            w = np.asarray(w)
            return w / w.sum()
        if past:
            # Metade do peso por dificuldade (PFSP), metade para os mais
            # recentes — o adversário mais parecido com a política atual.
            w = 0.5 * pfsp(past)
            recent = np.zeros(len(past))
            recent[-min(4, len(past)):] = 1.0
            w = w + 0.5 * recent / recent.sum()
            k = min(cfg.past_per_worker, len(past))
            pick = rng.choice(len(past), size=k, replace=False, p=w / w.sum())
            for i in pick:
                specs.append(past[int(i)])
                probs.append(p_past / k)
        if bots:
            for n, w in zip(bots, 0.5 * pfsp(bots) + 0.5 / len(bots)):
                specs.append(n)
                probs.append(p_bots * w)
        probs = np.asarray(probs, np.float64)
        return specs, (probs / probs.sum()).tolist()

    def launch(self, it, frac):
        cfg = self.cfg
        path = self.save_latest(it)
        hp = {"gamma": cfg.gamma, "lam": cfg.lam, "reward": cfg.reward,
              "ind": cfg.ind,
              "rule": cfg.rule or None,
              "opp_temp": cfg.opp_temp,
              "teacher": cfg.teacher or None,
              "beta": linear(cfg.beta, cfg.beta if cfg.beta_final < 0
                             else cfg.beta_final, frac)}
        for conn in self.conns:
            conn.send(("rollout", path, it, cfg.T,
                       self.league(self.rng), hp))

    def _from_shm(self, i, out):
        """O worker deixa os vetores do lote numa memória compartilhada e
        manda só o índice (nome, tipo, formato e posição de cada vetor).
        Devolve o resultado com vistas sobre essa memória, sem copiar."""
        from multiprocessing import shared_memory
        name, index = out.pop("shm")
        held = self._shm.get(i)
        if held is None or held.name != name:
            if held is not None:
                held.close()
            held = shared_memory.SharedMemory(name=name, track=False)
            self._shm[i] = held
        for key, (dtype, shape, off) in index.items():
            out[key] = np.ndarray(shape, dtype=np.dtype(dtype),
                                  buffer=held.buf, offset=off)
        return out

    def collect(self):
        outs = [conn.recv() for conn in self.conns]
        outs = [self._from_shm(i, o) if "shm" in o else o
                for i, o in enumerate(outs)]
        batch = {}
        for key in ("spatial", "scalars", "gstate", "action", "logp",
                    "teach", "adv", "ret", "val", "tsc", "tsh", "slot"):
            batch[key] = np.concatenate([o[key] for o in outs])
        results = [r for o in outs for r in o["results"]]
        steps = sum(o["world_steps"] for o in outs)
        return batch, results, steps

    # ------------------------------------------------------------------ #
    def update(self, batch, frac, actor=True):
        cfg, dev = self.cfg, self.dev
        n = len(batch["action"])
        # pop: a cópia do lote na CPU (~1 GB) sai da memória assim que a GPU
        # tem a dela; o resto desta função e o laço de treino não a usam.
        sp = torch.from_numpy(batch.pop("spatial")).to(dev)
        sc = torch.from_numpy(batch["scalars"]).to(dev)
        gs = torch.from_numpy(batch["gstate"]).to(dev)
        act = torch.from_numpy(batch["action"].astype(np.int64)).to(dev)
        logp_old = torch.from_numpy(batch["logp"]).to(dev)
        teach = torch.from_numpy(batch["teach"].astype(np.int64)).to(dev)
        adv = torch.from_numpy(batch["adv"]).to(dev)
        ret = torch.from_numpy(batch["ret"]).to(dev)
        slot = torch.from_numpy(batch["slot"].astype(np.int64)).to(dev)
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        lag_kl = None
        if cfg.offpolicy and cfg.c_ppo > 0:
            # Coleta em paralelo: o lote saiu com os pesos de uma atualização
            # atrás. Recalcula log π da política atual (antes de atualizar)
            # e usa-a como referência do PPO: a razão e o corte passam a ser
            # relativos a ela, e a vantagem leva o peso de importância
            # π_atual/π_coleta (truncado), como no V-trace de 1 passo.
            self.actor.eval()
            with torch.no_grad():
                ref = []
                # Blocos do tamanho do minibatch: com 16384 o driver do MPS
                # ia a 5–7 GB só nesta passagem e, somado aos workers, a
                # máquina gravava swap.
                for start in range(0, n, cfg.minibatch):
                    sl = slice(start, start + cfg.minibatch)
                    if bool(cfg.amp) and dev.type == "mps":
                        with torch.autocast(device_type="mps",
                                            dtype=torch.float16):
                            lg = self.actor.forward_parts(sp[sl], sc[sl])
                        lg = lg.float()
                    else:
                        lg = self.actor.forward_parts(sp[sl].float(), sc[sl])
                    ref.append(torch.log_softmax(lg, dim=-1).gather(
                        1, act[sl, None]).squeeze(1))
                logp_ref = torch.cat(ref)
                lag_kl = (logp_old - logp_ref).mean().item()
                adv = adv * torch.exp(logp_ref - logp_old).clamp(
                    max=cfg.iw_clip)
                logp_old = logp_ref
        has_teacher = bool((teach >= 0).all().item())
        soft = None
        if has_teacher and cfg.bc_tau > 0:
            # Rótulo suave: softmax das notas do professor sobre os 9
            # movimentos, cada um com o melhor tiro correspondente.
            tsc = torch.from_numpy(batch["tsc"]).to(dev)
            tsh = torch.from_numpy(batch["tsh"].astype(np.int64)).to(dev)
            p_move = torch.softmax(
                (tsc - tsc.max(1, keepdim=True).values) / cfg.bc_tau, dim=1)
            soft = torch.zeros(n, 81, device=dev)
            cols = torch.arange(9, device=dev)[None, :] * 9 + tsh
            soft.scatter_(1, cols, p_move)
        c_bc_final = cfg.c_bc if cfg.c_bc_final < 0 else cfg.c_bc_final
        c_bc = linear(cfg.c_bc, c_bc_final, frac) if has_teacher else 0.0
        ent_c = linear(cfg.ent, cfg.ent_final, frac)
        lr = linear(cfg.lr, cfg.lr_final, frac)
        for group in self.opt.param_groups:
            group["lr"] = lr
        logs = defaultdict(list)
        stop = False
        use_amp = bool(cfg.amp) and dev.type == "mps"
        self.actor.train()
        sp_e = sc_e = gs_e = None
        for epoch in range(cfg.epochs):
            # Embaralha o lote inteiro uma vez e fatia blocos contíguos
            # (indexação avançada por minibatch é lenta no MPS).
            # Solta a cópia embaralhada da época anterior antes de criar a
            # nova; senão as duas (~1 GB cada) convivem na GPU.
            sp_e = sc_e = gs_e = None
            perm = torch.randperm(n, device=dev)
            sp_e, sc_e, gs_e, act_e = sp[perm], sc[perm], gs[perm], act[perm]
            lpo_e, te_e, adv_e, ret_e = logp_old[perm], teach[perm], \
                adv[perm], ret[perm]
            slot_e = slot[perm]
            soft_e = soft[perm] if soft is not None else None
            kls = []
            for start in range(0, n, cfg.minibatch):
                sl = slice(start, start + cfg.minibatch)
                if n - start < cfg.minibatch // 4:
                    continue
                if use_amp:
                    with torch.autocast(device_type="mps",
                                        dtype=torch.float16):
                        logits = self.actor.forward_parts(sp_e[sl], sc_e[sl])
                    logits = logits.float()
                else:
                    logits = self.actor.forward_parts(sp_e[sl].float(),
                                                      sc_e[sl])
                logp_all = torch.log_softmax(logits, dim=-1)
                logp = logp_all.gather(1, act_e[sl, None]).squeeze(1)
                entropy = -(logp_all.exp() * logp_all).sum(1).mean()
                loss = -ent_c * entropy
                ratio = torch.exp(logp - lpo_e[sl])
                with torch.no_grad():
                    kl = (lpo_e[sl] - logp).mean()
                    logs["clipfrac"].append(
                        ((ratio - 1).abs() > cfg.clip).float().mean())
                if cfg.c_ppo > 0:
                    a = adv_e[sl]
                    pg = -torch.min(ratio * a, torch.clamp(
                        ratio, 1 - cfg.clip, 1 + cfg.clip) * a).mean()
                    loss = loss + cfg.c_ppo * pg
                    logs["pg"].append(pg.detach())
                if c_bc > 0:
                    if soft_e is not None:
                        bc = -(soft_e[sl] * logp_all).sum(1).mean()
                    else:
                        bc = F.nll_loss(logp_all, te_e[sl])
                    loss = loss + c_bc * bc
                    logs["bc"].append(bc.detach())
                    top = logits.argmax(1)
                    logs["agree"].append((top == te_e[sl]).float().mean())
                    logs["agree_move"].append(
                        (top // 9 == te_e[sl] // 9).float().mean())
                    logs["agree_shoot"].append(
                        (top % 9 == te_e[sl] % 9).float().mean())
                if not bool(torch.isfinite(loss)):
                    # A GPU (MPS, float16) devolve lixo quando falta memória;
                    # um lote assim estragaria os pesos de vez. Pula.
                    self.bad_batches = getattr(self, "bad_batches", 0) + 1
                    print(f"lote com perda inválida descartado "
                          f"({self.bad_batches} até agora)", flush=True)
                    continue
                if actor:
                    self.opt.zero_grad(set_to_none=True)
                    loss.backward()
                    norm = torch.nn.utils.clip_grad_norm_(
                        self.actor.parameters(), cfg.max_grad)
                    if bool(torch.isfinite(norm)):
                        self.opt.step()
                v = self.critic(gs_e[sl]).gather(
                    1, slot_e[sl, None]).squeeze(1)
                vloss = F.smooth_l1_loss(v, ret_e[sl])
                self.copt.zero_grad(set_to_none=True)
                vloss.backward()
                torch.nn.utils.clip_grad_norm_(self.critic.parameters(),
                                               cfg.max_grad)
                self.copt.step()
                logs["vloss"].append(vloss.detach())
                logs["entropy"].append(entropy.detach())
                logs["kl"].append(kl)
                kls.append(kl)
                # Parada antecipada por KL (sincroniza a GPU; a cada 4).
                if actor and cfg.c_ppo > 0 and len(kls) % 4 == 0 and \
                        torch.stack(kls[-4:]).mean().item() > \
                        1.5 * cfg.target_kl:
                    stop = True
                    break
            if stop:
                break
        logs = {k: torch.stack(v).float().cpu().numpy()
                for k, v in logs.items()}
        self.actor.eval()
        out = {k: float(np.mean(v)) for k, v in logs.items()}
        var = float(np.var(batch["ret"]))
        out["ev"] = 1.0 - float(np.var(batch["ret"] - batch["val"])) / \
            (var + 1e-8)
        out.update(lr=lr, ent_c=ent_c, c_bc=c_bc)
        if lag_kl is not None:
            out["lag_kl"] = lag_kl
        return out

    # ------------------------------------------------------------------ #
    def train(self):
        cfg = self.cfg
        t0 = time.time()
        end = self.it0 + cfg.iters
        self.launch(self.it0, 0.0)
        for it in range(self.it0 + 1, end + 1):
            frac = (it - self.it0) / max(1, cfg.iters)
            t_iter = time.time()
            batch, results, steps = self.collect()
            t_roll = time.time() - t_iter
            if it < end and not cfg.sync:
                self.launch(it, frac)
            t_up = time.time()
            logs = self.update(batch, frac,
                               actor=it - self.it0 > cfg.critic_warmup)
            t_up = time.time() - t_up
            if self.dev.type == "mps":
                # O alocador do MPS guarda os blocos do lote anterior; sem
                # isto o processo passa de 25 GB e a máquina vai para swap.
                torch.mps.empty_cache()
            if it < end and cfg.sync:
                self.launch(it, frac)
            n = len(batch["action"])
            # Solta o lote (~1 GB) antes de receber o próximo; senão o antigo
            # e o novo ficam na memória ao mesmo tempo durante a coleta.
            del batch
            self.total_samples += n
            self.total_games += len(results)
            by_opp = defaultdict(list)
            for r in results:
                key = r["opp"]
                self.stats[key].append(r["win"])
                group = "past" if key.startswith("ckpt:") else key
                by_opp[group].append(r)
            row = {"iter": it, "time": time.time() - t0, "samples": n,
                   "total_samples": self.total_samples,
                   "games": len(results), "sps": n / (time.time() - t_iter),
                   "t_roll": t_roll, "t_update": t_up, **logs}
            for group, rs in by_opp.items():
                row[f"win/{group}"] = float(np.mean([r["win"] for r in rs]))
                row[f"margin/{group}"] = float(np.mean(
                    [r["margin"] for r in rs]))
            if results:
                row["ep_steps"] = float(np.mean([r["steps"]
                                                 for r in results]))
                row["ep_level"] = float(np.mean([r["level"]
                                                 for r in results]))
                row["by_towers"] = float(np.mean(
                    [r["reason"] == "torres" for r in results]))
            self.log_file.write(json.dumps(row) + "\n")
            self.log_file.flush()
            wins = " ".join(
                f"{k[4:][:14]}={100 * v:.0f}" for k, v in sorted(row.items())
                if k.startswith("win/"))
            print(f"it {it:4d} | {n / 1000:5.0f}k am. {row['sps'] / 1000:4.1f}"
                  f"k/s | H {logs.get('entropy', 0):.2f} kl "
                  f"{logs.get('kl', 0):.4f}"
                  + (f" lag {logs['lag_kl']:.4f}" if "lag_kl" in logs else "")
                  + f" ev {logs['ev']:.2f}"
                  + (f" bc {logs['bc']:.3f} ac {100 * logs['agree']:.0f}%"
                     f" (m {100 * logs['agree_move']:.0f}"
                     f" t {100 * logs['agree_shoot']:.0f})"
                     if "bc" in logs else "")
                  + f" | {wins}", flush=True)
            if it % cfg.snapshot_every == 0 or it == end:
                snap = self.run / "snapshots" / f"iter_{it:05d}.pt"
                export_policy(snap, self.actor, self.arch,
                              meta={"iter": it,
                                    "samples": self.total_samples},
                              temperature=cfg.temperature)
                self.snapshots.append(str(snap))
                if len(self.snapshots) > cfg.max_snapshots:
                    # Mantém os mais recentes e uma amostra espaçada dos
                    # antigos (os arquivos continuam em disco).
                    old = self.snapshots[:-cfg.max_snapshots // 2]
                    keep = old[::2]
                    self.snapshots = keep + \
                        self.snapshots[-cfg.max_snapshots // 2:]
            if it % cfg.save_every == 0 or it == end:
                torch.save({
                    "model": self.actor.state_dict(),
                    "critic": self.critic.state_dict(),
                    "opt": self.opt.state_dict(),
                    "copt": self.copt.state_dict(),
                    "arch": self.arch, "iter": it,
                    "snapshots": self.snapshots}, self.run / "state.pt")
                export_policy(self.run / "policy.pt", self.actor, self.arch,
                              meta={"iter": it}, temperature=cfg.temperature)
        self.close()

    def close(self):
        for conn in self.conns:
            try:
                conn.send(("close",))
            except Exception:
                pass
        for p in self.procs:
            p.join(timeout=5)
        for held in self._shm.values():
            try:
                held.close()
            except Exception:
                pass
        self.log_file.close()
