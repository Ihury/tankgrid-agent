# Relatório — agente TankGrid

Estado em 22/11/2026, 17h30. **O agente final está escolhido e validado no
contrato do torneio**: a rede retreinada (com a direção dos tiros e a
classe do inimigo como entrada), a esquiva de tiros e uma regra de mira e
reposicionamento voltada às torres. Para gerar o `gbc063_submission.zip`
definitivo falta só completar o `equipe.json` (nome do time e segundo
integrante).

O painel com gráficos, vídeos e todas as decisões está em
[`dashboard/index.html`](dashboard/index.html) (dados gerados por
`python -m lab.dashboard`).

## O jogo, em uma frase

Quem segura mais torres por mais tempo vence; segurar as 3 por 100 passos
encerra a partida. O desempate do torneio é o saldo de placar.

## Resultado

Agente final: `checkpoints/policy.pt` (cópia em
`stages/10_final_mira.pt`). Uma rede de 2,9 M de parâmetros, 11,8 MB,
jogando sempre a ação mais provável, mais a esquiva de tiros e a regra de
mira descritas abaixo. 0,58 ms por ação em CPU (99% das ações em até
1,1 ms; pior caso medido: 1,9 ms).

### Agente final contra 13 adversários

Pelo adaptador oficial do torneio, 200 partidas por linha, metade de cada
lado do mapa. "Saldo" é a média de (nossos pontos − pontos deles). A
coluna do meio é o agente final anterior (estágio 09), nas linhas em que
ele foi medido contra o mesmo adversário. Dados:
[`media/final10_painel.json`](media/final10_painel.json),
[`media/exp_step8_painel.json`](media/exp_step8_painel.json).

| Adversário | Estágio 09 | Agente final (estágio 10) |
| --- | --- | --- |
| aleatório | — | 100%, +1603 |
| heurístico de referência | 100%, +1273 | 100%, +1261 |
| bot hunter | — | 100%, +1203 |
| bot deathball | 98,5%, +886 | 99,0%, +953 |
| bot turtle | — | 99,5%, +936 |
| bot rush | — | 97,5%, +871 |
| professor programado | 92,5%, +670 | 98,5%, +839 |
| bot brawler | 89,0%, +598 | 97,5%, +836 |
| melhor rede só de PPO, amostrando | 88,0%, +630 | 96,5%, +873 |
| melhor rede só de PPO, modo guloso | 77,0%, +346 | 94,0%, +680 |
| rede destilada 1 (estágio 07) | 69,5%, +217 | 89,0%, +506 |
| agente final anterior (estágio 09) | — | 80,0%, +328 |
| a mesma rede, sem a regra de mira | — | 74,0%, +263 |

Vídeos: [final × professor programado](media/estagio10_vs_programado.mp4)
(1654–574), [final × estágio 09](media/estagio10_vs_estagio09.mp4)
(1446–679) e [uma derrota para o estágio 09](media/estagio10_vs_estagio09_derrota.mp4)
(1064–1164).

O zip foi montado com o `submit.py` e jogado **fora do repositório**, só
com o conteúdo dele e o motor original do professor: 12 vitórias em 12
(heurístico, aleatório e parado, dos dois lados), com a regra de mira
ligada. [`scripts/hold_check.py`](scripts/hold_check.py) conferiu no motor
que a regra de mira respeita a regra da 3ª torre: em 88 partidas, 32 mil
passos segurando a torre, nenhum tiro nosso a feriu.

Contra os três zips públicos de outros times a medida é do estágio 09
(tabela mais abaixo); não foi repetida com o estágio 10.

### Estágio 09 (rede + esquiva) contra a rede sozinha

Mesmas sementes para as duas versões, 200 partidas por adversário, pelo
adaptador oficial do torneio ([`media/dodge_panel.json`](media/dodge_panel.json),
[`media/dodge_h2h.json`](media/dodge_h2h.json),
[`media/dodge_panel_fortes.json`](media/dodge_panel_fortes.json) e
[`media/dodge_panel_rede_sozinha.txt`](media/dodge_panel_rede_sozinha.txt)):

| Adversário | Rede sozinha | Com esquiva |
| --- | --- | --- |
| professor programado | 91,0%, +613 | 92,5%, +670 |
| heurístico de referência | 100%, +1248 | 100%, +1273 |
| melhor rede só de PPO, amostrando | 82,0%, +499 | 88,0%, +630 |
| bot brawler | 83,5%, +483 | 89,0%, +598 |
| bot deathball | 97,0%, +829 | 98,5%, +886 |
| melhor rede só de PPO, modo guloso | 68,5%, +327 | 77,0%, +346 |
| rede destilada 1 (candidata anterior) | 53,5%, +18 | 69,5%, +217 |

No confronto direto, a versão com esquiva vence a rede sozinha em 55,8% de
400 partidas (saldo +56).

### Rede do estágio 08 contra o painel de 14 adversários

Medida de 22/11, 04h, na arena rápida, antes da esquiva e do retreino.

Todas as partidas são metade de cada lado do mapa. "Saldo" é a média de
(nossos pontos − pontos deles). 200 partidas por linha, salvo indicação.

| Adversário | Vitórias | Saldo |
| --- | --- | --- |
| aleatório | 100% | +1583 |
| heurístico de referência | 100% | +1301 |
| heurístico que farma menos (`farm=3`) | 100% | +1076 |
| bots programados: deathball / turtle / farm9 | 96,5% / 91,5% / 90,5% | +855 / +629 / +622 |
| bots programados: brawler / rush | 90,0% / 89,0% | +537 / +575 |
| professor programado (ponto de partida do treino) | 88,5% | +598 |
| PPO 1, iteração 70 (primeiro candidato) | 88,0% | +519 |
| PPO 2, iteração 150 (maior Elo da escada do PPO) | 74,5% | +326 |
| PPO 4, iteração 120 (ramo de crédito individual) | 71,0% | +388 |
| PPO 2, iteração 390 (melhor rede só de PPO) | 64,5% | +246 |
| rede destilada 1 (candidata anterior), 800 partidas | 52,4% | +49 |

