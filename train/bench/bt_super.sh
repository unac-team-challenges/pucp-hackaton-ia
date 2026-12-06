#!/bin/bash
# "Súper red": una ResUNet con todo lo que funcionó (corrige al GFS, día completo, memoria de 14 días, variables del
# valle), más ancha y con más épocas. Exámenes 1-5 + versiones finales (normal, _g0601, _todo) en out_corrida1.
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
for k in ${KS:-1 2 3 4 5}; do   # tab_valle de cada examen ya está (bt_valle.sh y v18)
    read VS VE TE <<< "${EX[$k]}"
    VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4} python train_nn_k.py --name super --seeds 0 $SR > out_bt/$k/logs/super.log 2>&1 || echo "  FALLÓ super $k"
    echo "$(date +%T) examen $k: $(grep -h 'score=' out_bt/$k/logs/super.log | cut -c1-40)"
done
[ -n "${SOLO_EX:-}" ] && exit 0
export BENCH_OUT=$PWD/out_corrida1; L=$BENCH_OUT/logs
python valle.py > $L/valle.log 2>&1 && python train_nn_k.py --name super --seeds 0 $SR > $L/super.log 2>&1
TRN_END=2024060100 python valle.py > $L/valle.log 2>&1 && TRN_END=2024060100 TABSUF=_g0601 python train_nn_k.py --name super --seeds 0 $SR > $L/super_g0601.log 2>&1
VAL_START=9999 python valle.py > $L/valle.log 2>&1 && TABSUF=_todo python train_nn_k.py --name super_todo --todo --seeds 0 $SR > $L/super_todo.log 2>&1
for v in "" _g0601 _todo; do ln -sf $BENCH_OUT/super_s0$v.npz $PWD/out_v11_alex/; done
echo "$(date +%T) finales: $(grep -h 'score=' $L/super.log $L/super_g0601.log | cut -c1-40 | tr '\n' ' ')"
