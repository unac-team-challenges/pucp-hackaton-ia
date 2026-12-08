#!/bin/bash
# v34 = v25 con super_bs16_s0 reemplazada por M (super_unet_combo_s0 o super_unet_combo_e3) -> P14 -> SESGO+MAPA (como la v32).
# Uso: bash arma_v34.sh super_unet_combo_e3      NO sube nada a Kaggle.
set -euo pipefail
cd "$(dirname "$0")"; B=$PWD; M=$1; C=$B/out_corrida1; N=super_unet_combo
if [ $M = ${N}_e3 ] && [ ! -f $C/${M}_todo.npz ]; then   # promedio de las 3 _todo = un miembro (como el _e3 de los exámenes)
    python - $C/${N}_s0_todo.npz $C/${N}_x_s1_todo.npz $C/${N}_x_s2_todo.npz $C/${M}_todo.npz <<'PY'
import sys, numpy as np
zs = [np.load(f) for f in sys.argv[1:4]]
np.savez_compressed(sys.argv[4], **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')})
PY
fi
# como finales_super.sh: _todo de out_corrida1; normal y _g0601 = examen 4
ln -sf $C/${M}_todo.npz out_v11_alex/${M}_todo.npz
ln -sf $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}_g0601.npz
ln -sf $B/out_bt/4/${M}_g0601.npz out_v11_alex/${M}.npz
export BENCH_OUT=$B/out_v11_alex
POOL="1 2 3 4 5" NOMBRE=p0_v34 python arma_v17.py res_bgfs_dayf_noche_s0 fu_dil_dayf_s0 st_full_valle_s0 res_bgfs_vw2_dayf_s0 ext_linc_gfd res_bgfs_dayf_roll_s0 res_bgfs_dayf_noche_roll_s0 super_s0 super_metric_s0 super_lr4_s0 super_drop0_s0 super_roll3_s0 $M
python post_p14.py p0_v34 p0_v34_p14 0.9 1.08 1.03
SESGO="0.5,-0.044,-0.04,-0.04" MAPA=$B/correccion_mapa.npy python envio.py p0_v34_p14 tigers_v34_unetcombo
echo FIN
