#!/bin/bash
# Reproduce la v10a (envío 10) desde la data oficial (data/): 11 miembros en 3 versiones, mezcla, P14 y CSV.
# Versiones: normal (hasta 15-jun), _g0601 (hasta 1-jun, "con hueco") y _todo (P0, hasta 30-jun; predice el test).
# Comandos de cada miembro: COMANDOS_v10a.md. Las redes usan train_nn_k.py (GPU; en CPU también corre, más lento).
# Uso: cd train/bench && bash reproducir_v10a.sh [tablas|redes|estadisticos|mezcla]   (sin etapa = todas)
#   -> out/ (predicciones, pesos *_k.pt), out/logs/, submits/*.csv.zip
# Una red con su log ya terminado no se vuelve a entrenar (borra out/logs/<red>*.log para forzarlo).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out/logs
G="TRN_END=2024060100"
FULL="--fine fis,ini --base mos --wmj 3"

tablas() {
python tab_gfs.py
python tablas.py
env $G python tablas.py
TODO=1 python tablas.py
TAU=60 python tablas.py
TAU=60 TODO=1 python tablas.py
TAU=60 env $G python tablas.py
}

red() {   # red <nombre> <semillas> <flags...>: las 3 versiones
    local n=$1 s=$2; shift 2
    if grep -qs 'score=' out/logs/${n}_todo.log; then echo "  $n ya entrenada"; return; fi
    python train_nn_k.py --name $n --seeds $s "$@"                                > out/logs/$n.log 2>&1
    env $G TABSUF=_g0601 python train_nn_k.py --name $n --seeds $s "$@"           > out/logs/${n}_g0601.log 2>&1
    TABSUF=_todo python train_nn_k.py --name ${n}_todo --todo --seeds $s "$@"      > out/logs/${n}_todo.log 2>&1
    echo "  $(date +%T) $n: $(grep -h 'score=' out/logs/$n.log | cut -c1-45 | tr '\n' ' ')"
}
redes() {
red unet_nodoy 0 --arch unet --nodoy
red unet_full  0 --arch unet --nodoy $FULL
red st_full    0,1 $FULL
red fu_dil     0 --dil $FULL
red res_full   0 --arch resunet --nodoy --drop 0.1 --wd 0.05 $FULL
red fu_tau60   0 --fine fis,ini --base mos --tau 60          # sin --wmj 3 (así se entrenó)
# train_nn_k agrega _s<k>; la mezcla espera unet_nodoy sin semilla
for v in "" _g0601 _todo; do if [[ -f out/unet_nodoy_s0$v.npz ]]; then mv out/unet_nodoy_s0$v.npz out/unet_nodoy$v.npz; fi; done
python maestro.py st_full_e2 st_full_s0 st_full_s1
env $G python maestro.py st_full_e2_g0601 st_full_s0_g0601 st_full_s1_g0601
python maestro.py st_full_e2_todo st_full_s0_todo st_full_s1_todo
}

estadisticos() {
# analog y eof (st_full_e2 solo sirve para el reporte final de analogos.py)
for e in "" "$G" "TODO=1"; do env $e python analogos.py st_full_e2; env $e python micro_estad.py --model eof; done
# mos_h_t60: normal y _todo salen de tab_mos_t60*; el _g0601 se guarda como archivo
env $G python maestro.py mos_h_t60_g0601_npz mos_h_t60_g0601
# ext_eof_ncl10: analog fuera de pliegue -> base apilada (M) -> EOF con objetivo (1+λ)·Y − λ·M
FIN=2024-06-16 PYTHONPATH=. python ext/ext_analog_oof.py
FIN=2024-06-01 PYTHONPATH=. python ext/ext_analog_oof.py
PYTHONPATH=. python ext/ext_stk_tabs.py
for e in "" "$G" "TODO=1"; do (cd ext && env $e NCL_LAMBDA=1.0 python ext_f_eof.py --model eof --name ext_eof_ncl10); done
# ext_linc_gf3 (normal y _g0601 necesitan ya los 9 miembros de la v9)
(cd ext && python ext_f_linc.py gf3 && TODO=1 python ext_f_linc_todo.py gf3)
}

mezcla() {
python ext/arma_v10a.py
python post_p14.py p0_v10a p0_v10a_p14t09 0.9 1.15
python envio.py p0_v10a_p14t09 tigers_p0_v10a_p14t09
}

for etapa in ${1:-tablas redes estadisticos mezcla}; do echo "$(date +%T) == $etapa"; $etapa; done
echo "$(date +%T) LISTO"
