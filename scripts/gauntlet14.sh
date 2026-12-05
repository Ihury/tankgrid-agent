#!/bin/zsh
# Estágio 14 (`nos`) contra tudo o que temos: versões anteriores, bots
# programados e versões agressivas. Uso: zsh scripts/gauntlet14.sh A|B|C
# (uma parte por vez; os resultados vão para media/s14_g_*.json).
cd "$(dirname "$0")/.."
export VS_PROCS=${VS_PROCS:-12}
SEED=1500000
run() {   # run <arquivo> <partidas> <adversário>
    caffeinate -is .venv/bin/python scripts/vs_teams.py --out=$1 --seed=$SEED $2 nos "$3" 2>&1 | tail -1
}
P=temperature=0,aim_tower=1,aim_hunt=1,aim_step=8,hold_early=15,hold_keep=200,claim=50,spare=0
case $1 in
A)  for s in 12_mistura_motor_novo 11_final_mistura 10_final_mira 09_final_esquiva; do
        run s14_g_versoes.json 400 nos:stages/$s.pt
    done
    for n in 1 2 3; do run s14_g_agressivos.json 200 opp/matador$n; done ;;
B)  for b in script:hunter script:brawler script:deathball script:rushball \
             "script:hunter,w_tank=30,w_tower=1,engage=0.1,retreat_hp=0.1,hunt=20" \
             "script:brawler,w_tank=30,w_tower=1,engage=0.1,retreat_hp=0.1,hunt=20"; do
        run s14_g_agressivos.json 200 "$b"
    done
    for s in 08_destilado_2 07_destilado_1 06_candidato_ppo2_390_guloso 05_candidato_segura_torre \
             04_ppo1_iter070 03_ppo1_iter030 02_imitacao_iter120 01_imitacao_iter020; do
        run s14_g_versoes.json 100 nos:stages/$s.pt
    done ;;
C)  for b in heuristic heuristic:farm=3 heuristic:noise=0.1 random idle script:teacher \
             script:rush script:farm6 script:farm9 script:coward script:stack script:noisy \
             script:saldo script:saldo0 script:saldo60 script:lateball script:turtle script:focus; do
        run s14_g_bots.json 100 "$b"
    done
    for w in runs/lin/L3/c40/snapshots/iter_00060.pt runs/lin/L1/c24/snapshots/iter_00060.pt; do
        run s14_g_versoes.json 200 "cfg:${P}:$w"
    done ;;
esac
vm_stat | grep Swapouts
