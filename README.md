# TankGrid — agente do time Fazueli

Agente de aprendizado por reforço para a arena **TankGrid**, o torneio da
disciplina GBC063 — Inteligência Artificial (UFU, 2026).

**1º lugar no torneio da turma, em 10/12/2026.** Foram 45 partidas, 3
contra cada um dos outros 15 agentes, sem nenhuma derrota, e mais de 50 mil
pontos somados, mais que o triplo do segundo colocado. Esses números são os
informados ao time no dia do torneio; a tabela oficial é do professor.

![Estágio 15 contra o heurístico de referência](media/estagio15_vs_heuristico.gif)

*O agente final (azul) contra o heurístico de referência do professor:
toma as três torres e encerra a partida no passo 355, com 722 a 12.*

Time: Ihury Kewin de Oliveira Costa e Willian Casa Grandi.

## O jogo

Dois times de 3 tanques disputam 3 torres num mapa de 48 × 30 casas, por
até 800 passos. Cada torre dá 1 ponto por passo a quem a segura; segurar
as três por 100 passos encerra a partida. Cada tanque enxerga só uma
janela de 15 × 15 casas em volta de si e escolhe, a cada passo, uma de 81
ações (9 movimentos × 9 tiros). A classe de cada tanque é sorteada pelo
jogo. As regras completas estão em [RULES.md](RULES.md) e o contrato do
torneio em [ARENA.md](ARENA.md).

## O agente

O agente entregue é o **estágio 15** ([`agent.py`](agent.py) e
[`stages/15_conjunto_l4.pt`](stages/15_conjunto_l4.pt)), o mesmo conteúdo
do [`gbc063_submission.zip`](gbc063_submission.zip).

**Duas redes que decidem juntas.** As duas têm a mesma arquitetura (CNN
residual, 2,95 milhões de parâmetros cada) e histórias de treino
diferentes. As log-probabilidades das 81 ações são somadas com pesos 4 e
1, e o agente joga sempre a ação de maior pontuação.

| Entrada | O que é |
| --- | --- |
| 49 planos de 15 × 15 | os 16 canais espaciais da observação, mais distâncias até torres e base, direção deduzida dos tiros inimigos, atributos da classe de cada inimigo e a memória do time |
| 29 escalares | os 25 da observação (vida, nível, classe, tempo, posição, dono das torres) e 4 distâncias |
| 1.017 atributos de raio | o primeiro obstáculo em cada uma das 8 linhas de tiro, a partir da casa atual e das 8 vizinhas |

Tudo o que a rede recebe é calculado só a partir das observações. A
memória do time guarda o que os três tanques viram nos passos anteriores
e é zerada a cada partida.

**Quatro regras fixas sobre a saída da rede**, também só com a observação:

1. **Esquiva.** A observação não informa a direção dos tiros; o agente a
   deduz comparando dois passos seguidos e evita as casas que eles vão
   cruzar.
2. **Mira nas torres.** Se a mira da rede não acerta uma torre que não é
   nossa e outra acerta, troca a mira; se nenhuma acerta, aceita um
   movimento vizinho que dê linha de tiro.
3. **Coordenação.** Dois tanques não escolhem a mesma casa de destino, e a
   torre que os tiros já disparados vão derrubar é tratada como nossa.
4. **Segurar a terceira torre.** Na frente no placar, o agente evita
   encerrar a partida cedo, porque o saldo de pontos conta no desempate.

O custo é de 1 a 3 ms por ação em CPU.

## Como foi treinado

Cada troca de agente só entrou depois de vencer a versão anterior em
partidas que nenhuma das duas tinha visto. Somando todos os treinos
registrados em [`runs/`](runs): 28 mil iterações, 2,28 bilhões de amostras
e 77 horas num MacBook.

1. **Imitação (DAgger).** Um bot de regras com acesso ao estado do jogo
   ([`lab/bots.py`](lab/bots.py), usado só no treino) dá nota aos 9
   movimentos; a rede aprende a repetir a preferência dele.
2. **PPO em liga.** PPO com GAE e crítico centralizado (que vê o estado
   completo, só no treino), recompensa de soma zero, contra a própria
   rede, versões passadas dela e bots de regras.
3. **Conjunto e destilação.** Redes de ramos diferentes do treino erram em
   lugares diferentes. Somadas, vencem a melhor rede sozinha; uma rede só
   aprende a repetir a decisão do conjunto
   ([`lab/distill.py`](lab/distill.py)).
