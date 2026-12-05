"""Expert iteration, 2ª versão: busca à frente sem clarividência.

    python -m lab.expert2 gen --run runs/ex2 --ckpt REDE.pt --critic state.pt \
        --opponents a.pt,b.pt --procs 10 --rounds 40 --labels 1200
    python -m lab.expert2 train --run runs/ex2 --init REDE.pt --out e1

A primeira versão (`lab/expert.py`, 21/11) simulava exatamente o que o
adversário e o sorteio do jogo iam fazer; a rede não tinha como aprender
esses rótulos. Aqui:

- as simulações partem do estado real, mas cada ação candidata é avaliada
  em vários **cenários**: outro estado do gerador aleatório do jogo e o
  adversário *sorteando* as ações (os mesmos sorteios para todas as
  candidatas do cenário, então a comparação continua pareada);
- todos jogam como no torneio: rede com a memória do time e a regra de mira
  por cima (o nosso time no argmax);
- as candidatas são ações que a regra de mira executa de formas diferentes
  (o rótulo de uma ação é o retorno do que o agente de fato faria com ela);
- o alvo é suave, `softmax(retorno / τ)` sobre as candidatas, com um termo
  KL que segura a rede perto da política anterior.

O crítico centralizado (estado global) fecha o retorno no fim do horizonte;
ele e o simulador só existem no treino.
"""
from __future__ import annotations

import argparse
import copy
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np
import torch

RULE = "aim_tower=1,aim_hunt=1,aim_step=8"


