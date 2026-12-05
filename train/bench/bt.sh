#!/bin/bash
# Backtest: 4 exámenes de práctica de 15 días, cada uno con hueco de 15 días (como el test). Reduce el ruido de medir
# solo con 16-30 jun. Cada examen va en out_bt/<k>/; después: python bt_eval.py
# Uso: cd train/bench && bash bt.sh            (tablas de los 4, luego redes en GPU y estadísticos en CPU en paralelo)
set -uo pipefail
cd "$(dirname "$0")"
# examen: VAL_START VAL_END TRN_END
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100")
FULL="--fine fis,ini --base mos --wmj 3"; RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs"

entorno() {   # entorno <k>: exporta las variables del examen k
    read VS VE TE <<< "${EX[$1]}"; export VAL_START=$VS VAL_END=$VE BENCH_OUT=$PWD/out_bt/$1
    G=_g${TE:4:4}; TRN=$TE; mkdir -p $BENCH_OUT/logs
}
tablas() { entorno $1
    python tablas.py > /dev/null 2>&1                                  # fis (normalizada con el pasado de la val)
    TRN_END=$TRN python tablas.py > /dev/null 2>&1                     # mos, ini del corte
    TAU=60 TRN_END=$TRN python tablas.py > /dev/null 2>&1              # mos_t60 del corte
    TRN_END=$TRN python tab_gfs.py > /dev/null 2>&1
    for s in tr te; do cp $BENCH_OUT/tab_gfs${G}_$s.npy $BENCH_OUT/tab_gfs_$s.npy; done   # el ridge lee tab_gfs_*
    echo "$(date +%T) examen $1: tablas"
}
redes() { entorno $1
    r() { local n=$1 s=$2; shift 2
          TRN_END=$TRN TABSUF=$G python train_nn_k.py --name $n --seeds $s "$@" > $BENCH_OUT/logs/$n.log 2>&1 || echo "  FALLÓ $n"; }
    r unet_nodoy 0 --arch unet --nodoy
    r unet_full 0 --arch unet --nodoy $FULL
    r st_full 0,1 $FULL
    r fu_dil 0 --dil $FULL
    r res_full 0 --arch resunet --nodoy --drop 0.1 --wd 0.05 $FULL
    r fu_tau60 0 --fine fis,ini --base mos --tau 60
    r res_bgfs 0 $RB --wmj 3
    r res_bgfs_e10 0 $RB --wmj 3 --epochs 10
    r res_bgfs_t60 0 $RB --tau 60
    r res_bgfs_vw 0 $RB --wmj 3 --vw 0.5,0.5,1.5,1.5
    echo "$(date +%T) examen $1: redes"
}
estad() { entorno $1
    TRN_END=$TRN python analogos.py st_full_s0$G > $BENCH_OUT/logs/analog.log 2>&1   # falla al final (base): ya guardó
    TRN_END=$TRN python micro_estad.py --model eof > $BENCH_OUT/logs/eof.log 2>&1 || echo "  FALLÓ eof $1"
    TRN_END=$TRN TODO=0 GUARDAR=1 python ext/ext_f_linc_todo.py gf3 > $BENCH_OUT/logs/linc.log 2>&1 || echo "  FALLÓ linc $1"
    echo "$(date +%T) examen $1: estadísticos"
}
for k in 1 2 3 4; do tablas $k; done
(for k in 1 2 3 4; do redes $k; done) &
(for k in 1 2 3 4; do estad $k; done) &
wait; echo "$(date +%T) LISTO"
