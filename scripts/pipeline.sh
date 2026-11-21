#!/bin/zsh
# Treino longo sem supervisão: alterna um "explorador" (PPO contra o agente
# principal congelado, para achar fraquezas) e o agente principal (PPO em
# liga, agora também contra os exploradores). Uso:
#   scripts/pipeline.sh <primeiro_ciclo> <último_ciclo>
cd "$(dirname "$0")/.."
PY=.venv/bin/python
BOTS="heuristic,heuristic:farm=3,random,script:teacher,script:rush,script:brawler,script:farm6,script:farm9,script:stack,script:noisy,script:coward,script:saldo0"
COMMON=(--T 128 --workers 10 --envs-per-worker 24 --worker-device mps --c-ppo 1 --c-bc 0 --epochs 2 --minibatch 4096 --target-kl 0.02)

# espera um treino principal que já esteja rodando
while pgrep -f "run runs/ppo2" > /dev/null; do sleep 20; done

for c in $(seq $1 $2); do
  echo "=== ciclo $c: explorador $(date)" >> logs/pipeline.log
  MAIN=$(ls runs/ppo2/snapshots/*.pt | tail -1)
  if [ ! -f runs/exp$c/policy.pt ] || [ ! -f runs/exp$c/snapshots/iter_00120.pt ]; then
    rm -rf runs/exp$c
    $PY train.py --run runs/exp$c --init runs/ppo2/state.pt --iters 120 \
      --own-snapshots 0 --p-self 0 --p-past 1 --bots "" --past-per-worker 1 \
      --extra-ckpts "$MAIN" --snapshot-every 40 --save-every 40 \
      --lr 2e-4 --lr-final 1e-4 --ent 0.004 --ent-final 0.002 \
      "${COMMON[@]}" >> logs/exp$c.log 2>&1
  fi
  LR=$($PY -c "print(max(5e-5, 1.5e-4 * 0.8 ** ($c - 1)))")
  echo "=== ciclo $c: principal lr=$LR $(date)" >> logs/pipeline.log
  $PY train.py --run runs/ppo2 --iters 500 --lr $LR --lr-final $LR \
    --ent 0.002 --ent-final 0.002 --p-self 0.35 --p-past 0.30 \
    --extra-ckpts "runs/ppo1/snapshots/iter_00070.pt,runs/bc1/snapshots/iter_00120.pt,runs/exp*/snapshots/*.pt" \
    --bots "$BOTS" --snapshot-every 10 --max-snapshots 50 \
    "${COMMON[@]}" >> logs/ppo2.log 2>&1
  echo "=== ciclo $c: fim $(date)" >> logs/pipeline.log
done
echo "=== pipeline concluído $(date)" >> logs/pipeline.log
