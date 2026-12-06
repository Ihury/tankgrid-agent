#!/bin/zsh
# Fila de 07/12, pedida pelo time em 06/12: uma linhagem treinada do zero
# com incentivo a abate somado ao de torre (K1), para comparar com a L5.
#
# Motivo: na partida do estágio 15 contra ele mesmo (semente 7) só 5% das
# balas acertam tanque e cada time mata 4 vezes; com um inimigo na linha, o
# agente atira na torre em metade das vezes. Regras de "matar primeiro"
# postas por cima da rede já perderam (matadores, prioridade ao tanque que
# morre com 1 ou 2 tiros) e ramos de ajuste fino com prêmio por abate também
# (41%). Faltava uma rede treinada desde o começo com esse incentivo.
#
# A K1 parte da mesma imitação da L5 (runs/lin/L5/bc, que não usa
# recompensa) e roda o mesmo PPO, na mesma liga, pelo mesmo número de
# blocos. A única diferença é a recompensa do time: morte de inimigo vale
# 0,5 em vez de 0,1 (a nossa, −0,5) e dano em tanque passa a valer 0,01 por
# ponto (era 0). Captura (0,2), ponto de torre (0,005) e vitória (5) ficam
# iguais. A regra de mira continua ligada no treino e no jogo, como na L5:
# com torre alheia na linha o tiro vai na torre. O incentivo só muda o
# movimento e os tiros sem torre na linha.
#
# Ordem: espera a cadeia da noite (noite_l5.sh) terminar normalmente; se o
# candidato confirmado passou na regra de adoção, roda o painel dele antes;
# treina a K1; mede. Treino e medição nunca rodam juntos.
#
# Leitura, escrita antes de rodar (06/12, 20h): K1 × L5 em 2.000 partidas
# inéditas, as duas sozinhas com as mesmas opções de jogo. 53% ou mais para
# a K1: o incentivo ajudou. 47% ou menos: atrapalhou. Entre os dois: sem
# diferença mensurável. Para virar estágio vale a mesma regra de
# scripts/noite_l5.sh (confirmação em 8.000 partidas e painel), que este
# script não roda.
#
#   .venv/bin/python scripts/detach.py logs/fila_abate.log \
#       caffeinate -is zsh scripts/fila_abate.sh
# Para parar: pkill -f fila_abate.sh; pkill -f lineage.sh; pkill -f train.py; pkill -f vs_teams.py
cd "$(dirname "$0")/.."
PY=.venv/bin/python
P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
D1=runs/lin/d1/snapshots/iter_0012.pt
L4=runs/lin/L4/c82/snapshots/iter_00060.pt
L3=runs/lin/L3/c40/snapshots/iter_00060.pt
E15=nos:stages/15_conjunto_l4.pt

while pgrep -f "scripts/noite_l5.sh" >/dev/null; do sleep 60; done
sleep 30
if ! tail -2 logs/noite_l5.log | grep -q "== fim\|nenhum candidato"; then
    echo "== a cadeia da noite não terminou normalmente; parando $(date '+%H:%M')"
    exit 1
fi
if pgrep -f "train.py|scripts/vs_teams.py" >/dev/null; then
    echo "== ainda há treino ou medição rodando; parando $(date '+%H:%M')"
    exit 1
fi

# 1. painel do candidato a estágio 16, se a confirmação passou na regra
best=$($PY - <<'PYEOF'
import json
for x, need in (("a", 0.515), ("b", 0.52), ("c", 0.52)):
    try:
        r = [json.load(open(f"media/l5_conf_{x}_{i}.json"))[0] for i in (1, 2, 3, 4)]
    except Exception:
        continue
    n = sum(v["n"] for v in r)
    if sum(v["win"] * v["n"] for v in r) / n >= need:
        print(x)
PYEOF
)
case $best in
    a) W=runs/ens/d1x4_L5.pt ;;
    b) W=runs/ens/d1x4_L4c82_L5.pt ;;
    c) W=runs/ens/d1x4_L3c40_L4c82.pt ;;
    *) W="" ;;
esac
if [[ -n $W && ! -f media/s16_ens_painel.json ]]; then
    echo "== painel do candidato '$best' $(date '+%H:%M')"
    zsh scripts/painel.sh $W s16_ens_painel.json || exit 1
fi

# 2. linhagem K1, pelo mesmo número de blocos da L5
N=0
for d in runs/lin/L5/c*(N); do
    [[ -f $d/DONE && -f $d/snapshots/iter_00060.pt ]] && N=$((N + 1))
done
if [[ $N -lt 10 ]]; then echo "== L5 com $N blocos; parando"; exit 1; fi
NN=$(printf '%02d' $N)
mkdir -p runs/lin/K1
[[ -f runs/lin/K1/init.pt ]] || cp runs/lin/L5/init0.pt runs/lin/L5/init.pt runs/lin/K1/
[[ -d runs/lin/K1/bc ]] || cp -R runs/lin/L5/bc runs/lin/K1/bc
echo "== K1: $N blocos, como a L5 $(date '+%H:%M')"
STRONG="$D1,runs/lin/e2/snapshots/iter_0012.pt,$L4,runs/lin/L3/c68/snapshots/iter_00060.pt" \
RULE="aim_tower=1,aim_hunt=1,aim_step=8" \
EXTRA="--reward death=0.5,damage=0.01" MAXK=$N \
    zsh scripts/lineage.sh K1 11 32 1 4 $(date -v+20H '+%H:%M') \
    || { echo "== K1 interrompida $(date '+%H:%M')"; exit 1 }
pkill -f train.py; sleep 30
K1=runs/lin/K1/c$NN/snapshots/iter_00060.pt
L5=runs/lin/L5/c$NN/snapshots/iter_00060.pt
if [[ ! -f runs/lin/K1/c$NN/DONE || ! -f $K1 ]]; then
    echo "== K1 sem o bloco $NN completo; parando $(date '+%H:%M')"; exit 1
fi

# 3. medições (sementes 1940000+)
$PY scripts/mk_ens.py runs/ens/one_K1.pt $K1
$PY scripts/mk_ens.py runs/ens/d1x4_K1.pt "$D1*4" $K1
[[ -f runs/ens/one_L5.pt ]] || $PY scripts/mk_ens.py runs/ens/one_L5.pt $L5
run() {     # saída, semente, partidas, A, B
    [[ -f media/$1 ]] && return 0
    echo "== $1 semente $2 $(date '+%H:%M')"
    VS_PROCS=${VS_PROCS:-12} nice -n 10 $PY scripts/vs_teams.py \
        --out=$1 --seed=$2 $3 "$4" "$5"
}
run k1_vs_l5.json 1940000 2000 "cfg:${P}:runs/ens/one_K1.pt" "cfg:${P}:runs/ens/one_L5.pt"
run k1_solo.json 1942000 400 "cfg:${P}:runs/ens/one_K1.pt" $E15
run k1_tri.json 1944000 2000 "cfg:${P}:runs/ens/d1x4_K1.pt" $E15
echo "== fim $(date '+%H:%M')"
