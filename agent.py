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

Este arquivo é auto-contido: só usa torch e numpy, lê apenas o arquivo de
pesos recebido e não toca em rede, disco ou no processo do torneio.
"""
from __future__ import annotations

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
                 hidden: int = 512, blocks: int = 2, hold_until: int = 0):
        super().__init__()
        self.width, self.hidden, self.blocks = width, hidden, blocks
        self.hold_until = int(hold_until)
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
        self.stem = nn.Conv2d(N_SPATIAL + N_EXTRA_SPATIAL, width, 3,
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
        rays = torch.cat(
            [self.ray_features(spatial[:, :N_SPATIAL]),
             self.map_tower_rays[py, px].to(spatial.dtype)], dim=1)
        spatial = torch.cat(
            [spatial, self.map_planes[py, px].to(spatial.dtype)], dim=1)
        scalars = torch.cat(
            [scalars, self.map_scalars[py, px].to(scalars.dtype)], dim=1)
        return spatial, scalars, rays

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

    def forward_parts(self, spatial, scalars) -> torch.Tensor:
        logits = self.pi(self.features(spatial, scalars))
        if self.hold_until > 0:
            logits = logits.masked_fill(self.hold_mask(scalars), -1e4)
        return logits

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        """`obs`: (B, 41, 15, 15) → logits (B, 81)."""
        return self.forward_parts(obs[:, :N_SPATIAL],
                                  obs[:, N_SPATIAL:, 0, 0])


def build_net(arch: dict | None = None) -> PolicyNet:
    arch = arch or {}
    return PolicyNet(width=int(arch.get("width", 64)),
                     hidden=int(arch.get("hidden", 512)),
                     blocks=int(arch.get("blocks", 2)),
                     hold_until=int(arch.get("hold_until", 0)))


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
        # Modo de jogo: amostra com temperatura (0 = argmax).
        self.temperature = float(play.get("temperature", 1.0))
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
        if seed is not None:
            self._generator.manual_seed(int(seed) % (2 ** 31))

    def _logits(self, obs: torch.Tensor) -> torch.Tensor:
        if len(self.nets) == 1:
            return self.net(obs)
        spatial, scalars = obs[:, :N_SPATIAL], obs[:, N_SPATIAL:, 0, 0]
        prep = self.net.prepare(spatial, scalars)
        total = None
        for net in self.nets:
            logits = net.pi(net.trunk(*prep))
            if net.hold_until > 0:
                logits = logits.masked_fill(net.hold_mask(scalars), -1e4)
            logp = torch.log_softmax(logits.float(), dim=-1)
            total = logp if total is None else total + logp
        return total

    @torch.no_grad()
    def act(self, obs: np.ndarray, greedy: bool | None = None) -> int:
        try:
            x = torch.as_tensor(np.asarray(obs, dtype=np.float32),
                                device=self.device).unsqueeze(0)
            logits = self._logits(x).squeeze(0).float().cpu()
            if self.temperature <= 1e-6:
                return int(logits.argmax(dim=-1).item())
            probs = torch.softmax(logits / self.temperature, dim=-1)
            action = torch.multinomial(probs, num_samples=1,
                                       generator=self._generator)
            return min(N_ACTIONS - 1, max(0, int(action.item())))
        except Exception:
            # Nunca derruba a partida: na dúvida, fica parado sem atirar.
            return 0