4. **Entradas novas e regras.** Direção dos tiros, classe dos inimigos e
   memória do time como entradas; esquiva, mira e coordenação como regras.
5. **Linhagens do zero.** Redes treinadas a partir de pesos aleatórios
   ([`scripts/lineage.sh`](scripts/lineage.sh)), tendo as redes fortes da
   época como adversárias. A linhagem L4 é a segunda rede do agente final.

O [RELATORIO.md](RELATORIO.md) tem o histórico completo: o que funcionou,
as 32 tentativas medidas e descartadas, os comandos e os dados de cada
medição.

## Resultados medidos

Medições nossas, pelo adaptador oficial do torneio, com metade das partidas
de cada lado do mapa.

| Confronto | Partidas | Resultado |
| --- | --- | --- |
| Estágio 15 × estágio 14 | 10.000 | 53,5% de vitórias |
| Estágio 14 × estágio 13 | 3.200 | 53,4% |
| Estágio 13 × estágio 12 | 800 | 55,6% |
| Estágio 12 × estágio 11 | 1.000 | 60,7% |
| Estágio 15 × heurístico de referência | 200 | 100%, saldo médio de +1.248 |
| Estágio 15 × bot de regras usado na imitação | 200 | 98,5% |
| Estágio 15 × as 14 entregas públicas de outros times | 2.800 | 2.782 vitórias |

A última linha foi medida em 09 e 10/12, antes do torneio, com 200
partidas contra cada entrega. As 18 derrotas ficaram em quatro times; a
tabela por time está na seção "Depois da entrega" do
[RELATORIO.md](RELATORIO.md).

## Como rodar

O projeto exige Python 3.13.18 e as versões de
[`requirements.txt`](requirements.txt), as mesmas do torneio.

```bash
uv venv --python 3.13.18 .venv
uv pip install --python .venv/bin/python -r requirements.txt matplotlib imageio imageio-ffmpeg
source .venv/bin/activate
mkdir -p checkpoints && cp stages/15_conjunto_l4.pt checkpoints/policy.pt
```

A pasta `checkpoints/` não é versionada; a última linha copia para lá os
pesos do agente final.

```bash
# assistir ao agente final contra o heurístico (janela pygame)
python play.py --weights checkpoints/policy.pt

# gravar uma partida em vídeo ou GIF, sem janela
python -m lab.replay --blue ckpt:checkpoints/policy.pt --red heuristic --seed 3 --out media/demo.mp4

# medir pelo adaptador oficial do torneio (200 partidas por confronto)
python scripts/vs_teams.py 200 nos heuristic nos script:teacher

# validar e gerar o zip da submissão
python submit.py
```

Os jogadores aceitos são `heuristic`, `random`, `idle`, `script:<nome>`
(bots de `lab/bots.py`) e `ckpt:<arquivo.pt>`. Qualquer estágio antigo
joga do mesmo jeito, por exemplo `ckpt:stages/04_ppo1_iter070.pt`.

## O que há no repositório

| Caminho | Conteúdo |
| --- | --- |
| [`agent.py`](agent.py) | o agente submetido: rede, memória, esquiva, mira e regras |
| [`train.py`](train.py), [`lab/`](lab) | treino (imitação, PPO em liga, destilação, ciclo de população) e avaliação |
| [`scripts/`](scripts) | receitas de treino longo, medições e análises de partidas |
| [`stages/`](stages) | 15 checkpoints, da primeira imitação ao agente final |
| [`runs/`](runs) | métricas de cada treino e as redes que entraram em algum estágio |
| [`media/`](media) | dados de cada medição, gráficos e vídeos |
| [`dashboard/`](dashboard) | painel estático com etapas, decisões e vídeos |
| [`RELATORIO.md`](RELATORIO.md) | o que foi feito, resultados e como reproduzir |
| `tankgrid/`, `play.py`, `submit.py`, `tests/`, `ARENA.md`, `RULES.md` | pacote original do professor, sem alterações |

## Créditos

O jogo, o motor em `tankgrid/` e o pacote do torneio são do professor da
disciplina, publicados em
[albertiniufu/gbc063](https://github.com/albertiniufu/gbc063) sob CC0. O
agente, o treino e as análises são do time Fazueli.