def gen_worker(args):
    (wid, ckpt, critic_path, opponents, n_labels, seed, k, horizon, n_scen,
     q, eps, rule_spec, gamma) = args
    try:
        import os
        os.nice(5)
    except OSError:
        pass
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder, decode_action
    from agent import BulletTracker, augment, split_obs
    from lab.featurize import global_state
    from lab.nets import load_actor, load_critic
    from lab.search import clone_game
    from lab.worker import REWARD_DEFAULTS, make_rule, team_reward

    actor = load_actor(ckpt, "cpu")
    critic = load_critic(torch.load(critic_path, map_location="cpu",
                                    weights_only=False))
    nets = {"self": actor}
    rule = make_rule(rule_spec)
    rng = np.random.default_rng(seed)
    game = TankGridGame(TankGridConfig())
    builder = ObservationBuilder(game, 15)

    @torch.no_grad()
    def forward(net, obs_list):
        x = np.stack(obs_list)
        return x, net(torch.from_numpy(x)).float()

    def play(x, lg, mode, u=None):
        """Ações executadas (já com a regra): argmax ou sorteio com `u`."""
        if mode == "greedy":
            a = lg.argmax(dim=1).numpy()
        else:
            cdf = torch.softmax(lg, dim=1).cumsum(dim=1).numpy()
            a = np.array([min(80, int(np.searchsorted(c, uu)))
                          for c, uu in zip(cdf, u)])
        return rule(x, lg, a) if rule else a

    def search(tank, side, opp_net, kind, trackers, cur, base):
        """`cur[tid] = (obs, logits)` de todos os vivos neste passo;
        `base[tid]` = ação que cada um vai executar."""
        x0, lg0 = cur[tank.id]
        order = torch.argsort(lg0, descending=True).tolist()
        cands, execs = [], []
        for c in order[:24]:
            if float(lg0[c]) < -1e3:
                break
            e = int(rule(x0[None], lg0[None], np.array([c]))[0]) if rule \
                else c
            if e not in execs:
                cands.append(c)
                execs.append(e)
                if len(cands) == k:
                    break
        if len(cands) < 2:
            return None
        n_c = len(cands)
        games, trks, owner, scen = [], [], [], []
        U = rng.random((n_scen, horizon, 6))
        first = []      # 1º passo do adversário em cada cenário (sorteado)
        for s in range(n_scen):
            g_seed = int(rng.integers(1 << 30))
            first.append({
                tid: int(play(xo[None], lg[None], "sample",
                              [U[s, 0, tid]])[0])
                for tid, (xo, lg) in cur.items()
                if game.tanks[tid].team != side})
            for ci in range(n_c):
                g = clone_game(game)
                g.rng = np.random.default_rng(g_seed)
                games.append(g)
                trks.append(copy.deepcopy(trackers))
                owner.append(ci)
                scen.append(s)
        builders = [ObservationBuilder(g, 15) for g in games]
        n = len(games)
        ret, disc = np.zeros(n), np.ones(n)
        sign = 1.0 if side == 0 else -1.0
        for step in range(horizon):
            acts = [dict() for _ in range(n)]
            if step == 0:
                for i in range(n):
                    for tid in cur:
                        t = game.tanks[tid]
                        if tid == tank.id:
                            a = execs[owner[i]]
                        elif t.team == side:
                            a = base[tid]
                        else:
                            a = first[scen[i]][tid]
                        acts[i][tid] = decode_action(a, t.team)
            else:
                batch = {True: ([], []), False: ([], [])}
                for i, g in enumerate(games):
                    if g.done:
                        continue
                    for t in g.tanks:
                        if t.alive:
                            o = augment(builders[i].observe(t.id),
                                        trks[i][t.team])
                            mine = t.team == side
                            batch[mine][0].append(o)
                            batch[mine][1].append((i, t))
                for mine, net in ((True, actor), (False, opp_net)):
                    obs_list, meta = batch[mine]
                    if not obs_list:
                        continue
                    x, lg = forward(net, obs_list)
                    if mine:
                        a = play(x, lg, "greedy")
                    else:
                        a = play(x, lg, "sample",
                                 [U[scen[i], step, t.id] for i, t in meta])
                    for (i, t), ai in zip(meta, a):
                        acts[i][t.id] = decode_action(int(ai), t.team)
            alive = False
            for i, g in enumerate(games):
                if g.done:
                    continue
                ev = g.step(acts[i])
                ret[i] += disc[i] * sign * team_reward(ev, g, REWARD_DEFAULTS)
                disc[i] *= gamma
                alive = alive or not g.done
            if not alive:
                break
        leaf = [i for i, g in enumerate(games) if not g.done]
        if leaf:
            gs = np.stack([global_state(games[i], side, kind) for i in leaf])
            with torch.no_grad():
                v = critic(torch.from_numpy(gs)).float().numpy()
            v = v.mean(axis=1) if v.ndim == 2 else v
            for i, vv in zip(leaf, v):
                ret[i] += disc[i] * float(vv)
        ret = ret.reshape(n_scen, n_c)
        return cands, execs, ret.mean(axis=0), ret

    S, C, CA, EXE, RE, RS = [], [], [], [], [], []
    n_games = 0
    while len(S) < n_labels:
        opp = opponents[int(rng.integers(len(opponents)))]
        if opp not in nets:
            nets[opp] = load_actor(opp, "cpu")
        opp_net = nets[opp]
        kind = 0 if opp == "self" else 1
        side = int(rng.integers(2))
        game.reset(int(rng.integers(1 << 30)))
        for tank in game.tanks:
            tank.auto = True
        trackers = [BulletTracker(mem=1), BulletTracker(mem=1)]
        n_games += 1
        # começa a rotular num passo sorteado, para cobrir a partida toda
        start = int(rng.integers(0, 600))
        while not game.done and len(S) < n_labels:
            cur, acts = {}, {}
            for mine, net in ((True, actor), (False, opp_net)):
                tanks = [t for t in game.tanks
                         if t.alive and (t.team == side) == mine]
                if not tanks:
                    continue
                x, lg = forward(net, [augment(builder.observe(t.id),
                                              trackers[t.team])
                                      for t in tanks])
                a = play(x, lg, "greedy")
                for j, t in enumerate(tanks):
                    cur[t.id] = (x[j], lg[j])
                    if rng.random() < eps:
                        a[j] = int(play(x[j:j + 1], lg[j:j + 1], "sample",
                                        [rng.random()])[0])
                    acts[t.id] = int(a[j])
            if game.step_count >= start:
                for t in game.tanks:
                    if not (t.alive and t.team == side) or rng.random() >= q:
                        continue
                    out = search(t, side, opp_net, kind, trackers, cur, acts)
                    if out is None:
                        continue
                    cands, execs, rets, per_scen = out
                    sp, sc = split_obs(cur[t.id][0][None])
                    S.append(sp[0].astype(np.float16))
                    C.append(np.array(sc[0], np.float32))
                    pad = k - len(cands)
                    CA.append(list(cands) + [-1] * pad)
                    EXE.append(list(execs) + [-1] * pad)
                    RE.append(list(rets) + [-1e9] * pad)
                    RS.append(np.pad(per_scen, ((0, 0), (0, pad))))
                    acts[t.id] = int(execs[int(np.argmax(rets))])
            game.step({tid: decode_action(a, game.tanks[tid].team)
                       for tid, a in acts.items()})
    return {"spatial": np.stack(S), "scalars": np.stack(C),
            "cands": np.asarray(CA, np.int16),
            "execs": np.asarray(EXE, np.int16),
            "rets": np.asarray(RE, np.float32),
            "rets_s": np.asarray(RS, np.float32), "games": n_games}


