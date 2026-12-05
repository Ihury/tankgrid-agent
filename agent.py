"""Agente do time para a arena TankGrid (GBC063).

Contrato do torneio:

    class Agent:
        def __init__(self, weights_path: str, device: str = "cpu"): ...
        def reset(self, seed: int | None = None) -> None: ...
        def act(self, obs: numpy.ndarray) -> int: ...

O que mudou em relação ao template (média espacial + linear, REINFORCE):

- **Rede**: CNN residual que usa a janela 15 × 15 inteira. Os 16 canais
  espaciais passam por convoluções (com um estágio de stride 2) e os 25
  escalares entram por um MLP próprio; os dois ramos se juntam numa camada
  densa que produz os logits das 81 ações (movimento × tiro).
- **Treino** (ver `train.py` e `lab/`): imitação de um professor
  programado (DAgger) como partida a quente, seguida de PPO com GAE,
  crítico centralizado (estado global, só no treino) e self-play em liga
  (heurísticos, bots programados e versões passadas da própria política).
- **Conjunto**: o arquivo de pesos pode trazer várias redes do mesmo
  treino; as log-probabilidades são somadas e a ação é o argmax.
- **Esquiva**: a observação marca a casa de cada tiro, mas não a direção.
  O agente guarda os tiros inimigos vistos no passo anterior, deduz a
  direção de cada um e desconta os movimentos que terminam numa casa que
  um tiro vai cruzar (`BulletTracker`). Só usa as observações recebidas.

Este arquivo é auto-contido: só usa torch e numpy, lê apenas o arquivo de
pesos recebido e não toca em rede, disco ou no processo do torneio.
"""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

N_CHANNELS = 41
N_SPATIAL = 16
N_SCALAR = N_CHANNELS - N_SPATIAL
VIEW_SIZE = 15
N_ACTIONS = 81

# --------------------------------------------------------------------- #
# Conhecimento estático do mapa (público: é o tabuleiro fixo da arena).
# A observação traz a posição (x, y) do tanque; com ela a rede recebe, além
# da janela, campos de distância (BFS) até cada torre e até a própria base,
# recortados na mesma janela 15 × 15. Navegar vira um problema local.
# --------------------------------------------------------------------- #
MAP_W, MAP_H, BASE_W = 48, 30, 3
LEFT_WALLS = ((13, 1, 15, 1), (16, 2, 16, 5), (8, 5, 8, 11), (13, 6, 13, 8),
              (12, 10, 18, 10), (12, 12, 12, 13), (15, 20, 15, 22),
              (19, 23, 19, 25))
TOWER_CORNERS = ((23, 5), (23, 14), (23, 23))
N_EXTRA_SPATIAL = 6     # 3 torres + base + raios de tiro + distância
N_EXTRA_SCALAR = 4      # distância do tanque a cada torre e à base
TOWER_RAY = 20          # alcance máximo considerado para mirar em torres
N_TOWER_RAY = 9 * 8 * 3  # (casa candidata, direção, torre)


def _bfs(solid: np.ndarray, targets) -> np.ndarray:
    dist = np.full(solid.shape, 10_000, dtype=np.int32)
    frontier = []
    for x, y in targets:
        dist[y, x] = 0
        frontier.append((x, y))
    while frontier:
        nxt = []
        for x, y in frontier:
            d = dist[y, x] + 1
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if (dx or dy) and 0 <= nx < MAP_W and 0 <= ny < MAP_H \
                            and not solid[ny, nx] and dist[ny, nx] > d:
                        dist[ny, nx] = d
                        nxt.append((nx, ny))
        frontier = nxt
    return dist


def static_tables():
    """Tabelas indexadas pela posição canônica (y, x) do tanque:
    planos extras `(H, W, 6, 15, 15)`, escalares extras `(H, W, 4)` e
    torres na linha de tiro `(H, W, 216)`."""
    walls = np.zeros((MAP_H, MAP_W), dtype=bool)
    for x0, y0, x1, y1 in LEFT_WALLS:
        walls[y0:y1 + 1, x0:x1 + 1] = True
        walls[y0:y1 + 1, MAP_W - 1 - x1:MAP_W - x0] = True
    solid = walls.copy()
    fields = []
    cells = [[(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)]
             for cx, cy in TOWER_CORNERS]
    for group in cells:
        for x, y in group:
            solid[y, x] = True
    for group in cells:
        fields.append(_bfs(solid, group))
    fields.append(_bfs(solid, [(x, y) for y in range(MAP_H)
                               for x in range(BASE_W)]))
    r = VIEW_SIZE // 2
    planes = np.ones((MAP_H, MAP_W, N_EXTRA_SPATIAL, VIEW_SIZE, VIEW_SIZE),
                     np.float32)
    scal = np.zeros((MAP_H, MAP_W, N_EXTRA_SCALAR), np.float32)
    ii, jj = np.meshgrid(np.arange(VIEW_SIZE) - r, np.arange(VIEW_SIZE) - r,
                         indexing="ij")
    cheb = np.maximum(np.abs(ii), np.abs(jj))
    rays = ((ii == 0) | (jj == 0) | (np.abs(ii) == np.abs(jj))) & (cheb > 0)
    for k, field in enumerate(fields):
        padded = np.full((MAP_H + 2 * r, MAP_W + 2 * r), 10_000, np.int32)
        padded[r:r + MAP_H, r:r + MAP_W] = field
        for y in range(MAP_H):
            for x in range(MAP_W):
                here = field[y, x]
                if here >= 10_000:
                    continue
                win = padded[y:y + VIEW_SIZE, x:x + VIEW_SIZE]
                rel = np.clip((win - here) / 8.0, -1.0, 1.0)
                planes[y, x, k] = np.where(win >= 10_000, 1.0, rel)
                scal[y, x, k] = min(here, 40) / 40.0
    planes[:, :, 4] = rays.astype(np.float32)
    planes[:, :, 5] = cheb / float(r)
    # Torres na linha de tiro, mesmo além da janela (a posição delas é
    # fixa): para cada casa candidata e direção, qual torre é o primeiro
    # sólido no raio e a que distância (1 = colada, 0 = fora de alcance).
    tower_at = np.full((MAP_H, MAP_W), -1, np.int64)
    for k, group in enumerate(cells):
        for x, y in group:
            tower_at[y, x] = k
    dirs = ((0, 0), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1),
            (0, 1), (1, 1))
    trays = np.zeros((MAP_H, MAP_W, 9, 8, 3), np.float32)
    for y in range(MAP_H):
        for x in range(MAP_W):
            for c, (cx, cy) in enumerate(dirs):
                sx, sy = x + cx, y + cy
                if not (0 <= sx < MAP_W and 0 <= sy < MAP_H) or \
                        solid[sy, sx]:
                    continue
                for d in range(8):
                    dx, dy = dirs[d + 1]
                    for step in range(1, TOWER_RAY + 1):
                        tx, ty = sx + step * dx, sy + step * dy
                        if not (0 <= tx < MAP_W and 0 <= ty < MAP_H) or \
                                walls[ty, tx]:
                            break
                        if tower_at[ty, tx] >= 0:
                            trays[y, x, c, d, tower_at[ty, tx]] = \
                                1.0 - (step - 1) / TOWER_RAY
                            break
    return planes, scal, trays.reshape(MAP_H, MAP_W, N_TOWER_RAY)


# --------------------------------------------------------------------- #
# "Segurar a 3ª torre": dominar as 3 torres por 100 passos encerra a
# partida. Quando temos 2 torres, o adversário não tem nenhuma e estamos na
# frente, tomar a terceira cedo *reduz* o saldo final (a partida acaba).
# Nessa situação a rede proíbe os tiros que poderiam atingir a torre que
# falta, até o passo `hold_until`; a partir dali a captura já não encerra
# o jogo antes do tempo. Se o adversário tomar qualquer torre, a regra
# deixa de valer e o agente volta a disputar tudo.
# Rotação (em passos de 45°) dos canos de cada classe, na ordem do jogo;
# a Metralhadora inclui o desvio aleatório de ±45°.
# --------------------------------------------------------------------- #
CLASS_ROTATIONS = (
    (0,), (0,), (0,), (-1, 0, 1), (0, 4), (-1, 0, 1), (0, 2, 4, 6), (0, 4),
    (0,), (0,), (0,), (0,), (0, 3, 5), ())
CLASS_RADIUS = (2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 0)
SMASHER = 13
TOWER_FULL_HP = 15.0


