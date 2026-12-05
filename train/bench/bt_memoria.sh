#!/bin/bash
# Memoria lenta (medias del GFS de las últimas 24 h, 3 y 7 días) contra el error de nivel local de cada semana:
# ridge gf3m / gf3m7 (CPU) y la red del día con --roll 24,72,168 (GPU). Exámenes 1-5. Después:
# POOL="1 2 3 4 5" python bt_miembros.py ext_linc_gf3m ext_linc_gf3m7 res_bgfs_dayf_roll_s0
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE; G=_g${TE:4:4}
    ( for w in gf3m gf3m7; do TODO=0 GUARDAR=1 python ext/ext_f_linc_todo.py $w > $BENCH_OUT/logs/linc_$w.log 2>&1 || echo "  FALLÓ $w $k"; done ) &
    TABSUF=$G python train_nn_k.py --name res_bgfs_dayf_roll --seeds 0 $RB --roll 24,72,168 > $BENCH_OUT/logs/res_bgfs_dayf_roll.log 2>&1 || echo "  FALLÓ red $k"
    wait; echo "$(date +%T) examen $k: $(grep -h 'score=' $BENCH_OUT/logs/res_bgfs_dayf_roll.log | cut -c1-40)"
done
