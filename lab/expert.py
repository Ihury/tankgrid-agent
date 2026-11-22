"""Expert iteration: a busca à frente rotula, a rede imita, repete.

    python -m lab.expert --run runs/ex1 \
        --init runs/ppo2/snapshots/iter_00390.pt --state runs/ppo2/state.pt \
        --iters 6 --labels 40000

Cada iteração:

1. **Gerar**: processos jogam partidas da política atual (contra si mesma e
   contra versões passadas). Em parte das decisões roda a busca de
   `lab/search.py`: K ações candidatas, H passos simulados para cada uma. O
   rótulo é o retorno de cada candidata; a ação executada é a melhor.
2. **Treinar**: a rede aprende a preferir, entre as candidatas, as de maior
   retorno (entropia cruzada com alvo `softmax(retorno / τ)`), com um termo
   KL que a mantém perto da política anterior fora das candidatas.
3. **Guardar** um snapshot no formato de `agent.Agent`.

O crítico usado no fim das simulações vem de um `state.pt` do PPO.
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
import torch.nn.functional as F


def gen_worker(args):
    (wid, ckpt, state_path, opponents, n_labels, seed, device, k, horizon,
     q, eps, scenarios) = args
    try:
        import os
        os.nice(5)
    except OSError:
        pass
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.observations import ObservationBuilder, decode_action
    from lab.nets import load_actor, load_critic
    from lab.search import Searcher, bullet_planes

    dev = torch.device(device)
    actor = load_actor(ckpt, dev)
    critic = load_critic(torch.load(state_path, map_location="cpu",
                                    weights_only=False))
    nets = {"self": actor}
    rng = np.random.default_rng(seed)
    game = TankGridGame(TankGridConfig())
    builder = ObservationBuilder(game, 15)
    S, C, CA, RE, EX = [], [], [], [], []
    games = 0
    while len(S) < n_labels:
        opp = opponents[int(rng.integers(len(opponents)))]
        if opp not in nets:
            nets[opp] = load_actor(opp, dev)
        side = int(rng.integers(2))             # time da política atual
        searcher = Searcher(actor, critic, k, horizon, device=device,
                            opponent=nets[opp], scenarios=scenarios,
                            seed=seed + games)
        game.reset(int(rng.integers(1 << 30)))
        for tank in game.tanks:
            tank.auto = True
        games += 1
        while not game.done and len(S) < n_labels:
            acts = {}
            alive = [t for t in game.tanks if t.alive]
            for mine, net in ((True, actor), (False, nets[opp])):
                tanks = [t for t in alive if (t.team == side) == mine]
                if not tanks:
                    continue
                obs = np.stack([builder.observe(t.id) for t in tanks])
                with torch.no_grad():
                    logits = net(torch.from_numpy(obs).to(dev)).float().cpu()
                for t, row, o in zip(tanks, logits, obs):
                    if mine and rng.random() < q:
                        cands, ret, _ = searcher.evaluate(game, t)
                        S.append(o[:16].astype(np.float16))
                        C.append(o[16:, 0, 0].copy())
                        EX.append(bullet_planes(game, t).astype(np.float16))
                        pad = k - len(cands)
                        CA.append(list(cands) + [-1] * pad)
                        RE.append(list(ret) + [-1e9] * pad)
                        a = int(cands[int(np.argmax(ret))])
                    elif rng.random() < eps:
                        a = int(torch.multinomial(
                            torch.softmax(row, 0), 1).item())
                    else:
                        a = int(row.argmax())
                    acts[t.id] = decode_action(a, t.team)
            game.step(acts)
    return {"spatial": np.stack(S), "scalars": np.stack(C),
            "cands": np.asarray(CA, np.int16), "extra": np.stack(EX),
            "rets": np.asarray(RE, np.float32), "games": games}


def train(actor, data, device, epochs=3, lr=1e-5, tau=0.3, beta=1.0,
          batch=2048, holdout=0.05, seed=0, max_kl=0.05):
    """Ajuste fino com região de confiança: passo pequeno, termo KL forte
    contra a política anterior e parada quando o KL médio passa de
    `max_kl` (sem isso o treino supervisionado destrói a rede em poucas
    dezenas de passos)."""
    dev = torch.device(device)
    n = len(data["cands"])
    perm = np.random.default_rng(seed).permutation(n)
    n_val = max(256, int(n * holdout))
    sp = torch.from_numpy(data["spatial"][perm]).to(dev)
    sc = torch.from_numpy(data["scalars"][perm]).to(dev)
    cands = torch.from_numpy(data["cands"][perm].astype(np.int64)).to(dev)
    rets = torch.from_numpy(data["rets"][perm]).to(dev)
    pad = cands < 0
    target = torch.softmax(
        (rets - rets.max(1, keepdim=True).values) / tau, dim=1)
    target = target.masked_fill(pad, 0.0)
    best = rets.argmax(1)
    old = copy.deepcopy(actor).eval()
    actor.train()
    opt = torch.optim.Adam(actor.parameters(), lr=lr, eps=1e-5)

    def forward(net, sl):
        if dev.type == "mps":
            with torch.autocast(device_type="mps", dtype=torch.float16):
                out = net.forward_parts(sp[sl], sc[sl])
            return out.float()
        return net.forward_parts(sp[sl].float(), sc[sl])

    def agreement(net):
        hit, tot = 0, 0
        with torch.no_grad():
            for start in range(0, n_val, 4096):
                sl = slice(start, min(n_val, start + 4096))
                lg = forward(net, sl).gather(1, cands[sl].clamp(min=0))
                lg = lg.masked_fill(pad[sl], -1e9)
                hit += (lg.argmax(1) == best[sl]).sum().item()
                tot += sl.stop - sl.start
        return hit / tot

    before = agreement(actor)
    logs = []
    stop = False
    for epoch in range(epochs):
        order = n_val + torch.randperm(n - n_val, device=dev)
        for start in range(0, n - n_val, batch):
            idx = order[start:start + batch]
            logits = forward(actor, idx)
            lc = logits.gather(1, cands[idx].clamp(min=0)).masked_fill(
                pad[idx], -1e9)
            loss_s = -(target[idx] * torch.log_softmax(lc, 1)).sum(1).mean()
            with torch.no_grad():
                old_lp = torch.log_softmax(forward(old, idx), 1)
            new_lp = torch.log_softmax(logits, 1)
            kl = (old_lp.exp() * (old_lp - new_lp)).sum(1).mean()
            loss = loss_s + beta * kl
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(actor.parameters(), 1.0)
            opt.step()
            logs.append((loss_s.item(), kl.item()))
            if len(logs) >= 4 and np.mean([b for _, b in logs[-4:]]) > max_kl:
                stop = True
                break
        if stop:
            break
    actor.eval()
    after = agreement(actor)
    tail = logs[-20:]
    return {"agree_before": before, "agree_after": after,
            "steps": len(logs),
            "loss": float(np.mean([a for a, _ in tail])),
            "kl": float(np.mean([b for _, b in tail]))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", required=True)
    ap.add_argument("--init", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--iters", type=int, default=4)
    ap.add_argument("--labels", type=int, default=40000)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--cpu-procs", type=int, default=0)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--horizon", type=int, default=32)
    ap.add_argument("--q", type=float, default=0.25)
    ap.add_argument("--scenarios", type=int, default=1)
    ap.add_argument("--generate-only", type=int, default=0)
    ap.add_argument("--eps", type=float, default=0.05)
    ap.add_argument("--opponents", default="")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--tau", type=float, default=0.3)
    ap.add_argument("--beta", type=float, default=1.0)
    ap.add_argument("--max-kl", type=float, default=0.05)
    ap.add_argument("--keep", type=int, default=1,
                    help="iterações de rótulos acumuladas no treino")
    args = ap.parse_args(argv)

    from lab.nets import export_policy, load_actor
    run = Path(args.run)
    (run / "snapshots").mkdir(parents=True, exist_ok=True)
    (run / "data").mkdir(exist_ok=True)
    log = open(run / "metrics.jsonl", "a")
    current = args.init
    done = sorted((run / "snapshots").glob("iter_*.pt"))
    start = len(done)
    if done:
        current = str(done[-1])
    payload = torch.load(args.init, map_location="cpu", weights_only=True)
    arch = payload["arch"]
    pool = mp.get_context("spawn").Pool(args.procs + args.cpu_procs)
    extra = [o for o in args.opponents.split(",") if o]
    history = []
    for it in range(start + 1, start + args.iters + 1):
        t0 = time.time()
        opponents = ["self", "self"] + extra + [str(p) for p in sorted(
            (run / "snapshots").glob("iter_*.pt"))[-3:-1]]
        total = args.procs + args.cpu_procs
        per = args.labels // total
        jobs = [(w, current, args.state, opponents, per, 1000 * it + w,
                 "mps" if w < args.procs else "cpu", args.k, args.horizon,
                 args.q, args.eps, args.scenarios) for w in range(total)]
        outs = pool.map(gen_worker, jobs)
        data = {key: np.concatenate([o[key] for o in outs])
                for key in ("spatial", "scalars", "cands", "rets", "extra")}
        np.savez_compressed(run / "data" / f"iter_{it:04d}.npz", **data)
        t_gen = time.time() - t0
        rets = data["rets"]
        gain = rets.max(1) - rets[:, 0]
        if args.generate_only:
            print(f"it {it}: {len(rets)} rótulos em {t_gen / 60:.1f} min | "
                  f"busca muda a ação em {100 * (gain > 1e-6).mean():.0f}% "
                  f"(ganho médio {gain.mean():.3f})", flush=True)
            continue
        history = (history + [data])[-args.keep:]
        merged = {key: np.concatenate([h[key] for h in history])
                  for key in data}
        actor = load_actor(current, "mps")
        stats = train(actor, merged, "mps", args.epochs, args.lr, args.tau,
                      args.beta, seed=it, max_kl=args.max_kl)
        snap = run / "snapshots" / f"iter_{it:04d}.pt"
        export_policy(snap, actor, arch, meta={"iter": it, "from": current},
                      temperature=0.0)
        current = str(snap)
        row = {"iter": it, "labels": int(len(rets)),
               "games": int(sum(o["games"] for o in outs)),
               "changed": float((gain > 1e-6).mean()),
               "gain_mean": float(gain.mean()),
               "gain_when_changed": float(gain[gain > 1e-6].mean())
               if (gain > 1e-6).any() else 0.0,
               "t_gen": t_gen, "t_total": time.time() - t0, **stats}
        log.write(json.dumps(row) + "\n")
        log.flush()
        print(f"it {it}: {row['labels']} rótulos em {t_gen / 60:.1f} min | "
              f"busca muda a ação em {100 * row['changed']:.0f}% "
              f"(ganho médio {row['gain_mean']:.3f}) | concordância "
              f"{100 * stats['agree_before']:.0f}% → "
              f"{100 * stats['agree_after']:.0f}% | kl {stats['kl']:.4f}",
              flush=True)
    pool.close()


if __name__ == "__main__":
    main()