def hold_tables():
    """`shoot[c, k, y, x]`: bits das direções de tiro (1..8) que, para a
    classe `c` na casa (x, y), podem atingir a torre `k`. `move[k, y, x]`:
    bits dos movimentos (0..8) que encostam o Esmagador na torre `k`."""
    walls = np.zeros((MAP_H, MAP_W), dtype=bool)
    for x0, y0, x1, y1 in LEFT_WALLS:
        walls[y0:y1 + 1, x0:x1 + 1] = True
        walls[y0:y1 + 1, MAP_W - 1 - x1:MAP_W - x0] = True
    tower_at = np.full((MAP_H, MAP_W), -1, np.int64)
    for k, (cx, cy) in enumerate(TOWER_CORNERS):
        tower_at[cy:cy + 2, cx:cx + 2] = k
    # hits[d, k, y, x]: uma bala saindo de (x, y) na direção d alcança a
    # torre k (atravessando as outras torres, que podem ser aliadas).
    hits = np.zeros((9, 3, MAP_H, MAP_W), dtype=bool)
    for d in range(1, 9):
        dx, dy = DIRS[d]
        for y in range(MAP_H):
            for x in range(MAP_W):
                tx, ty = x + dx, y + dy
                while 0 <= tx < MAP_W and 0 <= ty < MAP_H and \
                        not walls[ty, tx]:
                    if tower_at[ty, tx] >= 0:
                        hits[d, tower_at[ty, tx], y, x] = True
                    tx += dx
                    ty += dy

    def dilate(a, radius):
        out = a.copy()
        for sy in range(-radius, radius + 1):
            for sx in range(-radius, radius + 1):
                shifted = np.zeros_like(a)
                ys = slice(max(0, sy), MAP_H + min(0, sy))
                yd = slice(max(0, -sy), MAP_H + min(0, -sy))
                xs = slice(max(0, sx), MAP_W + min(0, sx))
                xd = slice(max(0, -sx), MAP_W + min(0, -sx))
                shifted[..., yd, xd] = a[..., ys, xs]
                out |= shifted
        return out

    shoot = np.zeros((14, 3, MAP_H, MAP_W), np.int64)
    near = {r: dilate(hits, r) for r in set(CLASS_RADIUS) if r}
    for c, rots in enumerate(CLASS_ROTATIONS):
        if not rots:
            continue
        table = near[CLASS_RADIUS[c]]
        for aim in range(1, 9):
            any_hit = np.zeros((3, MAP_H, MAP_W), dtype=bool)
            for r in rots:
                any_hit |= table[(aim - 1 + r) % 8 + 1]
            shoot[c] |= any_hit.astype(np.int64) << aim
    # Esmagador: dano por contato e investida de 3 casas.
    close = np.zeros((3, MAP_H, MAP_W), dtype=bool)
    for k in range(3):
        close[k] = tower_at == k
    touch = dilate(close, 1)
    move = np.zeros((3, MAP_H, MAP_W), np.int64)
    for m, (dx, dy) in enumerate(DIRS):
        dest = np.zeros_like(touch)
        ys = slice(max(0, dy), MAP_H + min(0, dy))
        yd = slice(max(0, -dy), MAP_H + min(0, -dy))
        xs = slice(max(0, dx), MAP_W + min(0, dx))
        xd = slice(max(0, -dx), MAP_W + min(0, -dx))
        dest[:, yd, xd] = touch[:, ys, xs]
        move |= dest.astype(np.int64) << m
    shoot[SMASHER] = dilate(close, 5).astype(np.int64) * 0b111111110
    return shoot, move


# --------------------------------------------------------------------- #
# Raios de tiro: tiros só andam nas 8 direções, então o que importa para
# mirar (e para não ser alvejado) é "o que há primeiro" em cada uma das 8
# linhas, a partir da casa atual e das 8 vizinhas (para onde posso andar).
# Estes atributos saem só da observação, com operações fixas (sem pesos).
# --------------------------------------------------------------------- #
DIRS = ((0, 0), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1),
        (0, 1), (1, 1))
RAY_STEPS = 8
RAY_FEATS = 11
N_RAY = 9 * 8 * RAY_FEATS + 9

# --------------------------------------------------------------------- #
# Observação ampliada (opcional, `arch["aug"]`): além dos 41 canais do
# torneio, 8 planos com a direção deduzida de cada tiro inimigo e 9 planos
# constantes com o custo de cada movimento (tiros que cruzam o destino).
# Tudo sai do `BulletTracker`, que só usa as observações recebidas.
# --------------------------------------------------------------------- #
N_DIR_PLANES = 8
N_COST = 9
N_AUG_CHANNELS = N_CHANNELS + N_DIR_PLANES + N_COST
MAX_COST = 5.0
# Memória do time (opcional, `arch["mem"]`): mais 11 planos com o que os
# tanques do time viram nos passos anteriores (`TeamMemory`).
N_MEM = 11
N_MEM_CHANNELS = N_AUG_CHANNELS + N_MEM
MEM_COARSE = (7, 4)     # casas do mapa (x, y) por casa da visão larga
# Atributos públicos de cada classe (RULES.md), por índice de classe + 1
# (0 = casa sem tanque): dano, alcance, intervalo de recarga, nº de canos,
# atira para trás, canos lado a lado, leque, anda 2 casas.
CLASS_ATTRS = np.array([
    (0, 0, 0, 0, 0, 0, 0, 0),
    (1.0, 8, 1.00, 1, 0, 0, 0, 0),   # Básico
    (0.8, 8, 1.00, 2, 0, 1, 0, 0),   # Duplo
    (2.0, 14, 1.50, 1, 0, 0, 0, 0),  # Atirador
    (0.6, 8, 0.25, 1, 0, 0, 1, 0),   # Metralhadora
    (1.0, 8, 1.00, 2, 1, 0, 0, 0),   # Flanco
    (1.0, 8, 1.00, 3, 0, 0, 1, 0),   # Triplo
    (1.0, 8, 1.25, 4, 1, 0, 1, 0),   # Quádruplo
    (0.8, 8, 1.00, 4, 1, 1, 0, 0),   # Duplo-flanco
    (3.0, 20, 2.00, 1, 0, 0, 0, 0),  # Assassino
    (1.5, 14, 1.50, 1, 0, 0, 0, 0),  # Caçador
    (3.5, 8, 1.75, 1, 0, 0, 0, 0),   # Destruidor
    (0.6, 8, 0.25, 2, 0, 1, 0, 0),   # Artilheiro
    (1.0, 8, 1.00, 3, 1, 0, 0, 1),   # Tri-Ângulo
    (1.5, 3, 1.50, 0, 0, 0, 0, 0),   # Esmagador
], np.float32) / np.array((3.5, 20, 2, 4, 1, 1, 1, 1), np.float32)
N_CLASS_ATTRS = CLASS_ATTRS.shape[1]


def split_obs(obs):
    """`(B, C, 15, 15)` → planos espaciais e escalares, para a observação
    do torneio (41 canais), a ampliada (58) ou a ampliada com memória (69).
    Aceita numpy ou torch."""
    spatial, scalars = obs[:, :N_SPATIAL], obs[:, N_SPATIAL:N_CHANNELS, 0, 0]
    if obs.shape[1] > N_CHANNELS:
        cat = torch.cat if isinstance(obs, torch.Tensor) else np.concatenate
        split = N_CHANNELS + N_DIR_PLANES
        parts = [spatial, obs[:, N_CHANNELS:split]]
        if obs.shape[1] > N_AUG_CHANNELS:
            parts.append(obs[:, N_AUG_CHANNELS:])
        spatial = cat(parts, 1)
        scalars = cat([scalars, obs[:, split:N_AUG_CHANNELS, 0, 0]], 1)
    return spatial, scalars


def ray_index() -> np.ndarray:
    """Índices (na janela achatada; 225 = fora da janela) das casas ao
    longo de cada raio: `(9 casas, 8 direções, RAY_STEPS)`; a última linha
    extra `(9,)` guarda o índice da própria casa candidata."""
    r = VIEW_SIZE // 2
    idx = np.full((9, 8, RAY_STEPS), VIEW_SIZE * VIEW_SIZE, np.int64)
    cells = np.zeros(9, np.int64)
    for c, (cx, cy) in enumerate(DIRS):
        cells[c] = (r + cy) * VIEW_SIZE + (r + cx)
        for d in range(8):
            dx, dy = DIRS[d + 1]
            for k in range(1, RAY_STEPS + 1):
                x, y = r + cx + k * dx, r + cy + k * dy
                if 0 <= x < VIEW_SIZE and 0 <= y < VIEW_SIZE:
                    idx[c, d, k - 1] = y * VIEW_SIZE + x
    return idx, cells


class ResBlock(nn.Module):
    def __init__(self, ch: int):
        super().__init__()
        self.c1 = nn.Conv2d(ch, ch, 3, padding=1)
        self.c2 = nn.Conv2d(ch, ch, 3, padding=1)

    def forward(self, x):
        y = self.c1(F.relu(x))
        y = self.c2(F.relu(y))
        return x + y


