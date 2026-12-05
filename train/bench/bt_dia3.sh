#!/bin/bash
# Backtest: especialistas por hora (--hfocus) de la red del día y 2.ª semilla de st_full_dayf, sobre la v16.
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full"
for k in 1 2 3 4; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k; G=_g${TE:4:4}
    r() { local n=$1 s=$2; shift 2; TRN_END=$TE TABSUF=$G python train_nn_k.py --name $n --seeds $s "$@" > $BENCH_OUT/logs/${n}_s$s.log 2>&1 || echo "  FALLÓ $n $k"; }
    r res_bgfs_dayf_tarde 0 $RB --hfocus 15,18,21
    r res_bgfs_dayf_noche 0 $RB --hfocus 0,3,6,9,12
    r st_full_dayf 1 --fine fis,ini --base mos --wmj 3 --day full
    echo "$(date +%T) examen $k listo"
done
