#!/bin/bash
# v36 = v35 con uno o más reemplazos QUITA:NUEVO (cada NUEVO en el lugar de su QUITA) -> P14 -> SESGO+MAPA (como la v35).
# NUEVO = X_eN: su _todo es el promedio de las _todo de sus semillas (las entrena mega4.sh): _e3 = s0 + _x_s1,2;
# _e5 = _e3 + _y_s3,4; _e8 = _e5 + _z_s5,6,7. Uso: bash arma_v36.sh SUFIJO QUITA:NUEVO [QUITA:NUEVO ...]
# Control: bash arma_v36.sh v35chk super_s0:super_s0  -> submits/tigers_v35chk.csv debe ser idéntico a la v35.
# NO sube nada a Kaggle.
set -euo pipefail
cd "$(dirname "$0")"; B=$PWD; C=$B/out_corrida1; S=$1; shift
L=" res_bgfs_dayf_noche_s0 fu_dil_dayf_s0 st_full_valle_s0 res_bgfs_vw2_dayf_s0 ext_linc_gfd res_bgfs_dayf_roll_s0 res_bgfs_dayf_noche_roll_s0 super_s0 super_metric_s0 super_lr4_s0 super_drop0_s0 super_roll3_s0 super_unet_combo_e5 "
for p in "$@"; do
    Q=${p%%:*}; M=${p#*:}
    [[ $L == *" $Q "* ]] || { echo "$Q no está en la mezcla"; exit 1; }
    L=${L/ $Q / $M }
    [ -e out_v11_alex/${M}_todo.npz ] && continue
    X=${M%_e*}; F=($C/${X}_s0_todo.npz $C/${X}_x_s1_todo.npz $C/${X}_x_s2_todo.npz)
    case $M in *_e3) ;; *_e5) F+=($C/${X}_y_s{3,4}_todo.npz);; *_e8) F+=($C/${X}_y_s{3,4}_todo.npz $C/${X}_z_s{5,6,7}_todo.npz);;
        *) echo "$M debe terminar en _e3, _e5 o _e8"; exit 1;; esac
    [ -f $C/${M}_todo.npz ] || python - $C/${M}_todo.npz "${F[@]}" <<'PY'
import sys, numpy as np
zs = [np.load(f) for f in sys.argv[2:]]
np.savez_compressed(sys.argv[1], **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')})
print(sys.argv[1], 'promedio de', len(zs))
PY
    # como finales_super.sh: _todo de out_corrida1; normal y _g0601 = examen 4
    ln -s $C/${M}_todo.npz out_v11_alex/${M}_todo.npz
    ln -s $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}_g0601.npz
    ln -s $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}.npz
done
export BENCH_OUT=$B/out_v11_alex
POOL="1 2 3 4 5" NOMBRE=p0_${S%%_*} python arma_v17.py $L
python post_p14.py p0_${S%%_*} p0_${S%%_*}_p14 0.9 1.08 1.03
SESGO="0.5,-0.044,-0.04,-0.04" MAPA=$B/correccion_mapa.npy python envio.py p0_${S%%_*}_p14 tigers_$S
echo FIN