def generate(args):
    run = Path(args.run)
    (run / "data").mkdir(parents=True, exist_ok=True)
    opponents = ["self"] * args.self_weight + \
        [o for o in args.opponents.split(",") if o]
    pool = mp.get_context("spawn").Pool(args.procs)
    first = len(list((run / "data").glob("part_*.npz")))
    for r in range(first, first + args.rounds):
        t0 = time.time()
        jobs = [(w, args.ckpt, args.critic, opponents, args.labels,
                 args.seed + 1000 * r + w, args.k, args.horizon,
                 args.scenarios, args.q, args.eps, args.rule or None,
                 args.gamma) for w in range(args.procs)]
        outs = pool.map(gen_worker, jobs)
        data = {key: np.concatenate([o[key] for o in outs])
                for key in ("spatial", "scalars", "cands", "execs", "rets",
                            "rets_s")}
        np.savez_compressed(run / "data" / f"part_{r:04d}.npz", **data)
        rets = data["rets"]
        gain = rets.max(1) - rets[:, 0]
        valid = (data["cands"] >= 0)
        spread = np.where(valid, rets, np.nan)
        spread = np.nanmax(spread, 1) - np.nanmin(spread, 1)
        row = {"part": r, "labels": int(len(rets)),
               "games": int(sum(o["games"] for o in outs)),
               "changed": float((gain > 1e-6).mean()),
               "gain_mean": float(gain.mean()),
               "spread_median": float(np.median(spread)),
               "sd_mean": float(data["rets_s"].std(axis=1)[valid].mean()),
               "minutes": (time.time() - t0) / 60}
        with open(run / "gen.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(f"parte {r}: {row['labels']} rótulos em {row['minutes']:.1f} "
              f"min | busca muda a ação em {100 * row['changed']:.0f}% "
              f"(ganho médio {row['gain_mean']:.3f}, amplitude mediana "
              f"{row['spread_median']:.3f}, dp entre cenários "
              f"{row['sd_mean']:.3f})", flush=True)
    pool.close()


