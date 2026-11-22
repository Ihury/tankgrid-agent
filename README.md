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

Detalhes, resultados e comandos em [RELATORIO.md](RELATORIO.md); gráficos,
vídeos e decisões no painel ([`dashboard/index.html`](dashboard/index.html),
dados gerados por `python -m lab.dashboard`). Em resumo:

1. **Professor programado** (`lab/bots.py`): bot de regras com acesso ao
   estado do jogo, usado só no treino.
2. **Imitação (DAgger)**: o aluno joga, o professor rotula cada estado
   visitado com a nota de cada movimento (rótulos suaves).
3. **PPO em liga**: PPO + GAE com crítico centralizado, contra si mesmo,
   contra versões passadas (PFSP) e contra bots programados.
4. **Conjunto + destilação** (`lab/distill.py`): cinco redes de ramos
   diferentes do treino votam; uma rede só aprende a imitar o conjunto.
5. **Ciclo de população** (`lab/evolve.py`): variações → conjunto →
   destilação, aceitando a rede nova só se vencer a anterior. As rodadas
   2 e 6 foram aceitas; a 6 gerou a rede final.
6. **Esquiva de tiros** (`BulletTracker` em `agent.py`, sem treino): a
   observação não informa a direção dos tiros; o agente guarda os tiros do
   passo anterior, deduz a direção e evita as casas que eles vão cruzar.
   Na rede final essa direção também é entrada da rede, junto com os
   atributos da classe de cada inimigo.
7. **Mira e reposicionamento** (`AimView` e `Agent._aim` em `agent.py`,
   sem treino): se a mira escolhida pela rede não pega uma torre que não é
   nossa e outra pega, troca a mira; se nenhuma pega, aceita um movimento
   vizinho que dê linha. Saiu de uma análise de 800 partidas
   (`scripts/analyze_game.py`).

```bash
# medir o agente final pelo adaptador oficial do torneio (200 partidas)
python scripts/vs_teams.py 200 nos heuristic nos script:teacher

# medir só a rede, sem a regra de mira (200 partidas em lote na GPU)
python -m lab.fastarena 200 ckpt:checkpoints/policy.pt heuristic ckpt:checkpoints/policy.pt script:teacher
```
