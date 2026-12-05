#!/bin/bash
# Familia "del día con memoria": st_full_dayf y res_bgfs_dayf_noche con --roll 24,72,168 (exámenes 1-5).
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full --roll 24,72,168"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4}
    python train_nn_k.py --name res_bgfs_dayf_noche_roll --seeds 0 $RB --hfocus 0,3,6,9,12 > $BENCH_OUT/logs/res_bgfs_dayf_noche_roll.log 2>&1 || echo "  FALLÓ noche $k"
    python train_nn_k.py --name st_full_dayf_roll --seeds 0 --fine fis,ini --base mos --wmj 3 --day full --roll 24,72,168 > $BENCH_OUT/logs/st_full_dayf_roll.log 2>&1 || echo "  FALLÓ st $k"
    echo "$(date +%T) examen $k listo"
done