def train(args):
    from lab.nets import export_policy, load_actor
    run = Path(args.run)
    parts = sorted((run / "data").glob("part_*.npz"))[:args.parts or None]
    data = {}
    for key in ("spatial", "scalars", "cands", "rets"):
        data[key] = np.concatenate([np.load(p)[key] for p in parts])
    n = len(data["cands"])
    dev = torch.device("mps")
    perm = np.random.default_rng(args.seed).permutation(n)
    n_val = max(512, int(n * 0.05))
    sp = torch.from_numpy(data["spatial"][perm]).to(dev)
    sc = torch.from_numpy(data["scalars"][perm]).to(dev)
    cands = torch.from_numpy(data["cands"][perm].astype(np.int64)).to(dev)
    rets = torch.from_numpy(data["rets"][perm]).to(dev)
    pad = cands < 0
    adv = rets - rets.max(1, keepdim=True).values
    target = torch.softmax(adv / args.tau, dim=1).masked_fill(pad, 0.0)
    target = target / target.sum(1, keepdim=True)
    best = rets.argmax(1)
    arch = torch.load(args.init, map_location="cpu",
                      weights_only=True)["arch"]
    actor = load_actor(args.init, dev)
    old = copy.deepcopy(actor).eval()
    opt = torch.optim.Adam(actor.parameters(), lr=args.lr, eps=1e-5)

    def forward(net, sl):
        with torch.autocast(device_type="mps", dtype=torch.float16):
            out = net.forward_parts(sp[sl], sc[sl])
        return out.float()

    def evaluate(net):
        """No conjunto separado: concordância com a melhor da busca e
        retorno médio (relativo à melhor) da ação que a rede escolheria."""
        hit, regret, tot = 0, 0.0, 0
        with torch.no_grad():
            for start in range(0, n_val, 4096):
                sl = slice(start, min(n_val, start + 4096))
                lg = forward(net, sl).gather(1, cands[sl].clamp(min=0))
                pick = lg.masked_fill(pad[sl], -1e9).argmax(1)
                hit += (pick == best[sl]).sum().item()
                regret += adv[sl].gather(1, pick[:, None]).sum().item()
                tot += sl.stop - sl.start
        return hit / tot, regret / tot

    out_dir = run / args.out
    out_dir.mkdir(exist_ok=True)
    a0, r0 = evaluate(actor)
    print(f"{n} rótulos ({len(parts)} partes) | antes: concorda "
          f"{100 * a0:.1f}%, perda de retorno {r0:.4f}", flush=True)
    log = open(out_dir / "metrics.jsonl", "a")
    step = 0
    for epoch in range(1, args.epochs + 1):
        actor.train()
        order = n_val + torch.randperm(n - n_val, device=dev)
        kls, losses = [], []
        for start in range(0, n - n_val - args.batch + 1, args.batch):
            idx = order[start:start + args.batch]
            logits = forward(actor, idx)
            lc = logits.gather(1, cands[idx].clamp(min=0)).masked_fill(
                pad[idx], -1e9)
            loss_s = -(target[idx] * torch.log_softmax(lc, 1)).sum(1).mean()
            with torch.no_grad():
                old_lp = torch.log_softmax(forward(old, idx), 1)
            new_lp = torch.log_softmax(logits, 1)
            kl = (old_lp.exp() * (old_lp - new_lp)).sum(1).mean()
            loss = loss_s + args.beta * kl
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(actor.parameters(), 1.0)
            opt.step()
            step += 1
            kls.append(kl.item())
            losses.append(loss_s.item())
        actor.eval()
        a1, r1 = evaluate(actor)
        snap = out_dir / f"epoch_{epoch:02d}.pt"
        export_policy(snap, actor, arch, meta={"from": args.init,
                                               "labels": n, "epoch": epoch},
                      temperature=0.0)
        row = {"epoch": epoch, "labels": n, "agree": a1, "regret": r1,
               "agree0": a0, "regret0": r0, "kl": float(np.mean(kls[-20:])),
               "loss": float(np.mean(losses[-20:])), "steps": step}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(f"época {epoch}: concorda {100 * a1:.1f}%, perda de retorno "
              f"{r1:.4f} | kl {row['kl']:.4f} | perda {row['loss']:.4f}",
              flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--run", required=True)
    g.add_argument("--ckpt", required=True)
    g.add_argument("--critic", required=True)
    g.add_argument("--opponents", default="")
    g.add_argument("--self-weight", type=int, default=2)
    g.add_argument("--procs", type=int, default=10)
    g.add_argument("--rounds", type=int, default=1)
    g.add_argument("--labels", type=int, default=1000,
                   help="rótulos por processo em cada parte")
    g.add_argument("--k", type=int, default=4)
    g.add_argument("--horizon", type=int, default=16)
    g.add_argument("--scenarios", type=int, default=2)
    g.add_argument("--q", type=float, default=0.12)
    g.add_argument("--eps", type=float, default=0.03)
    g.add_argument("--gamma", type=float, default=0.995)
    g.add_argument("--rule", default=RULE)
    g.add_argument("--seed", type=int, default=0)
    t = sub.add_parser("train")
    t.add_argument("--run", required=True)
    t.add_argument("--init", required=True)
    t.add_argument("--out", default="fit")
    t.add_argument("--parts", type=int, default=0)
    t.add_argument("--epochs", type=int, default=3)
    t.add_argument("--lr", type=float, default=2e-5)
    t.add_argument("--tau", type=float, default=0.05)
    t.add_argument("--beta", type=float, default=1.0)
    t.add_argument("--batch", type=int, default=2048)
    t.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    (generate if args.cmd == "gen" else train)(args)


if __name__ == "__main__":
    main()
