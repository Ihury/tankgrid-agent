#!/bin/zsh
# 10 mil partidas inéditas do conjunto rede atual (peso 4) + L4 bloco 82
# contra o estágio 14 (`nos`), em 5 lotes de 2.000 (sementes 1910000,
# 1912000, ...), para separar do ruído o ganho de 1 a 2 pontos visto em
# 06/12. Cada lote grava media/l4_10k_<i>.json; lote já gravado é pulado.
#
#   .venv/bin/python scripts/detach.py logs/l4_10k.log \
#       caffeinate -is zsh scripts/l4_10k.sh
cd "$(dirname "$0")/.."
P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
for i in 1 2 3 4 5; do
    out=l4_10k_$i.json
    [[ -f media/$out ]] && continue
    seed=$((1910000 + (i - 1) * 2000))
    echo "== lote $i semente $seed $(date '+%H:%M')"
    VS_PROCS=${VS_PROCS:-12} nice -n 10 .venv/bin/python scripts/vs_teams.py \
        --out=$out --seed=$seed 2000 "cfg:${P}:runs/ens/d1x4_L4c82.pt" nos || exit 1
done
echo "== fim $(date '+%H:%M')"
