#!/bin/bash
# Backtest de las variables del valle (valle.py): en cada examen de bt.sh genera tab_valle y entrena 3 redes con ellas.
set -uo pipefail
cd "$(dirname "$0")"
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100")
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3"
for k in 1 2 3 4; do
    read VS VE TE <<< "${EX[$k]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$k; G=_g${TE:4:4}
    TRN_END=$TE python valle.py > $BENCH_OUT/logs/valle.log 2>&1 || { echo "FALLÓ valle $k"; continue; }
    r() { local n=$1; shift; TRN_END=$TE TABSUF=$G python train_nn_k.py --name $n --seeds 0 "$@" > $BENCH_OUT/logs/$n.log 2>&1 || echo "  FALLÓ $n $k"; }
    r res_bgfs_valle $RB
    r res_bgfs_vw_valle $RB --vw 0.5,0.5,1.5,1.5
    r st_full_valle --fine fis,ini,valle --base mos --wmj 3
    echo "$(date +%T) examen $k: $(grep -h 'score=' $BENCH_OUT/logs/*valle*.log | cut -c1-40 | tr '\n' ' ')"
done
