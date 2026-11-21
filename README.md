# TankGrid — agente do time (GBC063 / UFU)

Agente para a arena **TankGrid** da disciplina GBC063 — Inteligência
Artificial. O pacote original do professor (motor em `tankgrid/`, `play.py`,
`submit.py`) está intacto; o que é nosso:

| Arquivo | Papel |
| --- | --- |
| [`agent.py`](agent.py) | **o agente submetido**: rede + `Agent.act(obs)` |
| [`train.py`](train.py) | linha de comando do treino (imitação e PPO) |
| [`lab/`](lab) | infraestrutura de treino e avaliação (não entra no zip) |
| [`runs/`](runs) | métricas de cada treino (`metrics.jsonl`, `gauntlet.jsonl`) |
| [`stages/`](stages) | checkpoints de estágios do treino, para rever a evolução |
| [`media/`](media) | gráficos e vídeos gerados |
| [`RELATORIO.md`](RELATORIO.md) | o que foi feito, resultados e como reproduzir |

As regras do jogo estão em [RULES.md](RULES.md) e o contrato do torneio em
[ARENA.md](ARENA.md) (o README original do professor).

## Como rodar

```bash
uv venv --python 3.13.18 .venv
uv pip install --python .venv/bin/python -r requirements.txt matplotlib imageio imageio-ffmpeg
source .venv/bin/activate
```

```bash
# assistir o agente final contra o heurístico (janela pygame)
python play.py --weights checkpoints/policy.pt

# gravar um vídeo de qualquer confronto (sem janela)
python -m lab.replay --blue ckpt:checkpoints/policy.pt --red heuristic --seed 3 --out media/demo.mp4

# medir contra uma referência (100 partidas, metade de cada lado)
python -m lab.arena ckpt:checkpoints/policy.pt heuristic 100

# validar e gerar o zip da submissão
python submit.py
```

Jogadores aceitos por `lab.arena` / `lab.replay`: `heuristic`, `random`,
`idle`, `heuristic:farm=3`, `script:teacher` (e outros de `lab/bots.py`) e
`ckpt:<arquivo.pt>` (política treinada; `@greedy` ou `@T=0.5` muda o modo
de amostragem).

## Treino

Detalhes e resultados em [RELATORIO.md](RELATORIO.md). Em resumo:

1. **Professor programado** (`lab/bots.py`): bot de regras com acesso ao
   estado do jogo, usado só no treino.
2. **Imitação (DAgger)**: o aluno joga, o professor rotula cada estado
   visitado com a nota de cada movimento (rótulos suaves).
3. **PPO em liga**: PPO + GAE com crítico centralizado, contra si mesmo,
   contra versões passadas (PFSP) e contra bots programados; a perda de
   imitação decai até zero (*kickstarting*).

```bash
python train.py --run runs/bc1 --iters 120 --teacher script:teacher \
    --c-ppo 0 --c-bc 1 --beta 0.6 --beta-final 0 --p-self 0.25 --p-past 0 \
    --width 32 --hidden 512 --lr 2e-3 --lr-final 4e-4 --minibatch 2048

python train.py --run runs/ppo1 --init runs/bc1/state.pt --iters 400 \
    --teacher script:teacher --c-bc 0.5 --c-bc-final 0 --target-kl 0.02
```