Dados brutos: [`media/final_pick.json`](media/final_pick.json). Vídeos:
[final × heurístico](media/final_vs_heuristico.mp4) (1688–90),
[final × professor](media/final_vs_professor.mp4) (1365–785),
[evolução contra o heurístico](media/evolucao_vs_heuristico.mp4).

### Contra agentes de outros times

Em 22/11 três times tinham o `gbc063_submission.zip` público. Os três são
o agente-modelo do professor (média dos canais + uma camada linear, 3,4 mil
parâmetros) com pouco treino; os `equipe.json` dizem que são submissões de
teste. Joguei com o estágio 09 pelo adaptador oficial, 200 partidas contra
cada um
([`scripts/vs_teams.py`](scripts/vs_teams.py), dados em
[`media/vs_teams_final.json`](media/vs_teams_final.json)):

| Time (repositório) | Vitórias | Placar médio | Pior saldo | Eles × heurístico | Eles × aleatório |
| --- | --- | --- | --- | --- | --- |
| FogueteiroSocialistas (viniciussilva010) | 100% | 1582 a 1 | +1082 | 0% | 61% |
| Teste (giovanaalmeida19) | 100% | 1583 a 1 | +1176 | 0% | 51% |
| chimaera (FlorenceFrankllin) | 100% | 1586 a 1 | +1026 | 0% | 57% |

Esses números valem para as versões de teste. Não dizem nada sobre o que
esses times vão entregar no dia.

O que **não** foi medido: o estágio 10 contra esses três zips, agentes
finais de outros times e o tempo por ação na máquina do torneio.

## O que o agente faz dentro da partida

Medido com [`scripts/skills.py`](scripts/skills.py), que instrumenta o
motor sem alterá-lo. 64 partidas por adversário, médias por partida do
time inteiro. A tabela é da rede sozinha, antes da esquiva. "Linha livre" são os tiros que em algum passo estavam com
caminho desimpedido até um tanque inimigo dentro do alcance; a coluna diz
quantos deles acertaram (o resto o alvo evitou).

| Adversário | Time | Dano em tanques | Abates | Mortes | Tiros com linha livre que acertam | Nível final |
| --- | --- | --- | --- | --- | --- | --- |
| heurístico | nós | 240 | 9,6 | 0,2 | 70% | 14,9 |
| | eles | 109 | 0,2 | 9,6 | 45% | 5,1 |
| professor programado | nós | 134 | 2,4 | 5,2 | 40% | 14,6 |
| | eles | 253 | 5,2 | 2,4 | 54% | 15,0 |
| melhor rede só de PPO | nós | 271 | 9,3 | 4,0 | 57% | 15,0 |
| | eles | 209 | 4,0 | 9,3 | 60% | 13,7 |

- **Classes e atributos não são decisão do agente.** No torneio o upgrade
  é automático: o jogo distribui os pontos numa ordem fixa e sorteia a
  classe. O agente enxerga a própria classe e a dos tanques na janela e
  joga com o que recebe. Nas 192 partidas ele terminou com as 8 classes de
  nível 10 que o sorteio entrega (o Esmagador nunca sai no modo
  automático).
- **Vence pelo objetivo, não pelo duelo.** Contra o professor programado
  ele perde em dano e em abates e mesmo assim vence 84% dessas partidas.
- **Classes de tiro lateral rendem menos.** Quádruplo, Duplo-flanco e
  Tri-Ângulo causaram menos dano que Caçador e Destruidor nos três
  confrontos. A medida não separa o que é da classe do que é do agente.

O mapa do torneio é um só: muros, torres e bases são fixos. O que muda
com a semente são as formas, os invasores e as classes sorteadas.

### Por que ele perdia o duelo para o professor programado

[`scripts/diagnose.py`](scripts/diagnose.py) separa o dano sofrido por
origem, em 64 partidas contra o professor programado (dano por partida):

| Origem do dano | Nós | Eles |
| --- | --- | --- |
| Tiro disparado no mesmo passo (não dá para ver antes) | 133 | 114 |
| Tiro que já estava no ar e tinha casa livre para sair | 120 | 11 |
| Tiro de torre | 45 | 24 |
| Invasor, base inimiga, contato | 20 | 35 |

A diferença está quase toda em uma linha: tiros que já estavam no ar. A
causa é a observação, não o treino. Ela marca a casa de cada tiro, mas não
a direção. O professor programado lê a direção no estado do jogo; a rede
não tem como saber para que lado o tiro vai olhando um quadro só.

Na mira não há diferença relevante. Com a arma pronta e algum cano com
linha livre até um tanque inimigo, as duas partes usam uma dessas miras em
proporção parecida, classe por classe (Quádruplo 60% × 63%, Duplo-flanco
47% × 49%, Tri-Ângulo 39% × 38%, Triplo 65% × 65%). A exceção é o
Artilheiro (23% × 37%). O dano menor das classes de tiro lateral é da
classe, não do agente.

### A correção: esquiva com memória de um passo

O mesmo `Agent` atende os 3 tanques do time e cada observação traz a
posição absoluta do tanque. Com isso o agente guarda um mapa dos tiros
inimigos vistos no passo anterior (`BulletTracker` em
[`agent.py`](agent.py)). Um tiro anda 2 casas por passo em linha reta: se
há um tiro em `c` agora e havia um em `c - 2d` no passo anterior, ou há um
tanque ou torre inimiga em `c - 2d`, a direção é `d`. O agente então
desconta das ações os movimentos que terminam numa casa que um tiro vai
cruzar no próximo passo, e a rede escolhe a melhor entre as que sobram.
Usa só as observações recebidas, nada do estado do jogo.

| Contra o professor programado, 64 partidas | Rede sozinha | Com esquiva |
| --- | --- | --- |
| Dano de tiros no ar que dava para evitar | 120 | 10 |
| Dano total sofrido | 318 | 203 |
| Mortes por partida | 5,2 | 1,5 |
| Tiros deles com linha livre que acertam | 54% | 33% |

