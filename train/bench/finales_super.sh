#!/bin/bash
# Versiones finales (_todo) de súper redes del mega test, para el test de Kaggle (v25). Usa las opciones de mega_cola.txt.
# Uso: bash finales_super.sh metric lr4 drop0 bs16 roll3   (nombres sin el prefijo super_)
# Las versiones "normal" y _g0601 que pide la mezcla se toman del examen 4 (mismo corte que la _g0601; la normal solo
# entra a la val que se imprime, no al test).
set -uo pipefail
cd "$(dirname "$0")"; B=$PWD
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
export BENCH_OUT=$B/out_corrida1
VAL_START=9999 python valle.py > $BENCH_OUT/logs/valle.log 2>&1 || { echo "FALLÓ valle"; exit 1; }
for x in "$@"; do
    N=super_$x; OPC=$(awk -v n=$N '$1==n {$1=$2=""; print}' mega_cola.txt)
    [ -f $BENCH_OUT/${N}_s0_todo.npz ] || TABSUF=_todo python train_nn_k.py --name ${N}_todo --todo --seeds 0 $SR $OPC > $BENCH_OUT/logs/${N}_todo.log 2>&1 || { echo "FALLÓ $N"; continue; }
    ln -sf $BENCH_OUT/${N}_s0_todo.npz out_v11_alex/
    ln -sf $B/out_bt/4/${N}_s0_g0601.npz out_v11_alex/${N}_s0_g0601.npz
    ln -sf $B/out_bt/4/${N}_s0_g0601.npz out_v11_alex/${N}_s0.npz
    echo "$(date +%T) $N _todo lista ($OPC)"
done
