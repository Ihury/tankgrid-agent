"""Linha do tempo de partidas: onde o saldo é ganho e perdido.

    python scripts/analyze_game.py [--out=arquivo.json] N A B [seed0]
    python scripts/analyze_game.py --detail A B semente [semente ...]

`A` e `B` são jogadores como em `scripts/vs_teams.py` (`nos`,
`nos:<pesos>`, pasta de outro time, ou um bot de `make_player`). Joga N
partidas (sementes 900000+i, as mesmas de `vs_teams`), grava um resumo por
partida em `media/<arquivo>` e imprime as médias, separadas em vitórias e
derrotas de A.

Usa o estado verdadeiro do jogo só para medir (nada disso vai no agente):

- pontos por bloco de 100 passos e posse de cada torre;
- quando cada time chega a 1 e 2 torres, capturas e tempo para retomar;
- mortes por causa (tanque, torre, base inimiga, invasor), com o contexto:
  quantos aliados e inimigos vivos a até 7 casas, nível de quem morreu e de
  quem matou, de quem era a torre mais próxima;
- onde cada tanque passa o tempo (morto, na base, perto de torre inimiga
  ou neutra, perto de torre própria, no resto do mapa);
- nível médio do time ao longo da partida;
- tiros: com a arma pronta, havia mira com linha livre até uma torre que
  não é do time, ou até um tanque inimigo? Qual foi usada?
- distribuição dos tanques pelas torres e posse de cada torre conforme
  quantos tanques de cada time estão nela.
"""
import json
import multiprocessing as mp
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

NEAR = 7          # janela de observação: 7 casas para cada lado
TOWER_NEAR = 6    # alcance de tiro das torres
BLOCK = 100
LEVEL_MARKS = (50, 100, 150, 200, 300, 400)


def cheb(ax, ay, bx, by):
    return max(abs(ax - bx), abs(ay - by))


