#!/bin/bash
# Mega test (HORAS, por omisión 8; o HASTA="23:50", hora de fin): cola de variantes de la súper red (mega_cola.txt) en los exámenes 1-5; cada una se
# mide como miembro de la v22 (bt_miembros.py). Si la cola termina antes, repite las 3 mejores con la semilla 1 (control
# de suerte). Reanudable: salta lo que ya está en resultados.txt. NO sube nada a Kaggle.
# Resultado: out_bt/mega/resultados.txt  (nombre | Δ por examen, prom, gana n/4 | opciones)
cd "$(dirname "$0")"; FIN=$(( $(date +%s) + ${HORAS:-8} * 3600 )); R=out_bt/mega; mkdir -p $R
[ -n "${HASTA:-}" ] && FIN=$(date -d "$HASTA" +%s)
LIM=$(( FIN - 2700 ))   # la cola corta 45 min antes del fin: queda tiempo para repetir las 3 mejores
corre() {   # nombre semilla opciones...
    local N=$1 S=$2; shift 2
    [ $(date +%s) -gt $LIM ] && return 1
    grep -q "^$N " $R/resultados.txt 2>/dev/null && return 0
    echo "$(date '+%d %T') empieza $N ($*)" >> $R/log.txt
    SEMILLA=$S OPC="$*" NOMBRE=$N bash bt_attn.sh >> $R/log.txt 2>&1
    r=$(POOL="1 2 3 4 5" python bt_miembros.py ${N}_s$S 2>&1 | grep "^+ " | cut -c35-)
    echo "$N ${r:-ERROR} | $*" >> $R/resultados.txt; echo "$(date '+%d %T') listo $N: ${r:-ERROR}" >> $R/log.txt
}
grep -v '^#' mega_cola.txt | while read -r N S OPC; do [ -n "$N" ] && { corre $N $S $OPC || break; }; done
mejores() { grep -v ERROR $R/resultados.txt | grep -v '_seed1 ' | awk '{for(i=1;i<=NF;i++) if($i=="prom") print $(i+1)+0, $1}' | sort -gr | head -3; }
LIM=$FIN
mejores | while read -r p N; do
    corre ${N}_seed1 1 $(awk -v n=$N '$1==n {$1=$2=""; print}' mega_cola.txt) || break
done
echo "$(date '+%d %T') FIN" >> $R/log.txt
