#!/bin/bash
# Memoria lenta, 2.ª tanda (sobre la v20): especialista en viento del día, memoria de 14 días y ResUNet sin día.
# Exámenes 1-5. Después: POOL="1 2 3 4 5" python bt_miembros.py res_bgfs_vw_dayf_roll_s0 res_bgfs_dayf_roll14_s0 res_bgfs_roll_s0
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3"
for k in ${KS:-1 2 3 4 5}; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k TRN_END=$TE TABSUF=_g${TE:4:4}
    r() { local n=$1; shift; python train_nn_k.py --name $n --seeds 0 "$@" > $BENCH_OUT/logs/$n.log 2>&1 || echo "  FALLÓ $n $k"; }
    r res_bgfs_vw_dayf_roll $RB --day full --vw 0.5,0.5,1.5,1.5 --roll 24,72,168
    r res_bgfs_dayf_roll14 $RB --day full --roll 24,72,168,336
    r res_bgfs_roll $RB --roll 24,72,168
    echo "$(date +%T) examen $k listo"
done
