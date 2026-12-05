"""Destila um conjunto de redes numa rede só.

    python -m lab.distill --run runs/dist1 --init runs/ppo2/snapshots/iter_00390.pt \
        --teacher a.pt,b.pt,c.pt --iters 12 --samples 250000

O conjunto (soma das log-probabilidades das redes, argmax) joga melhor que
qualquer membro, mas custa uma passada por rede. Os membros podem ter
entradas diferentes (com e sem a memória do time); o aluno deve ter todas
as entradas que algum membro usa. Como professor e aluno enxergam a mesma
observação, o alvo é totalmente aprendível: o aluno
minimiza KL(professor ‖ aluno) sobre as 81 ações, em estados visitados pelo
professor e, a partir da segunda iteração, também pelo próprio aluno
(DAgger). Os dados são gerados e descartados a cada iteração.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np
import torch

OPPONENTS = ("mirror", "mirror", "mirror", "script:teacher", "script:rush",
             "script:brawler", "script:turtle", "heuristic",
             "heuristic:farm=3", "script:noisy")


def gen_worker(args):
    (wid, teacher_paths, student_path, n_samples, seed, beta, eps, n_envs,
     rule_spec, weights) = args
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder, decode_action
    from agent import BulletTracker, augment, split_obs
    from lab.arena import make_player
    from lab.nets import load_actor
    from lab.worker import make_rule

    rule = make_rule(rule_spec)     # regra de mira aplicada à ação jogada
    dev = torch.device("mps")
    teachers = [load_actor(p, dev) for p in teacher_paths]
    student = load_actor(student_path, dev) if student_path else None
    aug = any(net.aug for net in teachers)
    mem = any(net.mem for net in teachers + ([student] if student else []))
    rng = np.random.default_rng(seed)
    gen = torch.Generator().manual_seed(seed)

    class Env:
        pass
    envs = []
    for _ in range(n_envs):
        e = Env()
        e.game = TankGridGame(TankGridConfig())
        e.builder = ObservationBuilder(e.game, 15)
        e.need_reset = True
        e.trackers = [BulletTracker(mem=mem), BulletTracker(mem=mem)] \
            if aug else None
        envs.append(e)

    def reset(e):
        e.game.reset(int(rng.integers(1 << 30)))
        for tank in e.game.tanks:
            tank.auto = True
        e.opp = OPPONENTS[int(rng.integers(len(OPPONENTS)))]
        e.side = int(rng.integers(2))
        e.bot = None if e.opp == "mirror" else make_player(
            e.opp, seed=int(rng.integers(1 << 30)))
        e.by_student = student is not None and rng.random() < beta
        e.need_reset = False
        for tracker in e.trackers or ():
            tracker.reset()

    S, C, T = [], [], []
    count = 0
    while count < n_samples:
        obs, meta = [], []
        acts = [dict() for _ in envs]
        for k, e in enumerate(envs):
            if e.need_reset or e.game.done:
                reset(e)
            g = e.game
            for tank in g.tanks:
                if not tank.alive:
                    continue
                if e.bot is None or tank.team == e.side:
                    o = e.builder.observe(tank.id)
                    obs.append(augment(o, e.trackers[tank.team]) if aug
                               else o)
                    meta.append((k, tank))
                else:
                    acts[k][tank.id] = e.bot.act(g, tank)
        x = np.stack(obs)
        with torch.no_grad():
            xt = torch.from_numpy(x).to(dev)
            spatial, scalars = split_obs(xt)
            preps = {}      # uma preparação por formato de entrada
            total = 0
            for net, w in zip(teachers, weights):
                key = (bool(net.aug), bool(net.mem))
                if key not in preps:
                    preps[key] = net.prepare(spatial, scalars)
                logits = net.finish(net.pi(net.trunk(*preps[key])), scalars)
                total = total + w * torch.log_softmax(logits.float(), dim=-1)
            target = torch.log_softmax(total / sum(weights), dim=-1)
            choice = target.argmax(dim=1)
            t_logits = target.cpu()
            if student is not None:
                s_logits = student(xt).float().cpu()
                s_choice = s_logits.argmax(dim=1)
            explore = torch.multinomial(target.exp().cpu(), 1,
                                        generator=gen).squeeze(1)
            target = target.cpu().numpy().astype(np.float16)
            choice = choice.cpu().numpy()
            s_choice = s_choice.cpu().numpy() if student is not None else None
            explore = explore.numpy()
        for i, (k, tank) in enumerate(meta):
            e = envs[k]
            if rng.random() < eps:
                a = int(explore[i])
            elif e.by_student:
                a = int(s_choice[i])
            else:
                a = int(choice[i])
            if rule:
                lg = s_logits if e.by_student else t_logits
                a = int(rule(x[i:i + 1], lg[i:i + 1], [a])[0])
            acts[k][tank.id] = decode_action(a, tank.team)
        sp_np, sc_np = split_obs(x)
        S.append(sp_np.astype(np.float16))
        C.append(sc_np.copy())
        T.append(target)
        count += len(x)
        for k, e in enumerate(envs):
            e.game.step(acts[k])
    return {"spatial": np.concatenate(S)[:n_samples],
            "scalars": np.concatenate(C)[:n_samples],
            "target": np.concatenate(T)[:n_samples]}


def fit(student, data, lr, epochs, batch=2048, seed=0):
    dev = torch.device("mps")
    sp = torch.from_numpy(data["spatial"]).to(dev)
    sc = torch.from_numpy(data["scalars"]).to(dev)
    tg = torch.from_numpy(data["target"]).to(dev)
    n = len(tg)

    def forward(sl):
        with torch.autocast(device_type="mps", dtype=torch.float16):
            out = student.forward_parts(sp[sl], sc[sl])
        return torch.log_softmax(out.float(), dim=-1)

    def evaluate():
        kl, agree, m = 0.0, 0.0, 0
        with torch.no_grad():
            for start in range(0, n, 8192):
                sl = slice(start, min(n, start + 8192))
                lp = forward(sl)
                t = tg[sl].float()
                kl += (t.exp() * (t - lp)).sum(1).sum().item()
                agree += (lp.argmax(1) == t.argmax(1)).sum().item()
                m += sl.stop - sl.start
        return kl / m, agree / m

    before = evaluate()             # dados novos: é a medida de validação
    student.train()
    opt = torch.optim.Adam(student.parameters(), lr=lr, eps=1e-5)
    for epoch in range(epochs):
        perm = torch.randperm(n, device=dev)
        for start in range(0, n - batch + 1, batch):
            idx = perm[start:start + batch]
            lp = forward(idx)
            t = tg[idx].float()
            loss = (t.exp() * (t - lp)).sum(1).mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(student.parameters(), 1.0)
            opt.step()
    student.eval()
    return before


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", required=True)
    ap.add_argument("--init", required=True)
    ap.add_argument("--teacher", required=True,
                    help="caminhos por vírgula; `caminho*peso` dá peso "
                         "ao membro no conjunto (padrão 1)")
    ap.add_argument("--iters", type=int, default=12)
    ap.add_argument("--samples", type=int, default=250000)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--envs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--lr-final", type=float, default=3e-5)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--beta", type=float, default=0.6)
    ap.add_argument("--eps", type=float, default=0.05)
    ap.add_argument("--rule", default="",
                    help="regra de mira aplicada à ação jogada, ex.: "
                         "aim_tower=1,aim_hunt=1,aim_step=8")
    args = ap.parse_args(argv)

    from lab.nets import export_policy, load_actor
    run = Path(args.run)
    (run / "snapshots").mkdir(parents=True, exist_ok=True)
    teachers, weights = [], []
    for item in args.teacher.split(","):
        if item:
            path, _, w = item.partition("*")
            teachers.append(path)
            weights.append(float(w or 1.0))
    arch = torch.load(args.init, map_location="cpu",
                      weights_only=True)["arch"]
    student = load_actor(args.init, "mps")
    current = None
    log = open(run / "metrics.jsonl", "a")
    pool = mp.get_context("spawn").Pool(args.procs)
    for it in range(1, args.iters + 1):
        t0 = time.time()
        per = args.samples // args.procs
        jobs = [(w, teachers, current, per, 7000 * it + w, args.beta,
                 args.eps, args.envs, args.rule or None, weights)
                for w in range(args.procs)]
        outs = pool.map(gen_worker, jobs)
        data = {k: np.concatenate([o[k] for o in outs]) for k in outs[0]}
        t_gen = time.time() - t0
        frac = (it - 1) / max(1, args.iters - 1)
        lr = args.lr + (args.lr_final - args.lr) * frac
        kl, agree = fit(student, data, lr, args.epochs, seed=it)
        snap = run / "snapshots" / f"iter_{it:04d}.pt"
        export_policy(snap, student, arch, meta={"iter": it,
                                                 "teacher": teachers,
                                                 "weights": weights},
                      temperature=0.0)
        current = str(snap)
        row = {"iter": it, "samples": int(len(data["target"])),
               "kl_before": kl, "agree_before": agree, "lr": lr,
               "t_gen": t_gen, "t_total": time.time() - t0}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(f"it {it}: {row['samples'] / 1000:.0f}k amostras em "
              f"{t_gen:.0f}s | antes de treinar nelas: KL {kl:.4f}, "
              f"mesma ação que o conjunto em {100 * agree:.1f}% | "
              f"total {row['t_total']:.0f}s", flush=True)
    pool.close()


if __name__ == "__main__":
    main()
