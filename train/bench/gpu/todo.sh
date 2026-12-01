#!/bin/bash
# Orquestador único en la GPU (28 §3): encadena todas las fases sin nadie mirando y apaga el pod al final.
#   cd /workspace && tar -xf tigers_gpu.tar && nohup bash tigers_gpu/bench/gpu/todo.sh > tigers_gpu/todo.log 2>&1 &
#   tail -f /workspace/tigers_gpu/todo.log      (resumen por fase; detalle en cola.log, barrido.log, setup.log)
# Fases: 0 setup.sh, solo si falta el venv (si falla, no se entrena nada y se pasa al cierre)
#        1-3 run_gpu.sh (P0 full, full honesta, U-Net y ResUNet)
#        4 barrido.sh (ranking en bench/logs/barrido_ranking.txt)
#        5 ensamble ancho: run_gpu.sh SOLO=5, las TOP mejores del barrido x ESEEDS semillas, honesta y _todo
#        6 pendiente: la cabeza EOF y la TTA de 1/4 de celda requieren código (25 P19, P16)
# Una fase que falla no detiene las siguientes. PAR se ajusta solo (gpu/cola.sh). Lo producido: traer.tar y traer_bz.tar.
# Cierre: con APAGAR=1 (def.) espera ESPERA min (def. 30, para descargar los tar) y detiene el pod con
#   'runpodctl stop pod $RUNPOD_POD_ID'. Para que no se apague: touch /workspace/tigers_gpu/NO_APAGAR.
#   Sin runpodctl o sin RUNPOD_POD_ID avisa y NO apaga. Los tar deben quedar en el volumen persistente (/workspace).
# Variables: FASES (def. "0 1 2 3 4 5"), TOP (10), ESEEDS (0-7), APAGAR, ESPERA, y las de run_gpu.sh, barrido.sh y cola.sh.
set -u
cd "$(dirname "$0")/.."              # -> tigers_gpu/bench
R=$(cd .. && pwd)
FASES=${FASES:-0 1 2 3 4 5}; APAGAR=${APAGAR:-1}; ESPERA=${ESPERA:-30}
log() { echo "$(date '+%F %T') [todo] $*"; }
en() { [[ " $FASES " == *" $1 "* ]]; }
fase() {   # fase <nombre> <archivo de salida> <comando...>
    local n=$1 out=$2 t0=$SECONDS; shift 2
    log "fase $n: inicio (detalle en $out)"
    "$@" >> "$out" 2>&1
    log "fase $n: fin rc=$? en $(( (SECONDS - t0) / 60 )) min"
}

log "inicio en $(hostname); fases: $FASES"
ok=1
if en 0 && [ ! -f $R/venv/bin/activate ]; then
    fase 0 $R/setup.log bash gpu/setup.sh
    [ -f $R/venv/bin/activate ] && grep -q '^LISTO' $R/setup.log || { ok=0; log "fase 0 FALLÓ: no se entrena nada (ver setup.log)"; }
fi
if (( ok )); then
    S=""; for f in 1 2 3; do en $f && S+="$f "; done
    [[ -n $S ]] && fase "${S% }" $R/cola.log env SOLO="$S" bash gpu/run_gpu.sh
    en 4 && fase 4 $R/barrido.log bash gpu/barrido.sh
    en 5 && fase 5 $R/cola.log env SOLO=5 bash gpu/run_gpu.sh
    en 6 && log "fase 6: pendiente (requiere código: 25 P19 y P16); no se corre"
fi

log "cierre"; ls -lh $R/traer*.tar 2>/dev/null || log "AVISO: no hay traer*.tar"
[ -f logs/barrido_ranking.txt ] && head -15 logs/barrido_ranking.txt
if [[ $APAGAR != 1 ]]; then log "APAGAR=$APAGAR: el pod sigue encendido (y cobrando)"; exit 0; fi
if ! command -v runpodctl >/dev/null || [[ -z ${RUNPOD_POD_ID:-} ]]; then
    log "AVISO: falta runpodctl o RUNPOD_POD_ID; NO se apaga el pod. Apágalo a mano tras descargar."; exit 1
fi
log "apagado en $ESPERA min. Descarga ahora $R/traer*.tar. Para cancelar: touch $R/NO_APAGAR"
sleep $((ESPERA * 60))
[ -f $R/NO_APAGAR ] && { log "NO_APAGAR presente: el pod sigue encendido"; exit 0; }
log "runpodctl stop pod $RUNPOD_POD_ID"; runpodctl stop pod "$RUNPOD_POD_ID"