[`scripts/tracker_check.py`](scripts/tracker_check.py) compara o
rastreador com o estado verdadeiro: ele marca 98,6% das casas realmente
perigosas ao alcance do tanque, e 18% do que marca é alarme falso.

O que a esquiva não resolve: o tiro disparado no mesmo passo, a até 2
casas, que continua sendo a maior fonte de dano (137 por partida).

### Ele reage à classe do inimigo?

[`scripts/class_sensitivity.py`](scripts/class_sensitivity.py) pega 7175
observações reais com inimigo na janela e troca só a classe do inimigo. A
ação escolhida muda em 46% delas. A reação é de um tipo só: quanto maior o
número da classe, mais ele recua (aproxima em 33% dos casos contra um
Duplo e em 23% contra um Tri-Ângulo). Ele trata a classe como "inimigo
mais evoluído", não como tática por classe: um Atirador, que alcança 14
casas, recebe o mesmo tratamento de um Duplo. A observação entrega a
classe como um número só, o que dificulta aprender mais que isso.

O espaço para tática por classe é pequeno neste jogo: a janela mostra 7
casas para cada lado e a classe de menor alcance atira a 8, então todo
inimigo visível já alcança o tanque.

## Análise de partidas: onde dava para melhorar

[`scripts/analyze_game.py`](scripts/analyze_game.py) joga partidas pelo
adaptador oficial e registra, sem alterar o motor, quem tem cada torre,
onde cada tanque passa o tempo, para onde vai cada tiro (medido depois do
movimento, que é quando o jogo dispara), XP por origem e o contexto de cada
morte. Foram 200 partidas da rede retreinada contra cada um de quatro
adversários; os resumos estão em `media/analise_r6_*.txt`.

O que a análise mostrou, contra o professor programado:

- **O jogo é uma troca de torres.** Cada lado captura cerca de 67 torres
  por partida; mortes são raras (1,5 nossas, 2,1 deles). A fatia do tempo
  com cada torre é quase a razão entre o dano por passo que cada time
  sustenta nela. Atirar em torre rende mais que atirar em tanque.
- **Os primeiros 150 a 200 passos decidem.** A diferença de nível no passo
  150 tem correlação +0,5 com o saldo final (contra três adversários
  diferentes). Nas 15 derrotas, o nível médio no passo 200 era 8,9 contra
  13,1 do adversário.
- **Tempo na base é o sintoma das derrotas.** Em 132 partidas os tanques
  somaram menos de 20 passos na base (saldo +850, 99% de vitórias); em 22
  partidas somaram 400 ou mais (saldo +240, 68%). O padrão ruim: um tanque
  fraco foge para a base, cura e fica parado com a vida cheia enquanto um
  inimigo de nível 15 espera na saída.
- **Com a arma pronta, 9% dos tiros com linha para uma torre iam para outro
  lugar**, e em 16% dos passos não havia linha nenhuma, sendo que em metade
  desses casos uma casa vizinha daria linha.
- **A regra da 3ª torre custa contra adversário forte.** Ela deixa a torre
  neutra por 42 passos em média e em 170 de 200 partidas o adversário a
  toma primeiro (e leva os 25 de XP).

Os dois últimos itens viraram regras por cima da rede, descritas em "O que
funcionou". Os três primeiros são do treino: as rodadas 8 e 9 do ciclo de
população testaram ramos com recompensa voltada a eles.

### Farm no caminho até as torres

Observação de quem assistiu ao vídeo: na saída da base os tanques passam
por formas sem atirar. [`scripts/farm_check.py`](scripts/farm_check.py)
mediu isso em 64 partidas contra o professor programado
([`media/farm_check.json`](media/farm_check.json)):

| Passos | XP de formas por tanque (nós) | Professor programado | Nível médio (nós / ele) |
| --- | --- | --- | --- |
| 0–20 | 5,6 | 8,3 | 1,9 / 2,3 |
| 20–40 | 0,5 (mais 7,7 de torre) | 6,6 | 2,9 / 3,2 |
| 40–80 | 13,1 (mais 9,6 de torre) | 12,3 | 4,8 / 4,8 |
| 80–150 | 39,6 (mais 27,6 de torre) | 33,3 (mais 29,6) | 8,6 / 8,5 |

Nos primeiros 20 passos, com a arma pronta há forma na linha em 90% das
vezes e o agente atira nela em 75%; em 12% não atira e em 10% atira no
vazio. Depois ele larga as formas e toma a primeira torre no passo 40 (o
professor programado, que fica farmando, só no 86), e aos 80 passos os
níveis já são iguais.

Quanto vale esse XP: [`scripts/xp_bonus.py`](scripts/xp_bonus.py) joga o
agente final contra ele mesmo dando XP de graça a um dos lados no passo 20
(400 partidas por linha, [`media/xp_bonus.txt`](media/xp_bonus.txt)).

| XP extra por tanque | Vitórias | Saldo |
| --- | --- | --- |
| 0 | 48,2% | −17 |
| +3 (a distância para o professor programado) | 49,5% | +35 |
| +10 | 59,8% | +106 |
| +30 | 66,0% | +199 |

XP cedo vale, mas o que dá para farmar andando é pouco: em 20 passos cada
tanque dá cerca de 5 tiros, e 3 pontos a mais mexem o resultado dentro do
ruído. As tentativas de recuperar esse XP estão em "O que não funcionou".

### O agente final contra o anterior: mortes e linha de tiro

Em 23/11 o agente final foi observado contra o estágio 09, o adversário
que mais tira partidas dele (120 partidas com
[`scripts/analyze_game.py`](scripts/analyze_game.py), resumo em
[`media/analise_e10_s09.txt`](media/analise_e10_s09.txt); 75% de vitórias,
saldo +290).

