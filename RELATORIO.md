# Relatório — agente TankGrid

Estado em 21/11/2026, 17h40. O treino foi **interrompido na iteração 70 do
PPO** porque o MacBook estava numa fonte de 8 W e a bateria caiu a 5% (o
macOS reduziu o desempenho em ~3×). O candidato atual já está validado no
contrato do torneio; a continuação do treino está descrita no fim.

## O jogo, em uma frase

Quem segura mais torres por mais tempo vence; segurar as 3 por 100 passos
encerra a partida. O heurístico de referência farma até o nível 6 e só
então vai às torres, e as partidas dele acabam por volta do passo 300.

## O que foi construído

| Peça | Onde | O que faz |
| --- | --- | --- |
| Rede do agente | [`agent.py`](agent.py) | CNN residual sobre a janela 15 × 15 + três grupos de atributos calculados só da observação: campos de distância (BFS) até torres e base, "primeiro obstáculo" em cada uma das 8 linhas de tiro a partir da casa atual e das 8 vizinhas, e torres na linha de tiro além da janela. 2,9 M de parâmetros, 0,4 ms por ação em CPU. |
| Professor programado | [`lab/bots.py`](lab/bots.py) | Bot de regras com acesso ao estado (só no treino): avalia os 9 movimentos por valor do melhor tiro, perigo e objetivo. |
| Imitação (DAgger) | [`lab/learner.py`](lab/learner.py) | O aluno joga, o professor rotula cada estado com a nota dos 9 movimentos (rótulos suaves). |
| PPO em liga | [`lab/learner.py`](lab/learner.py), [`lab/worker.py`](lab/worker.py) | PPO + GAE, crítico centralizado (estado global, só no treino), recompensa de soma zero; adversários: a própria política, versões passadas (PFSP) e 8–9 bots. 240 partidas simultâneas em 10 processos. |
| Segurar a 3ª torre | [`agent.py`](agent.py) (`hold_mask`) | Máscara de ações dentro da rede; ver abaixo. |
| Avaliação | [`lab/arena.py`](lab/arena.py), [`lab/gauntlet.py`](lab/gauntlet.py), [`lab/ladder.py`](lab/ladder.py) | Partidas em paralelo, bateria fixa por snapshot, Elo. |
| Lastro | [`lab/replay.py`](lab/replay.py), [`lab/showcase.py`](lab/showcase.py), [`lab/plots.py`](lab/plots.py), [`lab/stages.py`](lab/stages.py) | Vídeos, gráficos e checkpoints de estágios. |

## Resultados medidos

Todas as partidas são metade de cada lado do mapa. "Saldo" é a média de
(nossos pontos − pontos deles).

| Confronto | Partidas | Vitórias | Saldo |
| --- | --- | --- | --- |
| heurístico `farm=1` (vai direto às torres) × heurístico padrão | 200 | 63,5% | +257 |
| professor programado × heurístico | 200 | 100% | +363 |
| imitação, iteração 120, amostrando × professor | 40 | 22,5% | −521 |
| imitação, iteração 120, argmax × professor | 40 | 57,5% | +37 |
| PPO iteração 60 × heurístico | 30 | 100% | +419 |
| PPO iteração 60 + segurar a 3ª torre × heurístico | 30 | 100% | +1218 |
| idem, temperatura 0,5 | 30 | 100% | +1370 |

Bateria fixa por snapshot (24 partidas por adversário, política amostrando;
amostra pequena, serve para ver a tendência — [gráfico](media/gauntlet.png)):

| Estágio | heurístico | professor | rush | brawler |
| --- | --- | --- | --- | --- |
| imitação it. 20 | 100% | 12% | 12% | 33% |
| imitação it. 120 | 100% | 33% | 25% | 12% |
| PPO it. 10 | 100% | 62% | 58% | 38% |
| PPO it. 60 | 100% | 67% | 71% | 67% |

Curvas do treino: [media/treino.png](media/treino.png). Vídeos:
[candidato × heurístico](media/candidato_vs_heuristico.mp4) (1570–0),
[candidato × professor](media/candidato_vs_professor.mp4) (1213–987),
[professor × heurístico](media/teacher_vs_heuristic.mp4).

### Três achados que mudaram o treino

