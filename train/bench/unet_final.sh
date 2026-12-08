#!/bin/bash
# super_unet_combo: examen 5 de las semillas 1,2 (_x, como mega2.sh) + versiones finales _todo (semillas 0 y 1,2, como
# finales_super.sh pero con las opciones de mega2_cola.txt). Reanudable: salta lo que ya existe. Avance: out_bt/unet_final/log.txt
set -uo pipefail
cd "$(dirname "$0")"; B=$PWD; R=out_bt/unet_final; mkdir -p $R; L=$R/log.txt
N=super_unet_combo; OPC=$(awk -v n=$N '$1==n {$1=$2=""; print}' mega2_cola.txt)
echo "$(date '+%d %T') inicio pid $$ ($OPC)" >> $L
# 1) examen 5, semillas 1,2 (agrupadas, igual que mega2.sh)
if [ -f out_bt/5/${N}_x_s1_g0401.npz ] && [ -f out_bt/5/${N}_x_s2_g0401.npz ]; then echo "$(date '+%d %T') ex5 ya estaba" >> $L
else KS=5 SEMILLA=1,2 OPC="$OPC" NOMBRE=${N}_x bash bt_attn.sh >> $L 2>&1; echo "$(date '+%d %T') LISTO ex5" >> $L; fi
# 2) finales _todo (receta de finales_super.sh)
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
export BENCH_OUT=$B/out_corrida1
VAL_START=9999 python valle.py > $BENCH_OUT/logs/valle.log 2>&1 || { echo "FALLÓ valle" >> $L; exit 1; }
[ -f $BENCH_OUT/${N}_s0_todo.npz ] || TABSUF=_todo python train_nn_k.py --name ${N}_todo --todo --seeds 0 $SR $OPC > $BENCH_OUT/logs/${N}_todo.log 2>&1 || echo "FALLÓ todo s0" >> $L
[ -f $BENCH_OUT/${N}_s0_todo.npz ] && echo "$(date '+%d %T') LISTO todo s0: $(grep -h 'score=' $BENCH_OUT/logs/${N}_todo.log | cut -c1-45)" >> $L
[ -f $BENCH_OUT/${N}_x_s2_todo.npz ] || TABSUF=_todo python train_nn_k.py --name ${N}_x_todo --todo --seeds 1,2 $SR $OPC > $BENCH_OUT/logs/${N}_x_todo.log 2>&1 || echo "FALLÓ todo s1,2" >> $L
[ -f $BENCH_OUT/${N}_x_s2_todo.npz ] && echo "$(date '+%d %T') LISTO todo s1,2: $(grep -h 'score=' $BENCH_OUT/logs/${N}_x_todo.log | cut -c1-45 | tr '\n' ' ')" >> $L
echo "$(date '+%d %T') FIN" >> $L
