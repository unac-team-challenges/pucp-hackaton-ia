#!/bin/bash
# Mega test 4 (8-dic): reemplazos sobre la v35 (= v34 con super_unet_combo_e3 -> _e5; Kaggle 0,51627), en los 5 exámenes
# (mide() como mega3.sh). Promedios de semillas como UN miembro: _e3 = s0 + _x_s1,2; _e8 = _e5 + _z_s5,6,7.
# Barras: mismo modelo con más semillas (_e3 de una súper ya en la mezcla, _e8) cambio >= +0,0003 y gana >= 4/5;
# miembro distinto en lugar de super_drop0_s0 >= +0,0005 y 5/5. Las medidas corren en segundo plano (CPU) mientras la
# GPU sigue; a las que pasan se les entrenan las _todo (receta de finales_super.sh) entre candidata y candidata.
# Orden: lo rápido primero (a sin GPU, c starters), roll3 (la ResUNet de más peso), e8, el resto de las ResUNet.
# Reanudable. No arranca exámenes después de HASTA (20:15) ni _todo después de 20:40. NO sube nada a Kaggle.
# Resultado: out_bt/mega4/resultados.txt
cd "$(dirname "$0")"; B=$PWD; R=out_bt/mega4; mkdir -p $R; C=$B/out_corrida1
LIM=$(date -d "${HASTA:-20:15}" +%s); LIM2=$(date -d "${HASTA2:-20:40}" +%s)
V35="super_metric_s0 super_lr4_s0 super_drop0_s0 super_roll3_s0 super_unet_combo_e5"
U="--arch unet --metric --lr 4e-3 --drop 0 --bs 16 --roll 72,168,336"
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
declare -A OP=([super]="--width 48" [super_roll3]="--roll 72,168,336" [super_lr4]="--lr 4e-3" [super_metric]="--metric"
    [super_drop0]="--drop 0" [super_stfilm]="--arch starter --film" [super_dilfilm]="--arch starter --dil --film"
    [super_st_combo]="--arch starter --metric --lr 4e-3 --drop 0 --bs 16 --roll 72,168,336" [super_unet]="--arch unet" [super_unet_combo]="$U")
CANDS="super_unet_e3:0.0005:5 super_stfilm_e3:0.0005:5 super_dilfilm_e3:0.0005:5 super_st_combo_e3:0.0005:5 super_roll3_e3:0.0003:4
       super_unet_combo_e8:0.0003:4 super_e3:0.0003:4 super_lr4_e3:0.0003:4 super_metric_e3:0.0003:4 super_drop0_e3:0.0003:4"
