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
    planos extras `(H, W, 6, 15, 15)` e escalares extras `(H, W, 4)`."""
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
    return planes, scal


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
                 hidden: int = 512, blocks: int = 2):
        super().__init__()
        self.width, self.hidden, self.blocks = width, hidden, blocks
        planes, scal = static_tables()
        self.register_buffer("map_planes", torch.from_numpy(planes),
                             persistent=False)
        self.register_buffer("map_scalars", torch.from_numpy(scal),
                             persistent=False)
        self.stem = nn.Conv2d(N_SPATIAL + N_EXTRA_SPATIAL, width, 3,
                              padding=1)
        self.res_a = nn.ModuleList(ResBlock(width) for _ in range(blocks))
        self.down = nn.Conv2d(width, 2 * width, 3, stride=2, padding=1)
        self.res_b = nn.ModuleList(ResBlock(2 * width)
                                   for _ in range(blocks))
        self.scalar = nn.Sequential(
            nn.Linear(N_SCALAR + N_EXTRA_SCALAR, 64), nn.ReLU())
        flat = 2 * width * 8 * 8
        self.fc = nn.Linear(flat + 64, hidden)
        self.fc2 = nn.Linear(hidden, hidden)
        self.pi = nn.Linear(hidden, n_actions)

    def features(self, spatial: torch.Tensor,
                 scalars: torch.Tensor) -> torch.Tensor:
        # Posição canônica do tanque (escalares 8 e 9 da observação).
        px = (scalars[:, 8].float() * (MAP_W - 1)).round().long().clamp(
            0, MAP_W - 1)
        py = (scalars[:, 9].float() * (MAP_H - 1)).round().long().clamp(
            0, MAP_H - 1)
        spatial = torch.cat(
            [spatial, self.map_planes[py, px].to(spatial.dtype)], dim=1)
        scalars = torch.cat(
            [scalars, self.map_scalars[py, px].to(scalars.dtype)], dim=1)
        x = self.stem(spatial)
        for block in self.res_a:
            x = block(x)
        x = self.down(F.relu(x))
        for block in self.res_b:
            x = block(x)
        x = F.relu(x).flatten(1)
        s = self.scalar(scalars)
        h = F.relu(self.fc(torch.cat([x, s], dim=1)))
        return F.relu(self.fc2(h))

    def forward_parts(self, spatial, scalars) -> torch.Tensor:
        return self.pi(self.features(spatial, scalars))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        """`obs`: (B, 41, 15, 15) → logits (B, 81)."""
        return self.forward_parts(obs[:, :N_SPATIAL],
                                  obs[:, N_SPATIAL:, 0, 0])


def build_net(arch: dict | None = None) -> PolicyNet:
    arch = arch or {}
    return PolicyNet(width=int(arch.get("width", 64)),
                     hidden=int(arch.get("hidden", 512)),
                     blocks=int(arch.get("blocks", 2)))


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
        self.net = build_net(arch).to(self.device)
        self.net.load_state_dict(state)
        self.net.eval()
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

    @torch.no_grad()
    def act(self, obs: np.ndarray, greedy: bool | None = None) -> int:
        x = torch.as_tensor(np.asarray(obs, dtype=np.float32),
                            device=self.device).unsqueeze(0)
        logits = self.net(x).squeeze(0).float().cpu()
        if self.temperature <= 1e-6:
            return int(logits.argmax(dim=-1).item())
        probs = torch.softmax(logits / self.temperature, dim=-1)
        action = torch.multinomial(probs, num_samples=1,
                                   generator=self._generator)
        return min(N_ACTIONS - 1, max(0, int(action.item())))
