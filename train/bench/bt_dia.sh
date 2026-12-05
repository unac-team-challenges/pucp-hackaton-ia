#!/bin/bash
# Backtest de las redes "del día completo" (--day full: GFS 00..21 UTC del día de corrida WRF + t) en los 4 exámenes.
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full"
for k in 1 2 3 4; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k; G=_g${TE:4:4}
    r() { local n=$1; shift; TRN_END=$TE TABSUF=$G python train_nn_k.py --name $n --seeds 0 "$@" > $BENCH_OUT/logs/$n.log 2>&1 || echo "  FALLÓ $n $k"; }
    r res_bgfs_dayf $RB
    r res_bgfs_vw_dayf $RB --vw 0.5,0.5,1.5,1.5
    r st_full_dayf --fine fis,ini --base mos --wmj 3 --day full
    echo "$(date +%T) examen $k: $(grep -h 'score=' $BENCH_OUT/logs/*dayf*.log | cut -c1-40 | tr '\n' ' ')"
done