class PolicyNet(nn.Module):
    """CNN residual sobre a janela local + MLP dos escalares."""

    def __init__(self, n_actions: int = N_ACTIONS, width: int = 64,
                 hidden: int = 512, blocks: int = 2, hold_until: int = 0,
                 aug: int = 0, dodge: float = 0.0, mem: int = 0):
        super().__init__()
        self.width, self.hidden, self.blocks = width, hidden, blocks
        self.hold_until = int(hold_until)
        # `aug`: a rede recebe a direção dos tiros inimigos e os atributos
        # da classe de cada inimigo. `dodge`: desconto (em logits) do
        # movimento cujo destino tem o custo máximo.
        self.aug, self.dodge = int(aug), float(dodge)
        # `mem`: a rede recebe também os planos da memória do time.
        self.mem = int(mem)
        self.register_buffer("class_attrs", torch.from_numpy(CLASS_ATTRS),
                             persistent=False)
        # Máscara já expandida por (classe, torre, y, x) → 81 ações: no
        # forward é uma única consulta de tabela.
        shoot, move = hold_tables()
        acts = np.arange(N_ACTIONS)
        table = ((shoot[..., None] >> (acts % 9)) & 1).astype(bool)
        table[SMASHER] |= ((move[..., None] >> (acts // 9)) & 1).astype(bool)
        table &= ~table.all(axis=-1, keepdims=True)   # nunca proíbe tudo
        self.register_buffer(
            "hold_table", torch.from_numpy(table.reshape(-1, N_ACTIONS)),
            persistent=False)
        planes, scal, trays = static_tables()
        self.register_buffer("map_tower_rays", torch.from_numpy(trays),
                             persistent=False)
        self.register_buffer("map_planes", torch.from_numpy(planes),
                             persistent=False)
        self.register_buffer("map_scalars", torch.from_numpy(scal),
                             persistent=False)
        idx, cells = ray_index()
        self.register_buffer("ray_idx", torch.from_numpy(idx.reshape(-1)),
                             persistent=False)
        self.register_buffer("cell_idx", torch.from_numpy(cells),
                             persistent=False)
        self.rays = nn.Sequential(nn.Linear(N_RAY + N_TOWER_RAY, 256),
                                  nn.ReLU())
        extra = (N_DIR_PLANES + N_CLASS_ATTRS) if self.aug else 0
        extra += N_MEM if self.mem else 0
        self.stem = nn.Conv2d(N_SPATIAL + N_EXTRA_SPATIAL + extra, width, 3,
                              padding=1)
        self.res_a = nn.ModuleList(ResBlock(width) for _ in range(blocks))
        self.down = nn.Conv2d(width, 2 * width, 3, stride=2, padding=1)
        self.res_b = nn.ModuleList(ResBlock(2 * width)
                                   for _ in range(blocks))
        self.scalar = nn.Sequential(
            nn.Linear(N_SCALAR + N_EXTRA_SCALAR, 64), nn.ReLU())
        flat = 2 * width * 8 * 8
        self.fc = nn.Linear(flat + 64 + 256, hidden)
        self.fc2 = nn.Linear(hidden, hidden)
        self.pi = nn.Linear(hidden, n_actions)

    def ray_features(self, spatial: torch.Tensor) -> torch.Tensor:
        """Primeiro obstáculo em cada raio: tipo, distância e bala inimiga
        a caminho. Saída `(B, N_RAY)`."""
        b = spatial.shape[0]
        flat = spatial.flatten(2)                      # (B, 16, 225)
        # Fora da janela: sentinela (canal extra "fora de vista").
        pad = torch.zeros(b, flat.shape[1], 1, dtype=flat.dtype,
                          device=flat.device)
        flat = torch.cat([flat, pad], dim=2)
        wall, shape, inv = flat[:, 0], flat[:, 1], flat[:, 2]
        ally, enemy, ecls = flat[:, 3], flat[:, 4], flat[:, 6]
        t_own, t_enemy, t_neutral = flat[:, 7], flat[:, 8], flat[:, 9]
        ebullet = flat[:, 11]
        oov = torch.zeros_like(wall)
        oov[:, -1] = 1.0
        feats = torch.stack([wall, shape, inv, enemy, ecls, t_enemy,
                             t_neutral, oov], dim=1)   # (B, 8, 226)
        block = (feats.sum(1) > 0).to(flat.dtype)      # (B, 226)
        g_feats = feats[:, :, self.ray_idx].view(b, 8, 72, RAY_STEPS)
        g_block = block[:, self.ray_idx].view(b, 72, RAY_STEPS)
        g_bul = ebullet[:, self.ray_idx].view(b, 72, RAY_STEPS)
        alive = torch.ones(b, 72, dtype=flat.dtype, device=flat.device)
        hit = torch.zeros(b, 8, 72, dtype=flat.dtype, device=flat.device)
        dist = torch.zeros_like(alive)
        bullet = torch.zeros_like(alive)
        for k in range(RAY_STEPS):
            near = 1.0 - k / RAY_STEPS
            bullet = torch.maximum(bullet, alive * g_bul[:, :, k] * near)
            w = alive * g_block[:, :, k]
            hit = hit + w[:, None] * g_feats[:, :, :, k]
            dist = dist + w * near
            alive = alive * (1.0 - g_block[:, :, k])
        rays = torch.cat([hit, dist[:, None], alive[:, None],
                          bullet[:, None]], dim=1)     # (B, 11, 72)
        occupied = (wall + shape + inv + ally + enemy + t_own + t_enemy
                    + t_neutral)[:, self.cell_idx]
        free = (occupied <= 0).to(flat.dtype)
        return torch.cat([rays.flatten(1), free], dim=1)

    def prepare(self, spatial: torch.Tensor, scalars: torch.Tensor):
        """Parte sem pesos da entrada (mapa estático e raios de tiro): num
        conjunto de redes é calculada uma vez e compartilhada."""
        # Posição canônica do tanque (escalares 8 e 9 da observação).
        px = (scalars[:, 8].float() * (MAP_W - 1)).round().long().clamp(
            0, MAP_W - 1)
        py = (scalars[:, 9].float() * (MAP_H - 1)).round().long().clamp(
            0, MAP_H - 1)
        base = spatial[:, :N_SPATIAL]
        rays = torch.cat(
            [self.ray_features(base),
             self.map_tower_rays[py, px].to(spatial.dtype)], dim=1)
        planes = [base, self.map_planes[py, px].to(spatial.dtype)]
        if self.aug:
            if spatial.shape[1] >= N_SPATIAL + N_DIR_PLANES:
                planes.append(spatial[:, N_SPATIAL:N_SPATIAL + N_DIR_PLANES])
            else:
                planes.append(torch.zeros_like(base[:, :N_DIR_PLANES]))
            cls = (base[:, 6].float() * 14.0).round().long().clamp(0, 14)
            planes.append(self.class_attrs[cls].permute(0, 3, 1, 2).to(
                spatial.dtype))
        if self.mem:
            k = N_SPATIAL + N_DIR_PLANES
            if spatial.shape[1] >= k + N_MEM:
                planes.append(spatial[:, k:k + N_MEM])
            else:
                planes.append(torch.zeros_like(base[:, :N_MEM]))
        scalars = torch.cat(
            [scalars[:, :N_SCALAR],
             self.map_scalars[py, px].to(scalars.dtype)], dim=1)
        return torch.cat(planes, dim=1), scalars, rays

    def trunk(self, spatial, scalars, rays) -> torch.Tensor:
        rays = self.rays(rays)
        x = self.stem(spatial)
        for block in self.res_a:
            x = block(x)
        x = self.down(F.relu(x))
        for block in self.res_b:
            x = block(x)
        x = F.relu(x).flatten(1)
        s = self.scalar(scalars)
        h = F.relu(self.fc(torch.cat([x, s, rays], dim=1)))
        return F.relu(self.fc2(h))

    def features(self, spatial: torch.Tensor,
                 scalars: torch.Tensor) -> torch.Tensor:
        return self.trunk(*self.prepare(spatial, scalars))

    def hold_mask(self, scalars: torch.Tensor) -> torch.Tensor:
        """Ações proibidas `(B, 81)` enquanto seguramos a 3ª torre."""
        sc = scalars.float()
        owners = sc[:, 10:13].round()
        third = (owners == 0).float().argmax(dim=1)
        active = ((owners == 1).sum(1) == 2) & ((owners == -1).sum(1) == 0) \
            & (sc[:, 6] * 800.0 < self.hold_until - 0.5) & (sc[:, 7] >= 0)
        cls = (sc[:, 5] * 14.0).round().long().clamp(1, 14) - 1
        px = (sc[:, 8] * (MAP_W - 1)).round().long().clamp(0, MAP_W - 1)
        py = (sc[:, 9] * (MAP_H - 1)).round().long().clamp(0, MAP_H - 1)
        idx = ((cls * 3 + third) * MAP_H + py) * MAP_W + px
        return self.hold_table.index_select(0, idx) & active[:, None]

    def finish(self, logits, scalars) -> torch.Tensor:
        """Regras fixas sobre os logits: esquiva e segurar a 3ª torre."""
        if self.dodge > 0 and scalars.shape[1] >= N_SCALAR + N_COST:
            cost = scalars[:, N_SCALAR:N_SCALAR + N_COST].to(logits.dtype)
            logits = logits - self.dodge * cost.repeat_interleave(9, dim=1)
        if self.hold_until > 0:
            logits = logits.masked_fill(self.hold_mask(scalars), -1e4)
        return logits

    def forward_parts(self, spatial, scalars) -> torch.Tensor:
        return self.finish(self.pi(self.features(spatial, scalars)), scalars)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        """`obs`: (B, 41 ou 58, 15, 15) → logits (B, 81)."""
        return self.forward_parts(*split_obs(obs))


def build_net(arch: dict | None = None) -> PolicyNet:
    arch = arch or {}
    return PolicyNet(width=int(arch.get("width", 64)),
                     hidden=int(arch.get("hidden", 512)),
                     blocks=int(arch.get("blocks", 2)),
                     hold_until=int(arch.get("hold_until", 0)),
                     aug=int(arch.get("aug", 0)),
                     dodge=float(arch.get("dodge", 0.0)),
                     mem=int(arch.get("mem", 0)))


DIRS = ((0, 0), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1),
        (1, 1))
# Classes cujo tiro nasce numa casa vizinha ao tanque. Desde o motor de
# 22/11 (PR #1 do professor) todo cano atira da casa do tanque: nenhuma.
LATERAL_CLASSES = ()
FAST_CLASS = 12                 # Tri-Ângulo anda 2 casas por passo
BULLET_SPEED = 2


class TeamMemory:
    """O que o time viu nos passos anteriores, só com as observações.

    O mesmo `Agent` atende os 3 tanques do time e cada observação traz a
    posição absoluta do tanque, então dá para manter mapas do tamanho da
    arena com o que qualquer um dos três viu: onde havia tanque inimigo
    nos dois passos anteriores (para onde ele está andando), um rastro que
    enfraquece com o tempo (última posição conhecida de quem saiu da
    janela), onde estão os aliados e a última vida vista de cada torre.
    `update` devolve `N_MEM` planos 15 × 15:

    0, 1  tanque inimigo (fração de vida) na janela em t-1 e t-2;
    2     rastro de inimigos na janela;
    3, 4  visão larga centrada no tanque (cada casa = 7 × 4 do mapa, a
          arena inteira cabe): rastro de inimigos e posição dos aliados;
    5–7   última vida vista de cada torre (plano constante);
    8–10  quão recente é essa leitura (1 = agora).
    """

    DECAY = 0.92            # rastro de inimigos, por passo
    TOWER_DECAY = 0.97      # idade da leitura da vida das torres
    PAD_X = (VIEW_SIZE * MEM_COARSE[0]) // 2    # borda dos mapas
    PAD_Y = (VIEW_SIZE * MEM_COARSE[1]) // 2

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        shape = (MAP_H + 2 * self.PAD_Y, MAP_W + 2 * self.PAD_X)
        self.time = None
        self.tick = None
        self.enemy = [np.zeros(shape, np.float32) for _ in range(3)]
        self.trace = np.zeros(shape, np.float32)
        self.ally = [np.zeros(shape, np.float32) for _ in range(2)]
        self.tower_hp = np.zeros(3, np.float32)
        self.tower_seen = np.zeros(3, np.float32)

    def update(self, obs: np.ndarray) -> np.ndarray:
        r, v = VIEW_SIZE // 2, VIEW_SIZE
        sc = obs[N_SPATIAL:, 0, 0]
        now = float(sc[6])
        px = min(MAP_W - 1, max(0, int(round(float(sc[8]) * (MAP_W - 1)))))
        py = min(MAP_H - 1, max(0, int(round(float(sc[9]) * (MAP_H - 1)))))
        if self.time is None or abs(now - self.time) > 1e-7:
            gap = None if self.time is None else now - self.time
            if gap is None or gap <= 0:
                self.reset()                # partida nova
            else:
                self.tick = gap if self.tick is None else min(self.tick, gap)
                steps = max(1, int(round(gap / self.tick)))
                cur, prev, old = self.enemy
                old.fill(0.0)
                if steps == 1:
                    self.enemy = [old, cur, prev]
                else:                       # o time ficou sem tanques
                    prev.fill(0.0)
                    cur.fill(0.0)
                self.trace *= self.DECAY ** steps
                self.tower_seen *= self.TOWER_DECAY ** steps
                a_cur, a_prev = self.ally
                a_prev.fill(0.0)
                self.ally = [a_prev, a_cur] if steps == 1 else \
                    [a_prev, np.zeros_like(a_cur)]
            self.time = now
        # janela do tanque dentro dos mapas com borda
        y0, x0 = py + self.PAD_Y - r, px + self.PAD_X - r
        win = (slice(y0, y0 + v), slice(x0, x0 + v))
        foe = obs[4]
        np.maximum(self.enemy[0][win], foe, out=self.enemy[0][win])
        np.maximum(self.trace[win], (foe > 0).astype(np.float32),
                   out=self.trace[win])
        np.maximum(self.ally[0][win], (obs[3] > 0).astype(np.float32),
                   out=self.ally[0][win])
        towers = np.maximum(np.maximum(obs[7], obs[8]), obs[9])
        for i, (tx, ty) in enumerate(TOWER_CORNERS):
            wx, wy = tx - px + r, ty - py + r
            if 0 <= wx < v and 0 <= wy < v and towers[wy, wx] > 0:
                self.tower_hp[i] = towers[wy, wx]
                self.tower_seen[i] = 1.0
        out = np.empty((N_MEM, v, v), np.float32)
        out[0] = self.enemy[1][win]
        out[1] = self.enemy[2][win]
        out[2] = self.trace[win]
        cx, cy = MEM_COARSE
        wide = (slice(py, py + v * cy), slice(px, px + v * cx))
        out[3] = self.trace[wide].reshape(v, cy, v, cx).max(axis=(1, 3))
        allies = np.maximum(self.ally[0][wide], self.ally[1][wide])
        out[4] = allies.reshape(v, cy, v, cx).max(axis=(1, 3))
        out[5:8] = self.tower_hp[:, None, None]
        out[8:11] = self.tower_seen[:, None, None]
        return out


class BulletTracker:
    """Para onde vão os tiros inimigos, só com o que a observação mostra.

    A observação marca a casa de cada tiro, mas não a direção. Como o
    mesmo `Agent` atende os 3 tanques do time e cada observação traz a
    posição absoluta do tanque, dá para guardar um mapa dos tiros inimigos
    vistos no passo anterior. Um tiro anda 2 casas por passo em linha
    reta, então a direção de um tiro em `c` é toda `d` tal que havia um
    tiro em `c - 2d` no passo anterior, ou há agora um tanque/torre
    inimigo em `c - 2d` (tiro recém-disparado). Como um tiro não muda de
    direção, a direção deduzida agora também tem de estar entre as
    deduzidas para o tiro de origem no passo anterior. Devolve, para cada
    um dos 9 movimentos, quantos tiros cruzam a casa de destino no próximo
    passo.
    """

    def __init__(self, mem: int = 0):
        # `mem`: guarda também a memória do time (planos extras em
        # `augment`).
        self.memory = TeamMemory() if mem else None
        self.reset()

    def reset(self) -> None:
        if self.memory is not None:
            self.memory.reset()
        self.time = None        # relógio da partida visto por último
        self.tick = None        # menor avanço do relógio já visto (1 passo)
        self.prev = None        # direções possíveis (bits) por casa, t-1
        self.prev_seen = None   # tiros vistos em t-1
        self.cur = None
        self.cur_seen = None
        self.danger = {}        # casa da janela → nº de tiros (diagnóstico)
        self.dirs = np.zeros((N_DIR_PLANES, VIEW_SIZE, VIEW_SIZE), np.float32)

    def update(self, obs: np.ndarray):
        r = VIEW_SIZE // 2
        sc = obs[N_SPATIAL:, 0, 0]
        now = float(sc[6])
        px = min(MAP_W - 1, max(0, int(round(float(sc[8]) * (MAP_W - 1)))))
        py = min(MAP_H - 1, max(0, int(round(float(sc[9]) * (MAP_H - 1)))))
        if self.time is None or abs(now - self.time) > 1e-7:
            # Passo novo. O mapa anterior só vale se for do passo
            # imediatamente anterior (o time pode ter ficado sem tanques).
            gap = None if self.time is None else now - self.time
            fresh = False
            if gap is not None and gap > 0:
                self.tick = gap if self.tick is None else min(self.tick, gap)
                fresh = gap < 1.5 * self.tick
            self.prev = self.cur if fresh else None
            self.prev_seen = self.cur_seen if fresh else None
            shape = (MAP_H + 2 * r, MAP_W + 2 * r)
            self.cur = np.zeros(shape, np.int32)
            self.cur_seen = np.zeros(shape, bool)
            self.time = now
        self.danger = danger = {}
        self.dirs = planes = np.zeros(
            (N_DIR_PLANES, VIEW_SIZE, VIEW_SIZE), np.float32)
        bullets = obs[11] > 0.5
        if not bullets.any():
            return None
        self.cur_seen[py:py + VIEW_SIZE, px:px + VIEW_SIZE] |= bullets
        prev, prev_seen = self.prev, self.prev_seen
        enemy, enemy_cls = obs[4], obs[6]
        enemy_tower = obs[8] > 0
        # O tiro para em muro, forma e torre que não é do dono dele.
        stop = (obs[0] > 0.5) | (obs[1] > 0) | (obs[7] > 0) | (obs[9] > 0)
        inside = lambda x, y: 0 <= x < VIEW_SIZE and 0 <= y < VIEW_SIZE
        reach = BULLET_SPEED + 2
        for by, bx in zip(*np.nonzero(bullets)):
            bx, by = int(bx), int(by)
            loose, strict = 0, 0
            for d in range(1, 9):
                dx, dy = DIRS[d]
                sx, sy = bx - BULLET_SPEED * dx, by - BULLET_SPEED * dy
                if not inside(sx, sy):
                    continue
                bit = 1 << d
                if prev_seen is not None and prev_seen[py + sy, px + sx]:
                    loose |= bit
                    known = int(prev[py + sy, px + sx])
                    if known == 0 or known & bit:
                        strict |= bit
                    continue
                source = enemy[sy, sx] > 0 or enemy_tower[sy, sx]
                if not source:
                    lx, ly = DIRS[(d + 1) % 8 + 1]      # perpendicular
                    for side in (-1, 1):
                        tx, ty = sx - side * lx, sy - side * ly
                        if inside(tx, ty) and enemy[ty, tx] > 0 and int(round(
                                float(enemy_cls[ty, tx]) * 14)) - 1 \
                                in LATERAL_CLASSES:
                            source = True
                if source:
                    loose |= bit
                    strict |= bit
            dirs = strict or loose
            self.cur[py + by, px + bx] |= dirs
            if not dirs:
                continue
            close = max(abs(bx - r), abs(by - r)) <= reach
            for d in range(1, 9):
                if not dirs & (1 << d):
                    continue
                planes[d - 1, by, bx] = 1.0
                if not close:
                    continue
                dx, dy = DIRS[d]
                for k in range(1, BULLET_SPEED + 1):
                    cx, cy = bx + k * dx, by + k * dy
                    if not inside(cx, cy) or stop[cy, cx]:
                        break
                    danger[(cx, cy)] = danger.get((cx, cy), 0) + 1
        if not danger:
            return None
        blocked = stop | (obs[3] > 0) | (obs[4] > 0) | enemy_tower
        speed = 2 if int(round(float(sc[5]) * 14)) - 1 == FAST_CLASS else 1
        cost = np.zeros(9, np.float32)
        for m in range(9):
            x, y = r, r
            if m:
                for _ in range(speed):
                    nx, ny = x + DIRS[m][0], y + DIRS[m][1]
                    if blocked[ny, nx] or not (0 <= px + nx - r < MAP_W
                                               and 0 <= py + ny - r < MAP_H):
                        break
                    x, y = nx, ny
            cost[m] = danger.get((x, y), 0)
        return cost


def augment(obs: np.ndarray, tracker: BulletTracker) -> np.ndarray:
    """Observação do torneio `(41, 15, 15)` → ampliada `(58, 15, 15)`, ou
    `(69, 15, 15)` se o rastreador guarda a memória do time."""
    memory = getattr(tracker, "memory", None)
    out = np.zeros((N_MEM_CHANNELS if memory is not None else N_AUG_CHANNELS,
                    VIEW_SIZE, VIEW_SIZE), np.float32)
    out[:N_CHANNELS] = obs
    if memory is not None:
        try:
            out[N_AUG_CHANNELS:] = memory.update(obs)
        except Exception:
            memory.reset()
    try:
        cost = tracker.update(obs)
    except Exception:
        tracker.reset()
        return out
    out[N_CHANNELS:N_CHANNELS + N_DIR_PLANES] = tracker.dirs
    if cost is not None and cost.max() > cost.min():
        cost = np.minimum(cost - cost.min(), MAX_COST) / MAX_COST
        out[N_CHANNELS + N_DIR_PLANES:N_AUG_CHANNELS] = \
            cost[:, None, None]
    return out


# --------------------------------------------------------------------- #
# Regra de mira: a rede escolhe movimento + mira; se, da casa de destino,
# a mira escolhida não acerta uma torre que não é nossa e outra acertaria,
# troca só a mira (a pontuação vem das torres, e quem dá o último tiro
# fica com ela). Tudo sai da observação: posição, classe, alcance, dono das
# torres (escalares) e o que está na janela.
# (rotação em passos de 45°, deslocamento lateral) de cada cano, por classe.
# O deslocamento é 0 para todos: no motor de 22/11 os canos lado a lado
# (Duplo, Duplo-flanco, Artilheiro) também atiram da casa do tanque.
# --------------------------------------------------------------------- #
BARRELS = (
    ((0, 0),), ((0, 0),), ((0, 0),), ((0, 0),), ((0, 0), (4, 0)),
    ((0, 0), (1, 0), (-1, 0)), ((0, 0), (2, 0), (4, 0), (6, 0)),
    ((0, 0), (4, 0)), ((0, 0),), ((0, 0),), ((0, 0),),
    ((0, 0),), ((0, 0), (3, 0), (5, 0)), ())
RANGE_BONUS = (0, 0, 6, 0, 0, 0, 0, 0, 12, 6, 0, 0, 0, 0)
PIERCE_CLASS = 10               # o tiro do Destruidor atravessa formas
BURST_CLASS = 9                 # o Caçador dá dois tiros por disparo
# Dano de cada tiro por classe (multiplica 1 + 0,5 × pontos de dano) e
# (vida, XP) de quadrado, triângulo, pentágono e invasor (RULES.md).
CLASS_DAMAGE = (1.0, 0.8, 2.0, 0.6, 1.0, 1.0, 1.0, 0.8, 3.0, 1.5, 3.5, 0.6,
                1.0, 1.0)
SHAPE_HP_XP = ((1.0, 2.0), (3.0, 5.0), (10.0, 20.0), (3.0, 8.0))


def _aim_tables():
    walls = np.zeros((MAP_H, MAP_W), dtype=bool)
    for x0, y0, x1, y1 in LEFT_WALLS:
        walls[y0:y1 + 1, x0:x1 + 1] = True
        walls[y0:y1 + 1, MAP_W - 1 - x1:MAP_W - x0] = True
    tower_at = np.full((MAP_H, MAP_W), -1, np.int64)
    for k, (cx, cy) in enumerate(TOWER_CORNERS):
        tower_at[cy:cy + 2, cx:cx + 2] = k
    return walls, tower_at


AIM_WALLS, AIM_TOWER_AT = _aim_tables()


class AimView:
    """Lê uma observação e responde o que cada mira acerta."""

    def __init__(self, obs: np.ndarray):
        sc = obs[N_SPATIAL:N_CHANNELS, 0, 0]
        self.obs = obs
        self.cls = int(np.clip(round(float(sc[5]) * 14) - 1, 0, 13))
        self.level = int(round(float(sc[1]) * 15))
        self.x = int(round(float(sc[8]) * (MAP_W - 1)))
        self.y = int(round(float(sc[9]) * (MAP_H - 1)))
        self.owner = [int(round(float(v))) for v in sc[10:13]]
        self.reach = 8 + 2 * int(round(float(sc[24]) * 5)) \
            + RANGE_BONUS[self.cls]
        self.damage = (1.0 + 0.5 * int(round(float(sc[22]) * 5))) \
            * CLASS_DAMAGE[self.cls]

    def shape_rate(self, x: int, y: int) -> float:
        """XP por tiro da forma nessa casa (0 se não há): XP dividido pelo
        número de tiros para destruí-la com o dano atual."""
        if self.window(2, x, y) > 0:
            hp, xp = SHAPE_HP_XP[3]
        else:
            kind = int(round(self.window(1, x, y) * 3)) - 1
            if kind < 0:
                return 0.0
            hp, xp = SHAPE_HP_XP[min(kind, 2)]
        return xp / max(1.0, float(np.ceil(hp / self.damage - 1e-6)))

    def window(self, channel: int, x: int, y: int) -> float:
        wx, wy = x - self.x + VIEW_SIZE // 2, y - self.y + VIEW_SIZE // 2
        if 0 <= wx < VIEW_SIZE and 0 <= wy < VIEW_SIZE:
            return float(self.obs[channel, wy, wx])
        return 0.0

    def free(self, x: int, y: int) -> bool:
        if not (0 <= x < MAP_W and 0 <= y < MAP_H) or AIM_WALLS[y, x] \
                or AIM_TOWER_AT[y, x] >= 0:
            return False
        return not any(self.window(c, x, y) > 0 for c in (1, 2, 3, 4))

    def after_move(self, move: int):
        """Casa de onde o tiro sai (o tanque anda antes de atirar)."""
        x, y = self.x, self.y
        if move:
            dx, dy = DIRS[move]
            for _ in range(2 if self.cls == FAST_CLASS else 1):
                if not self.free(x + dx, y + dy):
                    break
                x, y = x + dx, y + dy
        return x, y

    def hits(self, pos, aim: int):
        """(torre que não é nossa, distância do tanque inimigo ou 0, XP por
        tiro da melhor forma) que essa mira acerta a partir de `pos`."""
        tower, tank, shape = False, 0, 0.0
        for r, lateral in BARRELS[self.cls]:
            d = (aim - 1 + r) % 8 + 1
            dx, dy = DIRS[d]
            x, y = pos
            if lateral:
                px, py = DIRS[(d + 1) % 8 + 1]
                lx, ly = x + lateral * px, y + lateral * py
                if 0 <= lx < MAP_W and 0 <= ly < MAP_H \
                        and not AIM_WALLS[ly, lx] and AIM_TOWER_AT[ly, lx] < 0:
                    x, y = lx, ly
            for k in range(1, self.reach + 1):
                x, y = x + dx, y + dy
                if not (0 <= x < MAP_W and 0 <= y < MAP_H) or AIM_WALLS[y, x]:
                    break
                j = AIM_TOWER_AT[y, x]
                if j >= 0:
                    if self.owner[j] != 1:
                        tower = True
                        break
                    continue            # o tiro atravessa a nossa torre
                rate = self.shape_rate(x, y)
                if rate > 0:
                    shape = max(shape, rate)
                    if self.cls != PIERCE_CLASS:
                        break
                    continue
                if self.window(4, x, y) > 0:
                    tank = k if not tank else min(tank, k)
                    break
        return tower, tank, shape


    def tower_shots(self, pos, aim: int):
        """`[(torre, distância em casas)]` dos canos cuja bala para numa
        torre que não é nossa (mesma varredura de `hits`)."""
        out = []
        for r, _ in BARRELS[self.cls]:
            dx, dy = DIRS[(aim - 1 + r) % 8 + 1]
            x, y = pos
            for k in range(1, self.reach + 1):
                x, y = x + dx, y + dy
                if not (0 <= x < MAP_W and 0 <= y < MAP_H) or AIM_WALLS[y, x]:
                    break
                j = AIM_TOWER_AT[y, x]
                if j >= 0:
                    if self.owner[j] != 1:
                        out.append((int(j), k))
                        break
                    continue
                if self.shape_rate(x, y) > 0:
                    if self.cls != PIERCE_CLASS:
                        break
                    continue
                if self.window(4, x, y) > 0:
                    break
        return out

    def own_shots(self, pos, aim: int, doomed):
        """`[(torre, distância)]` dos canos cuja bala chega a uma torre
        nossa de `doomed` (as outras torres nossas ela atravessa)."""
        out = []
        for r, _ in BARRELS[self.cls]:
            dx, dy = DIRS[(aim - 1 + r) % 8 + 1]
            x, y = pos
            for k in range(1, self.reach + 1):
                x, y = x + dx, y + dy
                if not (0 <= x < MAP_W and 0 <= y < MAP_H) or AIM_WALLS[y, x]:
                    break
                j = AIM_TOWER_AT[y, x]
                if j >= 0:
                    if self.owner[j] == 1 and int(j) in doomed:
                        out.append((int(j), k))
                        break
                    if self.owner[j] != 1:
                        break
                    continue
                if self.shape_rate(x, y) > 0:
                    if self.cls != PIERCE_CLASS:
                        break
                    continue
                if self.window(4, x, y) > 0:
                    break
        return out


class Agent:
    """Carrega `policy.pt` e joga uma partida."""

    on_policy = True

    def __init__(self, weights_path: str = "checkpoints/policy.pt",
                 device: str = "cpu"):
        torch.set_num_threads(1)
        self.device = torch.device(device)
        self.weights_path = str(weights_path)
        payload = torch.load(self.weights_path, map_location=self.device,
                             weights_only=True)
        if isinstance(payload, dict) and "model" in payload:
            state = payload["model"]
            arch = payload.get("arch")
            play = payload.get("play") or {}
        else:
            state, arch, play = payload, None, {}
        # `members`: conjunto de redes (mesma arquitetura) cujas
        # log-probabilidades são somadas antes do argmax.
        members = payload.get("members") if isinstance(payload, dict) \
            else None
        self.nets = []
        for weights in (members or [state]):
            net = build_net(arch).to(self.device)
            net.load_state_dict(weights)
            net.eval()
            self.nets.append(net)
        self.net = self.nets[0]
        # Peso de cada membro do conjunto (padrão: todos iguais). A soma é
        # normalizada, então os logits ficam na escala de uma rede só.
        weights = payload.get("member_weights") \
            if isinstance(payload, dict) else None
        if not weights or len(weights) != len(self.nets):
            weights = [1.0] * len(self.nets)
        total = float(sum(weights)) or 1.0
        self.member_w = [float(w) / total for w in weights]
        # Modo de jogo: amostra com temperatura (0 = argmax).
        self.temperature = float(play.get("temperature", 1.0))
        # Esquiva: peso (em logits) de cada tiro inimigo que cruza a casa
        # de destino do movimento. 0 desliga.
        self.dodge = float(play.get("dodge", 0.0))
        # Regra de mira (só no modo argmax). `aim_tower`: troca a mira para
        # acertar uma torre que não é nossa. `aim_hunt`: se o tiro não iria
        # em torre nem em tanque e há tanque inimigo na linha, atira nele.
        # `aim_step`: sem linha para torre na casa de destino, aceita outro
        # movimento cujo melhor logit fique a até `aim_step` do escolhido e
        # que dê linha.
        self.aim_tower = int(play.get("aim_tower", 0))
        self.aim_hunt = int(play.get("aim_hunt", 0))
        self.aim_step = float(play.get("aim_step", 0.0))
        # `aim_farm`: abaixo do nível 15, tiro que não acertaria nada vira
        # tiro numa forma que esteja na linha (desligada no agente final:
        # empatou com ele em 1200 partidas diretas).
        self.aim_farm = int(play.get("aim_farm", 0))
        # `mem` = 0 apaga a memória do time de uma rede treinada com ela
        # (só para medir quanto a rede usa a memória).
        self.mem = int(bool(int(play.get("mem", 1))
                            and getattr(self.net, "mem", 0)))
        # `hold_early`: reserva antecipada da 3ª torre. Com 1 torre nossa
        # e as outras duas neutras, os tanques batem nas duas ao mesmo
        # tempo; quando a segunda cai, um tiro já no ar pode derrubar a
        # terceira e encerrar a partida cedo. Quando a neutra mais gasta
        # chega a `hold_early` de vida ou menos, os tiros na outra ficam
        # proibidos (mesma tabela da regra da 3ª torre). 0 desliga.
        self.hold_early = float(play.get("hold_early", 0.0))
        # Dois complementos da regra da 3ª torre, para não completar as 3
        # torres antes de `hold_until` quando estamos na frente por pelo
        # menos N pontos (valor da opção; negativo desliga):
        # `hold_keep`: com 1 torre nossa, 1 do adversário e 1 neutra, não
        # atira na neutra (retomamos a nossa e voltamos a "2 + neutra").
        # `hold_defer`: com 2 nossas e 1 do adversário, não atira na dele
        # (retomá-la encerraria a partida 100 passos depois).
        # `hold_first`: 1 + índice da torre reservada desde o começo (0
        # desliga): enquanto ela for neutra e o adversário não tiver torre,
        # ninguém atira nela, e as duas primeiras capturas são as outras.
        self.hold_first = int(play.get("hold_first", 0))
        # As duas só valem contra adversário fraco: o que somou no máximo
        # `hold_weak` pontos de torre até ali (contados pela observação,
        # sem os pontos da torre que estamos deixando com ele). Contra quem
        # disputa as torres, abrir mão de uma custa caro. Também exigem
        # que o time não tenha perdido tanques: no máximo `hold_deaths`
        # passos de tanque morto (o Agent não é chamado para tanque morto,
        # então conta as observações que faltam em cada passo).
        self.hold_keep = float(play.get("hold_keep", -1.0))
        self.hold_defer = float(play.get("hold_defer", -1.0))
        self.hold_weak = float(play.get("hold_weak", 60.0))
        self.hold_deaths = float(play.get("hold_deaths", 0.0))
        self._foe_points, self._foe_time, self._deferring = 0.0, -1.0, False
        self._dead_steps, self._seen_now = 0.0, 0
        self.tower_hp = [TOWER_FULL_HP] * 3
        self._last_time = -1.0
        # `claim`: os 3 tanques do time decidem em sequência dentro do mesmo
        # passo. Dois que escolhem a mesma casa de destino colidem: o jogo
        # move um e o outro fica parado (e atira da casa errada). Cada
        # tanque passa a descontar `claim` (em logits) dos movimentos que
        # terminam numa casa já escolhida por um companheiro neste passo.
        # 0 desliga.
        self.claim = float(play.get("claim", 0.0))
        self._claim_time, self._claims = None, set()
        # `spare`: o agente sabe os tiros que os três tanques já deram em
        # cada torre e quando chegam (a bala anda 2 casas por passo). Se o
        # dano a caminho já derruba a torre, ela vai virar nossa antes de um
        # tiro novo chegar, e esse tiro a atravessaria sem efeito. A regra
        # de mira passa a tratar essa torre como nossa (mira outra torre ou
        # um tanque). O valor é a folga, em pontos de vida, exigida além da
        # vida da torre; negativo desliga.
        self.spare = float(play.get("spare", -1.0))
        self._pend, self._condemned = [], ()
        self._tw_hp, self._tw_owner = [TOWER_FULL_HP] * 3, [0] * 3
        self._tw_now = -1
        # `prefire`: tiro antecipado na torre nossa que está caindo. A bala
        # atravessa a torre enquanto ela é nossa; se chegar depois da troca
        # de dono, já tira vida da torre do adversário. Quando a vida vista
        # da torre nossa é no máximo `prefire` × passos de voo da bala
        # (distância / 2), a regra de mira trata a torre como alvo (depois
        # das torres que não são nossas, antes dos tanques). 0 desliga.
        self.prefire = float(play.get("prefire", 0.0))
        # `focus`: concentração de fogo. Quando o tanque pode acertar mais
        # de uma torre que não é nossa, atira na que está mais perto de
        # cair (vida estimada menos o dano nosso no ar), se a diferença
        # para a torre que a rede escolheu for de pelo menos `focus` pontos
        # de vida. Usa o mesmo acompanhamento das torres da `spare`. 0
        # desliga.
        self.focus = float(play.get("focus", 0.0))
        # `idle`: tiro ocioso. Quando o tiro escolhido não acertaria torre
        # nem tanque (e forma só rende XP abaixo do nível 15), atira através
        # de uma torre nossa que esteja em linha: se ela cair antes de a
        # bala chegar, a bala já tira vida da torre do adversário; se não
        # cair, nada se perde. Entre as torres em linha, prefere a de menor
        # vida vista por passo de voo. 0 desliga.
        self.idle = int(play.get("idle", 0))
        # `burst`: o segundo tiro da rajada do Caçador sai um passo depois
        # do primeiro, na mesma direção, da casa em que o tanque estiver.
        # Se o tanque anda para fora da linha, o tiro erra a torre. No
        # passo do segundo tiro, quando o movimento escolhido tira a torre
        # da linha, o agente troca por outro (ou fica parado) que a
        # mantenha e cujo melhor logit fique a até `burst` do escolhido.
        # 0 desliga.
        self.burst = float(play.get("burst", 0.0))
        self._burst, self._burst_dir = {}, 0
        self._own_hist, self._doom = [[], [], []], {}
        self.tracker = BulletTracker(mem=self.mem)
        self._generator = torch.Generator(device="cpu")
        self._generator.manual_seed(0)

    def configure(self, mode: str) -> None:
        """`greedy`, `sample` ou `T=<temperatura>` (para avaliação)."""
        if mode == "greedy":
            self.temperature = 0.0
        elif mode == "sample":
            self.temperature = 1.0
        elif mode.startswith("T="):
            self.temperature = float(mode[2:])
        else:
            raise ValueError(mode)

    def reset(self, seed: int | None = None) -> None:
        self.tracker.reset()
        self.tower_hp = [TOWER_FULL_HP] * 3
        self._last_time = -1.0
        self._foe_points, self._foe_time, self._deferring = 0.0, -1.0, False
        self._dead_steps, self._seen_now = 0.0, 0
        self._claim_time, self._claims = None, set()
        self._pend, self._condemned = [], ()
        self._tw_hp, self._tw_owner = [TOWER_FULL_HP] * 3, [0] * 3
        self._tw_now = -1
        self._own_hist, self._doom = [[], [], []], {}
        self._burst, self._burst_dir = {}, 0
        if seed is not None:
            self._generator.manual_seed(int(seed) % (2 ** 31))

    def _aim(self, obs: np.ndarray, logits: torch.Tensor, action: int) -> int:
        """Troca a mira (e, com `aim_step`, o movimento) da ação escolhida.
        Nunca escolhe uma ação proibida pela regra da 3ª torre (−1e4)."""
        move, shoot = divmod(action, 9)
        view = AimView(obs)
        self.prefire_last = False
        if not BARRELS[view.cls]:
            return action
        for k in getattr(self, "_condemned", ()):
            view.owner[k] = 1       # vai cair antes de um tiro novo chegar
        table = logits.view(9, 9)
        pos = view.after_move(move)
        self._burst_dir = 0
        if self.burst > 0 and view.cls == BURST_CLASS \
                and float(obs[N_SPATIAL + 2, 0, 0]) < 0.5:
            now = int(round(float(obs[N_SPATIAL + 6, 0, 0]) * 800.0))
            entry = self._burst.get((view.x, view.y))
            if entry and entry[0] == now - 1:
                # 2º tiro da rajada: sai nesta direção neste passo
                self._burst_dir = aim = entry[1]
                if view.hits(pos, aim)[0]:
                    return action
                floor = float(table[move].max()) - self.burst
                best = None
                for m in range(9):
                    top = float(table[m].max())
                    if m == move or top < floor or top <= -9000.0 \
                            or (best and top <= best[0]):
                        continue
                    if view.hits(view.after_move(m), aim)[0]:
                        best = (top, m)
                if best:
                    return best[1] * 9 + int(table[best[1]].argmax())
        cur = view.hits(pos, shoot) if shoot else (False, 0, False)
        left = None
        if self.focus > 0 and self.aim_tower:
            # vida que falta em cada torre ao alcance de cada mira permitida
            flying = [0.0, 0.0, 0.0]
            for _, k, dmg in self._pend:
                flying[k] += dmg
            left = {}
            for aim in range(1, 9):
                if float(table[move, aim]) <= -9000.0:
                    continue
                shots = view.tower_shots(pos, aim)
                if shots:
                    left[aim] = min(self._tw_hp[k] - flying[k]
                                    for k, _ in shots)
            if cur[0] and shoot in left:
                best = min(left, key=lambda a: (left[a],
                                                -float(table[move, a])))
                if left[best] <= left[shoot] - self.focus + 1e-6:
                    return move * 9 + best
        if cur[0]:
            return action
        opts = {aim: view.hits(pos, aim) for aim in range(1, 9)
                if float(table[move, aim]) > -9000.0}
        if self.aim_tower:
            towers = [a for a, h in opts.items() if h[0]]
            if towers:
                if left:
                    low = min(left.get(a, 1e9) for a in towers)
                    towers = [a for a in towers
                              if left.get(a, 1e9) < low + self.focus]
                return move * 9 + max(towers,
                                      key=lambda a: float(table[move, a]))
            doom = getattr(self, "_doom", None) if self.prefire > 0 else None
            if doom:
                early = [a for a in opts if any(
                    doom[k] <= self.prefire * ((dist + 1) // 2) + 1e-6
                    for k, dist in view.own_shots(pos, a, doom))]
                if early:
                    self.prefire_last = True        # diagnóstico
                    return move * 9 + max(
                        early, key=lambda a: float(table[move, a]))
            if self.aim_step > 0 and any(o != 1 for o in view.owner):
                floor = float(table[move].max()) - self.aim_step
                best = None
                for m in range(9):
                    top = float(table[m].max())
                    if m == move or top < floor or (best and top <= best[0]):
                        continue
                    alt = view.after_move(m)
                    if alt == pos:
                        continue
                    aims = [a for a in range(1, 9)
                            if float(table[m, a]) > -9000.0
                            and view.hits(alt, a)[0]]
                    if aims:
                        best = (top, m, max(
                            aims, key=lambda a: float(table[m, a])))
                if best:
                    return best[1] * 9 + best[2]
        farming = cur[2] and view.level < 15     # XP das formas ainda vale
        if self.aim_hunt and not cur[1] and not farming:
            tanks = [a for a, h in opts.items() if h[1]]
            if tanks:
                return move * 9 + min(tanks, key=lambda a: (
                    opts[a][1], -float(table[move, a])))
        if self.aim_farm and view.level < 15 and not any(cur):
            # Abaixo do nível 15, tiro que não acertaria nada (ou tiro
            # nenhum) vira tiro na forma da linha que rende mais XP por tiro.
            shapes = [a for a, h in opts.items() if h[2]]
            if shapes:
                return move * 9 + max(shapes, key=lambda a: (
                    opts[a][2], float(table[move, a])))
        if self.idle and not cur[1] and not farming:
            own = [k for k in range(3) if view.owner[k] == 1]
            seen = getattr(self, "_doom", None) or {}
            best = None
            for a in (opts if own else ()):
                for k, dist in view.own_shots(pos, a, own):
                    key = (seen.get(k, TOWER_FULL_HP) / ((dist + 1) // 2),
                           -float(table[move, a]))
                    if best is None or key < best[0]:
                        best = (key, a)
            if best is not None:
                return move * 9 + best[1]
        return action

    def _towers_update(self, obs: np.ndarray) -> None:
        """Vida estimada de cada torre e as torres já derrubadas pelo dano
        nosso que ainda está no ar (`self._condemned`)."""
        sc = obs[N_SPATIAL:N_CHANNELS, 0, 0]
        now = int(round(float(sc[6]) * 800.0))
        owner = [int(round(float(v))) for v in sc[10:13]]
        if now < self._tw_now:                  # partida nova sem reset()
            self._pend = []
            self._tw_hp, self._tw_owner = [TOWER_FULL_HP] * 3, [0] * 3
        if now != self._tw_now:
            keep = []
            for land, k, dmg in self._pend:
                if land <= now:                 # já chegou: está na vida
                    self._tw_hp[k] -= dmg
                else:
                    keep.append((land, k, dmg))
            self._pend = keep
            self._tw_now = now
        px = int(round(float(sc[8]) * (MAP_W - 1)))
        py = int(round(float(sc[9]) * (MAP_H - 1)))
        half = VIEW_SIZE // 2
        cond = []
        for k, (cx, cy) in enumerate(TOWER_CORNERS):
            if owner[k] != self._tw_owner[k]:   # trocou de dono: vida cheia
                self._tw_owner[k] = owner[k]
                self._tw_hp[k] = TOWER_FULL_HP
                self._pend = [p for p in self._pend if p[1] != k]
            if owner[k] == 1:
                continue
            wx, wy = cx - px + half, cy - py + half
            if 0 <= wx < VIEW_SIZE and 0 <= wy < VIEW_SIZE:
                seen = float(obs[8 if owner[k] < 0 else 9, wy, wx]) \
                    * TOWER_FULL_HP
                if seen > 0:
                    self._tw_hp[k] = seen
            flying = sum(d for _, j, d in self._pend if j == k)
            if self.spare >= 0 and flying > 0 \
                    and flying >= self._tw_hp[k] + self.spare - 1e-6:
                cond.append(k)
        self._condemned = tuple(cond)

    def _own_update(self, obs: np.ndarray) -> None:
        """Última vida vista de cada torre nossa (`self._doom`, só leituras
        deste passo ou do anterior)."""
        sc = obs[N_SPATIAL:N_CHANNELS, 0, 0]
        now = int(round(float(sc[6]) * 800.0))
        owner = [int(round(float(v))) for v in sc[10:13]]
        px = int(round(float(sc[8]) * (MAP_W - 1)))
        py = int(round(float(sc[9]) * (MAP_H - 1)))
        half = VIEW_SIZE // 2
        doom = {}
        for k, (cx, cy) in enumerate(TOWER_CORNERS):
            hist = self._own_hist[k]
            if owner[k] != 1 or (hist and hist[-1][0] > now):
                hist.clear()
            if owner[k] != 1:
                continue
            wx, wy = cx - px + half, cy - py + half
            if 0 <= wx < VIEW_SIZE and 0 <= wy < VIEW_SIZE:
                seen = float(obs[7, wy, wx]) * TOWER_FULL_HP
                if seen > 0:
                    hist[:] = [(now, seen)]
            if hist and hist[-1][0] >= now - 1:
                doom[k] = hist[-1][1]
        self._doom = doom

    def _towers_fire(self, obs: np.ndarray, action: int) -> None:
        """Registra as balas deste tiro que vão parar numa torre."""
        move, shoot = divmod(int(action), 9)
        if not shoot or float(obs[N_SPATIAL + 2, 0, 0]) < 0.5:
            return
        view = AimView(obs)
        if not BARRELS[view.cls]:
            return
        for k, dist in view.tower_shots(view.after_move(move), shoot):
            self._pend.append((self._tw_now + (dist + 1) // 2, k,
                               view.damage))

    def _burst_note(self, obs: np.ndarray, action: int) -> None:
        """Guarda a direção da rajada que começa neste passo (pela casa
        em que o Caçador vai estar no próximo) e conta, para a `spare`,
        o segundo tiro da rajada em andamento."""
        view = AimView(obs)
        if view.cls != BURST_CLASS:
            return
        now = int(round(float(obs[N_SPATIAL + 6, 0, 0]) * 800.0))
        move, shoot = divmod(int(action), 9)
        self._burst = {k: v for k, v in self._burst.items()
                       if now - 1 <= v[0] <= now}
        dest = view.after_move(move)
        if self._burst_dir:
            if self.spare >= 0 or self.focus > 0:
                for k in getattr(self, "_condemned", ()):
                    view.owner[k] = 1
                for k, dist in view.tower_shots(dest, self._burst_dir):
                    self._pend.append((self._tw_now + (dist + 1) // 2, k,
                                       view.damage))
        elif shoot and float(obs[N_SPATIAL + 2, 0, 0]) >= 0.5:
            for pos in ((view.x, view.y), dest):
                self._burst[pos] = (now, shoot)
        self._burst_dir = 0

    def _claims_mask(self, obs: np.ndarray, logits: torch.Tensor):
        """Desconta os movimentos para casas já escolhidas neste passo por
        um companheiro que decidiu antes."""
        now = float(obs[N_SPATIAL + 6, 0, 0])
        if self._claim_time is None or abs(now - self._claim_time) > 1e-7:
            self._claim_time, self._claims = now, set()
        if not self._claims:
            return logits
        view = AimView(obs)
        here = (view.x, view.y)
        out = None
        for move in range(1, 9):
            dest = view.after_move(move)
            if dest != here and dest in self._claims:
                if out is None:
                    out = logits.clone()
                out[move * 9:move * 9 + 9] -= self.claim
        return logits if out is None else out

    def _claims_add(self, obs: np.ndarray, action: int) -> None:
        self._claims.add(AimView(obs).after_move(int(action) // 9))

    def _hold_early(self, obs: np.ndarray, logits: torch.Tensor):
        """Proíbe (−1e4) as ações que atingem a torre neutra reservada."""
        sc = obs[N_SPATIAL:N_CHANNELS, 0, 0]
        now = float(sc[6])
        if now < self._last_time - 1e-6:        # partida nova sem reset()
            self.tower_hp = [TOWER_FULL_HP] * 3
        self._last_time = now
        owner = [int(round(float(v))) for v in sc[10:13]]
        px = int(round(float(sc[8]) * (MAP_W - 1)))
        py = int(round(float(sc[9]) * (MAP_H - 1)))
        half = VIEW_SIZE // 2
        for k, (cx, cy) in enumerate(TOWER_CORNERS):
            if owner[k] != 0:
                self.tower_hp[k] = TOWER_FULL_HP    # capturada: vida cheia
                continue
            wx, wy = cx - px + half, cy - py + half
            if 0 <= wx < VIEW_SIZE and 0 <= wy < VIEW_SIZE:
                seen = float(obs[9, wy, wx]) * TOWER_FULL_HP
                if seen > 0:
                    self.tower_hp[k] = seen
        net = self.net
        if float(sc[7]) < 0 or now * 800.0 >= net.hold_until - 0.5:
            return logits
        first = self.hold_first - 1
        if 0 <= first < 3 and owner[first] == 0 and owner.count(-1) == 0:
            b = first                           # reserva fixa
        elif owner.count(1) != 1 or owner.count(0) != 2:
            return logits
        else:
            a, b = [k for k in range(3) if owner[k] == 0]
            if self.tower_hp[b] < self.tower_hp[a]:
                a, b = b, a                     # a = mais gasta, b = reserva
            if self.tower_hp[a] > self.hold_early:
                return logits
        cls = min(14, max(1, int(round(float(sc[5]) * 14)))) - 1
        row = ((cls * 3 + b) * MAP_H + py) * MAP_W + px
        return logits.masked_fill(net.hold_table[row].cpu(), -1e4)

    def _hold_more(self, obs: np.ndarray, logits: torch.Tensor):
        """`hold_keep` e `hold_defer`: proíbe (−1e4) os tiros na torre que
        completaria as 3 antes de `hold_until`."""
        sc = obs[N_SPATIAL:N_CHANNELS, 0, 0]
        net = self.net
        now = float(sc[6])
        owner = [int(round(float(v))) for v in sc[10:13]]
        mine, theirs = owner.count(1), owner.count(-1)
        # Pontos de torre do adversário, um passo por vez (o mesmo Agent
        # atende os 3 tanques: conta só na primeira observação do passo).
        if now < self._foe_time - 1e-7:         # partida nova sem reset()
            self._foe_points, self._deferring = 0.0, False
            self._dead_steps, self._seen_now, self._foe_time = 0.0, 0, -1.0
        steps = round((now - self._foe_time) * 800.0) \
            if self._foe_time >= 0 else 1
        if steps > 0:
            if not self._deferring:
                self._foe_points += theirs * steps
            if self._foe_time >= 0:
                # tanques que não apareceram no passo anterior + passos
                # inteiros sem nenhum tanque nosso
                self._dead_steps += max(0, 3 - self._seen_now) \
                    + 3 * (steps - 1)
            self._foe_time, self._seen_now = now, 0
        self._seen_now += 1
        self._deferring = False
        if now * 800.0 >= net.hold_until - 0.5 \
                or self._foe_points > self.hold_weak \
                or self._dead_steps > self.hold_deaths:
            return logits
        lead = float(sc[7])                 # tanh(diferença de placar / 200)
        if self.hold_keep >= 0 and mine == 1 and theirs == 1 \
                and lead >= math.tanh(self.hold_keep / 200.0):
            k = owner.index(0)
        elif self.hold_defer >= 0 and mine == 2 and theirs == 1 \
                and lead >= math.tanh(self.hold_defer / 200.0):
            k = owner.index(-1)
            self._deferring = True
        else:
            return logits
        px = min(MAP_W - 1, max(0, int(round(float(sc[8]) * (MAP_W - 1)))))
        py = min(MAP_H - 1, max(0, int(round(float(sc[9]) * (MAP_H - 1)))))
        cls = min(14, max(1, int(round(float(sc[5]) * 14)))) - 1
        row = ((cls * 3 + k) * MAP_H + py) * MAP_W + px
        return logits.masked_fill(net.hold_table[row].cpu(), -1e4)

    def _dodge_cost(self, obs: np.ndarray):
        """Penalidade `(81,)` das ações cujo movimento entra num tiro."""
        try:
            cost = self.tracker.update(obs)
        except Exception:
            self.tracker.reset()
            return None
        if cost is None or cost.max() <= cost.min():
            return None
        # Limitado para nunca passar por cima da máscara da 3ª torre (1e4).
        cost = np.minimum(cost - cost.min(), 5.0) * min(self.dodge, 1000.0)
        return torch.from_numpy(np.repeat(cost, 9))

    def _logits(self, obs: torch.Tensor) -> torch.Tensor:
        if len(self.nets) == 1:
            return self.net(obs)
        spatial, scalars = split_obs(obs)
        prep = self.net.prepare(spatial, scalars)
        total = None
        for net, w in zip(self.nets, self.member_w):
            logits = net.finish(net.pi(net.trunk(*prep)), scalars)
            logp = w * torch.log_softmax(logits.float(), dim=-1)
            total = logp if total is None else total + logp
        return total

    def scores(self, obs: np.ndarray) -> torch.Tensor:
        """Logits `(81,)` já com a esquiva e a regra da 3ª torre."""
        if self.net.aug:    # a esquiva é aplicada dentro da rede
            if not self.mem:
                self.tracker.memory = None
            x = augment(obs, self.tracker)
        else:
            x = obs
        self.obs_last = x       # diagnóstico (scripts/mem_check.py)
        x = torch.as_tensor(x, device=self.device).unsqueeze(0)
        logits = self._logits(x).squeeze(0).float().cpu()
        if self.dodge > 0 and not self.net.aug:
            cost = self._dodge_cost(obs)
            if cost is not None:
                logits = logits - cost
        self.scores_last = logits
        return logits

    @torch.no_grad()
    def act(self, obs: np.ndarray, greedy: bool | None = None) -> int:
        try:
            obs = np.asarray(obs, dtype=np.float32)
            logits = self.scores(obs)
            if self.hold_early > 0 and self.net.hold_until > 0:
                try:
                    logits = self._hold_early(obs, logits)
                except Exception:
                    pass
            if (self.hold_keep >= 0 or self.hold_defer >= 0) \
                    and self.net.hold_until > 0:
                try:
                    logits = self._hold_more(obs, logits)
                except Exception:
                    pass
            if self.spare >= 0 or self.focus > 0:
                try:
                    self._towers_update(obs)
                except Exception:
                    self._condemned = ()
            if self.prefire > 0 or self.idle:
                try:
                    self._own_update(obs)
                except Exception:
                    self._doom = {}
            if self.temperature <= 1e-6:
                if self.claim > 0:
                    try:
                        logits = self._claims_mask(obs, logits)
                    except Exception:
                        pass
                action = int(logits.argmax(dim=-1).item())
                if self.aim_tower or self.aim_hunt or self.aim_farm:
                    try:
                        action = self._aim(obs, logits, action)
                    except Exception:
                        pass
                if self.claim > 0:
                    try:
                        self._claims_add(obs, action)
                    except Exception:
                        pass
                if self.spare >= 0 or self.focus > 0:
                    try:
                        self._towers_fire(obs, action)
                    except Exception:
                        pass
                if self.burst > 0:
                    try:
                        self._burst_note(obs, action)
                    except Exception:
                        self._burst, self._burst_dir = {}, 0
                self.last_action = min(N_ACTIONS - 1, max(0, int(action)))
                return self.last_action
            probs = torch.softmax(logits / self.temperature, dim=-1)
            action = torch.multinomial(probs, num_samples=1,
                                       generator=self._generator)
            self.last_action = min(N_ACTIONS - 1, max(0, int(action.item())))
            return self.last_action
        except Exception:
            # Nunca derruba a partida: na dúvida, fica parado sem atirar.
            self.last_action = 0
            return 0
