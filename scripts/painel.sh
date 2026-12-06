#!/bin/zsh
# Painel de 13 adversários (200 partidas cada, semente 900000), o mesmo do
# estágio 14 (media/s14_ens_painel.json), para um arquivo de pesos.
#
#   zsh scripts/painel.sh <pesos> <saida.json em media/>
cd "$(dirname "$0")/.."
P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
A="cfg:${P}:$1"
args=()
for opp in heuristic random script:hunter script:deathball script:turtle \
    script:rush script:teacher script:brawler \
    ckpt:runs/ppo2/snapshots/iter_00390.pt \
    ckpt:runs/ppo2/snapshots/iter_00390.pt@greedy \
    ckpt:stages/07_destilado_1.pt nos:stages/09_final_esquiva.pt \
    nos:stages/10_final_mira.pt; do
    args+=("$A" "$opp")
done
VS_PROCS=${VS_PROCS:-12} nice -n 10 .venv/bin/python scripts/vs_teams.py \
    --out=$2 --seed=900000 200 "${args[@]}"
echo "== fim $(date '+%H:%M')"
