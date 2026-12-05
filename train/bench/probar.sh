#!/bin/bash
# Ciclo de prueba de UNA red nueva: la entrena normal y con hueco (_g0601) en GPU y mide cuánto le suma a la v10a.
# Uso: cd train/bench && [OUT_DIR=out] [SEED=0] bash probar.sh <nombre> <flags de train_nn_k.py...>
#   ej.: OUT_DIR=out_corrida1 bash probar.sh res_tau60 --arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base mos --tau 60
# EXTRA='ext_linc_gf3 ext_eof_ncl10 res_bgfs_s0' mide sobre la v11 en vez de la v10a.
# OUT_DIR debe tener ya los 11 miembros de la v10a (reproducir_v10a.sh). Resultado: una línea en OUT_DIR/pruebas.txt
# Regla para que entre (investigacion/34): sube >= +0.001 CON HUECO ("con") y su bootstrap P es alto; "sin" solo descarta.
set -euo pipefail
cd "$(dirname "$0")"
export BENCH_OUT=$(realpath "${OUT_DIR:-out}")
n=$1; shift; s=${SEED:-0}
mkdir -p "$BENCH_OUT/logs"
python train_nn_k.py --name $n --seeds $s "$@"                              > "$BENCH_OUT/logs/$n.log" 2>&1
TRN_END=2024060100 TABSUF=_g0601 python train_nn_k.py --name $n --seeds $s "$@" > "$BENCH_OUT/logs/${n}_g0601.log" 2>&1
echo "$(date '+%d-%m %H:%M') ${n}_s$s $*" >> "$BENCH_OUT/pruebas.txt"
(cd ext && EXTRA="${EXTRA:-ext_linc_gf3 ext_eof_ncl10}" python ext_f_linc_comb.py ${n}_s$s 2>&1 | grep -v Warning | tee -a "$BENCH_OUT/pruebas.txt")
