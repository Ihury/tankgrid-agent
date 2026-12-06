#!/bin/zsh
# Linhagem nova, do zero, no motor atual: imitação → PPO em liga → PPO em
# liga com a regra da 3ª torre, em blocos, até a hora-limite.
#
#   zsh scripts/lineage.sh <nome> <semente> <largura> <blocos> <workers> <fim HH:MM>
#
# Mesma receita de scripts/mem_ab.sh (braço com memória), com duas
# diferenças: a fase final roda em blocos de 60 iterações até a hora-limite
# (cada bloco parte do anterior e pode ser retomado), e a liga dessa fase
# inclui redes fortes já prontas (variável STRONG).
# Para parar: pkill -f lineage.sh; pkill -f train.py
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
NAME=$1; SEED=$2; WIDTH=$3; BLOCKS=$4; WORKERS=$5; END=$6
D=runs/lin/$NAME
mkdir -p $D logs
BOTS1="heuristic,heuristic:farm=3,script:teacher,script:rush,script:brawler,script:farm6,script:stack,script:noisy"
BOTS2="heuristic,heuristic:farm=3,random,script:teacher,script:rush,script:brawler,script:farm6,script:farm9,script:stack,script:noisy,script:coward,script:saldo0,script:turtle,script:hunter"
# Adversários fortes fixos na liga da fase final (STRONG=... troca a lista).
# A L1 (25/11) usou os estágios 10 e 11, a rodada 15 e a x2.
STRONG=${STRONG:-"runs/evo/r14_dist/snapshots/iter_0012.pt,runs/evo/r15_dist/snapshots/iter_0012.pt,runs/evo/r6_dist/snapshots/iter_0012.pt,runs/evo/x2_dist/snapshots/iter_0024.pt"}

power_ok() {    # falso se estiver na bateria com menos de 30%
    local b=$(pmset -g batt | grep -o '[0-9]*%' | head -1 | tr -d '%')
    if pmset -g batt | grep -q "Battery Power" && [[ ${b:-100} -lt 30 ]]; then
        echo "== bateria ${b}% sem tomada: parando $(date '+%H:%M')"
        return 1
    fi
}

# Hora-limite calculada uma vez, na partida: se HH:MM já passou hoje, vale
# a de amanhã (treino que atravessa a meia-noite).
LIMIT=$(date -j -f '%Y-%m-%d %H:%M' "$(date '+%Y-%m-%d') $END" '+%s')
[[ $LIMIT -le $(date '+%s') ]] && LIMIT=$((LIMIT + 86400))
# RULE=aim_tower=1,... aplica a regra de mira dentro do jogo nas fases de PPO.
RULE_OPT=()
[[ -n "$RULE" ]] && RULE_OPT=(--rule "$RULE")
# EXTRA="--reward death=0.5,damage=0.01": opções a mais do train.py nas fases
# de PPO (a imitação não usa recompensa). MAXK=N: para depois do bloco N.
EXTRA_OPT=(${=EXTRA})

before_end() {  # verdadeiro enquanto não passou da hora-limite
    [[ $(date '+%s') -lt $LIMIT ]]
}

phase() {   # nome da fase, opções do train.py
    local name=$1; shift
    local run=$D/$name
    if [[ -f $run/DONE ]]; then return 0; fi
    power_ok || exit 1
    echo "== $NAME $name $(date '+%H:%M')"
    $PY train.py --run $run --seed $SEED --workers $WORKERS "$@" \
        > logs/lin_${NAME}_$name.log 2>&1
    touch $run/DONE
}

if [[ ! -f $D/init.pt ]]; then
    $PY -m lab.fresh --seed $SEED --width $WIDTH --blocks $BLOCKS $D/init0.pt
    $PY -m lab.upgrade --mem $D/init0.pt $D/init.pt
fi

phase bc --init $D/init.pt --iters 120 \
    --envs-per-worker 24 --worker-device mps --teacher script:teacher \
    --c-ppo 0 --c-bc 1 --beta 0.6 --beta-final 0 --p-self 0.25 \
    --p-past 0 --minibatch 2048 --lr 2e-3 --lr-final 4e-4 \
    --snapshot-every 20 --sync 0
phase ppo1 --init $D/bc/state.pt --init-temperature 0.5 \
    --iters 70 --envs-per-worker 30 --worker-device mps \
    --c-bc 0 --lr 2e-4 --lr-final 1.8e-4 --ent 0.003 --ent-final 0.0027 \
    --target-kl 0.02 --p-past 0.25 --sync 0 --offpolicy 1 --bots $BOTS1 \
    $RULE_OPT $EXTRA_OPT

PREV=$D/ppo1/state.pt
OWN="$D/ppo1/snapshots/iter_00070.pt,$D/bc/snapshots/iter_00120.pt"
k=1
while true; do
    [[ -n "$MAXK" && $k -gt $MAXK ]] && break
    run=$D/c$(printf '%02d' $k)
    if [[ ! -f $run/DONE ]]; then
        before_end || break
    fi
    phase c$(printf '%02d' $k) --init $PREV --hold-until 700 \
        --iters 60 --envs-per-worker 30 --worker-device mps \
        --lr 1.5e-4 --lr-final 1.5e-4 --ent 0.002 --ent-final 0.002 \
        --target-kl 0.02 --sync 0 --offpolicy 1 --max-snapshots 50 \
        --snapshot-every 20 --save-every 20 \
        --extra-ckpts "$STRONG,$OWN" --bots $BOTS2 $RULE_OPT $EXTRA_OPT
    PREV=$run/state.pt
    # na liga do próximo bloco: os 3 últimos finais desta linhagem
    OWN="$D/ppo1/snapshots/iter_00070.pt"
    for j in $(seq $((k > 2 ? k - 2 : 1)) $k); do
        OWN="$OWN,$D/c$(printf '%02d' $j)/snapshots/iter_00060.pt"
    done
    k=$((k + 1))
done
echo "== $NAME fim $(date '+%H:%M') (último bloco: $((k - 1)))"
