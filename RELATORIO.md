# Relatório — agente TankGrid

**Torneio em 10/12/2026: 1º lugar.** O estágio 15 foi entregue às 7h02 de
10/12 e jogou 45 partidas, 3 contra cada um dos outros 15 agentes, sem
nenhuma derrota, somando mais de 50 mil pontos, mais que o triplo do
segundo colocado (números informados ao time no dia; a tabela oficial é do
professor). As medições de 09 e 10/12 contra as entregas públicas dos
outros times estão na seção "Depois da entrega".

Estado do agente em 07/12/2026, 5h30, sem mudança até a entrega. **O agente final é o estágio 15**: um
conjunto de duas redes na hora de jogar (a rede dos estágios 12 e 13, com
peso 4, e a linhagem L4 treinada do zero no motor atualizado pelo
professor, com peso 1), com as mesmas regras do estágio 13: esquiva de
tiros, mira e reposicionamento voltados às torres, regra da 3ª torre e as
duas regras de coordenação entre os três tanques. Ele vence o estágio 14
em 53,5% de 10.000 partidas inéditas (7 erros-padrão acima de 50%) e soma
+13301 de saldo no painel de 13 adversários, contra +13021; **o ganho é
real e pequeno, e ficou abaixo dos 55% que usamos como critério até o
estágio 13** (seção "Estágio 15"). O estágio 14 era o mesmo conjunto com a
linhagem L3 no lugar da L4 e vencia o 13 em 53,4% de 3.200 partidas; o 13
vencia o 12 em 55,6% de 800; o 12 vencia o 11 em 60,7% de 1.000. Os
estágios anteriores continuam em `stages/` (`14_conjunto_l3.pt`,
`13_coordenacao.pt`, `12_mistura_motor_novo.pt`, `11_final_mistura.pt`,
`10_final_mira.pt`). O `gbc063_submission.zip` definitivo, do time
Fazueli, está na raiz do repositório; foi gerado de novo em 06/12, 15h26,
com o estágio 15 (21,0 MB).
Na noite de 06 para 07/12 uma quinta linhagem do zero (L5) treinou 85
blocos e três candidatos a estágio 16 foram medidos em 2.000 partidas
cada contra o 15: 48,4%, 49,0% e 49,7%. Nenhum passou; o agente e o zip
não mudaram (seção "Linhagem L5").
Na tarde de 05/12 a L3 treinou mais 28 blocos e cinco candidatos a estágio
15 foram medidos: todos empatam com o 14 (seção "Mais 28 blocos da L3");
o que mudou de verdade foi o treino, que deixou de gravar swap (seção
"Linhagem L3").

**Os números das seções "Busca por um estágio 13", "Motor atualizado pelo
professor" e "Estágio 12" foram medidos no motor novo; todos os outros,
no motor antigo.**

As seções de análise mais abaixo foram escritas até 23/11: nelas, "agente
final" é o estágio 10, salvo quando o texto diz estágio 11 ou 12. Nas
seções de 24 e 25/11, "agente final" e "agente atual" são o estágio 12. Nas
medições da seção "Estágio 14", `nos` é o estágio 13; das seções seguintes
de 05/12 em diante, `nos` é o estágio 14, até a última medição da seção
"Estágio 15", em que `nos` já é o estágio 15, como nas seções de 07/12.

O painel com gráficos, vídeos e todas as decisões está em
[`dashboard/index.html`](dashboard/index.html) (dados gerados por
`python -m lab.dashboard`).

## Depois da entrega: as entregas dos outros times e o torneio (09 e 10/12)

### Entrega