1. **Atributos de raio.** A CNN pura aprendia devagar a mirar. Num teste
   offline (400 passos, mesmo conjunto de 209 mil amostras do professor),
   dar à rede "o que há primeiro em cada linha de tiro" baixou a perda de
   validação acima do piso de 1,82 para 1,67; subir a taxa de aprendizado
   de 7e-4 para 2e-3 já tinha baixado de 1,97 para 1,82. Tamanho da rede
   quase não importou, então ficou a menor (mais amostras por segundo).
2. **Temperatura.** A imitação com rótulos suaves deixa a política
   aleatória demais para jogar: a mesma rede passa de 22% para 57% de
   vitórias contra o professor só trocando amostragem por argmax. O PPO
   parte da política "afiada" (logits ÷ 0,5) e sem o termo de imitação, que
   empurrava a entropia de volta para cima.
3. **Saldo de placar.** Vencer cedo por torres rende ~+375; o desempate do
   torneio é o saldo. Com 2 torres nossas, nenhuma do adversário e placar à
   frente, o agente não atira na torre que falta até o passo 700 (depois
   disso a captura não encerra o jogo antes do tempo). Nos bots
   programados a regra levou o saldo contra o heurístico de +375 para +884
   sem mudar o resultado contra adversários do mesmo nível (51% × 53%, 100
   partidas cada, dentro do ruído); na rede, de +419 para +1218. A máscara
   foi conferida no motor: em 6000 testes aleatórios com todas as classes,
   nenhuma ação permitida feriu a torre.

## Candidato atual

`stages/05_candidato_segura_torre.pt` (= `checkpoints/policy.pt`): imitação
(120 iterações, 14,0 M amostras) + PPO (70 iterações, 8,8 M amostras), com
segurar a 3ª torre ligado e temperatura 0,5. Passa no teste de fumaça do
`submit.py` (versões, carga dos pesos, ações válidas).

O que **não** foi medido ainda: o candidato com temperatura 0,5 contra os
bots programados (só contra o heurístico), a escada de Elo entre estágios e
qualquer comparação com agentes de outros times.

## Para continuar

Com o MacBook numa fonte adequada (o treino usa ~10 processos + GPU):

```bash
# estágio 2: continua o PPO já com "segurar a 3ª torre" no treino
python train.py --run runs/ppo2 --init runs/ppo1/state.pt --hold-until 700 \
    --iters 600 --worker-device mps --lr 2e-4 --lr-final 8e-5 \
    --ent 0.003 --ent-final 0.001 --target-kl 0.02 \
    --extra-ckpts "runs/ppo1/snapshots/*.pt,runs/bc1/snapshots/iter_00120.pt" \
    --bots "heuristic,heuristic:farm=3,random,script:teacher,script:rush,script:brawler,script:farm6,script:stack,script:noisy"

# acompanha a bateria fixa enquanto treina
python -m lab.gauntlet runs/ppo2 --n 24 --procs 3 --every 3 --watch
```

Depois: escolher o checkpoint final por todos-contra-todos
(`lab.roundrobin`), medir temperatura (`lab.modes`), gerar o vídeo de
evolução (`lab.showcase stages/*.pt`) e empacotar (`submit.py`).

Pendências que dependem do time:

- `equipe.json` (nome do time, integrantes e matrículas) — sem ele o
  `submit.py` não gera o zip.
- Confirmar com o professor como o "saldo de placar" do desempate é
  calculado. Se for a soma de (pontos pró − pontos contra), segurar a 3ª
  torre vale muito; se não for, a regra pode ser desligada com
  `hold_until = 0` no checkpoint, sem retreinar.
- O repositório precisa ser público no GitHub com o zip na raiz.

## Reprodução do que já rodou

```bash
python train.py --run runs/bc1 --iters 120 --worker-device mps \
    --width 32 --hidden 512 --blocks 1 --teacher script:teacher \
    --c-ppo 0 --c-bc 1 --beta 0.6 --beta-final 0 --p-self 0.25 --p-past 0 \
    --minibatch 2048 --lr 2e-3 --lr-final 4e-4 --snapshot-every 20 --sync 0

python train.py --run runs/ppo1 --init runs/bc1/state.pt \
    --init-temperature 0.5 --iters 400 --worker-device mps --c-bc 0 \
    --lr 2e-4 --lr-final 1e-4 --ent 0.003 --ent-final 0.001 --target-kl 0.02
```

(`runs/ppo1` foi parado na iteração 70 de 400.)
