#!/bin/bash
# Súper red con una opción extra (por omisión --attn; OPC="--noise 0.1" NOMBRE=super_n10 para otra) en los exámenes 1-5.
# Después: POOL="1 2 3 4 5" python bt_miembros.py super_attn_s0
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35 ${OPC:---attn}"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"
    VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4} python train_nn_k.py --name ${NOMBRE:-super_attn} --seeds ${SEMILLA:-0} $SR > out_bt/$k/logs/${NOMBRE:-super_attn}.log 2>&1 || echo "  FALLÓ $k"
    echo "$(date +%T) examen $k: $(grep -h 'score=' out_bt/$k/logs/${NOMBRE:-super_attn}.log | cut -c1-40)"
done