Em 10/12, às 7h02, o `gbc063_submission.zip` do estágio 15 foi colocado na
raiz do repositório do time que estava na lista do professor
([williancasagrandi/gbc063-kvcache-rl](https://github.com/williancasagrandi/gbc063-kvcache-rl)).
O arquivo publicado é idêntico ao deste repositório (22.009.563 bytes,
sha256 `f57279a66e265d124c87ac046cc47c0b0a7331d260ed3d7eb9d53b4ee1a09e68`),
conferido baixando-o de volta sem autenticação.

### Estágio 15 contra as 14 entregas públicas

Entre 09 e 10/12, 14 times tinham um `gbc063_submission.zip` jogável em
repositório público. O estágio 15 jogou 200 partidas contra cada um, pelo
adaptador oficial, metade de cada lado do mapa
([`scripts/vs_teams.py`](scripts/vs_teams.py)). Cada entrega foi fixada
num commit, e os imports de todos os `.py` do zip foram conferidos antes
de rodar.

| Time | Repositório (commit) | Vitórias em 200 | Saldo médio | Pior saldo | Dados |
| --- | --- | --- | --- | --- | --- |
| NuanceBornPizza | DaveBornPizza/embaixadinhas-rl (`c613f661`) | 191 | +905 | −702 | [json](media/vs_dave.json) |
| CARAMELO VERDE | MateusViegasCode/gbc063-robo-aspirador (`bd4e7259`) | 194 | +935 | −567 | [json](media/vs_viegas.json) |
| AlphaTank | sergio-matos-tech/tankgrid-rl (`425aab57`) | 198 | +1237 | −81 | [json](media/vs_alphatank.json) |
| ggez | JoseEMiranda/Robo-Armazem (`aa7a77c0`) | 199 | +1704 | −123 | [json](media/vs_ggez.json) |
| Agente_CopyCat | Joaogabrielviana/Teste_arena (`454a229d`) | 200 | +1288 | +399 | [json](media/vs_copycat_zip.json) |
| IronStriker | Matheeusmh/gbc063-arena (`eeb1461b`) | 200 | +964 | +346 | [json](media/vs_ironstriker.json) |
| ThanksClaudio | math-mcruz/IA-Truco-Mineiro (`1e846306`) | 200 | +1524 | +384 | [json](media/vs_thanksclaudio.json) |
| cruzasco | giovanaalmeida19/gbc063---intelig-ncia-artificial (`65df8eb1`) | 200 | +1640 | +350 | [json](media/vs_giovana.json) |
| (sem nome de time) | gabrielhca/gbc063-tankgrid (`08292e65`) | 200 | +1194 | +305 | [json](media/vs_gabriel.json) |
| Bob Calça Quadrada | FlorenceFrankllin/Inteligencia-Computacional (`b328d313`) | 200 | +1358 | +292 | [json](media/vs_florence.json) |
| (sem nome de time) | vitormrocha/Trabalho_IA_GBC063 (`4f3c37c5`) | 200 | +1504 | +329 | [json](media/vs_vitor.json) |
| FogueteiroSocialistas | viniciussilva010/IA-gbc063- (`8615f25b`) | 200 | +1451 | +338 | [json](media/vs_vinicius.json) |
| STUART | Daniel-B-Oliveira/TankGrid (`4db551e4`) | 200 | +919 | +291 | [json](media/vs_daniel.json) |
| Tank You Very Much | IsaacMirandaCamargos/tank-you-very-much (`e852255b`) | 200 | +1267 | +292 | [json](media/vs_tankyou.json) |

Total: **2.782 vitórias em 2.800 partidas**, nenhum empate. As 18 derrotas
ficaram em quatro times (9, 6, 2 e 1). "Saldo" é a média de (nossos pontos
− pontos deles); "pior saldo" é a pior partida das 200.

O adversário mais forte foi o NuanceBornPizza: 95,5% de vitórias nossas,
placar médio de 1.560 a 656.

### As derrotas

As 8 derrotas para CARAMELO VERDE e AlphaTank foram analisadas partida a
partida ([`scripts/loss_check.py`](scripts/loss_check.py),
[`scripts/loss_report.py`](scripts/loss_report.py); fichas em
[`media/fichas_viegas.json`](media/fichas_viegas.json) e
[`media/fichas_alphatank.json`](media/fichas_alphatank.json)):

- Em 7 das 8, o adversário tinha sorteado um Artilheiro e nós nenhum. O
  Artilheiro é a classe de maior dano por passo em torre.
- Contra o CARAMELO VERDE, vencemos 7 das 12 partidas em que eles tinham
  mais Artilheiros que nós (nenhuma das 2 em que tinham dois) e 187 das
  188 restantes.

Quatro regras contra o Artilheiro já tinham sido medidas e descartadas
(seção "O estágio 14 contra tudo o que temos"), então o agente não foi
alterado antes da entrega. As 9 derrotas para o NuanceBornPizza e a
derrota para o ggez não foram analisadas.

### Torneio

O torneio foi em 10/12. Resultado informado ao time: 1º lugar, 45
partidas (3 contra cada um dos outros 15 agentes), nenhuma derrota, mais
de 50 mil pontos somados, mais que o triplo do segundo colocado. Este
repositório não tem a tabela do torneio; ela é do professor.

## Busca por um estágio 13 (noite de 04 para 05/12)

Com o computador livre por 12 horas (21h57 às 9h57, na tomada, sem deixar
a máquina usar swap), tentamos passar do estágio 12 por três caminhos:
redes novas, busca na hora de rotular e regras que usam o que só o `Agent`
sabe, por atender os três tanques. Toda medida é o confronto direto com o
estágio 12 (`nos`) pelo adaptador oficial, 400 partidas nas sementes
1100000+ (erro-padrão de 2,5 pontos), e confirmação em sementes que não
foram usadas na escolha.

### Redes: nenhuma passou do estágio 12

| Tentativa | Contra o estágio 12 |
| --- | --- |
| L3 no bloco 18, sozinha (a linhagem pausada em 25/11) | 33,5%, −277 (200 partidas) |
| Conjunto de duas redes na hora de jogar, estágio 12 + L1 (pesos iguais, 3,9 ms por ação) | 45,8%, −45 |
| Conjunto estágio 12 (peso 2) + L3 | 47,8%, −4 |
| Conjunto estágio 12 (peso 4) + L3 | 44,2%, −71 |
| e1: uma rede destilada do conjunto estágio 12 + L1 + L3 (`lab.distill`, o passo planejado em 25/11) | 44,5%, −76 com 4 iterações; 48,8%, −30 com 12 |
| X1: PPO a partir da rede do estágio 12, com a liga jogando em argmax e a regra de mira dentro do treino | 42,8%, −80 na iteração 70; 48,0%, −44 na 140; 44,2%, −80 na 210; 44,8%, −85 na 280, onde foi parado |
| X3: o mesmo treino a partir da L3 | 34,2%, −255 na iteração 140 |

O mecanismo que produziu os estágios 11 e 12 (misturar a rede atual com
uma linhagem independente) não funcionou desta vez: a L3 ficou bem abaixo
do estágio 12, e um parceiro fraco puxa o conjunto para baixo mesmo com
peso menor. Uma quarta linhagem do zero (L4) foi iniciada às 22h10 e
interrompida na iteração 29 do PPO em liga, para dar lugar aos treinos a
partir de redes prontas (a L3, com 5 horas de treino, parou em 33,5%). Dados: [`media/s13_ens_resumo.json`](media/s13_ens_resumo.json)
(conjuntos e destiladas, transcritos da saída do `scripts/vs_teams.py`),
[`media/s13_x1.json`](media/s13_x1.json), [`media/s13_x3.json`](media/s13_x3.json),
[`media/s13_ens1.json`](media/s13_ens1.json). O `agent.py` passou a aceitar
pesos por membro do conjunto (`member_weights`), e o
[`scripts/mk_ens.py`](scripts/mk_ens.py) monta esses arquivos.

Duas opções do treino entraram nesta noite: `--opp-temp 0` (as redes
congeladas da liga jogam em argmax, como no torneio) e a liberação do
cache da GPU depois de cada atualização (`lab/learner.py`), que derrubou a
memória do aprendiz de 26 GB para 9 a 15 GB.

### Busca para rotular (iteração de especialista): rótulos são ruído

[`lab/expert2.py`](lab/expert2.py) avalia, em cada estado, as ações
candidatas jogando alguns passos à frente em vários cenários (o adversário
sorteado da própria rede) e usa a melhor como rótulo. Antes de treinar,
medimos se o rótulo se repete: em 600 estados com 4 cenários por ação, a
vantagem estimada em metade dos cenários tem correlação 0,08 com a da
outra metade, e a melhor ação coincide em 31% dos estados (25% seria o
acaso). O ganho aparente de 0,174 cai para 0,027 quando medido em
cenários que não participaram da escolha. Com esse custo por rótulo não
dá para tirar um sinal útil em uma noite; a ideia foi abandonada antes do
treino.

### Regras de coordenação entre os três tanques

O mesmo `Agent` decide os três tanques do time, um depois do outro, no
mesmo passo. A rede decide cada tanque sem saber o que os outros dois
acabaram de escolher. Instrumentamos o motor para procurar o que se perde
com isso (12 partidas do estágio 12 contra ele mesmo, valores por partida
de um time; [`media/s13_instrumentos.json`](media/s13_instrumentos.json)):

| Medida | Valor | Script |
| --- | --- | --- |
| Movimentos que falham | 127,6 de cerca de 2.200; em 67,6 um companheiro chegou antes na casa (em 22,3 deles o tanque atirava, da casa errada) | [`scripts/move_check.py`](scripts/move_check.py) |
| Balas que chegam com a torre já nossa (atravessam sem efeito) | 80 de 474 a caminho de torre | [`scripts/overkill_check.py`](scripts/overkill_check.py) |
| Destino das balas | 38% torre, 19% forma, 5% tanque, 38% nada | [`scripts/shots_check.py`](scripts/shots_check.py) |
| Tempo com tanque morto | 36 de 2.400 tanque-passos; todos terminam no nível 15 | [`scripts/damage_check.py`](scripts/damage_check.py) |
| Torres | cada time toma (e perde) cerca de 105 torres por partida; a torre fica 11 passos com cada dono | [`scripts/refire_check.py`](scripts/refire_check.py) |

Entre dois agentes iguais a partida é uma corrida de dano nas torres, com
quase nada a ganhar em sobrevivência. Três regras saíram daí, todas
opções do `agent.py` desligadas por padrão:

**`claim` (reserva de casa).** O jogo move os tanques numa ordem
sorteada; dois que escolhem a mesma casa colidem e um fica parado. Cada
tanque passa a descontar dos seus logits os movimentos que terminam numa
casa já escolhida por um companheiro neste passo. As colisões entre
companheiros vão de 67,6 para 0 por partida e os movimentos que falham,
de 127,6 para 50,8 (os que restam são casas tomadas antes pelo
adversário, formas e muros).

**`spare` (poupar tiro em torre condenada).** O agente guarda os tiros
que os três tanques já deram em cada torre e o passo em que chegam; se o
dano no ar já derruba a torre, a regra de mira a trata como nossa. A
previsão é boa (de 95,5 condenações por partida, 93,9 caem em 2,2 passos
em média, [`scripts/spare_debug.py`](scripts/spare_debug.py)), mas o
tanque quase nunca tem alvo melhor para o tiro poupado: a fração de balas
desperdiçadas não cai (17% com e sem a regra).

**`prefire` (tiro antecipado na torre nossa que vai cair).** A bala
atravessa a torre enquanto ela é nossa; se chegar depois da troca de
dono, já tira vida. Um oráculo que conhece o passo da queda acha 41,5
tiros desses por partida (9% a mais de balas em torre). Na prática quase
todos acontecem quando o tanque já tem outra torre para acertar: a regra,
que só age quando não há, soma 3 balas úteis por partida
([`scripts/prefire_debug.py`](scripts/prefire_debug.py)). Descartada sem
medir força.

| Regra | Contra o estágio 12 |
| --- | --- |
| `claim = 50` | 52,5%, +29 (400, sementes 1100000); 52,9%, +31 (800, sementes 1110000); 53,5%, +32 (800, sementes 1120000). **Soma: 53,1% em 2.000 partidas**, 2,7 erros-padrão acima de 50% |
| `spare = 0` | 53,0%, +23 (400) |
| **`claim = 50` + `spare = 0`** | 53,5%, +47 (400, sementes 1100000); **55,6%, +70 (800, sementes 1130000)**. Soma: 54,9% em 1.200 partidas, 3,4 erros-padrão acima de 50% |
| `aim_step = 12` (reposicionar com mais folga; hoje 8) | 50,2%, +3 (400) |
| `aim_step = 5` | 47,5%, −17 (400) |

Dados: [`media/s13_claim.json`](media/s13_claim.json),
[`media/s13_spare.json`](media/s13_spare.json),
[`media/s13_rules.json`](media/s13_rules.json).

### Estágio 13: as duas regras de coordenação

O critério para trocar o agente final é o das trocas anteriores, fixado
antes: 55% ou mais no confronto direto em sementes inéditas e painel sem
piorar na soma dos saldos. A `claim` sozinha não chega lá: o ganho dela é
real (53,1% em 2.000 partidas) e pequeno. As duas regras juntas passam:
55,6% em 800 partidas que não participaram de nenhuma escolha. A `spare`
entra porque a combinação mede 1,8 ponto acima da `claim` sozinha (54,9%
em 1.200 contra 53,1% em 2.000), mas essa diferença é de um erro-padrão e
a instrumentação não mostra de onde ela vem; o que a regra muda de fato é
tirar da mira, cerca de 2 passos antes, a torre que já vai cair.

Painel, 200 partidas por linha, mesmas sementes (900000+) e mesmos
adversários do painel do estágio 12
([estágio 13](media/s13_painel.json); estágio 12 com `hold_keep` em
[`media/hold4_e12.json`](media/hold4_e12.json) e
[`media/hold5_keep_painel.json`](media/hold5_keep_painel.json); uma linha
da base foi rodada de novo nesta noite e deu o mesmo resultado até a casa
decimal, [`media/s13_base_check.json`](media/s13_base_check.json)):

| Adversário | Estágio 12 | Estágio 13 |
| --- | --- | --- |
| heurístico | 100%, +1181 | 100%, +1199 |
| aleatório | 100%, +1597 | 100%, +1601 |
| bot hunter | 99,5%, +1112 | 100%, +1167 |
| bot deathball | 100%, +1055 | 99,5%, +1025 |
| bot turtle | 99,0%, +952 | 100%, +995 |
| bot rush | 98,0%, +916 | 98,0%, +908 |
| professor programado | 97,5%, +857 | 98,5%, +881 |
| bot brawler | 98,5%, +893 | 96,0%, +900 |
| PPO 2 (amostrando) | 99,5%, +1209 | 100%, +1200 |
| PPO 2 (maior pontuação) | 99,0%, +1048 | 98,5%, +1049 |
| estágio 07 | 96,0%, +763 | 99,0%, +843 |
| estágio 09 | 91,0%, +688 | 93,0%, +696 |
| estágio 10 | 64,5%, +197 | 65,0%, +255 |
| **soma dos saldos** | **+12468** | **+12720** |

Dez linhas sobem e três caem, a pior em 30 pontos (deathball). Contra o
bot brawler as vitórias vão de 98,5% para 96,0% com o saldo 7 pontos
maior.

**O estágio 13 é a rede do estágio 12 com `play.claim = 50` e
`play.spare = 0`** no arquivo de pesos (`stages/13_coordenacao.pt`,
copiado para `checkpoints/policy.pt` em 05/12, 2h22). Conferido antes de
gerar o zip:

- com as opções novas desligadas, o `agent.py` desta noite decide igual
  ao do commit anterior (9.354 decisões em duas partidas, nenhuma
  diferente);
- o arquivo do estágio 13 decide igual à configuração medida (4.648
  decisões, nenhuma diferente);
- o zip jogado fora do repositório com o motor do professor: 12 vitórias
  em 12 (heurístico, aleatório e parado, dos dois lados, metade das
  partidas sem chamar `reset()`); 0,60 ms por ação em média, 99% das
  ações em até 0,77 ms, máximo 1,41 ms. As duas regras não mudam o tempo
  por ação;
- o motor do professor não mudou (`arena/` igual à versão de 22/11).

Para voltar ao estágio 12 basta copiar
`stages/12_mistura_motor_novo.pt` para `checkpoints/policy.pt` e rodar
`python submit.py`.

### Depois do estágio 13: mais regras e medições, nada adotado

Com o estágio 13 como base (`nos`), a mesma noite teve mais quatro regras
e quatro instrumentações. Todas as regras são opções do `agent.py`
desligadas por padrão; com elas desligadas o agente decide igual ao do
commit do estágio 13 (9.472 decisões, nenhuma diferente).

| Regra | O que faz | Contra o estágio 13 |
| --- | --- | --- |
| `focus = 1` | Com mais de uma torre alheia na linha, atira na que está mais perto de cair (vida estimada menos o dano nosso no ar) | 52,4%, +23 (800, sementes 1140000) |
| `focus = 3` | O mesmo, só quando a diferença é de 3 pontos de vida ou mais | 50,7%, −3 (800, mesmas sementes) |
| `idle = 1` | Tiro que não acertaria nada vira tiro através de uma torre nossa em linha (se ela cair antes de a bala chegar, a bala já tira vida) | 50,0%, −8 (800, sementes 1150000) |
| `focus = 1` + `burst = 50` | Foco e a regra da rajada do Caçador (abaixo) | **50,0%, +4 (2.400, sementes 1160000)** |

Dados: [`media/s14_focus.json`](media/s14_focus.json),
[`media/s14_focus3.json`](media/s14_focus3.json),
[`media/s14_idle.json`](media/s14_idle.json),
[`media/s14_focus_burst.json`](media/s14_focus_burst.json).

Os 52,4% da `focus = 1` em 800 partidas não se repetiram: com a regra da
rajada junto, em 2.400 partidas inéditas, o candidato empata com o estágio
13 (erro-padrão de 1 ponto). Nenhuma das quatro regras foi adotada.

O que a instrumentação mostra (estágio 13 contra ele mesmo, valores por
partida de um time):

- **Escolha de torre** ([`scripts/focus_check.py`](scripts/focus_check.py)):
  de 951 decisões com o canhão pronto, 638 têm torre alheia na linha (617
  atiram nela) e só 112 têm duas ou mais. Nessas, a rede já escolhe a de
  menor vida em 61% das vezes.
- **Sem torre na linha** ([`scripts/blocked_check.py`](scripts/blocked_check.py)):
  das 313 decisões restantes, 136 atiram em tanque, 108 em forma e 63 em
  nada; em só 10,5 a torre está escondida atrás de uma forma. Dos tiros
  perdidos, 107 têm uma torre nossa na linha, mas um oráculo que conhece o
  passo da queda só aproveitaria 11,8.
- **Posição** ([`scripts/position_check.py`](scripts/position_check.py), 12
  partidas): dos 2.354 tanque-passos vivos, 65,3% têm torre alheia na
  linha, 13,0% acontecem com as três torres nossas (não há alvo), 12,3% só
  têm torre nossa na linha e 9,4% não têm linha nenhuma (4,1% a até 8
  casas de uma torre, 5,3% longe: é o caminho de volta depois de morrer).
  Quando a torre em que o tanque batia vira nossa (242 vezes), ele volta a
  ter torre alheia na linha em 0,86 passo em média, 70% das vezes no passo
  seguinte: a `spare` tira a torre condenada da mira antes da queda e o
  reposicionamento da regra de mira já leva o tanque para outra linha.
- **Classes** ([`scripts/class_check.py`](scripts/class_check.py), 36
  partidas): o motor sorteia a classe de cada tanque nos níveis 5 e 10 e o
  agente não escolhe (o contrato é `act(obs) -> 0..80`). O dano em torre
  por tanque-passo vai de 0,56 (Quádruplo) a 1,28 (Artilheiro), então o
  sorteio pesa no resultado de cada partida. Em relação ao teto de cada
  classe (dano da bala × canos da frente ÷ recarga, atirando sempre), as
  que mais perdem são as de tiro a cada passo e a de rajada:

  | Classe | Tanque-passos por partida (dois times) | Dano em torre por passo | Fração do teto |
  | --- | --- | --- | --- |
  | Quádruplo | 599 | 0,56 | 89% |
  | Duplo-flanco | 552 | 0,92 | 69% |
  | Caçador | 547 | 0,90 | 48% |
  | Básico | 526 | 0,21 | 62% |
  | Artilheiro | 487 | 1,28 | 43% |
  | Tri-Ângulo | 449 | 0,57 | 69% |
  | Destruidor | 448 | 0,91 | 52% |
  | Assassino | 366 | 0,75 | 60% |
  | Flanco | 177 | 0,40 | 72% |
  | Triplo | 177 | 0,60 | 72% |
  | Atirador | 153 | 0,47 | 63% |
  | Metralhadora | 123 | 0,51 | 46% |
  | Duplo | 101 | 0,48 | 56% |

  O teto não é alcançável: o Artilheiro e a Metralhadora atiram todo
  passo e perdem cada passo de reposicionamento, o tiro da Metralhadora
  desvia em 30% das vezes, e o Destruidor desperdiça dano que passa da
  vida da torre.
- **Rajada do Caçador** ([`scripts/burst_check.py`](scripts/burst_check.py),
  36 partidas, dois times somados): o segundo tiro sai um passo depois, na
  mesma direção, da casa em que o tanque estiver. De 135 rajadas por
  partida, 83 têm o primeiro tiro em torre e 29 delas perdem o segundo.
  Em 18 a torre já era nossa quando a segunda bala acabou (não há o que
  fazer); em 11 a torre continuava alheia e o tanque tinha saído da linha.
  A regra `burst` (no passo do segundo tiro, trocar o movimento por um que
  mantenha a torre na linha) reduz essas 11 para 8.

Conclusão desta parte: no agente atual o que falta de dano em torre é
quase todo estrutural (sem alvo, caminho de volta, torre que cai com bala
no ar), e as regras que sobraram mexem em menos de 1% do dano.

### Estágio 14: L3 até o bloco 40 e o conjunto 4:1 (05/12, 4h às 9h)

Com as regras esgotadas, o resto da noite foi para "simplesmente treinar
mais": a linhagem L3 (do zero no motor novo, parada no bloco 18 desde
25/11) treinou sozinha na máquina das 4h04 às 7h31 e chegou ao bloco 40:
22 blocos novos de 60 iterações, 123 milhões de amostras, na mesma liga
(redes dos estágios 10, 11 e 12, a L1, os três últimos finais da própria
L3 e os adversários programados).

Medições contra o estágio 13 (`nos`), todas com as opções de jogo do
estágio 13 e em sementes que não tinham sido usadas:

| Candidato | Resultado | Partidas (sementes) |
| --- | --- | --- |
| L3 do bloco 40, sozinha | 40,5%, −134 | 400 (1170000) |
| Conjunto na hora de jogar: rede atual + L3, pesos iguais | 50,5%, +4 | 400 (1180000) |
| Conjunto: rede atual com peso 4 + L3 | 55,0%, +40 | 400 (1190000) |
| O mesmo conjunto 4:1, confirmação | **53,4%, +41** | 1.600 (1300000) |
| Segunda confirmação, depois da troca: o `policy.pt` instalado contra `stages/13_coordenacao.pt` | **53,4%, +46** | 1.600 (1400000) |

Dados: [`media/s14_L3c40_resumo.json`](media/s14_L3c40_resumo.json)
(três primeiras linhas, transcritas da saída impressa) e
[`media/s14_ens_d1x4_L3c40_conf.json`](media/s14_ens_d1x4_L3c40_conf.json),
[`media/s14_final_conf2.json`](media/s14_final_conf2.json).

O treino a mais rendeu: a L3 sozinha subiu de 33,5% (bloco 18, contra o
estágio 12) para 40,5% (bloco 40, contra o estágio 13, que é mais forte),
e o conjunto com ela passou de abaixo de 50% para acima. O conjunto 4:1 é
melhor que o estágio 13 com folga estatística (53,4% nas duas
confirmações de 1.600 partidas inéditas; juntas, erro-padrão de 0,9
ponto; somando as 400 primeiras, 53,6% em 3.600, saldo entre +40 e +46
nas três medições), mas **fica abaixo dos 55% do
critério de troca**, como a rodada 7 do ciclo de população (54,3%) e a
`claim` sozinha (53,1%) ficaram. O conjunto custa o dobro por ação (duas
redes; 2,9 ms com 12 processos disputando a CPU, contra 1,8 ms de uma
rede nas mesmas condições) e o `policy.pt` dele tem 23,6 MB (limite do
`submit.py`: 50 MB).

Painel, 200 partidas por linha, mesmas sementes (900000+) e mesmos
adversários do painel do estágio 13
([`media/s14_ens_painel.json`](media/s14_ens_painel.json)):

| Adversário | Estágio 13 | Conjunto 4:1 |
| --- | --- | --- |
| heurístico | 100%, +1199 | 100%, +1181 |
| aleatório | 100%, +1601 | 100%, +1596 |
| bot hunter | 100%, +1167 | 100%, +1239 |
| bot deathball | 99,5%, +1025 | 99,5%, +1085 |
| bot turtle | 100%, +995 | 99%, +964 |
| bot rush | 98%, +908 | 98,5%, +942 |
| professor programado | 98,5%, +881 | 99%, +972 |
| bot brawler | 96%, +900 | 98%, +996 |
| PPO 2 (amostrando) | 100%, +1200 | 100%, +1210 |
| PPO 2 (maior pontuação) | 98,5%, +1049 | 99%, +1044 |
| estágio 07 | 99%, +843 | 96%, +816 |
| estágio 09 | 93%, +696 | 95,5%, +726 |
| estágio 10 | 65%, +255 | 68,5%, +251 |
| **soma dos saldos** | **+12720** | **+13021** |

7 linhas sobem e 6 caem, a pior em 31 pontos (turtle). Contra o
estágio 07 as vitórias vão de 99,0% para 96,0% (6 derrotas a mais em 200)
e contra o brawler sobem de 96,0% para 98,0%.

**Decisão: o conjunto 4:1 virou o estágio 14, sabendo que ele não bate os
55%.** O critério das trocas anteriores tem duas partes. O painel não
piora (a soma sobe 301 pontos, 2,4%). O confronto direto deu 55,0% nas
400 primeiras partidas inéditas, mas a confirmação, quatro vezes maior,
deu 53,4%: a melhor estimativa do ganho é 3,5 pontos, não 5. Os 55%
existem para não adotar ruído de medições de 400 partidas (erro-padrão de
2,5 pontos); aqui eram 2.000 partidas inéditas na hora da decisão, 3,3
erros-padrão acima de 50%, com o mesmo saldo (+40 e +41) nas duas
medições e o painel concordando. Uma segunda confirmação, rodada depois
da troca com o arquivo já instalado, repetiu o número (53,4%, +46 em
1.600): no total, 3.600 partidas e 4,3 erros-padrão. Para o torneio, um agente que é melhor por pouco continua
sendo o melhor que temos, e a troca não mexe em regra nenhuma. O que ela
custa: duas redes por decisão (1,00 ms por ação no teste do zip, contra
0,64 ms) e um `policy.pt` de 23,6 MB (zip de 21,0 MB; limites do
`submit.py`: 50 e 60 MB). **Se o time preferir manter a regra dos 55% à
risca**, voltar é um comando: copiar `stages/13_coordenacao.pt` para
`checkpoints/policy.pt` e rodar `python submit.py`.

O arquivo `stages/14_conjunto_l3.pt` (copiado para
`checkpoints/policy.pt` em 05/12, 8h58) tem as duas redes, os pesos 4 e 1
e as opções de jogo do estágio 13; o `agent.py` não mudou (ele já somava
as log-probabilidades dos membros com os pesos do arquivo). O zip jogado
fora do repositório com o motor do professor: 12 vitórias em 12
(heurístico, aleatório e parado, dos dois lados, metade das partidas sem
chamar `reset()`); 1,00 ms por ação em média, 99% das ações em até
1,21 ms, máximo 1,86 ms.

Não deu tempo de destilar o conjunto numa rede só (o que voltaria a
0,6 ms por ação) nem de testar outros pesos; a destilação exige treino na
GPU, e o treino desta noite gravou swap (abaixo).

**Swap durante o treino.** O time pediu que a máquina não entrasse em
swap. Às 3h29 o treino e uma medição de 12 processos rodaram juntos por
4 minutos e o swap cresceu 40 MB; a partir daí foi um de cada vez. Mesmo
assim, o treino da L3 sozinho gravou cerca de 780 MB de swap entre 4h16 e
7h20 (contador de swapouts de 13.296.791 para 13.346.523 páginas de
16 KB), em umas 25 rajadas curtas: a memória livre oscila entre 17% e 82%
a cada atualização e o vigia ([`scripts/mem_watch.sh`](scripts/mem_watch.sh)),
que olhava só a porcentagem livre a cada 5 s, não pegou nenhuma. Isso só
foi visto às 7h31, no fim do treino. O vigia agora encerra tudo quando o
contador de swapouts cresce mais de 4 MB entre duas leituras, e as
medições depois das 7h31 não gravaram swap (contador parado). A causa foi
achada à tarde (o alocador do macOS segurando memória já liberada) e está
em "Linhagem L3".

### O estágio 14 contra tudo o que temos, e por que ele perde (05/12, 10h30 às 14h15)

Pedido do time: pôr o estágio 14 para jogar com todas as versões e com
adversários agressivos, ver se alguém ganha dele e, nas partidas que ele
perde, entender o motivo. Tudo pelo adaptador oficial, sementes 1500000+
([`scripts/gauntlet14.sh`](scripts/gauntlet14.sh)).

**Ninguém que temos ganha dele.** Versões anteriores
([`media/s14_g_versoes.json`](media/s14_g_versoes.json)):

| Adversário | Partidas | Vitórias do 14 | Saldo | Abates / mortes do 14 |
| --- | --- | --- | --- | --- |
| estágio 13 (três medições da adoção) | 3.600 | 53,6% | +43 | 7,3 / 5,8 |
| estágio 12 | 400 | 56,0% | +63 | 7,8 / 5,0 |
| estágio 11 | 400 | 66,2% | +204 | 8,3 / 3,6 |
| estágio 10 | 400 | 66,0% | +211 | 6,9 / 3,7 |
| estágio 09 | 400 | 94,0% | +728 | 3,9 / 4,1 |
| estágio 08 | 100 | 94,0% | +764 | 7,2 / 4,1 |
| estágio 07 | 100 | 100% | +863 | 5,5 / 2,6 |
| estágio 06 | 100 | 99,0% | +1060 | 9,5 / 1,9 |
| estágios 05, 04, 03, 02, 01 | 100 cada | 100% | +1035 a +1298 | — |

Adversários agressivos ([`media/s14_g_agressivos.json`](media/s14_g_agressivos.json)).
Os "matadores" são o próprio estágio 14 com a mira trocada depois da
decisão da rede ([`scripts/matador.py`](scripts/matador.py), pastas
`opp/matadorN`), então sem a regra o resultado seria 50%:

| Adversário | Partidas | Vitórias do 14 | Saldo | Abates / mortes do 14 |
| --- | --- | --- | --- | --- |
| matador 1: atira no tanque que estiver na linha, mesmo com torre na linha | 200 | 81,5% | +436 | 6,5 / 9,3 |
| matador 2: também troca o movimento para pôr um tanque na linha | 200 | 100% | +1218 | 24,9 / 3,6 |
| matador 3: também persegue o inimigo que vê | 200 | 100% | +1171 | 23,3 / 2,9 |
| bot hunter | 200 | 99,5% | +1227 | 4,5 / 1,7 |
| bot brawler | 200 | 97,0% | +963 | 7,0 / 2,9 |
| bot deathball | 200 | 99,5% | +1068 | 3,2 / 1,5 |
| bot rushball | 200 | 100% | +1084 | 3,3 / 1,4 |
| hunter extremo (dano em tanque vale 30, em torre 1, não recua) | 200 | 100% | +1391 | 15,9 / 1,7 |
| brawler extremo (idem) | 200 | 100% | +1342 | 16,0 / 1,9 |

O matador 1 mata mais do que morre e perde 81,5% das partidas: cada tiro
em tanque é um tiro a menos em torre. Os que vão atrás de tanque morrem
mais de 20 vezes por partida e mais da metade das partidas acaba antes do
fim, com o 14 segurando as três torres por 100 passos.

Demais bots, 100 partidas cada ([`media/s14_g_bots.json`](media/s14_g_bots.json)):
100% contra heurístico (padrão, `farm=3` e com 10% de ruído), aleatório,
parado, professor programado, rush, farm9, coward, stack e noisy; 99%
contra farm6. Não rodaram (a máquina passou a ser usada pelo time e o
vigia de memória encerrou a rodada): saldo, saldo0, saldo60, lateball,
turtle, focus e as linhagens L1 e L3 sozinhas. Turtle está no painel do
estágio 14 (99,0%) e a L3 sozinha faz 40,5% contra o estágio 13.

**Por que ele perde: o sorteio de classes.** Para cada partida de 600
contra o estágio 13 (as mesmas sementes da primeira confirmação) gravamos
uma ficha ([`scripts/loss_check.py`](scripts/loss_check.py),
[`media/s14_fichas_x13.json`](media/s14_fichas_x13.json); comparação de
vitórias e derrotas em [`scripts/loss_report.py`](scripts/loss_report.py)):
placar, torres e níveis a cada 50 passos, classes sorteadas, mortes por
trecho. O motor sorteia a classe de cada tanque nos níveis 5 e 10, o
agente não escolhe e a classe não muda mais. O Artilheiro (dois canos de
0,6 que atiram todo passo; 12,5% dos sorteios do nível 10) decide a
partida:

| Artilheiros do 14 menos os do 13 | Partidas | Vitórias do 14 | Saldo |
| --- | --- | --- | --- |
| −2 ou −3 | 21 | 0% | −839 |
| −1 | 126 | 4,0% | −523 |
| 0 | 299 | 54,8% | +59 |
| +1 | 136 | 96,3% | +557 |
| +2 | 18 | 100% | +808 |

- Em metade das partidas os dois times têm números diferentes de
  Artilheiros.
- Somando o dano em torre por passo de cada classe (tabela da seção
  anterior), 250 das 282 derrotas (89%) aconteceram com classes piores
  que as do adversário, e o sinal dessa diferença sozinho acerta o
  vencedor de 88,3% das partidas. Das 28 derrotas com soma melhor, 16
  têm diferença menor que 0,15 (classes praticamente iguais), 2 têm o
  Artilheiro do outro lado com dois Quádruplos, e em 18 das outras 26 o
  14 morreu mais que o 13 até o passo 200.
- Sem Artilheiro em campo (259 partidas) as outras classes também pesam:
  ter mais Duplo-flanco (77% contra 28%), Caçador (69% contra 37%) ou
  Destruidor (62% contra 25%) ajuda; ter mais Quádruplo, Tri-Ângulo ou
  Triplo atrapalha (26%, 22% e 42%).
- Com Artilheiros iguais, o segundo fator é o começo: quem morre menos
  até o passo 200 vence 69% (33% para quem morre mais), porque a morte
  tira metade do XP e o entrega a quem matou. Quem está 3 níveis à frente
  no passo 100 vence 65%.
- O lado do mapa não pesa: os 48,3% e 57,7% que apareceram contra o
  estágio 13 viram 53,0% e 55,3% no controle (14 contra 14).

Nos quadros ([`scripts/loss_frames.py`](scripts/loss_frames.py) grava PNGs
com a classe escrita ao lado de cada tanque):

- semente 1300000 (814 a 1454): no [passo 100](media/s14_derrota_1300000_p100.png)
  o 14 lidera 136 a 32 com as três torres, mas tem um tanque no nível 1
  (morreu) e dois Atiradores; no [passo 200](media/s14_derrota_1300000_p200.png)
  o 13 tem Artilheiro nível 15, Caçador 13 e Triplo 10 contra níveis 9,
  10 e 5, e as três torres;
- semente 1300012 (932 a 1363): o 14 mata 8 e morre 2, tem os três
  tanques no nível 15 contra níveis 8 e 9 e lidera 465 a 330 no passo
  300. Daí em diante perde por 560 pontos: no
  [passo 400](media/s14_derrota_1300012_p400.png) o Artilheiro do 13 está
  colado na torre do meio e a derruba sozinho.

**Contra quem o sorteio nos derrota.** A mesma ficha contra adversários
mais fracos, 300 partidas cada (`media/s14_fichas_x12.json`, `_x10`,
`_x09`, `_xbrawler`, `_xprofessor`):

| Adversário | Geral | Adversário com mais Artilheiros | Iguais | Nós com mais |
| --- | --- | --- | --- | --- |
| estágio 12 | 56,3% | 6%, −528 | 60%, +104 | 96%, +601 |
| estágio 10 | 69,3% | 29%, −200 | 74%, +263 | 100%, +835 |
| estágio 09 | 93,7% | 85%, +429 | 95%, +730 | 100%, +1007 |
| bot brawler | 99,0% | 97%, +616 | 99%, +967 | 100%, +1324 |
| professor programado | 98,3% | 94%, +579 | 99%, +945 | 100%, +1169 |

O sorteio só vira derrota contra quem joga quase tão bem quanto nós.
Contra o estágio 09 e os bots, o Artilheiro do outro lado custa uns 350
pontos de saldo e poucas partidas.

**Dá para neutralizar o Artilheiro inimigo? Quatro regras, nenhuma
funcionou.** Cada uma é o estágio 14 com uma regra a mais
(`scripts/matador.py`, pastas `opp/anti_artN` e `opp/evita_artN`), 600
partidas contra o estágio 14 normal nas mesmas sementes (1600000+). A
coluna que importa é a das partidas em que só o adversário tem mais
Artilheiros:

| Variante | Partidas nessa situação | Vitórias | Saldo | Abates / mortes |
| --- | --- | --- | --- | --- |
| controle (14 contra 14) | 122 | 6,6% | −588 | 3,7 / 9,2 |
| atira no Artilheiro quando ele está na linha | 129 | 5,4% | −607 | 5,0 / 8,8 |
| também troca o movimento para alinhar com ele | 138 | 0,7% | −1110 | 5,2 / 30,1 |
| desconto de 3 logits nos movimentos que entram na linha de tiro dele | 124 | 9,7% | −590 | 3,5 / 8,8 |
| desconto de 10 logits | 129 | 3,9% | −635 | 2,9 / 7,9 |

Nas outras situações as quatro variantes jogam como o controle (92% com
mais Artilheiros, 54% com iguais; o controle dá 54,2% no geral, e não
50%, porque nessas 600 partidas o lado A teve mais Artilheiros em 148 e
menos em 122). Caçar o Artilheiro não adianta porque ele também ganha os
duelos; fugir dele reduz as mortes e entrega as torres. Dados:
`media/s14_fichas_espelho.json`, `_anti1`, `_anti2`, `_evita3`,
`_evita10`.

**Conclusão.** As derrotas do estágio 14 para o 13 não apontam um defeito
que o 13 explore: os dois jogam quase igual e quem recebe o Artilheiro
vence. Treinar mais contra o 13 não muda o sorteio. O que sobra para
treino é (a) um treino só do cenário "adversário com Artilheiro e nós
sem", com o sorteio forçado no motor, que no melhor caso mexe em 20% das
partidas contra adversários do nosso nível, e (b) mais força geral pelo
caminho que deu o estágio 14 (mais blocos da L3 e novo conjunto). Os dois
dependem de o treino caber na memória sem swap. O caminho (b) foi feito
na mesma tarde, na seção seguinte.

### Mais 28 blocos da L3 e cinco candidatos a estágio 15 (05/12, 15h15 às 21h)

Com o treino cabendo na memória (causa e correção em "Linhagem L3"), a L3
foi do bloco 40 ao 68 das 15h15 às 18h31: 1.680 iterações, 104 milhões de
amostras, 6 minutos por bloco depois das correções (10 mil amostras por
segundo com 4 workers). Nenhum swap gravado depois das 15h38.

Depois, tudo medido contra o estágio 14 (`nos`) em partidas inéditas, com
as mesmas regras de jogo dos dois lados
([dados](media/s15_busca.json)):

| Candidato | Partidas | Vitórias | Saldo | ms por ação |
| --- | --- | --- | --- | --- |
| L3 no bloco 68, sozinha | 400 | 39,5% | −148 | 1,7 |
| Conjunto rede atual (peso 4) + L3 bloco 68: o estágio 14 com a L3 nova | 800 | 51,2% | −2 | 3,0 |
| Conjunto rede atual (4) + L3 bloco 40 + L3 bloco 68 | 800 | 49,0% | −8 | 4,3 |
| Conjunto rede atual (2) + L3 bloco 68 | 800 | 48,9% | −24 | 3,2 |
| e2: uma rede só, destilada do conjunto rede atual (4) + L3 bloco 68 (12 iterações, 7 min) | 800 | 51,0% | +7 | 2,0 |
| Conjunto e2 (4) + L3 bloco 68 | 800 | 52,0% | +30 | 3,1 |
| o mesmo, confirmação em outras sementes | 1.600 | 49,7% | −9 | 3,1 |

(Os tempos por ação são os da medição, com 12 processos disputando a CPU;
no teste do zip, sozinho, o estágio 14 gasta 1,0 ms.)

Leitura:

- **28 blocos a mais de L3 não mudaram o conjunto.** A L3 sozinha fazia
  40,5% contra o estágio 13 no bloco 40 e faz 39,5% contra o 14 no bloco
  68; como o 14 é uns 3 pontos mais forte que o 13, ela andou pouco. No
  papel de segunda rede do conjunto, o bloco 68 empata com o bloco 40.
- **Pôr as duas L3 juntas ou dar mais peso à L3 não ajuda** (49%).
- **A destilada e2 joga igual ao estágio 14 com uma rede só** (51,0%, +7),
  ou seja, metade do custo por jogada e um zip de 10 MB em vez de 21. Não
  troquei o agente por isso: não há ganho de força e o tempo do estágio 14
  (1,0 ms) já é folgado.
- O conjunto e2 + L3 foi o melhor nas primeiras 800 (52,0%, +30) e
  voltou a 49,7% nas 1.600 de confirmação: 50,5% em 2.400. Era ruído,
  como o 52,4% da regra `focus` na madrugada.

**O estágio 14 continua sendo o agente final.** Nada aqui chega perto dos
55% do critério: são 5.200 partidas em que cinco variações do mesmo
material (a rede atual e a L3) ficam entre 48,9% e 51,2%. A leitura é a
mesma da análise das derrotas: entre agentes deste nível o resultado é o
sorteio de classes, e mais treino da L3 ou outra forma de misturar as duas
redes não mexe nisso. Um ganho novo teria de vir de material diferente
(outra linhagem do zero, que custa de 7 a 10 horas de máquina para chegar
perto da rede atual, ou o treino do cenário de desvantagem de classe).

A destilação (`lab.distill`, 6 processos, 250 mil amostras por iteração)
não gravou swap, mas levou a memória comprimida do sistema de 1,8 para
6,8 GB; para rodar mais vezes, diminuir `--samples` ou `--procs`. Ela foi
rodada com `MallocLargeCache=0` no ambiente.

### Linhagem L4, do zero (05/12, 22h28, até 06/12, 7h31)

Material novo para um conjunto ou uma destilação: uma quarta linhagem do
zero (`runs/lin/L4`, semente 7, mesma arquitetura). A imitação já estava
pronta desde 04/12; o PPO em liga foi refeito (70 iterações em 8 minutos)
e os blocos começaram às 22h36. Duas diferenças para a L3: a regra de mira
do agente é aplicada dentro do treino (`RULE`), e a liga tem as redes de
hoje (a rede atual, a destilada e2, a L3 no bloco 68 e a L1).

```bash
STRONG="runs/lin/d1/snapshots/iter_0012.pt,runs/lin/e2/snapshots/iter_0012.pt,runs/lin/L3/c68/snapshots/iter_00060.pt,runs/lin/L1/c24/snapshots/iter_00060.pt" \
RULE="aim_tower=1,aim_hunt=1,aim_step=8" \
  .venv/bin/python scripts/detach.py logs/lin_L4_0512.log \
  caffeinate -is zsh scripts/lineage.sh L4 7 32 1 4 07:30
```

O `scripts/detach.py` roda o comando em sessão própria, para o treino não
morrer se o aplicativo que o lançou fechar (o vigia de memória tinha
morrido assim às 21h22). Para parar antes da hora:
`pkill -f lineage.sh; pkill -f train.py`.

A L4 rodou até as 7h31 de 06/12: 82 blocos, 4.920 iterações, 306 milhões
de amostras, 6,5 minutos por bloco. **Nenhum swap gravado a noite toda**
(contador de `vm_stat` em 13414316 às 22h28 e às 10h28, depois das
medições); o vigia não precisou agir.

Medição contra o estágio 14 (`nos`) em partidas inéditas, sementes
1900000 em diante, mesmas regras de jogo dos dois lados
([dados](media/l4_busca.json)):

| Candidato | Partidas | Vitórias | Saldo | ms por ação |
| --- | --- | --- | --- | --- |
| L4 no bloco 82, sozinha | 400 | 41,2% | −124 | 2,1 |
| Conjunto rede atual (4) + L4 bloco 82 | 800 | 53,6% | +53 | 3,0 |
| o mesmo, confirmação em outras sementes | 1.600 | 51,4% | +28 | 3,0 |
| Conjunto rede atual (4) + L3 bloco 40 + L4 bloco 82 (o estágio 14 mais a L4) | 800 | 55,5% | +74 | 4,1 |
| o mesmo, confirmação em outras sementes | 1.600 | 51,6% | +30 | 4,2 |

Leitura:

- **A L4 sozinha chega onde a L3 chegou** (41,2% contra o estágio 14; a
  L3 no bloco 68 faz 39,5%), com 82 blocos numa noite em vez de 68 em
  três sessões. A regra de mira dentro do treino e a liga com as redes de
  05/12 não a levaram além disso.
- **Os dois conjuntos passaram bem na primeira medição e não repetiram.**
  O de três redes bateu o critério nas primeiras 800 (55,5%) e fez 51,6%
  nas 1.600 de confirmação; o de duas, 53,6% e depois 51,4%. Somando
  tudo: 52,9% e 52,1% em 2.400 partidas cada. Nas 3.200 partidas de
  confirmação, que são as que não foram usadas para escolher o candidato,
  os dois juntos fazem 51,5%, com saldo +29: 1,7 erro-padrão acima de 50%.
- Pode haver um ganho real de 1 a 2 pontos com a L4 no conjunto, mas ele
  não se separa do ruído nem em 3.200 partidas e fica longe dos 55%. O
  estágio 14 foi adotado com 53,4% repetidos em duas confirmações de
  1.600 e painel melhor; aqui a confirmação caiu 4 pontos, e o conjunto de
  três redes ainda custaria uns 40% a mais de tempo por jogada e um zip de
  31 MB.

**Naquele momento (06/12, 10h30) o estágio 14 continuou sendo o agente
final e o zip não mudou.** Não
rodei o painel de 13 adversários nem a destilação dos três, porque os
dois só serviriam para um candidato confirmado. Com isto, as três
linhagens do zero no motor novo (L1, L3, L4) dão o mesmo retrato: sozinhas
ficam perto de 40% contra o agente atual e, no conjunto, valem de 0 a 2
pontos. Mais uma linhagem pela mesma receita não deve mudar o resultado.

**Correção, 06/12, 15h30:** a medição de 10 mil partidas da seção seguinte
mostrou que a leitura acima subestimou o conjunto de duas redes. Ele vale
3,5 pontos sobre o estágio 14, e as 1.600 partidas de confirmação (51,4%)
tinham caído no lado baixo do ruído. Ele virou o estágio 15.

Para retomar a L4: `runs/lin/L4/c82/state.pt`. Os conjuntos medidos estão
em `runs/ens/d1x4_L4c82.pt` e `runs/ens/d1x4_L3c40_L4c82.pt` (fora do
git; refazer com `scripts/mk_ens.py`).

Um cuidado de medição que apareceu aqui: o `caffeinate` do treino termina
com ele, e o Mac voltou a dormir às 7h39 com a primeira medição rodando
(400 partidas levaram 28 minutos em vez de 8). Medições longas também
precisam de `caffeinate -is`.

### Estágio 15: a L4 no lugar da L3, medido em 10 mil partidas (06/12, 10h57 às 15h50)

A seção anterior terminou numa dúvida: o conjunto da rede atual com a L4
parecia valer 1 a 2 pontos, e 3.200 partidas não separavam isso do ruído.
O time perguntou se o estágio 14 ainda podia melhorar e pediu a medição
grande. A regra ficou escrita antes de rodar
([`scripts/l4_10k.sh`](scripts/l4_10k.sh), commit `ecf4689`): trocar a L3
pela L4 dentro do conjunto (mesmo custo, duas redes com pesos 4 e 1) só
se o conjunto fizesse 51,5% ou mais em 10.000 partidas inéditas contra o
estágio 14, o que dá 3 erros-padrão acima de 50%, e se o painel de 13
adversários não piorasse na soma.

```bash
.venv/bin/python scripts/detach.py logs/l4_10k.log \
    caffeinate -is zsh scripts/l4_10k.sh
```

Cinco lotes de 2.000 partidas, sementes 1910000 a 1919999, mesmas regras
de jogo dos dois lados, 12 processos
([lote 1](media/l4_10k_1.json), [2](media/l4_10k_2.json),
[3](media/l4_10k_3.json), [4](media/l4_10k_4.json),
[5](media/l4_10k_5.json)):

| Lote | Partidas | Vitórias | Saldo | Placar médio |
| --- | --- | --- | --- | --- |
| 1 | 2.000 | 53,2% | +39 | 1151 a 1111 |
| 2 | 2.000 | 53,8% | +47 | 1155 a 1108 |
| 3 | 2.000 | 54,6% | +56 | 1159 a 1104 |
| 4 | 2.000 | 51,6% | +29 | 1146 a 1117 |
| 5 | 2.000 | 54,3% | +39 | 1151 a 1111 |
| **total** | **10.000** | **53,5%** | **+42** | **1152 a 1110** |

São 5.351 vitórias, 6 empates e 4.643 derrotas: 7,0 erros-padrão acima de
50%. Os cinco lotes ficaram acima de 51,5%.

Painel, 200 partidas por linha, mesmas sementes (900000+) e mesmos
adversários do painel do estágio 14
([`media/s15_ens_painel.json`](media/s15_ens_painel.json), rodado com
[`scripts/painel.sh`](scripts/painel.sh)):

| Adversário | Estágio 14 | Conjunto com a L4 |
| --- | --- | --- |
| heurístico | 100%, +1181 | 100%, +1248 |
| aleatório | 100%, +1596 | 100%, +1600 |
| bot hunter | 100%, +1239 | 100%, +1198 |
| bot deathball | 99,5%, +1085 | 100%, +1103 |
| bot turtle | 99%, +964 | 98%, +976 |
| bot rush | 98,5%, +942 | 100%, +987 |
| professor programado | 99%, +972 | 98,5%, +956 |
| bot brawler | 98%, +996 | 99%, +940 |
| PPO 2 (amostrando) | 100%, +1210 | 100%, +1211 |
| PPO 2 (maior pontuação) | 99%, +1044 | 99%, +1057 |
| estágio 07 | 96%, +816 | 97,5%, +866 |
| estágio 09 | 95,5%, +726 | 97%, +804 |
| estágio 10 | 68,5%, +251 | 76%, +355 |
| **soma dos saldos** | **+13021** | **+13301** |

10 linhas sobem e 3 caem, a pior em 56 pontos (brawler). A maior subida
é contra o estágio 10: de 68,5% para 76,0% das vitórias.

**Decisão: o conjunto com a L4 virou o estágio 15.** As duas partes da
regra passaram: 53,5% em 10.000 partidas (pedia 51,5%) e painel 280
pontos acima (2,2%). O custo não muda: duas redes por decisão (3,0 ms por
ação com 12 processos disputando a CPU, igual ao estágio 14), `policy.pt`
de 23,6 MB e zip de 21,0 MB. As regras de jogo são as mesmas do estágio
13 e o `agent.py` não mudou.

O que este resultado é e o que não é:

- **O ganho é do tamanho do anterior.** O estágio 14 passou do 13 com
  53,4%; o 15 passa do 14 com 53,5%. Os dois ficam abaixo dos 55% que
  valeram até o estágio 13. A diferença é a quantidade de evidência: aqui
  são 10.000 partidas escolhidas antes de olhar o resultado.
- **A confirmação de 1.600 partidas da manhã (51,4%) estava no lado baixo
  do ruído.** O erro-padrão dela é 1,25 ponto, e 51,4% fica a 1,7
  erro-padrão de 53,5%. Somando tudo o que este conjunto jogou contra o
  estágio 14 (800 + 1.600 + 10.000), ele faz 53,2% em 12.400 partidas.
  Diferenças de 2 a 4 pontos só aparecem com milhares de partidas; as
  medições de 800 e 1.600 das seções anteriores não tinham como
  enxergá-las.
- **Não medi o estágio 15 contra o 13 direto**, nem o conjunto de três
  redes (rede atual + L3 + L4) contra o estágio 15. O de três redes fez
  51,6% contra o 14 nas 1.600 partidas de confirmação, com 40% a mais de
  tempo por jogada; pode valer o mesmo que o estágio 15 ou um pouco mais,
  e só outra medição de 10 mil partidas diria.

O arquivo `stages/15_conjunto_l4.pt` (copiado para `checkpoints/policy.pt`
em 06/12, 15h26) tem as duas redes, os pesos 4 e 1 e as opções de jogo do
estágio 13. Conferências depois da troca:

- O zip novo extraído e jogado fora do repositório, com o motor do
  professor ([`scripts/zip_check.py`](scripts/zip_check.py)): 12 vitórias
  em 12, 22.041 ações, nenhuma inválida, 1,05 ms por ação em média, 99%
  das ações em até 1,6 ms, máximo 2,4 ms, nenhum acesso fora da pasta
  (seção "Conferência do contrato").
- O arquivo instalado (`nos`) contra o estágio 14, em mais 800 partidas
  inéditas (sementes 1920000 em diante): **53,4%, +55**
  ([dados](media/s15_empacotado.json)). É o mesmo número das 10 mil.

Nenhum swap gravado nas cinco horas de medição (contador de `vm_stat` em
13414316 do começo ao fim). Para voltar ao estágio 14: copiar
`stages/14_conjunto_l3.pt` para `checkpoints/policy.pt` e rodar
`python submit.py`.

### Linhagem L5 e três candidatos a estágio 16: nenhum passou (06/12, 15h57, até 07/12, 5h12)

Uma quinta linhagem do zero (`runs/lin/L5`, semente 11, mesma
arquitetura e mesma receita da L4), com a liga atualizada: a rede atual, a
destilada e2, a L4 no bloco 82 e a L3 no bloco 68. A regra de mira
continua dentro do treino. A cadeia inteira (treino, triagem e
confirmação) está em [`scripts/noite_l5.sh`](scripts/noite_l5.sh), escrita
e versionada antes de rodar, com a regra de adoção no cabeçalho: 51,5% ou
mais em 8.000 partidas inéditas para um conjunto de duas redes (52,0% para
três) e painel de 13 adversários não pior que +13301.

O treino foi das 15h57 às 19h06 (25 blocos), parou uma hora para o
computador ser usado e voltou das 20h07 às 2h36: **85 blocos, 5.100
iterações, cerca de 320 milhões de amostras**, 6,4 minutos por bloco.
Nenhum swap gravado (contador de `vm_stat` em 13414316 do começo ao fim).

Triagem contra o estágio 15 (`nos`), mesmas regras de jogo dos dois
lados, sementes 1921000 a 1927999
([solo](media/l5_solo.json), [a](media/l5_tri_a.json),
[b](media/l5_tri_b.json), [c](media/l5_tri_c.json)):

| Candidato | Partidas | Vitórias | Saldo | Abates/mortes | ms por ação |
| --- | --- | --- | --- | --- | --- |
| L5 no bloco 85, sozinha | 400 | 32,8% | −276 | 5,6 / 7,7 | 1,9 |
| a. Rede atual (4) + L5 | 2.000 | 48,4% | −22 | 7,1 / 7,3 | 3,0 |
| b. Rede atual (4) + L4 + L5 | 2.000 | 49,0% | −3 | 7,5 / 7,0 | 4,2 |
| c. Rede atual (4) + L3 bloco 40 + L4 (o conjunto de três que faltava medir) | 2.000 | 49,7% | −1 | 7,3 / 6,4 | 4,2 |

O erro-padrão de cada linha de 2.000 partidas é 1,1 ponto.

Leitura:

- **Nenhum candidato chegou aos 51% da triagem**, então a confirmação em
  8.000 partidas não rodou e o painel também não. **O estágio 15 continua
  sendo o agente final e o zip não mudou.**
- **Trocar a L4 pela L5 não ajuda** (48,4%, 1,4 erro-padrão abaixo de
  50%), e somar a L5 como terceira rede empata (49,0%) com 40% a mais de
  tempo por jogada.
- **O conjunto de três redes com a L3 e a L4 empata com o estágio 15**
  (49,7%). Era a medição que a seção "Estágio 15" deixou em aberto; a
  terceira rede não vale o custo.
- A L5 sozinha faz 32,8% contra o estágio 15. A L4 sozinha fazia 41,2%,
  mas contra o estágio 14, que é 3,5 pontos mais fraco; os dois números
  não se comparam direto.
- É a quarta linhagem do zero no motor novo com o mesmo retrato: sozinha
  perde do agente atual e, no conjunto, vale de 0 a 3 pontos. A L4 foi a
  única que deu um ganho confirmado. A receita está no teto do que
  consegue com esta arquitetura e este tempo de treino.

Para retomar a L5: `runs/lin/L5/c85/state.pt`.

### O estágio 15 contra ele mesmo: os tanques se matam pouco, e é de propósito (06/12)

Vídeo da partida (semente 7, azul vence por 1142 a 1070):
[12 passos por segundo](media/estagio15_vs_estagio15.mp4) e
[4 passos por segundo](media/estagio15_vs_estagio15_lento.mp4). Para ver
numa janela: `python scripts/watch.py --seed 7`.

Quem assiste vê os seis tanques no meio do mapa, frente a frente,
atirando nas torres e quase nunca um no outro. Instrumentei o motor nessa
partida para contar o destino de cada bala:

| Na partida da semente 7 | Azul | Vermelho |
| --- | --- | --- |
| Abates | 4 | 4 |
| Capturas de torre | 109 | 108 |
| Dano em torres | 2.123 | 1.736 |
| Dano em tanques inimigos | 212 | 228 |
| Com inimigo na linha e arma pronta: atirou na torre | 51% | 49% |
| Com inimigo na linha e arma pronta: atirou no tanque | 36% | 45% |

Das 1.213 balas do azul, 41% acertaram torre, 20% formas, 5% tanques e
33% nada. Em outras sete sementes o retrato é o mesmo: 3 a 10 abates por
time, 90 a 125 capturas por time, 4% a 7% das balas em tanques.

Não é limitação do jogo nem falha de mira; é a regra do agente
(`_aim` no `agent.py`): com uma torre que não é nossa na linha, o tiro vai
na torre; só sem torre na linha ele atira no tanque. O motivo é a
pontuação: **só torre dá ponto** (1 por torre por passo), e uma torre
troca de dono com 15 de dano, cerca de 110 vezes por time numa partida.
O abate rende XP e tira o tanque do jogo por uns 30 passos, mas quem
gasta as balas no tanque deixa de virar torres nesse intervalo. As
variantes que priorizam o tanque já tinham sido medidas e perdem (tabela
"O que não funcionou": tiro à queima-roupa, tanque que morre com 1 ou 2
tiros, ramo "caçador" do ciclo de população).

O que nunca tinha sido testado é uma rede treinada **desde o início** com
incentivo a abate somado ao de torre. É o experimento K1, na seção
seguinte.

### K1: rede treinada do zero com incentivo a abate (07/12, 5h15 às 15h56)

A linhagem K1 parte da mesma imitação da L5 e roda o mesmo treino pelo
mesmo número de blocos (85, semente 11, mesma liga, mesma regra de mira).
Só muda a recompensa do time: o abate passa de 0,1 para 0,5 e o dano em
tanque inimigo passa a valer 0,01 por ponto
(`--reward death=0.5,damage=0.01`); torre e vitória ficam iguais. A
cadeia e a leitura foram escritas antes de rodar
([`scripts/fila_abate.sh`](scripts/fila_abate.sh)): K1 contra L5 em 2.000
partidas, 53% ou mais = o incentivo ajudou, 47% ou menos = atrapalhou.

| Confronto (sementes 1940000 em diante) | Partidas | Vitórias | Saldo | Abates/mortes |
| --- | --- | --- | --- | --- |
| K1 sozinha × L5 sozinha ([dados](media/k1_vs_l5.json)) | 2.000 | 43,2% | −75 | 7,2 / 3,3 |
| K1 sozinha × estágio 15 ([dados](media/k1_solo.json)) | 400 | 24,0% | −334 | 6,1 / 4,5 |
| Rede atual (4) + K1 × estágio 15 ([dados](media/k1_tri.json)) | 2.000 | 48,4% | −32 | 7,6 / 6,1 |

**O incentivo atrapalhou.** A K1 mata mais que o dobro do que morre contra
a L5 (7,2 a 3,3) e mesmo assim perde 56,8% das partidas, 6 erros-padrão
abaixo de 50%. Contra o estágio 15 ela faz 24,0%, onde a L5 faz 32,8%. No
conjunto com a rede atual dá o mesmo que a L5 (48,4%). É o mesmo resultado
das regras de mira que priorizam o tanque, agora com a rede treinada para
isso desde o início: abate tira tempo de torre, e só torre pontua.
Limite do teste: a regra de mira (`aim_tower`) continuou ligada no treino
e no jogo, então com torre na linha o tiro ainda vai na torre; o que mudou
foi o movimento e os tiros sem torre na linha. Nenhum swap gravado.
O estágio 15 continua sendo o agente final.

## Motor atualizado pelo professor

Em 22/11 o professor publicou correções no motor (`arena/tankgrid/`, PRs
#1 e #2 do repositório dele); vimos em 24/11. O contrato do agente, o
`submit.py` e as versões obrigatórias não mudaram. O que mudou no jogo:

| Mudança | Antes | Agora |
| --- | --- | --- |
| Canos lado a lado (Duplo, Duplo-flanco, Artilheiro) | cada tiro nascia numa casa vizinha ao tanque e os dois passavam ao lado de um alvo alinhado | todo tiro nasce na casa do tanque |
| Escalar "recarga pronta" da observação | 1 só com a recarga zerada (um passo atrasado) | 1 no passo em que o tiro sairia |
| Torre | atirava a cada 4 passos | a cada 3, como diz o `RULES.md` |
| Renascimento | 7 decisões fora | 8 |
| Crédito de abate | qualquer dano anterior, sem prazo | só dano dos últimos 30 passos |
| `env.reset()` sem seed | repetia a mesma partida | joga a partida seguinte |

Também entraram replays (`tankgrid/replay.py`, `play.py --save-replay`) e
testes do motor (`tests/`). Copiamos tudo para este repositório.

**O que ajustamos no agente.** Duas regras do `agent.py` supunham o tiro
nascendo ao lado do tanque: a regra de mira (`BARRELS`) e o rastreador de
tiros da esquiva (`LATERAL_CLASSES`). As duas passaram a usar a casa do
tanque. A rede é a mesma do estágio 11. Os bots programados de `lab/bots.py`
tinham a mesma suposição e também foram corrigidos, então ficaram mais
fortes.

| No motor novo, 200 partidas por linha (semente 900000) | Zip de 9h40, sem ajuste | Com o ajuste |
| --- | --- | --- |
| heurístico | 100%, +1286 | 100%, +1251 |
| aleatório | 100%, +1602 | 100%, +1601 |
| professor programado (corrigido na 2ª coluna) | 100%, +1137 | 98,5%, +889 |
| bot hunter (idem) | 100%, +1303 | 99,0%, +1147 |
| bot brawler (idem) | 99,5%, +1048 | 96,0%, +862 |
| estágio 10 (com o mesmo código do agente) | 63,0%, +102 | 51,0%, +37 |

As colunas não se comparam linha a linha, porque na segunda os bots
programados e o estágio 10 também receberam a correção. A comparação
direta é o agente ajustado contra o agente do zip de 9h40, mesma rede:
**68,2% de 400 partidas, saldo +247**
([dados](media/motor2_ab_canos.json)). O zip anterior perderia cerca de 2
em cada 3 partidas para o atual.

Conferido no motor novo: regra da 3ª torre (88 partidas, 47 mil passos
segurando, nenhum tiro nosso na torre); rastreador de tiros (96,4% das
casas perigosas marcadas, 14,9% de alarme falso; com a suposição antiga,
95,9% e 18,7%); memória do time; zip jogado fora do repositório com o
motor novo (12 vitórias em 12, 0,59 ms por ação).

### Retreino no motor novo (rodada 15)

Em 24/11, das 12h às 16h (com uma pausa de 2 h), rodamos uma rodada do
ciclo de população no motor novo, partindo da rede do estágio 11: quatro
treinos de PPO de 70 iterações e a destilação do conjunto. Resultado, em
300 partidas por linha:

| Rede | Contra a base (rede do estágio 11) |
| --- | --- |
| treino "plano" | 49%, −71 |
| treino "individual" | 46%, −21 |
| treino "afiado" | 52%, +24 |
| treino "explorador" | 39%, −119 |
| **destilada do conjunto** | **50,7%, +17** |

O critério do ciclo é 55% contra a base; a rodada foi rejeitada. Conferimos
à parte, com a rede destilada usando as mesmas regras do agente final
(inclusive a reserva antecipada da 3ª torre):

- **Confronto direto com o agente atual, 600 partidas em sementes
  inéditas: 51,8%, saldo +26** ([dados](media/motor2_r15_direto.json)).
  Com o erro de cerca de 2 pontos percentuais para esse tamanho de
  amostra, não se distingue de 50%.
- Painel de 13 adversários, 200 partidas por linha
  ([agente atual](media/motor2_painel_nos.json),
  [rodada 15](media/motor2_painel_r15.json)):

| Adversário (motor novo) | Agente atual (estágio 11) | Rede da rodada 15 |
| --- | --- | --- |
| heurístico | 100%, +1251 | 100%, +1255 |
| aleatório | 100%, +1601 | 100%, +1600 |
| bot hunter | 99,0%, +1147 | 100%, +1129 |
| bot deathball | 100%, +1024 | 100%, +1022 |
| bot turtle | 98,5%, +890 | 98,5%, +907 |
| bot rush | 99,0%, +882 | 100%, +922 |
| professor programado | 98,5%, +889 | 99,5%, +867 |
| bot brawler | 96,0%, +862 | 97,5%, +848 |
| PPO 2 (amostrando) | 98,5%, +1056 | 99,5%, +1116 |
| PPO 2 (maior pontuação) | 97,0%, +895 | 98,5%, +943 |
| estágio 07 | 90,5%, +637 | 94,0%, +708 |
| estágio 09 | 86,0%, +492 | 83,5%, +529 |
| estágio 10 | 51,0%, +37 | 56,5%, +26 |
| **soma dos saldos** | **+11663** | **+11872** |

A rede da rodada 15 não é pior em nada que medimos e fica um pouco à
frente na soma (+209 em 13 linhas, cerca de 16 pontos por adversário), mas
tudo dentro do ruído dessas medidas (até uns 60 pontos de saldo em 200
partidas). O critério para trocar o agente estava fixado antes: 55% ou
mais no confronto direto em sementes inéditas. Com 51,8%, **mantivemos o
estágio 11** e o zip de 11h50, que já está conferido no motor novo. A rede
candidata fica guardada em `runs/evo/r15_dist/snapshots/iter_0012.pt`.

A leitura: a rede do estágio 11 já joga bem no motor novo. O que as
correções do professor exigiam do agente estava nas regras (mira e
rastreador de tiros), e isso foi ajustado. As rodadas 7 a 15 do ciclo de
população oscilam entre 48% e 54% contra a base: esse caminho de treino
chegou ao patamar dele.

## Estágio 12: linhagem nova no motor novo e mistura

Na madrugada de 25/11, com o computador livre por 12 horas, treinamos uma
linhagem do zero no motor novo e a misturamos com a rede do estágio 11. Foi
o mesmo mecanismo que tinha produzido o estágio 11 (seção "Misturar
treinos independentes"): continuar treinando a rede pronta não saía do
lugar havia nove rodadas, e duas redes com históricos diferentes erram em
lugares diferentes.

**A linhagem L1** ([`scripts/lineage.sh`](scripts/lineage.sh), `runs/lin/L1`):
pesos aleatórios, rede do mesmo tamanho da atual com memória do time,
imitação do professor programado (120 iterações), PPO em liga (70) e PPO em
liga com a regra da 3ª torre em 24 blocos de 60 iterações (1.440), com as
redes dos estágios 10 e 11 e a da rodada 15 entre os adversários. Das
0h50 às 8h10, com uma queda às 3h50 (ver abaixo). Sozinha, com as regras
do agente final, contra o estágio 11 em 200 partidas:

| Ponto da L1 | Vitórias | Saldo |
| --- | --- | --- |
| bloco 1 (130 iterações de PPO) | 35,0% | −208 |
| bloco 8 | 41,5% | −75 |
| bloco 16 | 50,0% | −5 |
| bloco 24 | 42,5% | −87 |

As linhagens do zero anteriores (1h40 de treino) faziam 42% contra o
estágio 10, que é mais fraco. Com 7 horas a L1 fica perto do estágio 11,
sem passar dele ([dados](media/lin_L1_evolucao.json)).

**A mistura** (`lab.distill`, `runs/lin/d1` a `d4`): o conjunto joga e uma
rede só, partindo dos pesos do estágio 11, aprende a repetir a decisão
dele. Contra o estágio 11, com as mesmas regras dos dois lados:

| Destilada | Conjunto | Sementes 980000, 400 partidas | Sementes 990000, 600 partidas |
| --- | --- | --- | --- |
| **d1, 12 iterações** | estágio 11 + L1 (bloco 24) | 60,5%, +156 | **60,8%, +126** |
| d1, 36 iterações | os mesmos | 57,5%, +101 | 56,8%, +105 |
| d2, 36 iterações | os mesmos + rodada 15 | 57,8%, +101 | — |

A d1 de 12 iterações soma 60,7% em 1.000 partidas, 6,8 erros-padrão acima
de 50% ([dados](media/lin_d12_direto.json),
[confirmação](media/lin_d1_confirma.json)). As destilações d3 (dois pontos
da L1 no conjunto) e d4 (aluno partindo da L1) foram treinadas e ainda não
foram medidas, porque o computador ficou sem tomada.

Painel no motor novo, 200 partidas por linha, mesmas sementes
([dados](media/lin_d1it12_painel.json)):

| Adversário | Estágio 11 | Estágio 12 |
| --- | --- | --- |
| heurístico | 100%, +1251 | 100%, +1032 |
| aleatório | 100%, +1601 | 100%, +1597 |
| bot hunter | 99,0%, +1147 | 99,5%, +1148 |
| bot deathball | 100%, +1024 | 100%, +1058 |
| bot turtle | 98,5%, +890 | 99,0%, +953 |
| bot rush | 99,0%, +882 | 98,0%, +915 |
| professor programado | 98,5%, +889 | 97,5%, +860 |
| bot brawler | 96,0%, +862 | 98,5%, +893 |
| PPO 2 (amostrando) | 98,5%, +1056 | 99,5%, +1209 |
| PPO 2 (maior pontuação) | 97,0%, +895 | 99,0%, +1049 |
| estágio 07 | 90,5%, +637 | 96,0%, +763 |
| estágio 09 | 86,0%, +492 | 91,0%, +688 |
| estágio 10 | 51,0%, +37 | 64,5%, +197 |
| **soma dos saldos** | **+11664** | **+12361** |

O critério para trocar estava fixado antes: 55% ou mais no confronto direto
em sementes inéditas e painel sem piorar na soma. Passou nos dois. **O
ponto fraco é o saldo contra o heurístico, 219 pontos menor**: a rede nova
derruba as torres mais rápido e a partida acaba cedo mais vezes. É o mesmo
efeito visto na troca para o estágio 11 e o alvo das regras da subseção
seguinte.

Conferido com a rede nova: regra da 3ª torre (88 partidas, 42 mil passos
segurando, nenhum tiro nosso na torre), memória do time (0,62 ms por ação)
e o zip jogado fora do repositório com o motor do professor (12 vitórias
em 12; média 0,56 ms por ação, p99 0,73 ms, máximo 1,39 ms).

**O que deu errado no caminho.** O plano era treinar duas linhagens em
paralelo, a segunda (L2) com uma rede maior (64 canais, 2 blocos, 5,8
milhões de parâmetros). As duas juntas não cabem nos 24 GB: às 3h50 a L1
caiu por falta de memória da GPU e a L2 estava a 0,3 mil amostras por
segundo, com 8,6 GB em swap. A L2 foi encerrada na metade da segunda fase
e a L1 seguiu sozinha a 6–11 mil amostras por segundo. O teste da rede
maior não foi feito.

### Regras para não encerrar a partida cedo contra adversário fraco

Contra o heurístico, 68% das partidas do estágio 11 acabavam antes do
tempo por dois caminhos ([`scripts/hold_guard_diag.py`](scripts/hold_guard_diag.py),
64 partidas): em 34 ele toma a torre que deixamos neutra e nós a
retomamos; em cerca de 14 ele toma uma das nossas, a regra da 3ª torre
desliga e nós pegamos a neutra também. Testamos quatro ideias, todas
opções do `agent.py` desligadas por padrão:

| Ideia | Contra o heurístico (base +1238 em 96 partidas) | Contra os outros |
| --- | --- | --- |
| Guarda: puxar 1 a 3 tanques para perto da torre reservada | +1182 a +849: piora. Os tiros que ele dá nos nossos tanques acertam a torre atrás | — |
| `hold_keep`: com 1 nossa, 1 dele e 1 neutra, não atirar na neutra | +1339 | junto com a seguinte |
| `hold_defer`: com 2 nossas e 1 dele, só retomar a partir do passo 700 | +1331 | junto com a anterior |
| As duas | +1376 (200 partidas: +1397) | saldo cai uns 500 pontos contra os bots e 46% no confronto direto |
| As duas + `hold_first`: reservar a torre do meio desde o início | +1496 (200 partidas: +1457) | idem |
| As duas, só contra adversário fraco (200 pontos à frente, ele com até 60 pontos de torre e nenhum tanque nosso morto) | +1357 | redes: igual; bots: −20 a −85 |

A versão restrita preserva o ganho contra o heurístico e não muda nada
contra as redes, mas os bots programados ainda disparam a regra e perdem
saldo. Dados em `media/guard_scan1.json`, `media/hold_more_scan*.json` e
`media/hold3_*.json`.

**Cada regra isolada, com a rede do estágio 12** (200 partidas por linha,
sempre restrita a adversário fraco; [dados](media/hold4_e12.json)):

| Regra | heurístico | hunter | deathball | professor programado | Direto contra o estágio 12 sem regra (600) |
| --- | --- | --- | --- | --- | --- |
| nenhuma | +1032 | +1148 | +1058 | +860 | — |
| **`hold_keep`** | **+1181** | +1112 | +1055 | +857 | **51,2%, +18** |
| `hold_first` (torre do meio) | +1209 | +1132 | +1054 | +867 | — |
| `hold_keep` + `hold_first` | +1280 | +1127 | +1055 | +868 | 46,7%, −38 |
| `hold_defer` | +1166 | +1044 | +997 | +849 | — |

Quem custa caro é `hold_defer` (deixar a torre com o adversário). A
reserva da torre do meio rende mais contra o heurístico, mas atrasa a
abertura: junto com `hold_keep` faz 46,7% em 600 partidas diretas. **Só
`hold_keep` foi adotada** (`play.hold_keep = 200`, em 25/11, 15h): +149
contra o heurístico, 51,2% no confronto direto e as outras nove linhas do
painel iguais ao estágio 12 sem a regra, com diferença de no máximo 1
ponto ([painel](media/hold5_keep_painel.json),
[direto](media/hold5_keep_direto.json)). O saldo contra o heurístico fica
em +1181; o estágio 11 fazia +1251.

### Linhagem L3: no bloco 68, e por que o treino gravava swap

A segunda linhagem do zero no motor novo (`runs/lin/L3`, semente 5, liga
com as redes dos estágios 10, 11 e 12 e a L1) rodou em 25/11 das 11h24 às
16h31: imitação (120 iterações), PPO em liga (70) e 18 blocos completos
de 60 iterações. O bloco 19 foi interrompido na iteração 19, quando a
sessão de trabalho terminou; não era esse o plano (ela ia até as 19h).
**A L3 ainda não foi medida nem misturada**, então o agente final continua
sendo o estágio 12.

*Atualização de 05/12:* a L3 do bloco 18 foi medida (33,5% contra o
estágio 12) e a mistura de três, feita (48,8%). Nenhuma das duas serviu;
ver "Busca por um estágio 13".

*Atualização de 05/12, 7h31:* a L3 foi retomada das 4h04 às 7h31 e
chegou ao bloco 40 (22 blocos novos, 1.320 iterações, 123 milhões de
amostras). Sozinha ela faz 40,5% contra o estágio 13; em conjunto com a
rede atual, 53,4% (ver "Estágio 14"). Esse
treino gravou swap do começo ao fim (ver a mesma seção); a causa e a
correção estão na atualização seguinte.

*Atualização de 05/12, 16h:* **achada a causa do swap, e o treino voltou a
caber.** Olhando a memória segundo a segundo (`vm_stat`) e por processo
(`footprint`, `vmmap`), o que aparecia era:

- a "memória livre" de 39% a 45% que eu vinha usando (`memory_pressure`)
  engana: no mesmo instante sobravam 140 MB de páginas livres de verdade e
  o sistema já tinha 5,6 GB de memória comprimida;
- o processo aprendiz ocupava 16 GB, dos quais 12 GB em mais de mil blocos
  grandes **já liberados** pelo programa. O alocador do macOS guarda os
  blocos grandes liberados em vez de devolvê-los. O aprendiz recebe cerca
  de 1 GB por iteração dos workers pelo pipe, em buffers que crescem de 12%
  em 12%, e cada tamanho intermediário ficava guardado. O sistema comprimia
  esse lixo e, quando a parte comprimida passava do limite, gravava no
  swap. Os workers tinham o mesmo problema em escala menor (3 GB cada).

Um teste de 30 linhas que só imita o recebimento dos lotes reproduz o
efeito: 6,3 GB retidos depois de 24 recebimentos; com a variável de
ambiente `MallocLargeCache=0`, 17 MB. O `train.py` agora se reexecuta com
essa variável (os workers herdam). Duas mudanças menores no
`lab/learner.py`: a passagem de referência do PPO fora de política usa
blocos de 4.096 amostras em vez de 16.384 (a GPU ia a 5–7 GB só nela) e o
lote antigo é solto antes de o próximo chegar.

| | antes | depois |
|---|---|---|
| aprendiz | 13–16 GB (10 GB comprimidos) | 2–5 GB |
| cada worker | 2,6–3,5 GB | 0,5–1,3 GB |
| memória comprimida do sistema durante o bloco | sobe de 3 para 5,6 GB | não sobe |
| swap gravado | 780 MB em 3h30 (6 workers); 14 MB em 23 min (4 workers) | zero |

Com 4 workers × 30 ambientes cada bloco de 60 iterações leva de 7 a 9
minutos (8 mil amostras/s, 63 mil amostras por iteração; com 6 workers eram
12,5 mil/s e 93 mil). Não voltei a testar 6 workers depois da correção.

O comando usado (um treino por vez, na tomada, sem medições junto):

```bash
STRONG="runs/lin/d1/snapshots/iter_0012.pt,runs/evo/r14_dist/snapshots/iter_0012.pt,runs/lin/L1/c24/snapshots/iter_00060.pt,runs/evo/r6_dist/snapshots/iter_0012.pt" \
  caffeinate -is zsh scripts/lineage.sh L3 5 32 1 4 HH:MM > logs/lin_L3.log 2>&1
```

`HH:MM` é a hora de parar, no mesmo dia. O script pula as fases com
marcador `DONE` e recomeça do bloco 41 a partir de
`runs/lin/L3/c40/state.pt` (o bloco 41 foi interrompido na iteração 2).
Os arquivos de que essa retomada precisa estão no repositório, embora o
resto de `runs/` (checkpoints intermediários) fique só no disco local: os
marcadores `DONE`, o estado do bloco 40, os finais dos blocos 38 a 40, o
final do PPO em liga, o final da L1 e as três redes fortes da liga.

Depois do treino, o passo seguinte é a mistura de três, medida contra o
estágio 12 (`nos`) em partidas inéditas; só troca o agente com 55% ou
mais em 400+ partidas e painel sem piora:

```bash
.venv/bin/python -m lab.distill --run runs/lin/e1 \
  --init runs/lin/d1/snapshots/iter_0012.pt \
  --teacher runs/lin/d1/snapshots/iter_0012.pt,runs/lin/L1/c24/snapshots/iter_00060.pt,runs/lin/L3/cNN/snapshots/iter_00060.pt \
  --iters 36 --samples 250000 --rule aim_tower=1,aim_hunt=1,aim_step=8
.venv/bin/python scripts/vs_teams.py --out=lin_e1_direto.json --seed=1010000 400 \
  "cfg:temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200:runs/lin/e1/snapshots/iter_0012.pt" nos
```

## O jogo, em uma frase

Quem segura mais torres por mais tempo vence; segurar as 3 por 100 passos
encerra a partida. O desempate do torneio é o saldo de placar.

## Resultado

Agente final: `checkpoints/policy.pt` (cópia em
`stages/11_final_mistura.pt`). Uma rede de 2,9 M de parâmetros, 11,8 MB,
jogando sempre a ação mais provável, mais a memória do time, a esquiva de
tiros, a regra de mira e a reserva antecipada da 3ª torre, descritas
abaixo. 0,58 ms por ação em CPU (99% das ações em até 0,8 ms; pior caso
medido: 3,4 ms).

### Agente final contra 13 adversários

Pelo adaptador oficial do torneio, 200 partidas por linha, metade de cada
lado do mapa, nas mesmas sementes para os dois agentes. "Saldo" é a média
de (nossos pontos − pontos deles). A coluna do meio é o agente final
anterior (estágio 10). O confronto direto tem 600 partidas em sementes
que nenhum dos dois tinha visto. Dados:
[`media/r14_he15_painel.json`](media/r14_he15_painel.json),
[`media/hold_early.json`](media/hold_early.json),
[`media/r14_final.json`](media/r14_final.json),
[`media/final10_painel.json`](media/final10_painel.json),
[`media/exp_step8_painel.json`](media/exp_step8_painel.json).

| Adversário | Estágio 10 | Agente final (estágio 11) |
| --- | --- | --- |
| aleatório | 100%, +1603 | 100%, +1600 |
| heurístico de referência | 100%, +1261 | 100%, +1324 |
| bot hunter | 100%, +1203 | 100%, +1202 |
| bot deathball | 99,0%, +953 | 100%, +1008 |
| bot turtle | 99,5%, +936 | 99,5%, +972 |
| bot rush | 97,5%, +871 | 98,5%, +904 |
| professor programado | 98,5%, +839 | 100%, +917 |
| bot brawler | 97,5%, +836 | 99,5%, +904 |
| melhor rede só de PPO, amostrando | 96,5%, +873 | 99,5%, +886 |
| melhor rede só de PPO, modo guloso | 94,0%, +680 | 96,5%, +721 |
| rede destilada 1 (estágio 07) | 89,0%, +506 | 86,5%, +468 |
| estágio 09 | 80,0%, +328 | 76,5%, +339 |
| agente final anterior (estágio 10), 600 partidas | — | 56,8%, +44 |

O estágio 11 vence mais ou empata em 10 das 12 linhas do painel, soma 356
pontos de saldo a mais e ganha o confronto direto. As duas linhas em que
fica abaixo (estágios 07 e 09) estão dentro do ruído de 200 partidas. A
diferença entre os dois agentes é pequena: contra tudo o que não é ele
mesmo, o estágio 10 já vencia mais de 94%.

Vídeos: [estágio 11 × estágio 10](media/estagio11_vs_estagio10.mp4)
(1338–902), [estágio 10 × professor programado](media/estagio10_vs_programado.mp4)
(1654–574), [estágio 10 × estágio 09](media/estagio10_vs_estagio09.mp4)
(1446–679).

O zip foi montado com o `submit.py` e jogado **fora do repositório**, só
com o conteúdo dele e o motor original do professor: 12 vitórias em 12
(heurístico, aleatório e parado, dos dois lados; metade das partidas sem
chamar `reset()`, para conferir que a memória se limpa sozinha quando a
partida recomeça). [`scripts/hold_check.py`](scripts/hold_check.py)
conferiu no motor a regra da 3ª torre: em 88 partidas, 49 mil passos
segurando a torre, nenhum tiro nosso a feriu.
[`scripts/mem_check.py`](scripts/mem_check.py) conferiu a memória.

O teste fora do repositório foi repetido com o `gbc063_submission.zip`
definitivo (10,5 MB; `equipe.json`, `policy.pt` e `agent.py`): 12 vitórias
em 12, 0,61 ms por ação em média, 99% das ações em até 1,1 ms, pior caso
3,1 ms, com o computador na bateria.

Contra os três zips públicos de outros times a medida é do estágio 09
(tabela mais abaixo); não foi repetida com os estágios 10 e 11.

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

O que **não** foi medido nessa data: o estágio 10 contra esses três zips e
o tempo por ação na máquina do torneio. As entregas finais dos outros
times foram medidas em 09 e 10/12 (seção "Depois da entrega").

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
| Estágio 10 (os dois lados com a regra de mira) | 42,5%, −57 | 44,0%, −84 |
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
   treino, os dois braços já fazem 42% a 44% contra o estágio 10; a
   rede original na mesma fase faz 23,5%. A direção dos tiros e a esquiva
   como entrada desde o primeiro passo valem mais que a memória.

Dados: [`media/memab_1.json`](media/memab_1.json),
[`media/memab_1_ppo.json`](media/memab_1_ppo.json),
[`media/memab_1_painel.json`](media/memab_1_painel.json),
[`media/memab_1_final.json`](media/memab_1_final.json), treinos em
`runs/memab/` e `logs/memab_1_*.log`.

### Misturar treinos independentes

A rede com memória treinada do zero (braço B) passou por uma rodada do
ciclo de população, a rodada 13, com a rede do estágio 10 entre os
adversários da liga. Não saiu do lugar: a destilada fez 53,7% contra a
própria base e 42,0% (saldo −104) contra o estágio 10, em 300 partidas
cada. Rejeitada.

O que deu resultado foi juntar as duas linhagens em uma rede só. O
`lab.distill` passou a aceitar professores com entradas diferentes: a rede
do estágio 10 (sem memória) e a destilada da rodada 13 (com memória)
formam um conjunto, o conjunto joga, e uma rede com memória aprende a
repetir a decisão dele. As duas redes vieram de pesos iniciais e de
históricos de treino diferentes, então erram em lugares diferentes.

Contra o estágio 10, com a regra de mira dos dois lados e jogando a
ação mais provável:

| Rede | Professores do conjunto | Sementes 950000, 300 partidas | Sementes 960000, 400 partidas | Total |
| --- | --- | --- | --- | --- |
| Braço A do zero, semente 1 | — | — | — | 42,5%, −57 (200) |
| Braço A do zero, semente 2 | — | 40,7%, −117 | — | 40,7% (300) |
| Destilada da rodada 13 | — | — | — | 42,0%, −104 (300) |
| x1: 12 iterações de destilação | estágio 10 + rodada 13 | 54,0%, +31 | — | 54,0% (300) |
| x2: x1 + 24 iterações | estágio 10 + rodada 13 | 56,3%, +75 | 53,5%, +53 | 54,7%, +62 (700) |
| x3: x2 + 24 iterações | os dois + braço A das sementes 1 e 2 | 52,0%, +23 | 55,5%, +51 | 54,0%, +39 (700) |

Nenhuma rede sozinha passava de 44% contra o estágio 10; a mistura de
duas linhagens passa de 50% e o resultado se repete em sementes novas
(54,7% em 700 partidas fica 2,5 erros-padrão acima de 50%). Acrescentar
mais duas linhagens do zero, mais fracas, não somou: x2 e x3 empatam.

A rede x2 contra o painel, 200 partidas por linha, nas mesmas sementes do
estágio 10:

| Adversário | Estágio 10 | x2 com a regra de mira |
| --- | --- | --- |
| Professor programado | 98,5%, +839 | 100%, +873 |
| Bot brawler | 97,5%, +836 | 98,5%, +892 |
| Estágio 09 | 80,0%, +328 | 82,5%, +447 |
| Heurístico de referência | 100%, +1261 | 100%, +1145 |

A x2 é um pouco melhor contra os adversários fortes e tem saldo menor
contra o heurístico: ela toma as três torres mais cedo (565 passos em
média, contra 622) e a partida acaba antes.

Dados: [`media/evo_x.json`](media/evo_x.json),
[`media/evo_x_painel.json`](media/evo_x_painel.json), `runs/evo/log.jsonl`
(rodada 13), treinos em `runs/evo/x1_dist`, `x2_dist`, `x3_dist` e
`runs/memab_s2/`.

### Rodada 14 e a troca do agente final

A rodada 14 do ciclo de população partiu da x2: quatro ramos curtos de
PPO, e o conjunto destilado recebeu também a rede do estágio 10 e a x3
(opção `--mix` do `lab.evolve`). A destilada empata com a x2 (51,0% em 300
partidas, então pelo critério do ciclo a rodada conta como rejeitada), mas
contra o estágio 10 é a melhor das três:

| Sementes | Partidas | Rodada 14 × estágio 10 |
| --- | --- | --- |
| 900000 | 300 | 57,7%, +73 |
| 950000 | 300 | 57,0%, +83 |
| 960000 | 400 | 51,5%, +14 |
| 970000, arquivo já no formato de submissão | 600 | 55,7%, +43 |
| Total | 1600 | 55,3%, +49 |

O critério para trocar o agente final estava fixado antes de medir: vencer
o estágio 10 em 55% ou mais de 400 partidas inéditas e não piorar a soma
dos saldos do painel. O confronto passou. O painel mostrou um problema: a
rede nova ganhava saldo contra os adversários fortes e perdia uns 60
pontos contra o aleatório e o heurístico.

### Reserva antecipada da 3ª torre

A causa estava em 10% das partidas contra o aleatório, que acabavam cedo
por torres (a pior no passo 185, com 330 a 0). Os três tanques da rede
nova batem nas três torres ao mesmo tempo. A regra da 3ª torre só liga
quando já temos duas; quando a segunda cai, um tiro que já está no ar
derruba a terceira um passo depois, e a partida acaba 100 passos adiante.

A correção fica no `agent.py` (`Agent._hold_early`, ligada por
`play.hold_early` no arquivo de pesos): com 1 torre nossa, as outras duas
neutras e placar à frente, o agente reserva a neutra mais inteira e proíbe
os tiros que podem atingi-la, com a mesma tabela da regra da 3ª torre. A
vida de cada torre vem do que os tanques veem. Com o limiar em 15 a
reserva vale desde a primeira torre; com 4, só quando a outra neutra está
a 4 de vida ou menos.

| Rede da rodada 14, 200 partidas | Aleatório | Heurístico |
| --- | --- | --- |
| Sem a reserva | +1540, 10% acabam cedo | +1196 |
| Reserva com limiar 4 | +1580, 8% acabam cedo | +1252 |
| Reserva com limiar 15 | +1600, nenhuma acaba cedo | +1324 |
| Estágio 10, para comparar | +1603 | +1261 |

Contra adversário forte a reserva quase não entra em ação, porque ela
desliga assim que o adversário tem uma torre: nas mesmas 600 partidas
contra o estágio 10, 56,8% (+44) com a reserva e 55,7% (+43) sem. O painel
completo com a reserva é a tabela do início deste relatório; o painel sem
ela está em [`media/r14_painel.json`](media/r14_painel.json).

Com isso a rede da rodada 14, a regra de mira e a reserva com limiar 15
viraram o estágio 11.

## Como a rede foi treinada

| Etapa | Onde | O que faz | Volume |
| --- | --- | --- | --- |
| Professor programado | [`lab/bots.py`](lab/bots.py) | Bot de regras com acesso ao estado (só no treino): dá nota aos 9 movimentos por valor do melhor tiro, perigo e objetivo. Vence o heurístico em 100%. | — |
| Imitação (DAgger) | [`lab/learner.py`](lab/learner.py) | O aluno joga, o professor rotula cada estado com a nota dos 9 movimentos (rótulos suaves). | 120 iterações, 14,0 M amostras |
| PPO em liga, estágios 1 e 2 | [`lab/learner.py`](lab/learner.py), [`lab/worker.py`](lab/worker.py) | PPO + GAE, crítico centralizado (estado global, só no treino), recompensa de soma zero; adversários: a própria política, versões passadas (PFSP) e 8–9 bots. 240 partidas simultâneas. | 70 + 391 iterações, 58,5 M amostras |
| Ramos alternativos de PPO | `runs/ppo3`, `ppo4`, `ppo5` | Crédito individual por tanque e PPO "afiado". Nenhum superou o estágio 2, mas serviram de membros do conjunto. | 451 iterações, 55,1 M amostras |
| Conjunto de redes | [`lab/nets.py`](lab/nets.py), [`lab/fastarena.py`](lab/fastarena.py) | Soma das log-probabilidades de 5 redes de ramos diferentes, argmax. | — |
| Destilação | [`lab/distill.py`](lab/distill.py) | Uma rede só aprende a imitar o conjunto (KL sobre as 81 ações, com DAgger). | 12 iterações de 250 mil amostras, 7 min |
| Ciclo de população | [`lab/evolve.py`](lab/evolve.py) | Quatro variações curtas de PPO a partir da melhor rede → conjunto → destilação → aceita se vencer a base em 55% de 300 partidas. | 13 rodadas, 2 aceitas (a 2 e a 6); a 14 deu a rede do agente final |
| Entradas novas + retreino | [`lab/upgrade.py`](lab/upgrade.py), `runs/aug`, `runs/evo/r6_*` | A rede passa a receber a direção deduzida de cada tiro, o custo de cada movimento e os atributos da classe de cada inimigo. Os canais novos entram com peso zero (o ponto de partida joga igual ao estágio 09) e a rede segue pelo ciclo de população. | rodada 6 aceita; 7 e 8 rejeitadas |
| Regra de mira e reposicionamento | [`agent.py`](agent.py) (`AimView`, `Agent._aim`), experimentos em [`lab/tower_aim.py`](lab/tower_aim.py) | Sem treino: por cima da ação da rede, troca a mira para a torre e, se preciso, o movimento para uma casa com linha. Ligada por `play.aim_*` no arquivo de pesos. | 30 confrontos de 200 a 800 partidas |
| Memória do time + treino do zero | [`agent.py`](agent.py) (`TeamMemory`), [`lab/fresh.py`](lab/fresh.py), [`scripts/mem_ab.sh`](scripts/mem_ab.sh) | A rede recebe 11 planos com o que os três tanques viram nos passos anteriores. Três redes treinadas do zero (duas sem memória, uma com). | 1h15 a 1h40 por rede |
| Mistura de linhagens | [`lab/distill.py`](lab/distill.py), `runs/evo/x*_dist`, `runs/evo/r14_*` | Conjunto com a rede do estágio 10 e as redes treinadas do zero, destilado em uma rede com memória; depois uma rodada do ciclo de população. | 60 iterações de destilação + rodada 14 (98 min) |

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

10. **Misturar treinos independentes.** Redes que vêm de pesos iniciais
   e históricos de treino diferentes erram em lugares diferentes. Nenhuma
   rede treinada do zero passava de 44% contra o estágio 10; o conjunto
   dela com a rede do estágio 10, destilado em uma rede só, faz 55%. Foi
   a única coisa que moveu o confronto direto desde a rodada 6.
11. **Reserva antecipada da 3ª torre.** Com 1 torre nossa e duas neutras,
   poupar a neutra mais inteira evita que as três caiam juntas. Saldo
   contra o heurístico: +1196 → +1324; contra o aleatório, nenhuma partida
   acaba cedo.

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
| Rodada 15 do ciclo de população, no motor novo (24/11) | Destilada fez 50,7% contra a base e 51,8% contra o agente atual em 600 partidas inéditas; painel de 13 adversários empatado dentro do ruído. Mantido o estágio 11. |
| Linhagem L3 sozinha e misturada (05/12) | No bloco 18: 33,5% contra o estágio 12; conjuntos com ela e a destilação de três ficam em 44% a 49%. Com mais 22 blocos de treino (bloco 40) ela entrou no estágio 14. |
| Mais 28 blocos da L3 e cinco candidatos a estágio 15 (05/12, tarde) | Conjuntos e destilada da rede atual com a L3 no bloco 68 ficam entre 48,9% e 51,2% contra o estágio 14 em 5.200 partidas. |
| Quarta linhagem do zero, L4, sozinha e como terceira rede (06/12) | Sozinha 41,2% contra o estágio 14. Somada ao estágio 14 (três redes): 55,5% nas primeiras 800 partidas e 51,6% nas 1.600 de confirmação, com 40% a mais de tempo por jogada. No lugar da L3 (duas redes) ela funcionou: 53,5% em 10 mil partidas, virou o estágio 15. |
| Quinta linhagem do zero, L5, e conjuntos de três redes (07/12) | L5 sozinha: 32,8% contra o estágio 15. No lugar da L4: 48,4%; como terceira rede: 49,0%; rede atual + L3 + L4: 49,7% (2.000 partidas cada). Nenhum chegou aos 51% da triagem. |
| Rede treinada do zero com incentivo a abate, K1 (07/12) | 43,2% contra a L5 em 2.000 partidas, matando 7,2 e morrendo 3,3 por partida; 24,0% contra o estágio 15 (a L5 faz 32,8%). |
| PPO a partir da rede do estágio 12, liga em argmax e regra de mira no treino (X1, 05/12) | 42,8%, 48,0%, 44,2% e 44,8% contra o estágio 12 nas iterações 70, 140, 210 e 280: fica em torno de 45%. O mesmo treino a partir da L3 (X3) fez 34,2%. |
| Iteração de especialista com busca (05/12) | Rótulo não se repete entre cenários (correlação 0,08); abandonada antes do treino. |
| Tiro antecipado na torre nossa que vai cair, `prefire` (05/12) | 3 balas úteis a mais por partida; o oráculo acha 41, quase todas quando o tanque já tem outra torre na mira. |
| Concentrar o fogo na torre mais perto de cair, `focus` (05/12) | 52,4% em 800 partidas contra o estágio 13 e, com a regra da rajada junto, 50,0% em 2.400 inéditas. Só 112 de 951 decisões por partida têm duas torres na linha. |
| Tiro ocioso através da torre nossa, `idle` (05/12) | 50,0%, −8 em 800 partidas. |
| Manter o Caçador na linha no segundo tiro da rajada, `burst` (05/12) | Recupera cerca de 3 balas por partida (dois times somados); a maioria dos segundos tiros perdidos é em torre que já virou nossa. |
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
- `stages/`: 15 checkpoints, da imitação inicial ao agente final. Qualquer um
  joga com `python -m lab.replay --blue ckpt:stages/<arquivo>.pt`.
- `media/`: vídeos, escada de Elo (`ladder.json`), comparação final.
- `dashboard/notes.json`: decisões com data, achado e evidência.

## Reprodução

Para assistir a uma partida numa janela (padrão: o agente final contra
ele mesmo; ↑ e ↓ mudam a velocidade, espaço pausa, → avança um passo, R
recomeça):

```bash
python scripts/watch.py --seed 7              # 1119 × 1085, a mais disputada de 8 sementes
python scripts/watch.py --red heuristic --fps 2
```

A mesma partida da semente 7 está gravada em
[`media/estagio12_vs_estagio12.mp4`](media/estagio12_vs_estagio12.mp4).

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

# rodada 13 sobre a rede com memória do zero, com o agente final na liga
R=aim_tower=1,aim_hunt=1,aim_step=8
python -m lab.evolve --base runs/memab/b_ppo2/snapshots/iter_00150.pt --rounds 1 \
    --first 13 --rule ${R} --ref nos --workers 6 \
    --league runs/evo/r6_dist/snapshots/iter_0012.pt,runs/memab/a_ppo2/snapshots/iter_00150.pt

# mistura de linhagens: conjunto (agente final + rodada 13) destilado em uma rede
python -m lab.distill --run runs/evo/x1_dist --rule ${R} --iters 12 --samples 250000 \
    --init runs/evo/r13_dist/snapshots/iter_0012.pt \
    --teacher runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/r13_dist/snapshots/iter_0012.pt
python -m lab.distill --run runs/evo/x2_dist --rule ${R} --iters 24 --samples 250000 \
    --lr 1e-4 --lr-final 2e-5 --init runs/evo/x1_dist/snapshots/iter_0012.pt \
    --teacher runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/r13_dist/snapshots/iter_0012.pt
ARMS=a zsh scripts/mem_ab.sh 2        # terceira linhagem do zero (1h15)
python scripts/vs_teams.py --out=evo_x.json --seed=960000 400 \
    "cfg:temperature=0,${R}:runs/evo/x2_dist/snapshots/iter_0024.pt" nos:stages/10_final_mira.pt

# rodada 14 (a rede do estágio 11) e a reserva antecipada da 3ª torre
python -m lab.distill --run runs/evo/x3_dist --rule ${R} --iters 24 --samples 250000 \
    --lr 1e-4 --lr-final 2e-5 --init runs/evo/x2_dist/snapshots/iter_0024.pt \
    --teacher runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/r13_dist/snapshots/iter_0012.pt,runs/memab/a_ppo2/snapshots/iter_00150.pt,runs/memab_s2/a_ppo2/snapshots/iter_00150.pt
python -m lab.evolve --base runs/evo/x2_dist/snapshots/iter_0024.pt --rounds 1 \
    --first 14 --rule ${R} --ref nos:stages/10_final_mira.pt --workers 6 \
    --league runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/r13_dist/snapshots/iter_0012.pt \
    --mix runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/x3_dist/snapshots/iter_0024.pt
python scripts/vs_teams.py --seed=970000 600 nos nos:stages/10_final_mira.pt
python scripts/vs_teams.py --seed=900000 200 cfg:hold_early=0:stages/11_final_mistura.pt random \
    cfg:hold_early=4:stages/11_final_mistura.pt random nos random
python scripts/hold_check.py checkpoints/policy.pt 48 random

# noite de 04 para 05/12: conjuntos, destilação de três, PPO a partir da rede
# pronta, instrumentação e as regras de coordenação (estágio 13)
D1=runs/lin/d1/snapshots/iter_0012.pt; L1=runs/lin/L1/c24/snapshots/iter_00060.pt
L3=runs/lin/L3/c18/snapshots/iter_00060.pt; E12=nos:stages/12_mistura_motor_novo.pt
python scripts/mk_ens.py runs/ens/d1x2_L3.pt "${D1}*2" ${L3}      # conjunto com pesos
python scripts/vs_teams.py --seed=1100000 400 nos:runs/ens/d1x2_L3.pt ${E12}
python -m lab.distill --run runs/lin/e1 --init ${D1} --teacher ${D1},${L1},${L3} \
    --iters 24 --samples 250000 --rule ${R}
python train.py --run runs/gx/X1 --seed 11 --init runs/gx/init_d1.pt --workers 8 \
    --envs-per-worker 22 --worker-device mps --iters 140 --lr 1e-4 --lr-final 1e-4 \
    --ent 0.002 --ent-final 0.002 --target-kl 0.02 --sync 0 --offpolicy 1 \
    --critic-warmup 5 --p-self 0.2 --p-past 0.6 --past-per-worker 2 \
    --extra-ckpts ${D1},runs/evo/r14_dist/snapshots/iter_0012.pt,${L1},${L3} \
    --rule ${R} --opp-temp 0
python scripts/move_check.py 12 nos nos               # movimentos que falham
python scripts/overkill_check.py 12 nos nos           # balas em torre que já caiu
python scripts/shots_check.py 12 nos nos              # destino das balas
python scripts/damage_check.py 12 nos nos             # dano e mortes por fonte
python scripts/refire_check.py 12 nos nos             # atraso para retomar a torre
python scripts/spare_debug.py 8 spare=0               # previsão de queda da regra spare
python scripts/prefire_debug.py 8 prefire=3           # tiro antecipado: oráculo e regra
python scripts/vs_teams.py --seed=1130000 800 \
    cfg:claim=50,spare=0:stages/12_mistura_motor_novo.pt ${E12}     # 55,6%
zsh scripts/mem_watch.sh &      # vigia a memória e derruba as medições antes do swap
# Estágio 14 (E13 = o agente do estágio 13; depois da troca, `nos` é o 14)
E13=nos:stages/13_coordenacao.pt; P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
python scripts/mk_ens.py runs/ens/d1x4_L3c40.pt "runs/lin/d1/snapshots/iter_0012.pt*4" runs/lin/L3/c40/snapshots/iter_00060.pt
python scripts/vs_teams.py --out=conf.json --seed=1300000 1600 "cfg:${P}:runs/ens/d1x4_L3c40.pt" ${E13}   # 53,4%
# Estágio 15 (E14 = o agente do estágio 14; depois da troca, `nos` é o 15)
E14=nos:stages/14_conjunto_l3.pt
python scripts/mk_ens.py runs/ens/d1x4_L4c82.pt "runs/lin/d1/snapshots/iter_0012.pt*4" runs/lin/L4/c82/snapshots/iter_00060.pt
caffeinate -is zsh scripts/l4_10k.sh                  # 10 mil partidas contra o 14: 53,5% (rodar com `nos` = estágio 14)
zsh scripts/painel.sh runs/ens/d1x4_L4c82.pt s15_ens_painel.json   # painel de 13 adversários: +13301
python scripts/vs_teams.py --out=s15_empacotado.json --seed=1920000 800 nos ${E14}   # 53,4%
# Linhagem L5 e candidatos a estágio 16 (`nos` = estágio 15): treino, triagem e confirmação numa cadeia só
caffeinate -is zsh scripts/noite_l5.sh 02:30          # 48,4%, 49,0% e 49,7%; nenhum candidato
python -m lab.replay --blue ckpt:checkpoints/policy.pt --red ckpt:checkpoints/policy.pt --seed 7 --fps 12 --stride 1 --out media/estagio15_vs_estagio15.mp4
```

Cuidado com a GPU do Mac (MPS, float16): com a memória da máquina
disputada por outros programas, ou com medições rodando junto com o
treino, ela devolve valores inválidos. O `lab/learner.py` descarta o lote
quando a perda não é finita (4 lotes em 440 iterações dos treinos do
zero) e as medições rodam com o treino parado.

## Conferência do contrato (06/12)

A pedido do time, o agente final foi conferido item a item contra o
contrato do `README.md` do professor. O zip conferido é o que está
commitado (`agent.py` e `policy.pt` idênticos aos do repositório). A
conferência foi repetida às 15h30 com o zip do estágio 15; os números da
tabela são os dessa segunda rodada.

| Regra do professor | Como foi conferido | Resultado |
| --- | --- | --- |
| Zip `gbc063_submission.zip` na raiz, layout plano, só `agent.py`, `policy.pt` e `equipe.json` | `unzip -l` | 3 arquivos, 21,0 MB (limites do `submit.py`: 50 MB de pesos, 60 MB de zip) |
| Versões obrigatórias (Python 3.13.18, torch 2.15.0, numpy 2.5.4, gymnasium 1.4.0, pygame 2.6.1) | `python submit.py --dry-run` | ok |
| `equipe.json` com time, integrantes e `alteracoes` | `submit.py` | ok; `alteracoes` atualizado em 06/12 (conjunto de duas redes e regras de coordenação) |
| Interface `Agent(weights_path, device)`, `reset(seed)`, `act(obs) -> int` de 0 a 80 | 22.041 ações em 12 partidas pelo adaptador oficial `PolicyBot`, nos dois lados do mapa | nenhuma ação inválida |
| Pesos carregados do caminho recebido | leitura do `agent.py`; zip extraído e jogado em outra pasta | ok (`torch.load(weights_path, weights_only=True)`) |
| Só bibliotecas do `requirements.txt` | imports do `agent.py` | `math`, `numpy`, `torch` |
| Não ler nem escrever fora da própria pasta, não abrir rede, não criar subprocesso | gancho de auditoria do Python ligado durante a carga e as 12 partidas | 0 arquivos fora da pasta, 0 escritas, 0 sockets, 0 subprocessos |
| Não usar informação privilegiada (objeto do jogo, RNG do jogo) | leitura do `agent.py` | o agente não importa `tankgrid`; tudo vem do `obs` |
| Não modificar `tankgrid/` | `diff -r` com o repositório do professor (commit `5ddf0bf`) | idêntico; `submit.py`, `play.py`, `versions.json` e `requirements.txt` também |
| Modificar o agente e o algoritmo de treino | `agent.py`, `train.py`, `lab/` | CNN residual, DAgger, PPO em liga, destilação |
| `act` rápido | cronômetro por ação | 1,05 ms em média sozinho na máquina, 99% das ações em até 1,6 ms, máximo 2,4 ms (numa rodada anterior uma única ação levou 231 ms; com outra medição ocupando todos os núcleos, 3,5 ms de média e 46 ms de máximo); 0,3 s para carregar os pesos; 318 MB de memória |

O zip extraído venceu 12 de 12 partidas fora do repositório, com o motor
do professor (6 contra `heuristic`, 6 contra `random`). Para repetir:

```bash
mkdir /tmp/zipcheck && unzip -q gbc063_submission.zip -d /tmp/zipcheck
.venv/bin/python -I scripts/zip_check.py /tmp/zipcheck ../professor_gbc063/arena
```

O que o contrato não diz e não dá para conferir daqui:

- **O orçamento de tempo por ação e os limites de CPU e memória** não têm
  número no README. Se o tempo apertar, a rede destilada e2
  (`runs/lin/e2/snapshots/iter_0012.pt`) empata com o estágio 14, que o
  estágio 15 vence em 53,5%, com metade do custo.
- **Regras fixas e memória entre chamadas.** O agente guarda estado entre
  uma chamada de `act` e a seguinte (tiros vistos, inimigos vistos pelos
  três tanques) e aplica regras escritas à mão sobre a saída da rede. O
  contrato não proíbe nenhuma das duas coisas: proíbe o objeto do jogo, o
  RNG do jogo e mexer no processo de avaliação. Tudo o que o agente usa
  chega pelo `obs`, e as duas coisas estão declaradas em `alteracoes`.

## Pendências que dependiam do time (todas resolvidas)

- Feito em 24/11: `equipe.json` com o nome do time e os dois integrantes,
  e `gbc063_submission.zip` gerado na raiz (regerado em 06/12, 15h26, com
  o estágio 15). Se o `agent.py` ou os pesos
  mudarem, é preciso rodar `python submit.py` de novo.
- Desempate, respondido pelo professor em 06/12 (por mensagem, a pedido do
  time): entre times empatados em pontos vale primeiro o confronto direto
  ("mais importante ter vencido o adversário") e, se o empate continuar,
  os pontos do placar. O placar segue contando, então a regra de segurar a
  3ª torre fica ligada: ela não custa vitórias (100% contra os bots de
  referência com ela) e aumenta o placar. Ele não disse se "contar os
  pontos" é a diferença de placar ou os pontos marcados; o agente ganha
  nos dois casos. Se a regra mudar para algo que não use o placar, a regra
  da 3ª torre pode ser desligada com `hold_until = 0` no checkpoint, sem
  retreinar.
- **Entrega: feita em 10/12/2026, às 7h02** (prazo: 8h). O
  `gbc063_submission.zip` foi colocado na raiz do repositório que estava
  na lista do professor (`williancasagrandi/gbc063-kvcache-rl`). Este
  repositório (`github.com/Ihury/tankgrid-agent`) ficou privado até o
  torneio, para o agente não ser copiado, e foi aberto pelo time em
  10/12, depois do resultado.
