#!/bin/bash
# Ruta del viento: estadísticos "del día" (ridge ext_linc_gfd y análogos analog_dia, con el GFS de las 00..21 UTC del
# día de la corrida, como --day full) y una red especialista casi pura en viento del día. Exámenes 1-5.
# Después: POOL="1 2 3 4 5" python bt_miembros.py ext_linc_gfd analog_dia res_bgfs_vw2_dayf_s0
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3 --day full"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE; G=_g${TE:4:4}
    ( TODO=0 GUARDAR=1 python ext/ext_f_linc_todo.py gfd > $BENCH_OUT/logs/linc_gfd.log 2>&1 || echo "  FALLÓ linc_gfd $k"
      DIA=1 NAME=analog_dia python analogos.py st_full_s0$G > $BENCH_OUT/logs/analog_dia.log 2>&1 ) &
    TABSUF=$G python train_nn_k.py --name res_bgfs_vw2_dayf --seeds 0 $RB --vw 0.1,0.1,1.9,1.9 > $BENCH_OUT/logs/res_bgfs_vw2_dayf.log 2>&1 || echo "  FALLÓ red $k"
    wait; echo "$(date +%T) examen $k: $(ls $BENCH_OUT | grep -c 'gfd\|analog_dia\|vw2_dayf') archivos"
done