echo "pid $$ pgid $(ps -o pgid= $$ | tr -d ' ') desde $(date '+%d %T')" > $R/pid.txt
log() { echo "$(date '+%d %T') $*" >> $R/log.txt; }
mide() {   # miembro quitado
    grep -q "^$1 " $R/resultados.txt 2>/dev/null && return
    local o r; o=$(POOL="1 2 3 4 5" CALIF="1 2 3 4 5" MAS="$V35" python bt_miembros.py $1 -$2 2>&1 | grep "^+ " | grep -oE '[+-][0-9]\.[0-9]{4} .*')
    [ $(grep -c . <<< "$o") -eq 3 ] && r="agregado: $(sed -n 1p <<< "$o") | cambio: $(sed -n 3p <<< "$o")" || r=ERROR
    echo "$1 | $r | quita $2" >> $R/resultados.txt; log "medido $1: $r"
}
entrena() {   # nombre semillas opciones... (salta si ya están los 5 exámenes de cada semilla)
    local N=$1 S=$2 s; shift 2
    for s in ${S//,/ }; do [ $(ls out_bt/[1-5]/${N}_s${s}_g*.npz 2>/dev/null | wc -l) -eq 5 ] || break; done
    [ $(ls out_bt/[1-5]/${N}_s${s}_g*.npz 2>/dev/null | wc -l) -eq 5 ] && return 0
    [ $(date +%s) -gt $LIM ] && { log "sin tiempo: $N"; return 1; }
    log "entrena $N semillas $S ($*)"; SEMILLA=$S OPC="$*" NOMBRE=$N bash bt_attn.sh >> $R/log.txt 2>&1
}
promedia() {   # salida miembro1 miembro2 ...: promedio de semillas = un miembro
    python - "$@" <<'EOF' >> $R/log.txt 2>&1
import glob, os, sys, numpy as np
out, ms = sys.argv[1], sys.argv[2:]
for f in sorted(glob.glob(f'out_bt/[1-5]/{ms[0]}_g*.npz')):
    D, g = os.path.dirname(f), f[-10:-4]
    zs = [np.load(f'{D}/{m}{g}.npz') for m in ms]
    np.savez_compressed(f'{D}/{out}{g}.npz', **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')}); print(out, D, g)
EOF
}
pasa() {   # miembro barra gana_mínimo
    awk -v n=$1 -v b=$2 -v g=$3 '$1==n {sub(/.*cambio: /, ""); for (i = 1; i < NF; i++) {if ($i == "prom") p = $(i+1) + 0; if ($i == "gana") w = $(i+1) + 0}
        if (p >= b - 0.00001 && w >= g) print 1}' $R/resultados.txt | grep -q 1
}
todo() {   # nombre semillas opciones...: versión _todo (salta si ya está la última semilla)
    local n=$1 ss=$2; shift 2
    [ -f $C/${n%_todo}_s${ss##*,}_todo.npz ] && return 0
    [ $(date +%s) -gt $LIM2 ] && { log "sin tiempo: $n"; return 1; }
    log "todo $n semillas $ss"; BENCH_OUT=$C TABSUF=_todo python train_nn_k.py --name $n --todo --seeds $ss $SR "$@" > $C/logs/$n.log 2>&1
    log "todo LISTO $n: $(grep -h 'score=' $C/logs/$n.log | cut -c1-45 | tr '\n' ' ')"
}
todos() {   # _todo de las que ya pasaron su barra
    local c M X
    for c in $CANDS; do
        IFS=: read M b g <<< "$c"; pasa $M $b $g || continue; X=${M%_e*}
        case $M in
            *_e3) todo ${X}_todo 0 ${OP[$X]}; todo ${X}_x_todo 1,2 ${OP[$X]};;
            *_e8) todo ${X}_z_todo 5,6,7 ${OP[$X]};;
        esac
    done
}
e3() {   # X quitado: semillas 1,2 (_x) + promedio de 3 + medida en segundo plano
    local X=$1; entrena ${X}_x 1,2 ${OP[$X]} || return 1
    [ -f out_bt/5/${X}_e3_g0401.npz ] || promedia ${X}_e3 ${X}_s0 ${X}_x_s1 ${X}_x_s2
    mide ${X}_e3 $2 &
}
log "inicio"
mide super_unet_e3 super_drop0_s0 &                                          # a) sin GPU
for X in super_stfilm super_dilfilm super_st_combo; do e3 $X super_drop0_s0; todos; done   # c) starters
e3 super_roll3 super_roll3_s0; todos                                          # b) la ResUNet de más peso
N=super_unet_combo                                                            # d) 3 semillas más -> _e8
if entrena ${N}_z 5,6,7 $U; then
    [ -f out_bt/5/${N}_e8_g0401.npz ] || promedia ${N}_e8 ${N}_s0 ${N}_x_s1 ${N}_x_s2 ${N}_y_s3 ${N}_y_s4 ${N}_z_s5 ${N}_z_s6 ${N}_z_s7
    mide ${N}_e8 ${N}_e5 &
fi
todos
for X in super super_lr4 super_metric super_drop0; do e3 $X ${X}_s0; todos; done   # b) resto de las ResUNet
wait; todos; log FIN