**De onde vem a vantagem.** Cada time captura 85 torres por partida e o
dano total em torres é igual (1296 e 1287), porque cada troca custa os
mesmos 15 de vida. O que muda é a velocidade: com a arma pronta, o agente
final tem linha para uma torre alheia em 79% dos tiros e usa 98% deles; o
estágio 09 tem 73% e usa 86%. A razão entre os dois (77 contra 63 tiros
úteis em cada 100) prevê 55% do tempo de torre e saldo de +240; o medido
foi +290.

**Onde ele perde.** Morre 2,5 vezes mais (3,9 por partida contra 1,6),
porque atira na torre mesmo com um tanque inimigo ao lado. Nas 30 derrotas
foram 6,3 mortes contra 0,9, e o adversário já estava na frente em nível
no passo 100 (6,2 contra 5,1) e no 200 (12,2 contra 9,7). Quem morre perde
metade do XP e desce de nível, e quem mata fica com esse XP: a derrota é
uma bola de neve que começa entre os passos 100 e 300.
[`scripts/death_check.py`](scripts/death_check.py) (60 partidas) mostra
que a morte quase nunca é surpresa: em 83% delas o tanque passou uma
mediana de 10 passos com menos da metade da vida, com o inimigo a 2 casas,
e só recuou 3 casas ou mais em 36%.

| Passos | Mortes nossas por partida | Nível ao renascer | Mortes deles |
| --- | --- | --- | --- |
| 0–100 | 0,15 | 3,3 | 0,05 |
| 100–200 | 0,48 | 5,7 | 0,18 |
| 200–300 | 0,60 | 9,4 | 0,23 |
| 300–500 | 1,27 | 11,8 | 0,37 |
| 500–800 | 1,58 | 14,1 | 0,62 |

