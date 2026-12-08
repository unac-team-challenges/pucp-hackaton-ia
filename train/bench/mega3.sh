#!/bin/bash
# Mega test 3 (8-dic): SEGUNDO reemplazo sobre la v34 (= v25 con super_bs16_s0 -> super_unet_combo_e3). Se saca
# super_drop0_s0 (la súper red de menos peso en el jurado de la v34: 0,0216; fijada antes de ver candidatas) y se pone
# cada candidata UNet (receta súper de bt_attn.sh), calificando los 5 exámenes como mega2.sh. Excepción:
# super_unet_combo_e5 (5 semillas) reemplaza a super_unet_combo_e3. Barra: cambio >= +0,0010 y gana 5/5; a las semilla 0
# que la pasan se les entrenan las semillas 1,2 y se mide su _e3. Reanudable. No arranca nada después de HASTA (19:45).
# NO sube nada a Kaggle. Resultado: out_bt/mega3/resultados.txt (nombre | agregado: Δ ex1..5 | cambio: ídem | quita)
cd "$(dirname "$0")"; R=out_bt/mega3; mkdir -p $R; LIM=$(date -d "${HASTA:-19:45}" +%s)
V34="super_metric_s0 super_lr4_s0 super_drop0_s0 super_roll3_s0 super_unet_combo_e3"; QUITA=super_drop0_s0
C="--arch unet --metric --lr 4e-3 --drop 0 --bs 16 --roll 72,168,336"   # opciones de super_unet_combo
echo "pid $$ pgid $(ps -o pgid= $$ | tr -d ' ') desde $(date '+%d %T')" > $R/pid.txt
log() { echo "$(date '+%d %T') $*" >> $R/log.txt; }
mide() {   # miembro [quitado]
    grep -q "^$1 " $R/resultados.txt 2>/dev/null && return
    local o r; o=$(POOL="1 2 3 4 5" CALIF="1 2 3 4 5" MAS="$V34" python bt_miembros.py $1 -${2:-$QUITA} 2>&1 | grep "^+ " | grep -oE '[+-][0-9]\.[0-9]{4} .*')
    [ $(grep -c . <<< "$o") -eq 3 ] && r="agregado: $(sed -n 1p <<< "$o") | cambio: $(sed -n 3p <<< "$o")" || r=ERROR
    echo "$1 | $r | quita ${2:-$QUITA}" >> $R/resultados.txt; log "medido $1: $r"
}
entrena() {   # nombre semillas opciones... (salta si ya están los 5 exámenes de cada semilla)
    local N=$1 S=$2 s; shift 2
    for s in ${S//,/ }; do [ $(ls out_bt/[1-5]/${N}_s${s}_g*.npz 2>/dev/null | wc -l) -eq 5 ] || break; done
    [ $(ls out_bt/[1-5]/${N}_s${s}_g*.npz 2>/dev/null | wc -l) -eq 5 ] && return 0
    [ $(date +%s) -gt $LIM ] && { log "sin tiempo: $N"; return 1; }
    log "entrena $N semillas $S ($*)"; SEMILLA=$S OPC="$*" NOMBRE=$N bash bt_attn.sh >> $R/log.txt 2>&1
}
promedia() {   # salida miembro1 miembro2 ...: promedio de semillas = un miembro (como el _e3 de mega2.sh)
    python - "$@" <<'EOF' >> $R/log.txt 2>&1
import glob, os, sys, numpy as np
out, ms = sys.argv[1], sys.argv[2:]
for f in sorted(glob.glob(f'out_bt/[1-5]/{ms[0]}_g*.npz')):
    D, g = os.path.dirname(f), f[-10:-4]
    zs = [np.load(f'{D}/{m}{g}.npz') for m in ms]
    np.savez_compressed(f'{D}/{out}{g}.npz', **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')}); print(out, D, g)
EOF
}
pasa() { awk -v n=$1 '$1==n {sub(/.*cambio: /, ""); for (i = 1; i < NF; i++) if ($i == "prom") p = $(i+1) + 0; if (p >= 0.00099 && $0 ~ /gana 5\/5/) print 1}' $R/resultados.txt | grep -q 1; }
e3() {   # nombre opciones...: semillas 1,2 (_x) + promedio de 3 + medida
    local N=$1; shift
    entrena ${N}_x 1,2 "$@" || return 1
    [ -f out_bt/5/${N}_e3_g0401.npz ] || promedia ${N}_e3 ${N}_s0 ${N}_x_s1 ${N}_x_s2
    mide ${N}_e3
}
log "inicio (quita $QUITA)"
mide super_unet_s0                                                     # a) ya entrenada, sin GPU
e3 super_unet --arch unet                                              # b) semillas 1,2 y promedio de 3
entrena super_unet_w64c 0 $C --width 64 && mide super_unet_w64c_s0     # c) más ancha (la súper ya usa 48)
entrena super_unet_rl 0 --arch unet --roll 72,168,336 --metric && mide super_unet_rl_s0   # d) combo parcial
if entrena super_unet_combo_y 3,4 $C; then                             # e) semillas 3,4 (_y: no pisa el .pt de _x)
    N=super_unet_combo; [ -f out_bt/5/${N}_e5_g0401.npz ] || promedia ${N}_e5 ${N}_s0 ${N}_x_s1 ${N}_x_s2 ${N}_y_s3 ${N}_y_s4
    mide ${N}_e5 ${N}_e3                                               # REEMPLAZO de super_unet_combo_e3
fi
pasa super_unet_w64c_s0 && e3 super_unet_w64c $C --width 64
pasa super_unet_rl_s0 && e3 super_unet_rl --arch unet --roll 72,168,336 --metric
log FIN
