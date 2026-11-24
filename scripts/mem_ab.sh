#!/bin/zsh
# Memória do time: comparação do zero, em igualdade de condições.
#
#   zsh scripts/mem_ab.sh [semente]
#   ARMS=a zsh scripts/mem_ab.sh 2      (só o braço A, outra semente)
#
# Dois braços partem dos mesmos pesos aleatórios (o braço B recebe os
# canais da memória com peso zero, então no início joga igual ao A) e
# passam pela mesma receita das primeiras fases do treino original:
# imitação do professor programado (120 iterações), PPO em liga (70) e
# PPO em liga com a regra da 3ª torre (150). Tudo em runs/memab/.
#   a = entradas novas, sem memória        b = entradas novas + memória
# A comparação dos braços usa scripts/vs_teams.py (comandos no RELATORIO.md).
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
SEED=${1:-1}
ARMS=${ARMS:-a b}      # ARMS=a treina só um braço
D=runs/memab
[[ $SEED != 1 ]] && D=runs/memab_s$SEED
mkdir -p $D logs
BOTS1="heuristic,heuristic:farm=3,script:teacher,script:rush,script:brawler,script:farm6,script:stack,script:noisy"
BOTS2="heuristic,heuristic:farm=3,random,script:teacher,script:rush,script:brawler,script:farm6,script:farm9,script:stack,script:noisy,script:coward,script:saldo0"

[[ -f $D/a_init.pt ]] || $PY -m lab.fresh --seed $SEED $D/a_init.pt
[[ -f $D/b_init.pt ]] || $PY -m lab.upgrade --mem $D/a_init.pt $D/b_init.pt

phase() {   # nome da fase, braço, opções do train.py
    local name=$1 arm=$2; shift 2
    local run=$D/${arm}_$name
    if [[ -f $run/DONE ]]; then return; fi
    echo "== $name $arm $(date '+%H:%M')"
    $PY train.py --run $run --seed $SEED "$@" > logs/memab_${SEED}_${arm}_$name.log 2>&1
    touch $run/DONE
}

for arm in ${=ARMS}; do
    phase bc $arm --init $D/${arm}_init.pt --iters 120 \
        --envs-per-worker 24 --worker-device mps --teacher script:teacher \
        --c-ppo 0 --c-bc 1 --beta 0.6 --beta-final 0 --p-self 0.25 \
        --p-past 0 --minibatch 2048 --lr 2e-3 --lr-final 4e-4 \
        --snapshot-every 20 --sync 0
done
for arm in ${=ARMS}; do
    phase ppo1 $arm --init $D/${arm}_bc/state.pt --init-temperature 0.5 \
        --iters 70 --workers 8 --envs-per-worker 30 --worker-device mps \
        --c-bc 0 --lr 2e-4 --lr-final 1.8e-4 --ent 0.003 --ent-final 0.0027 \
        --target-kl 0.02 --p-past 0.25 --sync 0 --offpolicy 1 --bots $BOTS1
done
for arm in ${=ARMS}; do
    phase ppo2 $arm --init $D/${arm}_ppo1/state.pt --hold-until 700 \
        --iters 150 --workers 8 --envs-per-worker 30 --worker-device mps \
        --lr 1.5e-4 --lr-final 1.5e-4 --ent 0.002 --ent-final 0.002 \
        --target-kl 0.02 --sync 0 --offpolicy 1 --max-snapshots 50 \
        --extra-ckpts "$D/${arm}_ppo1/snapshots/iter_00070.pt,$D/${arm}_bc/snapshots/iter_00120.pt" \
        --bots $BOTS2
done
echo "== fim $(date '+%H:%M')"
