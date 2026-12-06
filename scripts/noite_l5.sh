#!/bin/zsh
# Noite de 06 para 07/12: linhagem L5 do zero e, depois dela, triagem e
# confirmação de candidatos a estágio 16 contra o estágio 15 (`nos`).
# Treino e medição nunca rodam juntos: a medição só começa quando o treino
# acaba.
#
#   .venv/bin/python scripts/detach.py logs/noite_l5.log \
#       caffeinate -is zsh scripts/noite_l5.sh 01:30
#
# 1. L5: semente 11, mesma receita da L4 (regra de mira no treino), liga com
#    a rede atual, a destilada e2, a L4 no bloco 82 e a L3 no bloco 68.
# 2. Triagem, 2.000 partidas inéditas cada (L5 sozinha: 400):
#      a) rede atual (4) + L5                  sementes 1922000
#      b) rede atual (4) + L4 bloco 82 + L5    sementes 1924000
#      c) rede atual (4) + L3 bloco 40 + L4    sementes 1926000
# 3. Confirmação do melhor da triagem (se fez 51% ou mais), em 8.000
#    partidas que a triagem não usou (sementes 1930000 a 1937999). Entre
#    candidatos a menos de 0,5 ponto do melhor, vale o de duas redes.
#
# Regra de adoção, escrita antes de rodar (06/12, 16h): o candidato
# confirmado vira o estágio 16 só se, nas 8.000 partidas de confirmação,
# fizer 51,5% ou mais (duas redes, mesmo custo do estágio 15) ou 52,0% ou
# mais (três redes, 40% a mais de tempo por jogada), e se o painel de 13
# adversários não piorar na soma (+13301 no estágio 15).
cd "$(dirname "$0")/.."
END=${1:-01:30}
PY=.venv/bin/python
P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
D1=runs/lin/d1/snapshots/iter_0012.pt
L4=runs/lin/L4/c82/snapshots/iter_00060.pt
L3=runs/lin/L3/c40/snapshots/iter_00060.pt

STRONG="$D1,runs/lin/e2/snapshots/iter_0012.pt,$L4,runs/lin/L3/c68/snapshots/iter_00060.pt" \
RULE="aim_tower=1,aim_hunt=1,aim_step=8" \
    zsh scripts/lineage.sh L5 11 32 1 4 $END \
    || echo "== lineage.sh saiu com erro $(date '+%H:%M')"
pkill -f train.py; sleep 30

last=""
for d in runs/lin/L5/c*(N); do
    [[ -f $d/DONE && -f $d/snapshots/iter_00060.pt ]] && last=$d
done
if [[ -z $last ]]; then echo "== sem bloco completo da L5, parando"; exit 1; fi
L5=$last/snapshots/iter_00060.pt
echo "== medições com $L5 $(date '+%H:%M')"
$PY scripts/mk_ens.py runs/ens/one_L5.pt $L5
$PY scripts/mk_ens.py runs/ens/d1x4_L5.pt "$D1*4" $L5
$PY scripts/mk_ens.py runs/ens/d1x4_L4c82_L5.pt "$D1*4" $L4 $L5
[[ -f runs/ens/d1x4_L3c40_L4c82.pt ]] || \
    $PY scripts/mk_ens.py runs/ens/d1x4_L3c40_L4c82.pt "$D1*4" $L3 $L4

run() {     # saída, semente, partidas, pesos
    [[ -f media/$1 ]] && return 0
    echo "== $1 semente $2 $(date '+%H:%M')"
    VS_PROCS=${VS_PROCS:-12} nice -n 10 $PY scripts/vs_teams.py \
        --out=$1 --seed=$2 $3 "cfg:${P}:$4" nos
}
run l5_solo.json 1921000 400 runs/ens/one_L5.pt
run l5_tri_a.json 1922000 2000 runs/ens/d1x4_L5.pt
run l5_tri_b.json 1924000 2000 runs/ens/d1x4_L4c82_L5.pt
run l5_tri_c.json 1926000 2000 runs/ens/d1x4_L3c40_L4c82.pt

best=$($PY - <<'PYEOF'
import json
w = {}
for k in "abc":
    try:
        w[k] = json.load(open(f"media/l5_tri_{k}.json"))[0]["win"]
    except Exception:
        pass
if w:
    top = max(w.values())
    pick = "a" if "a" in w and w["a"] >= top - 0.005 else max(w, key=w.get)
    if w[pick] >= 0.51:
        print(pick)
PYEOF
)
echo "== triagem: escolhido '${best}' $(date '+%H:%M')"
case $best in
    a) W=runs/ens/d1x4_L5.pt ;;
    b) W=runs/ens/d1x4_L4c82_L5.pt ;;
    c) W=runs/ens/d1x4_L3c40_L4c82.pt ;;
    *) echo "== nenhum candidato com 51% ou mais; fim $(date '+%H:%M')"; exit 0 ;;
esac
for i in 1 2 3 4; do
    run l5_conf_${best}_$i.json $((1930000 + (i - 1) * 2000)) 2000 $W || exit 1
done
echo "== fim $(date '+%H:%M')"