def trace(job):
    """Joga uma partida e devolve o resumo; `job = (A, B, seed, keep)`."""
    spec_a, spec_b, seed, keep = job
    import torch
    torch.set_num_threads(1)
    from tankgrid import TankGridConfig, TankGridGame
    from tankgrid.classes import (DIRS, bullet_range, perpendicular,
                                  rotate_dir)
    from vs_teams import make
    me = seed % 2
    game = TankGridGame(TankGridConfig(seed=seed), seed=seed)
    for t in game.tanks:
        t.auto = True
    bots = {me: make(spec_a, seed + 1), 1 - me: make(spec_b, seed + 2)}
    side = lambda team: "nos" if team == me else "eles"
    sides = ("nos", "eles")

    ctx = {"phase": "outros"}
    recent = {t.id: deque(maxlen=64) for t in game.tanks}
    dmg_tank = game._damage_tank

    def spy_tank(tank, amount, owner, team):
        if tank.alive and tank.hp > 0:
            if ctx["phase"] == "balas":
                src = "torre" if owner is None or owner < 0 else "tanque"
            else:
                src = ctx["phase"]
            recent[tank.id].append((game.step_count, src, float(amount),
                                    owner if src == "tanque" else None))
        dmg_tank(tank, amount, owner, team)

    def phase(name, fn):
        def wrapped(*a, **k):
            ctx["phase"] = name
            try:
                return fn(*a, **k)
            finally:
                ctx["phase"] = "outros"
        return wrapped

    game._damage_tank = spy_tank
    game._bullet_phase = phase("balas", game._bullet_phase)
    game._invader_phase = phase("invasor", game._invader_phase)
    game._contact_phase = phase("contato", game._contact_phase)
    game._base_and_regen_phase = phase("base", game._base_and_regen_phase)

    n_blocks = game.config.max_steps // BLOCK
    blocks = {s: [0] * n_blocks for s in sides}
    tower_share = [{"nos": 0, "eles": 0, "neutra": 0} for _ in game.towers]
    place = {s: Counter() for s in sides}
    acts_stat = {s: Counter() for s in sides}
    levels = {s: {} for s in sides}
    first = {s: {} for s in sides}
    deaths, captures, frames = [], [], []
    lost_at = {}
    retake = []
    max_hold = {s: 0 for s in sides}

    W, H = game.W, game.H
    fire = {s: Counter() for s in sides}
    tower_dmg = {s: 0.0 for s in sides}
    alloc = {s: Counter() for s in sides}
    presence = Counter()
    dmg_tower = game._damage_tower

    first_hit = {}
    latency = {s: [] for s in sides}
    hold_rule = {"passos": 0, "terceira_para": None}

    def spy_tower(tower, amount, owner, team):
        if team is not None and team >= 0 and tower.owner != team:
            tower_dmg[side(team)] += min(float(amount), max(0.0, tower.hp))
            key = (tower.index, team)
            if key in lost_at and key not in first_hit:
                first_hit[key] = game.step_count
                latency[side(team)].append(game.step_count - lost_at[key])
        dmg_tower(tower, amount, owner, team)

    game._damage_tower = spy_tower

    # de onde vem a experiência, por trecho da partida
    xp = {s: defaultdict(float) for s in sides}
    give_xp = game.give_xp
    kinds = {2.0: "quadrado", 5.0: "triangulo", 20.0: "pentagono",
             8.0: "invasor"}

    def spy_xp(tank, amount):
        caller = sys._getframe(1).f_code.co_name
        if caller == "_damage_tower":
            src = "torre"
        elif caller == "_resolve_deaths":
            src = "abate"
        else:
            src = kinds.get(float(amount), "outros")
        phase_ = "0-100" if game.step_count < 100 else \
            "100-200" if game.step_count < 200 else \
            "200-400" if game.step_count < 400 else "400+"
        xp[side(tank.team)][f"{phase_}|{src}"] += float(amount)
        give_xp(tank, amount)

    game.give_xp = spy_xp

    def targets(tank, aim, pos=None):
        """O que os canos acertam primeiro com essa mira: torre, tanque."""
        klass = tank.klass
        reach = bullet_range(klass, tank.points)
        tower = enemy = shape = False
        for rot, lateral, _ in klass.barrels:
            d = rotate_dir(aim, rot)
            dx, dy = DIRS[d]
            x, y = pos or (tank.x, tank.y)
            if lateral:
                px, py = perpendicular(d)
                lx, ly = x + lateral * px, y + lateral * py
                if 0 <= lx < W and 0 <= ly < H and not game.solid[ly, lx]:
                    x, y = lx, ly
            for _ in range(reach):
                x, y = x + dx, y + dy
                if not (0 <= x < W and 0 <= y < H) or game.walls[y, x]:
                    break
                j = game.tower_at[y, x]
                if j >= 0:
                    if game.towers[j].owner != tank.team:
                        tower = True
                        break
                    continue
                if game.shape_at[y, x] >= 0:
                    shape = True
                    if not klass.pierce:
                        break
                    continue
                t = game.tank_at[y, x]
                if t >= 0 and game.tanks[t].team != tank.team:
                    enemy = True
                    break
        return tower, enemy, shape

    pre_pos = {}
    shot_info = {}
    shoot_phase = game._shoot_phase

    def reachable(tank):
        """Casas a que o tanque podia ter ido neste passo (9 movimentos)."""
        x0, y0 = pre_pos[tank.id]
        cells = {(x0, y0)}
        for m in range(1, 9):
            dx, dy = DIRS[m]
            x, y = x0, y0
            for _ in range(tank.klass.speed):
                nx, ny = x + dx, y + dy
                if (nx, ny) != (tank.x, tank.y) and not game.is_free(nx, ny):
                    break
                x, y = nx, ny
            cells.add((x, y))
        return cells

    def flush(total, f, tank):
        total.update(f)
        if tank.level >= 15:
            total.update({"m_" + k: v for k, v in f.items()})

    def spy_shoot(acts):
        shot_info.clear()
        for t in game.tanks:
            if not t.alive or not t.klass.barrels or \
                    not any(tw.owner != t.team for tw in game.towers):
                continue
            s_ = side(t.team)
            hits = {aim: targets(t, aim) for aim in range(1, 9)}
            can_tower = any(h[0] for h in hits.values())
            can_tank = any(h[1] for h in hits.values())
            f = Counter()
            total = fire[s_]
            f["passos"] += 1
            f["posicao_com_linha_torre"] += can_tower
            if t.reload > 1 or t.burst_left > 0:
                flush(total, f, t)
                continue
            shoot = acts[t.id][1]
            used = hits.get(shoot, (False, False, False))
            shot_info[t.id] = (int(can_tower), int(used[0]), int(used[1]))
            f["pronto"] += 1
            f["linha_torre"] += can_tower
            f["linha_tanque"] += can_tank
            f["usou_torre"] += used[0]
            f["usou_tanque"] += used[1] and not used[0]
            f["nao_atirou"] += shoot == 0
            if can_tower and can_tank:
                f["ambos"] += 1
                f["ambos_torre"] += used[0]
                f["ambos_tanque"] += used[1] and not used[0]
            if can_tower and not used[0]:
                f["torre_desperdicada"] += 1
                f["desp_tanque"] += used[1]
                f["desp_forma"] += used[2] and not used[1]
                f["desp_nada"] += shoot > 0 and not (used[1] or used[2])
                f["desp_sem_tiro"] += shoot == 0
            if not can_tower:
                f["sem_linha_torre"] += 1
                f["sl_tanque"] += used[1]
                f["sl_forma"] += used[2] and not used[1]
                # outra casa ao alcance neste passo daria linha para torre?
                f["sl_outra_casa"] += any(
                    targets(t, aim, cell)[0]
                    for cell in reachable(t) if cell != (t.x, t.y)
                    for aim in range(1, 9))
            if not can_tower and not can_tank:
                f["sem_alvo"] += 1
            flush(total, f, t)
        shoot_phase(acts)

    game._shoot_phase = spy_shoot

    def near_counts(x, y, team):
        allies = sum(1 for t in game.tanks if t.alive and t.team == team
                     and cheb(t.x, t.y, x, y) <= NEAR)
        foes = sum(1 for t in game.tanks if t.alive and t.team != team
                   and cheb(t.x, t.y, x, y) <= NEAR)
        return allies, foes

    while not game.done:
        acts = {}
        for t in game.tanks:
            if t.alive:
                acts[t.id] = bots[t.team].act(game, t)
        step = game.step_count
        before_owner = [tw.owner for tw in game.towers]
        if sorted(before_owner) == sorted([me, me, -1]):
            hold_rule["passos"] += 1
        before = {t.id: (t.alive, t.x, t.y, t.level, t.deaths, t.hp,
                         t.klass.label) for t in game.tanks}
        # onde cada tanque está neste passo
        for t in game.tanks:
            pre_pos[t.id] = (t.x, t.y)
        for t in game.tanks:
            s = side(t.team)
            if not t.alive:
                place[s]["morto"] += 1
                continue
            a = acts[t.id]
            acts_stat[s]["vivo"] += 1
            acts_stat[s]["parado"] += a[0] == 0
            acts_stat[s]["atira"] += a[1] > 0
            if game.base[t.team][t.y, t.x]:
                place[s]["base"] += 1
                continue
            d_own = min((tw.distance(t.x, t.y) for tw in game.towers
                         if tw.owner == t.team), default=99)
            d_other = min((tw.distance(t.x, t.y) for tw in game.towers
                           if tw.owner != t.team), default=99)
            if d_other <= TOWER_NEAR and d_other <= d_own:
                place[s]["torre_alheia"] += 1
            elif d_own <= TOWER_NEAR:
                place[s]["torre_propria"] += 1
            else:
                place[s]["resto"] += 1
        count = {sd: [0] * len(game.towers) for sd in sides}
        for t in game.tanks:
            if t.alive:
                k = min(range(len(game.towers)),
                        key=lambda j: game.towers[j].distance(t.x, t.y))
                if game.towers[k].distance(t.x, t.y) <= 9:
                    count[side(t.team)][k] += 1
        for sd in sides:
            alloc[sd]["".join(map(str, sorted(count[sd], reverse=True)))] += 1
        for k, tw in enumerate(game.towers):
            o = tw.owner
            presence[(count["nos"][k], count["eles"][k],
                      "neutra" if o < 0 else side(o))] += 1
        if keep:
            frames.append({
                "own": [0 if o < 0 else (1 if o == me else -1)
                        for o in before_owner],
                "score": [game.score[me], game.score[1 - me]],
                "tanks": [[side(t.team), int(t.alive), t.x, t.y,
                           round(t.hp / t.max_hp, 2), t.level,
                           t.klass.label, acts.get(t.id, (0, 0, 0))[0],
                           acts.get(t.id, (0, 0, 0))[1], None]
                          for t in game.tanks]})
        events = game.step(acts)
        if keep:
            for row, t in zip(frames[-1]["tanks"], game.tanks):
                row[9] = shot_info.get(t.id)
        b = min(step // BLOCK, n_blocks - 1)
        for team in (0, 1):
            blocks[side(team)][b] += events[team]["score"]
        for k, tw in enumerate(game.towers):
            o = tw.owner
            tower_share[k]["neutra" if o < 0 else side(o)] += 1
            if o != before_owner[k]:
                prev = before_owner[k]
                ours = [t for t in game.tanks if t.team != o]
                captures.append({
                    "passo": step, "torre": k, "para": side(o),
                    "de": "neutra" if prev < 0 else side(prev),
                    "defensores_perto": sum(
                        1 for t in ours if t.alive
                        and tw.distance(t.x, t.y) <= NEAR),
                    "defensores_vivos": sum(1 for t in ours if t.alive),
                    "atacantes_perto": sum(
                        1 for t in game.tanks if t.team == o and t.alive
                        and tw.distance(t.x, t.y) <= NEAR)})
                if prev >= 0:
                    lost_at[(k, prev)] = step
                if (k, o) in lost_at:
                    first_hit.pop((k, o), None)
                    retake.append({"lado": side(o),
                                   "passos": step - lost_at.pop((k, o))})
                if prev < 0 and hold_rule["terceira_para"] is None and \
                        sum(x >= 0 for x in before_owner) == 2:
                    hold_rule["terceira_para"] = side(o)
        for team in (0, 1):
            s = side(team)
            n = sum(tw.owner == team for tw in game.towers)
            for need in (1, 2, 3):
                if n >= need and need not in first[s]:
                    first[s][need] = step
            max_hold[s] = max(max_hold[s], game.hold[team])
        for t in game.tanks:
            was = before[t.id]
            if t.deaths > was[4]:
                last = [r for r in recent[t.id] if r[0] >= step - 20]
                by = Counter()
                for _, src, amount, _ in last:
                    by[src] += amount
                killers = [r[3] for r in last if r[3] is not None]
                killer = game.tanks[killers[-1]] if killers else None
                x, y = was[1], was[2]
                allies, foes = near_counts(x, y, t.team)
                k = min(range(len(game.towers)),
                        key=lambda j: game.towers[j].distance(x, y))
                tw = game.towers[k]
                o = before_owner[k]
                deaths.append({
                    "passo": step, "lado": side(t.team), "classe": was[6],
                    "nivel": was[3], "x": x if me == 0 else game.W - 1 - x,
                    "y": y,
                    "causa": by.most_common(1)[0][0] if by else "outros",
                    "dano": {k2: round(v, 1) for k2, v in by.items()},
                    "aliados_perto": allies + 1, "inimigos_perto": foes,
                    "nivel_matador": killer.level if killer else None,
                    "classe_matador": killer.klass.label if killer else None,
                    "torre": k, "dist_torre": tw.distance(x, y),
                    "dona_torre": "neutra" if o < 0 else
                    ("propria" if o == t.team else "inimiga"),
                    "na_base_inimiga": bool(game.base[1 - t.team][y, x])})
        for mark in LEVEL_MARKS:
            if game.step_count == mark:
                for team in (0, 1):
                    levels[side(team)][mark] = sum(
                        t.level for t in game.team_tanks(team)) / 3.0

    s = game.summary()
    out = {"seed": seed, "a": spec_a, "b": spec_b,
           "win": 1.0 if s["winner"] == me else
           0.5 if s["winner"] == -1 else 0.0,
           "margin": s["score"][me] - s["score"][1 - me],
           "score": [s["score"][me], s["score"][1 - me]],
           "steps": s["step"], "reason": s["win_reason"],
           "classes": {"nos": s["classes"][me], "eles": s["classes"][1 - me]},
           "final_levels": {"nos": s["levels"][me],
                            "eles": s["levels"][1 - me]},
           "blocks": blocks, "tower_share": tower_share, "place": place,
           "acts": acts_stat, "levels": levels, "first": first,
           "deaths": deaths, "captures": captures, "retake": retake,
           "max_hold": max_hold, "fire": fire, "tower_dmg": tower_dmg,
           "alloc": alloc, "latency": latency, "xp": xp,
           "hold_rule": hold_rule,
           "presence": [[a_, b_, o_, v] for (a_, b_, o_), v
                        in sorted(presence.items())]}
    if keep:
        out["frames"] = frames
    return out


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def report(games, title):
    if not games:
        return
    n = len(games)
    print(f"\n== {title}: {n} partidas | saldo médio "
          f"{mean(g['margin'] for g in games):+.0f} ==")
    nb = len(games[0]["blocks"]["nos"])
    print("saldo por bloco de 100 passos: " + " ".join(
        f"{mean(g['blocks']['nos'][b] - g['blocks']['eles'][b] for g in games):+.0f}"
        for b in range(nb)))
    print("pontos nossos por bloco:       " + " ".join(
        f"{mean(g['blocks']['nos'][b] for g in games):.0f}"
        for b in range(nb)))
    print("pontos deles por bloco:        " + " ".join(
        f"{mean(g['blocks']['eles'][b] for g in games):.0f}"
        for b in range(nb)))
    for k, name in enumerate(("cima", "meio", "baixo")):
        tot = mean(sum(g["tower_share"][k].values()) for g in games)
        print(f"torre {name:5s}: nossa "
              f"{mean(g['tower_share'][k]['nos'] for g in games) / tot:.0%}"
              f" | deles "
              f"{mean(g['tower_share'][k]['eles'] for g in games) / tot:.0%}"
              f" | neutra "
              f"{mean(g['tower_share'][k]['neutra'] for g in games) / tot:.0%}")
    for s in ("nos", "eles"):
        f1 = [g["first"][s].get(1, g["steps"]) for g in games]
        f2 = [g["first"][s].get(2, g["steps"]) for g in games]
        lv = " ".join(f"{m}:{mean(g['levels'][s].get(m, float('nan')) for g in games if m in g['levels'][s]):.1f}"
                      for m in LEVEL_MARKS)
        d = [x for g in games for x in g["deaths"] if x["lado"] == s]
        causes = Counter(x["causa"] for x in d)
        out_n = mean(x["inimigos_perto"] > x["aliados_perto"] for x in d)
        alone = mean(x["aliados_perto"] == 1 for x in d)
        lower = mean(x["nivel"] < x["nivel_matador"] for x in d
                     if x["nivel_matador"] is not None)
        zone = Counter(x["dona_torre"] if x["dist_torre"] <= TOWER_NEAR
                       else "longe" for x in d)
        early = mean(sum(1 for x in g["deaths"] if x["lado"] == s
                         and x["passo"] < 200) for g in games)
        pl = Counter()
        for g in games:
            pl.update(g["place"][s])
        tot = sum(pl.values())
        ac = Counter()
        for g in games:
            ac.update(g["acts"][s])
        caps = [c for g in games for c in g["captures"] if c["para"] == s]
        steal = [c for c in caps if c["de"] != "neutra"]
        rt = [r["passos"] for g in games for r in g["retake"]
              if r["lado"] == s]
        print(f"[{s}] 1ª torre no passo {mean(f1):.0f}, 2ª no {mean(f2):.0f}"
              f" | nível médio {lv}")
        print(f"   mortes/partida {len(d) / n:.1f} (antes do passo 200: "
              f"{early:.1f}) | causa " + ", ".join(
                  f"{k} {v / max(1, len(d)):.0%}"
                  for k, v in causes.most_common()))
        print(f"   ao morrer: em desvantagem numérica {out_n:.0%}, sozinho "
              f"{alone:.0%}, nível menor que o de quem matou {lower:.0%}"
              f" | perto de torre " + ", ".join(
                  f"{k} {v / max(1, len(d)):.0%}"
                  for k, v in zone.most_common()))
        print("   tempo: " + ", ".join(
            f"{k} {v / tot:.0%}" for k, v in pl.most_common())
            + f" | atira em {ac['atira'] / max(1, ac['vivo']):.0%} dos "
            f"passos, parado em {ac['parado'] / max(1, ac['vivo']):.0%}")
        f = Counter()
        for g in games:
            f.update(g["fire"][s])
        al = Counter()
        for g in games:
            al.update(g["alloc"][s])
        pr = max(1, f["pronto"])
        print(f"   tiros: em posição com linha para torre alheia em "
              f"{f['posicao_com_linha_torre'] / max(1, f['passos']):.0%} "
              f"dos passos | arma pronta: linha p/ torre {f['linha_torre'] / pr:.0%}"
              f" (usou {f['usou_torre'] / max(1, f['linha_torre']):.0%}), "
              f"linha p/ tanque {f['linha_tanque'] / pr:.0%}, sem alvo "
              f"{f['sem_alvo'] / pr:.0%}, não atirou {f['nao_atirou'] / pr:.0%}")
        print(f"   com torre e tanque na mira: torre "
              f"{f['ambos_torre'] / max(1, f['ambos']):.0%}, tanque "
              f"{f['ambos_tanque'] / max(1, f['ambos']):.0%} "
              f"({f['ambos'] / pr:.0%} dos tiros prontos) | dano em torres/"
              f"partida {mean(g['tower_dmg'][s] for g in games):.0f}")
        d_ = max(1, f["torre_desperdicada"])
        lat = [x for g in games for x in g["latency"][s]]
        print(f"   com linha p/ torre e sem usar ({f['torre_desperdicada'] / pr:.0%}"
              f" dos tiros prontos): mirou tanque {f['desp_tanque'] / d_:.0%},"
              f" forma {f['desp_forma'] / d_:.0%}, nada "
              f"{f['desp_nada'] / d_:.0%}, não atirou "
              f"{f['desp_sem_tiro'] / d_:.0%} | sem linha p/ torre "
              f"({f['sem_linha_torre'] / pr:.0%}): tanque "
              f"{f['sl_tanque'] / max(1, f['sem_linha_torre']):.0%}, forma "
              f"{f['sl_forma'] / max(1, f['sem_linha_torre']):.0%}; outra "
              f"casa ao alcance daria linha em "
              f"{f['sl_outra_casa'] / max(1, f['sem_linha_torre']):.0%}")
        mp_ = max(1, f["m_pronto"])
        md_ = max(1, f["m_torre_desperdicada"])
        print(f"   só nível 15 ({f['m_pronto'] / pr:.0%} dos tiros prontos): "
              f"linha p/ torre {f['m_linha_torre'] / mp_:.0%} (usou "
              f"{f['m_usou_torre'] / max(1, f['m_linha_torre']):.0%}); com "
              f"linha e sem usar: tanque {f['m_desp_tanque'] / md_:.0%}, forma "
              f"{f['m_desp_forma'] / md_:.0%}, nada {f['m_desp_nada'] / md_:.0%}"
              f" | sem linha {f['m_sem_linha_torre'] / mp_:.0%}: tanque "
              f"{f['m_sl_tanque'] / max(1, f['m_sem_linha_torre']):.0%}, forma "
              f"{f['m_sl_forma'] / max(1, f['m_sem_linha_torre']):.0%}, outra "
              f"casa daria linha "
              f"{f['m_sl_outra_casa'] / max(1, f['m_sem_linha_torre']):.0%}")
        print(f"   torre perdida: 1º dano de volta em {mean(lat):.1f} passos")
        for ph in ("0-100", "100-200", "200-400"):
            row = {src: mean(g["xp"][s].get(f"{ph}|{src}", 0.0)
                             for g in games)
                   for src in ("quadrado", "triangulo", "pentagono",
                               "invasor", "torre", "abate")}
            print(f"   XP do time nos passos {ph}: total "
                  f"{sum(row.values()):.0f} | " + ", ".join(
                      f"{k} {v:.0f}" for k, v in row.items()))
        print("   tanques por torre (ordenado): " + ", ".join(
            f"{k} {v / sum(al.values()):.0%}" for k, v in al.most_common(6)))
        print(f"   capturas/partida {len(caps) / n:.1f} (tomadas do outro "
              f"time: {len(steal) / n:.1f}; sem defensor a 7 casas: "
              f"{mean(c['defensores_perto'] == 0 for c in steal):.0%}) | "
              f"retoma torre perdida em {mean(rt):.0f} passos "
              f"({len(rt) / n:.1f}/partida)")


def presence_table(games):
    tab = defaultdict(Counter)
    for g in games:
        for a, b, o, v in g["presence"]:
            tab[(a, b)][o] += v
    print("\nposse da torre conforme tanques presentes (nossos x deles a "
          "até 9 casas):")
    total = sum(sum(c.values()) for c in tab.values())
    for (a, b), c in sorted(tab.items()):
        n = sum(c.values())
        if n / total < 0.01:
            continue
        print(f"  {a} x {b}: {n / total:5.1%} do tempo | nossa "
              f"{c['nos'] / n:.0%}, deles {c['eles'] / n:.0%}, neutra "
              f"{c['neutra'] / n:.0%} | saldo/passo "
              f"{(c['nos'] - c['eles']) / n:+.2f} | contribuição no saldo "
              f"{(c['nos'] - c['eles']) / len(games):+.0f}")


def detail(a, b, seed, block=50):
    """Linha do tempo de uma partida, em blocos de `block` passos."""
    g = trace((a, b, seed, True))
    fr = g["frames"]
    print(f"semente {seed}: {a} x {b} | placar {g['score'][0]} a "
          f"{g['score'][1]} (saldo {g['margin']:+d}) | {g['steps']} passos, "
          f"fim por {g['reason']}")
    print(f"classes finais: nós {g['classes']['nos']} | eles "
          f"{g['classes']['eles']}")
    print("bloco   | pontos nós/eles | torres nossas (cima meio baixo) | "
          "nível nós/eles | tiros prontos: c/ linha p/ torre → usados | "
          "tanques nossos por torre | mortes")
    names = ("cima", "meio", "baixo")
    for b0 in range(0, len(fr), block):
        chunk = fr[b0:b0 + block]
        nxt = fr[min(len(fr) - 1, b0 + block)]
        pts = (nxt["score"][0] - chunk[0]["score"][0],
               nxt["score"][1] - chunk[0]["score"][1])
        if b0 + block >= len(fr):
            pts = (g["score"][0] - chunk[0]["score"][0],
                   g["score"][1] - chunk[0]["score"][1])
        share = [mean(f["own"][k] == 1 for f in chunk) for k in range(3)]
        lv = {s: mean(t[5] for f in chunk for t in f["tanks"] if t[0] == s)
              for s in ("nos", "eles")}
        st = {s: [sum(t[9][i] for f in chunk for t in f["tanks"]
                      if t[0] == s and t[9]) for i in range(3)]
              + [sum(1 for f in chunk for t in f["tanks"]
                     if t[0] == s and t[9])] for s in ("nos", "eles")}
        towers_y = (5.5, 14.5, 23.5)
        where = Counter()
        for f in chunk:
            for t in f["tanks"]:
                if t[0] == "nos" and t[1]:
                    where[min(range(3),
                              key=lambda k: abs(t[3] - towers_y[k]))] += 1
        tot = max(1, sum(where.values()))
        dd = [d for d in g["deaths"] if b0 <= d["passo"] < b0 + block]
        dtxt = "; ".join(
            f"{d['lado']} {d['classe']} nv{d['nivel']} p{d['passo']} "
            f"({d['causa']}, {d['aliados_perto']}x{d['inimigos_perto']}, "
            f"torre {names[d['torre']]} {d['dona_torre']})" for d in dd)
        fmt = lambda s_: (f"{st[s_][0]}/{st[s_][3]}→{st[s_][1]}"
                          if st[s_][3] else "-")
        print(f"{b0:3d}-{b0 + len(chunk):3d} | {pts[0]:3d}/{pts[1]:3d} | "
              f"{share[0]:4.0%} {share[1]:4.0%} {share[2]:4.0%} | "
              f"{lv['nos']:4.1f}/{lv['eles']:4.1f} | nós {fmt('nos')} eles "
              f"{fmt('eles')} | {where[0] / tot:.0%} {where[1] / tot:.0%} "
              f"{where[2] / tot:.0%} | {dtxt}")
    return g


def main():
    args = sys.argv[1:]
    if args[0] == "--detail":
        for seed in args[3:]:
            detail(args[1], args[2], int(seed))
            print()
        return
    out_name = "analise.json"
    if args[0].startswith("--out="):
        out_name = args.pop(0)[6:]
    n, a, b = int(args[0]), args[1], args[2]
    seed0 = int(args[3]) if len(args) > 3 else 900000
    with mp.get_context("spawn").Pool(8) as pool:
        games = pool.map(trace, [(a, b, seed0 + i, False) for i in range(n)])
    (ROOT / "media" / out_name).write_text(
        json.dumps(games, ensure_ascii=False))
    print(f"{a} x {b}: V {mean(g['win'] == 1 for g in games):.1%} | saldo "
          f"{mean(g['margin'] for g in games):+.0f}")
    report(games, "todas")
    hr = Counter(str(g["hold_rule"]["terceira_para"]) for g in games)
    print(f"\n2 torres nossas e 1 neutra: {mean(g['hold_rule']['passos'] for g in games):.0f}"
          f" passos/partida | a terceira torre foi primeiro para: {dict(hr)}")
    report([g for g in games if g["win"] == 1], "vitórias")
    report([g for g in games if g["win"] < 1], "derrotas e empates")
    order = sorted(games, key=lambda g: g["margin"])
    print("\npiores:", [(g["seed"], g["margin"]) for g in order[:6]])
    print("mediana:", [(g["seed"], g["margin"])
                       for g in order[n // 2 - 1:n // 2 + 2]])
    print("melhores:", [(g["seed"], g["margin"]) for g in order[-3:]])


if __name__ == "__main__":
    main()
