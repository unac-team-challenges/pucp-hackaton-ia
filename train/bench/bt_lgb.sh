#!/bin/bash
# LightGBM ampliado (ext/ext_lgb.py) en los exámenes 1-5. Uso: [NOMBRE=ext_lgb] [extra env: SUB, NR] bash bt_lgb.sh
# Después: POOL="1 2 3 4 5" python bt_miembros.py ext_lgb
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
N=${NOMBRE:-ext_lgb}
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"
    VAL_START=$VS VAL_END=$VE TRN_END=$TE BENCH_OUT=$PWD/out_bt/$k python ext/ext_lgb.py $N 2>&1 | grep -v "Warning\|frozen" | tail -1 | sed "s/^/examen $k: /"
done
