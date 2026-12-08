#!/bin/bash
# Mide super_unet_combo como REEMPLAZO de super_bs16_s0 en la v25 (igual que mide() de mega2.sh): (b) promedio de 3
# semillas _e3, (c) semilla 1 sola _x_s1, (a) semilla 0 (control). Reanudable. Resultado: out_bt/unet_final/resultados.txt
cd "$(dirname "$0")"; R=out_bt/unet_final; N=super_unet_combo
V25="super_metric_s0 super_lr4_s0 super_drop0_s0 super_bs16_s0 super_roll3_s0"; QUITA=super_bs16_s0
python - $N 0 1 2 <<'PY' >> $R/log.txt 2>&1   # promedio de las 3 semillas = un miembro (como mega2.sh)
import glob, os, sys, numpy as np
n, s0, a, b = sys.argv[1:]
for f in sorted(glob.glob(f'out_bt/[1-5]/{n}_s{s0}_g*.npz')):
    D, g = os.path.dirname(f), f[-10:-4]
    if os.path.exists(f'{D}/{n}_e3{g}.npz'): continue
    zs = [np.load(x) for x in (f, f'{D}/{n}_x_s{a}{g}.npz', f'{D}/{n}_x_s{b}{g}.npz')]
    np.savez_compressed(f'{D}/{n}_e3{g}.npz', **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')}); print('e3', D, g)
PY
for M in ${N}_e3 ${N}_x_s1 ${N}_s0; do
    grep -q "^$M " $R/resultados.txt 2>/dev/null && continue
    o=$(POOL="1 2 3 4 5" CALIF="1 2 3 4 5" MAS="$V25" python bt_miembros.py $M -$QUITA 2>&1 | grep "^+ " | grep -oE '[+-][0-9]\.[0-9]{4} .*')
    [ $(grep -c . <<< "$o") -eq 3 ] && r="agregado: $(sed -n 1p <<< "$o") | cambio: $(sed -n 3p <<< "$o")" || r=ERROR
    echo "$M | $r" >> $R/resultados.txt; echo "$(date '+%d %T') medido $M: $r" >> $R/log.txt
done
echo "$(date '+%d %T') FIN medición" >> $R/log.txt