Duas regras tentaram cortar isso, sem ganho (linhas em "O que não
funcionou"): dar prioridade ao tanque que morre com um ou dois tiros, e
recuar com pouca vida. O abate tira do adversário uns 30 passos de um
tanque, e custa os tiros que tomariam uma torre no mesmo tempo.

**Quanto ainda dá para ganhar em posição.**
[`scripts/line_check.py`](scripts/line_check.py) separa por causa os tiros
sem linha para torre alheia (60 partidas,
[`media/line_check.txt`](media/line_check.txt)). Depois do passo 300:

| Situação do tanque com a arma pronta | Fatia dos tiros |
| --- | --- |
| Com linha para torre alheia | 73,6% |
| As 3 torres são nossas (não há alvo) | 16,6% |
| No alcance, mas a 2 ou mais passos de uma linha | 3,4% |
| Voltando da base depois de morrer | 2,1% |
| Trocando de torre | 2,0% |
| Linha bloqueada por forma ou tanque | 1,7% |
| Uma casa vizinha daria linha | 0,6% |

Quando existe torre para atacar, o agente tem linha em 88% dos tiros. O
que sobra para uma regra de posicionamento é pouco; o caminho que resta é
a rede aprender a se mover já contando com a regra de mira (rodada 11 do
ciclo de população, a seguir).

### Treino com a regra de mira dentro do jogo (rodada 11)

Até a rodada 10 a rede treinava jogando sozinha e a regra de mira só
entrava na hora de jogar. Na rodada 11 a regra passou a valer dentro do
treino: a ação que a rede sorteia é a que entra no cálculo do PPO, mas a
que o jogo executa é a ação já corrigida pela regra, para os tanques que
aprendem e para as redes adversárias da liga. A destilação joga do mesmo
jeito e toda a medição passa pelo agente completo
(`python -m lab.evolve --rule aim_tower=1,aim_hunt=1,aim_step=8`). O custo
é a velocidade: 8 a 10 mil amostras por segundo, 17 minutos por ramo de
70 iterações.

Resultado: a rede destilada da rodada 11 não passou no corte de 55%.

| Medida (agente completo, regra de mira dos dois lados) | Rede da rodada 11 | Rede do agente final |
| --- | --- | --- |
| Contra a rede do agente final, 300 partidas | 54,0%, +26 | — |
| Contra o estágio 09, 400 partidas | 76,2%, +306 | 80,0%, +328 |
| Contra o professor programado, 300 partidas | 99,3%, +849 | 98,5%, +839 (200 partidas) |
| Contra o bot brawler, 300 partidas | 98,0%, +844 | 97,5%, +836 (200 partidas) |

Dos três ramos, só o "plano" ficou acima da base (56% em 100 partidas; os
ramos "individual" e "explorador" fizeram 39% e 42%). Com 300 partidas,
54% está a menos de dois erros-padrão de 50%, e contra o estágio 09 a rede
nova não é melhor. Treinar com a regra dentro do jogo não mudou o patamar:
a rede do agente final já estava no limite do que esse treino acha com a
informação que ela recebe. Dados: `runs/evo/log.jsonl` (rodada 11),
[`media/evo_rule.json`](media/evo_rule.json),
[`media/r11_check.txt`](media/r11_check.txt).

## Memória do time

O contrato do torneio (`Agent.__init__`, `reset(seed)` opcional,
`act(obs)`) não proíbe o agente de guardar estado entre as chamadas, e o
mesmo `Agent` atende os 3 tanques do time. A rede do agente final decide
só com a observação do passo atual: um inimigo que sai da janela 15 × 15
deixa de existir para ela.

### O que a memória guarda

`agent.TeamMemory` monta, só com as observações, mapas do tamanho da arena
com o que qualquer um dos três tanques viu, e entrega 11 planos a mais
para a rede (a observação passa de 58 para 69 canais):

| Planos | Conteúdo |
| --- | --- |
| 0, 1 | Tanques inimigos na janela nos dois passos anteriores (para onde cada um está andando) |
| 2 | Rastro de inimigos na janela, que enfraquece 8% por passo |
| 3, 4 | Visão larga, a arena inteira em 15 × 15 (cada casa = 7 × 4 do mapa): rastro de inimigos e posição dos aliados |
| 5–7 | Última vida vista de cada torre |
| 8–10 | Quão recente é essa leitura |

[`scripts/mem_check.py`](scripts/mem_check.py) confere a memória contra
o estado verdadeiro do jogo: os 9.596 inimigos vistos no passo anterior
aparecem no plano, sem nenhuma marca falsa; a visão larga tem rastro na
casa certa para 93% dos inimigos vivos, enquanto a janela do próprio
tanque enxerga 69% deles. O custo é 0,1 ms por ação.

### Acrescentar a memória à rede pronta não funcionou (rodada 12)

`python -m lab.upgrade --mem` acrescenta os canais com peso zero: a rede
joga exatamente igual (diferença de logits 0) e o treino decide se usa a
entrada nova. Uma rodada do ciclo de população a partir daí (rodada 12)
foi rejeitada: a destilada fez 48,0%, −16 em 300 partidas contra a base,
97,7% contra o professor programado e 99,0% contra o brawler. Dois ramos
terminaram (45% e 47% contra a base) e dois caíram com a máquina
dividida: um por falta de memória da GPU e outro com valores inválidos
nos pesos.

A rede não passou a usar a entrada. Depois de 70 iterações, os pesos dos
canais da memória na primeira camada tinham norma entre 0,03 e 0,16; a
mediana dos outros canais é 1,42. Desligando a memória na hora de jogar
(`cfg:...,mem=0`), a mesma rede faz o mesmo resultado: 49,5%, +12 e
44,0%, −42 em 200 partidas ([dados](media/mem_ablation_r12.json)). Uma
rede que já joga bem sem a memória não tem por que mudar em 70 iterações
com taxa de aprendizado baixa.

### Treino do zero, com e sem memória

Para saber se a memória vale quando a rede cresce com ela,
[`scripts/mem_ab.sh`](scripts/mem_ab.sh) treina dois braços a partir dos
mesmos pesos aleatórios (`lab.fresh`), com a mesma semente e a mesma
receita das primeiras fases do treino original: imitação do professor
programado (120 iterações), PPO em liga (70) e PPO em liga com a regra da
3ª torre (150). O braço A tem as entradas novas (direção dos tiros,
classe do inimigo, esquiva); o braço B tem as mesmas entradas mais a
memória, com os canais da memória começando em zero, então no início os
dois jogam igual. Foram 1h40 de treino por braço com a máquina livre.

Confronto direto, B (com memória) contra A, jogando a ação mais provável:

| Fase | Partidas | Vitórias de B | Saldo de B |
| --- | --- | --- | --- |
| Imitação, 120 iterações | 200 | 40,5% | −104 |
| PPO 1, 70 iterações | 400 | 52,5% | +23 |
| PPO 2, 150 iterações | 400 | 56,5% | +78 |

Ao fim do PPO 2, cada braço contra as mesmas referências (200 partidas):

| Adversário | A, sem memória | B, com memória |
| --- | --- | --- |
| Professor programado | 92,0%, +681 | 93,5%, +653 |
| Rede original na mesma fase (`runs/ppo2`, iteração 150) | 80,0%, +297 | 76,0%, +328 |
| Agente final (os dois lados com a regra de mira) | 42,5%, −57 | 44,0%, −84 |
| A própria rede B com a memória desligada | — | 85,5%, +542 |

Três leituras:

1. **Treinada do zero, a rede usa a memória.** Com a memória desligada,
   a rede B perde 85,5% das partidas para ela mesma com a memória ligada.
   É o contrário da rodada 12.
2. **O ganho medido é pequeno.** 56,5% em 400 partidas está 2,6
   erros-padrão acima de 50%, com uma semente só, e contra os outros
   adversários os dois braços empatam. A vantagem cresceu de fase em fase
   (40,5% → 52,5% → 56,5%), mas não dá para afirmar mais que isso.
3. **A receita nova é muito mais rápida que a original.** Com 1h40 de
   treino, os dois braços já fazem 42% a 44% contra o agente final; a
   rede original na mesma fase faz 23,5%. A direção dos tiros e a esquiva
   como entrada desde o primeiro passo valem mais que a memória.

Dados: [`media/memab_1.json`](media/memab_1.json),
[`media/memab_1_ppo.json`](media/memab_1_ppo.json),
[`media/memab_1_painel.json`](media/memab_1_painel.json),
[`media/memab_1_final.json`](media/memab_1_final.json), treinos em
`runs/memab/` e `logs/memab_1_*.log`.

## Como a rede foi treinada

| Etapa | Onde | O que faz | Volume |
| --- | --- | --- | --- |
| Professor programado | [`lab/bots.py`](lab/bots.py) | Bot de regras com acesso ao estado (só no treino): dá nota aos 9 movimentos por valor do melhor tiro, perigo e objetivo. Vence o heurístico em 100%. | — |
| Imitação (DAgger) | [`lab/learner.py`](lab/learner.py) | O aluno joga, o professor rotula cada estado com a nota dos 9 movimentos (rótulos suaves). | 120 iterações, 14,0 M amostras |
| PPO em liga, estágios 1 e 2 | [`lab/learner.py`](lab/learner.py), [`lab/worker.py`](lab/worker.py) | PPO + GAE, crítico centralizado (estado global, só no treino), recompensa de soma zero; adversários: a própria política, versões passadas (PFSP) e 8–9 bots. 240 partidas simultâneas. | 70 + 391 iterações, 58,5 M amostras |
| Ramos alternativos de PPO | `runs/ppo3`, `ppo4`, `ppo5` | Crédito individual por tanque e PPO "afiado". Nenhum superou o estágio 2, mas serviram de membros do conjunto. | 451 iterações, 55,1 M amostras |
| Conjunto de redes | [`lab/nets.py`](lab/nets.py), [`lab/fastarena.py`](lab/fastarena.py) | Soma das log-probabilidades de 5 redes de ramos diferentes, argmax. | — |
| Destilação | [`lab/distill.py`](lab/distill.py) | Uma rede só aprende a imitar o conjunto (KL sobre as 81 ações, com DAgger). | 12 iterações de 250 mil amostras, 7 min |
| Ciclo de população | [`lab/evolve.py`](lab/evolve.py) | Quatro variações curtas de PPO a partir da melhor rede → conjunto → destilação → aceita se vencer a base em 55% de 300 partidas. | 7 rodadas, 2 aceitas (a 2 e a 6) |
| Entradas novas + retreino | [`lab/upgrade.py`](lab/upgrade.py), `runs/aug`, `runs/evo/r6_*` | A rede passa a receber a direção deduzida de cada tiro, o custo de cada movimento e os atributos da classe de cada inimigo. Os canais novos entram com peso zero (o ponto de partida joga igual ao estágio 09) e a rede segue pelo ciclo de população. | rodada 6 aceita; 7 e 8 rejeitadas |
| Regra de mira e reposicionamento | [`agent.py`](agent.py) (`AimView`, `Agent._aim`), experimentos em [`lab/tower_aim.py`](lab/tower_aim.py) | Sem treino: por cima da ação da rede, troca a mira para a torre e, se preciso, o movimento para uma casa com linha. Ligada por `play.aim_*` no arquivo de pesos. | 30 confrontos de 200 a 800 partidas |

A rede ([`agent.py`](agent.py)) é uma CNN residual sobre a janela 15 × 15
mais três grupos de atributos calculados só da observação: campos de
distância (BFS) até torres e base, "primeiro obstáculo" em cada uma das 8
linhas de tiro a partir da casa atual e das 8 vizinhas, e torres na linha
de tiro além da janela.

## O que funcionou

1. **Atributos de raio.** A CNN pura aprendia devagar a mirar. Num teste
   offline (mesmas 209 mil amostras do professor), dar à rede "o que há
   primeiro em cada linha de tiro" baixou a perda de validação de 1,82
   para 1,67. O tamanho da rede quase não importou, então ficou a menor.
2. **Jogar a ação mais provável.** A mesma rede (PPO 2 it. 390) vence o
   professor em 78% jogando o argmax e em 60% amostrando. O argmax não
   travou em laços contra nenhum de 18 adversários.
3. **Segurar a 3ª torre.** Vencer cedo por torres rende cerca de +375; o
   desempate é o saldo. Com 2 torres nossas, a outra neutra e placar à
   frente, uma máscara dentro da rede proíbe os tiros que podem atingir a
   torre que falta até o passo 700. Saldo contra o heurístico: +419 →
   +1218. Conferida no motor: em 6000 testes aleatórios com todas as
   classes, nenhuma ação permitida feriu a torre.
4. **Conjunto de redes diferentes.** Cada checkpoint erra em lugares
   diferentes. Cinco redes de ramos distintos do treino (inclusive os
   descartados) venceram a melhor rede sozinha em 71,5% de 200 partidas.
5. **Destilar o conjunto.** Como professor e aluno enxergam a mesma
   observação, o alvo é aprendível: a rede destilada empata com o conjunto
   (50,5%) pelo custo de uma rede, e vence a melhor rede do PPO em 69%.
6. **Esquiva com memória de um passo.** A observação não dá a direção dos
   tiros; comparando dois passos seguidos o agente a deduz e sai da
   frente. O dano de tiros evitáveis caiu de 120 para 10 por partida e o
   agente vence a rede sozinha em 55,8% de 400 partidas.
7. **Dar à rede a direção dos tiros e a classe do inimigo.** A rede passou
   a receber 8 planos com a direção deduzida de cada tiro inimigo, o custo
   de cada movimento e os atributos públicos da classe de cada inimigo, e
   foi retreinada pelo mesmo caminho (destilação + ciclo de população). A
   rodada 6 foi aceita: vence o agente anterior em 63,0% de 200 partidas
   (saldo +134) e o professor programado em 92,5% (+690).
8. **Mira nas torres por cima da rede.** A análise de partidas mostrou
   tiros com linha para uma torre indo para outro lugar. Uma regra confere,
   a partir da casa de destino do movimento, o que cada uma das 8 miras
   acerta (com os canos e o alcance da classe) e, se a mira da rede não
   pega uma torre que não é nossa e outra pega, troca só a mira. Se o tiro
   não iria em torre nem em tanque e há tanque inimigo na linha, atira
   nele. Só usa a observação e nunca escolhe ação proibida pela regra da
   3ª torre.
9. **Reposicionamento de um passo.** Se da casa de destino nenhuma mira
   pega torre, o agente aceita outro movimento que dê linha, desde que a
   rede não o considere muito pior (folga de 8 nos logits; a esquiva pesa
   5000, então a troca nunca entra num tiro). Foi o maior ganho isolado
   desta fase.

Itens 8 e 9 juntos, sobre a mesma rede e nas mesmas sementes (200 partidas
por linha; [`media/exp_tac_painel.json`](media/exp_tac_painel.json) e
[`media/exp_step8_painel.json`](media/exp_step8_painel.json)):

| Adversário | Rede retreinada | + mira | + mira e reposicionamento |
| --- | --- | --- | --- |
| a própria rede retreinada, sem regras | — | 60,0%, +130 | 74,0%, +263 |
| agente anterior (estágio 09) | 63,0%, +134 | 63,5%, +174 | 80,0%, +328 |
| melhor rede só de PPO, modo guloso | 80,5%, +455 | 92,5%, +580 | 94,0%, +680 |
| rede destilada 1 (estágio 07) | 65,0%, +195 | 77,0%, +319 | 89,0%, +506 |
| professor programado | 92,5%, +690 | 96,5%, +783 | 98,5%, +839 |
| bot brawler | 95,0%, +724 | 95,0%, +747 | 97,5%, +836 |
| heurístico de referência | 100%, +1238 | 100%, +1220 | 100%, +1261 |

## O que não funcionou

| Tentativa | Resultado |
| --- | --- |
| Continuar o PPO (estágio 2, 391 iterações) | Estacionou: a iteração 340 fez 48,3% contra a iteração 30. Elo da escada: it. 150 = 1236, it. 390 = 1203. |
| Crédito individual por tanque (PPO 3 e 4) | 48,8% e 53% contra o estágio 2; pior contra o professor. |
| PPO "afiado", entropia baixa (PPO 5) | 44% contra o estágio 2. |
| Explorador treinado só contra a rede principal | Não passou de 50%: não achou fraqueza explorável. |
| Busca à frente com o simulador + imitação da busca | A busca com estado privilegiado vence 40 de 40, mas os rótulos não são aprendíveis da observação (concordância em dados novos caiu de 63% para 46%). |
| Média dos pesos de vários checkpoints | 49% a 57%, dentro do ruído. |
| Mais rodadas do ciclo de população | Rodadas 3 e 4: 51,0% e 52,7%, rejeitadas. Conjunto de todas as redes destiladas: 52,3%. Saturou. |
| Rodada 7 do ciclo de população (sobre a rede retreinada) | Destilada fez 54,3% contra a base, abaixo dos 55% exigidos; os quatro ramos ficaram entre 35% e 48%. |
| Ramos de estilo no ciclo de população (rodada 8): caçador (recompensa por abate), largada (por XP), defensor (pena por morte e dano sofrido) | 41%, 47% e 43% contra a base; destilada 49,7%. Recompensa individual por estilo piora o jogo de torres. |
| Manter a mira da rede quando ela acerta um tanque (em vez de trocar para a torre) | Saldo pior que trocar sempre em 6 de 7 adversários (ex.: 54,0% contra 60,0% no confronto com a rede sem regras). |
| Tiro à queima-roupa em tanque com prioridade sobre a torre | 91,0%, +649 contra o professor programado; a regra de mira sem isso faz 96,5%, +767. |
| Com as torres dominadas, trocar tiros em formas por tiros em tanques | Igual ou pior em 3 de 4 adversários (+802 contra +860 no professor programado). O XP das formas ainda vale mais. |
| Soltar a regra da 3ª torre quando o adversário começa a atirar nela | 97,5%, +769 contra 96,5%, +783: dentro do ruído. Com a mira nas torres, segurar a 3ª deixou de custar contra adversário forte ([dados](media/exp_hold_release.txt)). |
| Regra de farm: abaixo do nível 15, tiro que iria no vazio vira tiro na forma da linha que rende mais XP por tiro (`play.aim_farm`) | O agente passa a atirar em 90% das formas na linha (era 75%), o XP dos passos 0–20 sobe de 5,6 para 6,1 e o resultado não muda: 51,4% em 1200 partidas diretas, soma dos saldos em 6 adversários 4467 contra 4450. Ficou no `agent.py`, desligada. Variantes que também trocam o movimento ou trocam uma forma por outra melhor: 50,0% e 51,2% em 400. |
| Treino com recompensa de XP (rodada 10): prêmio individual pelo XP antes do passo 150, e XP do time com peso 5× | XP dos passos 0–20 igual (5,5 e 5,6); 42,5% e 40,5% contra o agente final; destilada 48,3% contra a base. O ramo "largada" da rodada 8 farmava menos ainda (4,7). |
| Prioridade ao tanque inimigo que morre com 1 tiro (ou com até 2), acima da torre | 1 tiro: 48,0%, −21 em 400 partidas contra o agente final e 81,5%, +309 contra o estágio 09 (sem a regra: 80,0%, +328). Até 2 tiros: 37,5%, −112, mesmo matando 4,7 por partida em vez de 3,5 ([dados](media/exp_kill.json)). |
| Recuo com pouca vida: abaixo de 35% da vida e com inimigo a até 6 casas, trocar o movimento pelo que deixa menos inimigos com linha de tiro | 46,2%, −38 em 400 partidas contra o agente final, e as mortes não caem (3,2 por partida contra 3,0 do outro lado). Fugir de um tiro que anda 2 casas por passo não salva o tanque e tira tiros das torres ([dados](media/exp_flee.txt)). |
| Treinar com a regra de mira dentro do jogo (rodada 11): a rede aprende já contando com a correção da mira | Destilada 54,0%, +26 em 300 partidas contra a base (corte de 55%) e 76,2% contra o estágio 09, que o agente final vence em 80,0%. Ramos: 56%, 39% e 42%. |
| Acrescentar a memória do time à rede pronta (rodada 12): canais novos com peso zero e uma rodada do ciclo de população | Destilada 48,0%, −16 em 300 partidas contra a base. A rede não usa a entrada: pesos dos canais da memória com norma 0,03 a 0,16 (mediana dos outros: 1,42) e o mesmo resultado com a memória desligada ([dados](media/mem_ablation_r12.json)). |
| Deixar a 3ª torre com o adversário quando ele a toma | +30 a +90 de saldo contra o heurístico, −45 a −85 contra adversários médios. Descartada ([dados](media/hold_variants_parcial.txt)). |

O último item veio de um rastreamento
([`scripts/tower_flips.py`](scripts/tower_flips.py)): em 40 de 64 partidas
contra o heurístico ele toma a torre neutra, nós a retomamos em uns 10
passos e a partida acaba 100 passos depois (saldo +1170, contra +1567
quando vai até o fim). Uma torre nunca volta a ser neutra, então não há
como recuperar o estado "2 nossas, 1 neutra"; é um teto do saldo contra
adversários fracos que a rede atual não contorna.

## Lastro

- `runs/<treino>/metrics.jsonl`: uma linha por iteração de cada treino;
  `runs/<treino>/gauntlet.jsonl`: bateria fixa por snapshot.
- `runs/evo/log.jsonl`: cada rodada do ciclo de população.
- `stages/`: 10 checkpoints, da imitação inicial ao agente final. Qualquer um
  joga com `python -m lab.replay --blue ckpt:stages/<arquivo>.pt`.
- `media/`: vídeos, escada de Elo (`ladder.json`), comparação final.
- `dashboard/notes.json`: decisões com data, achado e evidência.

## Reprodução

```bash
# imitação
python train.py --run runs/bc1 --iters 120 --worker-device mps \
    --width 32 --hidden 512 --blocks 1 --teacher script:teacher \
    --c-ppo 0 --c-bc 1 --beta 0.6 --beta-final 0 --p-self 0.25 --p-past 0 \
    --minibatch 2048 --lr 2e-3 --lr-final 4e-4 --snapshot-every 20 --sync 0

# PPO em liga, estágio 1 (parado na iteração 70) e estágio 2
python train.py --run runs/ppo1 --init runs/bc1/state.pt \
    --init-temperature 0.5 --iters 400 --worker-device mps --c-bc 0 \
    --lr 2e-4 --lr-final 1e-4 --ent 0.003 --ent-final 0.001 --target-kl 0.02
python train.py --run runs/ppo2 --init runs/ppo1/state.pt --hold-until 700 \
    --iters 600 --worker-device mps --lr 2e-4 --lr-final 8e-5 \
    --ent 0.003 --ent-final 0.001 --target-kl 0.02 --sync 0 --offpolicy 1 \
    --extra-ckpts "runs/ppo1/snapshots/*.pt,runs/bc1/snapshots/iter_00120.pt" \
    --bots "heuristic,heuristic:farm=3,random,script:teacher,script:rush,script:brawler,script:farm6,script:stack,script:noisy"

# conjunto de 5 redes → rede destilada 1
python -m lab.distill --run runs/dist1 --init runs/ppo2/snapshots/iter_00390.pt \
    --teacher runs/ppo2/snapshots/iter_00150.pt,runs/ppo2/snapshots/iter_00390.pt,runs/ppo1/snapshots/iter_00070.pt,runs/ppo5/snapshots/iter_00100.pt,runs/ppo4/snapshots/iter_00120.pt

# ciclo de população (a rodada 2 gerou a rede do estágio 08; a rodada 6,
# já com as entradas novas, gerou a rede final; 7 e 8 foram rejeitadas)
python -m lab.evolve --base runs/dist1/snapshots/iter_0012.pt --rounds 7 --first 2
python -m lab.evolve --base runs/aug/base.pt --rounds 2 --first 6
python -m lab.evolve --base runs/evo/r6_dist/snapshots/iter_0012.pt --rounds 1 \
    --first 8 --branches plano,explorador,cacador,largada,defensor

# comparação final e medidas
python scripts/final_pick.py
python -m lab.fastarena 200 ckpt:checkpoints/policy.pt heuristic
# (a arena rápida joga só a rede, sem a esquiva; o agente completo joga
#  em scripts/vs_teams.py, pelo adaptador oficial)
python scripts/vs_teams.py 200 nos script:teacher nos heuristic

# diagnóstico do duelo, rastreador de tiros e outros times
python scripts/diagnose.py script:teacher 64
python scripts/tracker_check.py script:teacher 6
python scripts/class_sensitivity.py script:teacher 12
python scripts/vs_teams.py 200 nos <pasta com agent.py e policy.pt>

# análise de partidas, regra de mira (opções trocadas na hora) e 3ª torre
python scripts/analyze_game.py 200 nos script:teacher
python scripts/vs_teams.py 200 cfg:aim_step=0:stages/10_final_mira.pt script:teacher   # sem reposicionar
python scripts/hold_check.py checkpoints/policy.pt 40 heuristic

# farm na largada: medida, regra, treino (rodada 10) e teto
python scripts/farm_check.py --n=64 nos script:teacher cfg:aim_farm=1:stages/10_final_mira.pt script:teacher
python -m lab.evolve --base runs/evo/r6_dist/snapshots/iter_0012.pt --rounds 1 --first 10 --branches farm,xptime
python scripts/xp_bonus.py 400 0,3,10,30 20

# regra de mira dentro do treino (rodada 11)
python -m lab.evolve --base runs/evo/r6_dist/snapshots/iter_0012.pt --rounds 1 \
    --first 11 --branches plano,individual,explorador \
    --rule aim_tower=1,aim_hunt=1,aim_step=8

# memória do time: conferência, rede pronta + memória (rodada 12), ablação
python scripts/mem_check.py 2
python -m lab.upgrade --mem runs/evo/r6_dist/snapshots/iter_0012.pt runs/mem/base.pt
python -m lab.evolve --base runs/mem/base.pt --rounds 1 --first 12 \
    --rule aim_tower=1,aim_hunt=1,aim_step=8
python scripts/vs_teams.py 200 \
    cfg:temperature=0,aim_tower=1,aim_hunt=1,aim_step=8:runs/evo/r12_dist/snapshots/iter_0012.pt \
    cfg:temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,mem=0:runs/evo/r12_dist/snapshots/iter_0012.pt

# treino do zero com e sem memória (dois braços, 1h40 cada) e comparação
zsh scripts/mem_ab.sh 1
python scripts/vs_teams.py --out=memab_1_ppo.json --seed=920000 400 \
    cfg:temperature=0:runs/memab/b_ppo2/snapshots/iter_00150.pt \
    cfg:temperature=0:runs/memab/a_ppo2/snapshots/iter_00150.pt
```

Cuidado com a GPU do Mac (MPS, float16): com a memória da máquina
disputada por outros programas, ou com medições rodando junto com o
treino, ela devolve valores inválidos. O `lab/learner.py` descarta o lote
quando a perda não é finita (4 lotes em 440 iterações dos treinos do
zero) e as medições rodam com o treino parado.

## Pendências que dependem do time

- `equipe.json`: nome do time (hoje está `DEFINIR NOME DO TIME`) e o
  segundo integrante. Depois, `python submit.py` gera o zip na raiz.
- Confirmar com o professor como o saldo de placar do desempate é
  calculado. Se não for a soma de (pontos pró − pontos contra), segurar a
  3ª torre pode ser desligado com `hold_until = 0` no checkpoint, sem
  retreinar.
- O repositório precisa ser público no GitHub com o zip na raiz.
