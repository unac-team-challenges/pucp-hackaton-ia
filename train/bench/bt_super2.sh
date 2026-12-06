#!/bin/bash
# Súper red especializada (sobre la v22): noche (--hfocus 0,3,6,9,12) y viento (--vw 0.5,0.5,1.5,1.5). Exámenes 1-5.
# Después: POOL="1 2 3 4 5" python bt_miembros.py super_noche_s0 super_vw_s0
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4}
    python train_nn_k.py --name super_noche --seeds 0 $SR --hfocus 0,3,6,9,12 > $BENCH_OUT/logs/super_noche.log 2>&1 || echo "  FALLÓ noche $k"
    python train_nn_k.py --name super_vw --seeds 0 $SR --vw 0.5,0.5,1.5,1.5 > $BENCH_OUT/logs/super_vw.log 2>&1 || echo "  FALLÓ vw $k"
    echo "$(date +%T) examen $k listo"
done
