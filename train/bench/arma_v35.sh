#!/bin/bash
# v35 = v34 con el miembro QUITA reemplazado (en su lugar de la lista) por NUEVO -> P14 -> SESGO+MAPA (como arma_v34.sh).
# NUEVO = X_s0, X_e3 (s0 + _x_s1,2) o X_e5 (+ _y_s3,4): entrena las _todo que falten con OPC (receta de
# finales_super.sh) y las promedia en un miembro. Uso: bash arma_v35.sh QUITA NUEVO SUFIJO [OPC...]
# Control: bash arma_v35.sh super_s0 super_s0 v34chk  -> submits/tigers_v34chk.csv debe ser idéntico a la v34.
# NO sube nada a Kaggle.
set -euo pipefail
cd "$(dirname "$0")"; B=$PWD; C=$B/out_corrida1; Q=$1; M=$2; S=$3; shift 3; OPC="$*"
L=" res_bgfs_dayf_noche_s0 fu_dil_dayf_s0 st_full_valle_s0 res_bgfs_vw2_dayf_s0 ext_linc_gfd res_bgfs_dayf_roll_s0 res_bgfs_dayf_noche_roll_s0 super_s0 super_metric_s0 super_lr4_s0 super_drop0_s0 super_roll3_s0 super_unet_combo_e3 "
[[ $L == *" $Q "* ]] || { echo "$Q no está en la v34"; exit 1; }
L=${L/ $Q / $M }
if [ ! -e out_v11_alex/${M}_todo.npz ]; then
    X=${M%_*}; SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
    case $M in *_s0) G="_todo:0";; *_e3) G="_todo:0 _x_todo:1,2";; *_e5) G="_todo:0 _x_todo:1,2 _y_todo:3,4";; *) echo "NUEVO debe terminar en _s0, _e3 o _e5"; exit 1;; esac
    F=()
    for g in $G; do
        n=$X${g%:*}; ss=${g#*:}
        for s in ${ss//,/ }; do F+=($C/${n%_todo}_s${s}_todo.npz); done
        [ -f ${F[-1]} ] || BENCH_OUT=$C TABSUF=_todo python train_nn_k.py --name $n --todo --seeds $ss $SR $OPC > $C/logs/$n.log 2>&1
    done
    if [ ${#F[@]} -gt 1 ]; then   # promedio de las _todo = un miembro (como el _e3 de los exámenes)
        [ -f $C/${M}_todo.npz ] || python - $C/${M}_todo.npz "${F[@]}" <<'PY'
import sys, numpy as np
zs = [np.load(f) for f in sys.argv[2:]]
np.savez_compressed(sys.argv[1], **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')})
PY
    fi
    # como finales_super.sh: _todo de out_corrida1; normal y _g0601 = examen 4
    ln -s $C/${M}_todo.npz out_v11_alex/${M}_todo.npz
    ln -s $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}_g0601.npz
    ln -s $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}.npz
fi
export BENCH_OUT=$B/out_v11_alex
POOL="1 2 3 4 5" NOMBRE=p0_${S%%_*} python arma_v17.py $L
python post_p14.py p0_${S%%_*} p0_${S%%_*}_p14 0.9 1.08 1.03
SESGO="0.5,-0.044,-0.04,-0.04" MAPA=$B/correccion_mapa.npy python envio.py p0_${S%%_*}_p14 tigers_$S
echo FIN
