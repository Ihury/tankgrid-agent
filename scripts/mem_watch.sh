#!/bin/zsh
# Vigia de memória: confere swap e memória livre a cada 5 s (registra em
# logs/mem_watch.log a cada 30 s). Se a memória livre cair abaixo de 22%,
# encerra as medições (vs_teams e seus filhos); abaixo de 15%, também
# destilação e treino. Se o contador de swapouts crescer mais de 256 páginas
# (4 MB) entre duas leituras, encerra tudo na hora: em 05/12 o treino da
# linhagem, sozinho, gravou ~780 MB de swap em 3h30 em rajadas curtas, sem
# nunca passar pelo limite de 15% nas leituras. O usuário não quer swap
# (desgaste do SSD).
cd "$(dirname "$0")/.."
kill_tree() {   # mata processos cujo comando casa com $1 e os filhos deles
    for pid in $(pgrep -f "$1"); do
        pkill -P $pid 2>/dev/null
        kill $pid 2>/dev/null
    done
}
n=0
prev=""
while true; do
    free=$(memory_pressure | tail -1 | grep -o '[0-9]*%' | tr -d '%')
    swap=$(sysctl -n vm.swapusage | sed -E 's/.*used = ([0-9.]+)M.*/\1/')
    out=$(vm_stat | awk '/Swapouts/ {print $2}' | tr -d '.')
    n=$((n + 1))
    if [[ $((n % 6)) -eq 0 ]]; then
        echo "$(date '+%H:%M:%S') livre ${free}% swap ${swap}M swapouts ${out}" >> logs/mem_watch.log
    fi
    if [[ -n "$prev" && $((out - prev)) -gt 256 ]]; then
        echo "$(date '+%H:%M:%S') SWAP +$((out - prev)) páginas (livre ${free}%): encerrando tudo" >> logs/mem_watch.log
        # as cadeias primeiro, para não seguirem para a etapa seguinte
        kill_tree "scripts/fila_abate.sh"; kill_tree "scripts/noite_l5.sh"; kill_tree "scripts/lineage.sh"
        kill_tree "scripts/vs_teams.py"; kill_tree "lab.distill"; kill_tree "lab.expert2"; kill_tree "train.py"
    fi
    prev=$out
    if [[ ${free:-100} -lt 15 ]]; then
        echo "$(date '+%H:%M:%S') LIVRE ${free}%: encerrando treino e destilação" >> logs/mem_watch.log
        kill_tree "scripts/vs_teams.py"; kill_tree "lab.distill"; kill_tree "lab.expert2"; kill_tree "train.py"
    elif [[ ${free:-100} -lt 22 ]]; then
        echo "$(date '+%H:%M:%S') LIVRE ${free}%: encerrando medições" >> logs/mem_watch.log
        kill_tree "scripts/vs_teams.py"
    fi
    sleep 5
done
