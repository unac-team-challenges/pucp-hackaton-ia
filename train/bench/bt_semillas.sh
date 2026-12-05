#!/bin/bash
# 2.ª semilla de las 3 redes del día con más peso en el jurado (exámenes 1-5). Después:
# POOL="1 2 3 4 5" python bt_miembros.py res_bgfs_dayf_s1 res_bgfs_dayf_noche_s1 st_full_dayf_s1
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4}
    r() { local n=$1; shift; [ -f $BENCH_OUT/${n}_s1$TABSUF.npz ] || python train_nn_k.py --name $n --seeds 1 "$@" > $BENCH_OUT/logs/${n}_s1.log 2>&1 || echo "  FALLÓ $n $k"; }
    r res_bgfs_dayf $RB
    r res_bgfs_dayf_noche $RB --hfocus 0,3,6,9,12
    r st_full_dayf --fine fis,ini --base mos --wmj 3 --day full
    echo "$(date +%T) examen $k listo"
done
