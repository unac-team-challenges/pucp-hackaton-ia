#!/bin/bash
# Mega test 2 (HASTA="2026-12-08 07:00" o HORAS=n): súper redes estructurales (mega2_cola.txt) en los exámenes 1-5, medidas
# contra la v25 (v22 + sus 5 súper redes), calificando los 5 exámenes, como AGREGADO (v25 + nueva) y como REEMPLAZO
# ("cambio": v25 sin super_bs16_s0, la de menos peso del jurado, + nueva). Barra: cambio +0,0010 y gana 5/5.
# Al terminar la cola, a las de mejor cambio (prom > 0, de mejor a peor) les entrena 2 semillas más y mide el promedio de
# las 3 como UN miembro (_e3) y la 2.ª semilla sola (_x_sN, control de suerte). Reanudable. NO sube nada a Kaggle.
# Resultado: out_bt/mega2/resultados.txt  (nombre | agregado: Δ ex1..ex5 prom gana n/5 | cambio: ídem | opciones)
cd "$(dirname "$0")"; FIN=$(( $(date +%s) + ${HORAS:-8} * 3600 )); R=out_bt/mega2; mkdir -p $R
[ -n "${HASTA:-}" ] && FIN=$(date -d "$HASTA" +%s)
[ $FIN -lt $(date +%s) ] && FIN=$(( FIN + 86400 ))   # HASTA="07:00" de noche = mañana
LIM=$(( FIN - 1800 ))   # no arranca nada en los últimos 30 min
V25="super_metric_s0 super_lr4_s0 super_drop0_s0 super_bs16_s0 super_roll3_s0"; QUITA=super_bs16_s0
echo "pid $$ pgid $(ps -o pgid= $$ | tr -d ' ') desde $(date '+%d %T') hasta $(date -d @$FIN '+%d %T')" > $R/pid.txt
mide() {   # miembro -> "agregado: ... | cambio: ..."
    local o; o=$(POOL="1 2 3 4 5" CALIF="1 2 3 4 5" MAS="$V25" python bt_miembros.py $1 -$QUITA 2>&1 | grep "^+ " | grep -oE '[+-][0-9]\.[0-9]{4} .*')
    [ $(grep -c . <<< "$o") -eq 3 ] && echo "agregado: $(sed -n 1p <<< "$o") | cambio: $(sed -n 3p <<< "$o")" || echo ERROR
}
corre() {   # nombre semilla opciones...
    local N=$1 S=$2; shift 2
    [ $(date +%s) -gt $LIM ] && return 1
    grep -q "^$N " $R/resultados.txt 2>/dev/null && return 0
    echo "$(date '+%d %T') empieza $N ($*)" >> $R/log.txt
    SEMILLA=$S OPC="$*" NOMBRE=$N bash bt_attn.sh >> $R/log.txt 2>&1
    r=$(mide ${N}_s$S)
    echo "$N | $r | $*" >> $R/resultados.txt; echo "$(date '+%d %T') listo $N: $r" >> $R/log.txt
}
grep -v '^#' mega2_cola.txt | while read -r N S OPC; do [ -n "$N" ] && { corre $N $S $OPC || break; }; done
mejores() { grep -v 'ERROR\|_e3 \|_x_s[0-9]* ' $R/resultados.txt | awk '{n = $1; sub(/.*cambio: /, ""); for (i = 1; i < NF; i++) if ($i == "prom" && $(i+1) + 0 > 0) {print $(i+1) + 0, n; break}}' | sort -gr; }
mejores | while read -r p N; do
    [ $(date +%s) -gt $LIM ] && break
    grep -q "^${N}_e3 " $R/resultados.txt && continue
    S0=$(awk -v n=$N '$1==n {print $2}' mega2_cola.txt); A=$((S0 + 1)); B=$((S0 + 2))
    OPC=$(awk -v n=$N '$1==n {$1=$2=""; print}' mega2_cola.txt)
    echo "$(date '+%d %T') semillas $A,$B de $N" >> $R/log.txt
    SEMILLA=$A,$B OPC="$OPC" NOMBRE=${N}_x bash bt_attn.sh >> $R/log.txt 2>&1
    python - $N $S0 $A $B <<'EOF' >> $R/log.txt 2>&1   # promedio de las 3 semillas = un miembro
import glob, os, sys, numpy as np
n, s0, a, b = sys.argv[1:]
for f in glob.glob(f'out_bt/[1-5]/{n}_s{s0}_g*.npz'):
    D, g = os.path.dirname(f), f[-10:-4]
    zs = [np.load(x) for x in (f, f'{D}/{n}_x_s{a}{g}.npz', f'{D}/{n}_x_s{b}{g}.npz')]
    np.savez_compressed(f'{D}/{n}_e3{g}.npz', **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')})
EOF
    echo "${N}_x_s$A | $(mide ${N}_x_s$A) | semilla $A sola (control de suerte):$OPC" >> $R/resultados.txt
    echo "${N}_e3 | $(mide ${N}_e3) | promedio de las semillas $S0,$A,$B:$OPC" >> $R/resultados.txt
    echo "$(date '+%d %T') listo ${N}_e3" >> $R/log.txt
done
echo "$(date '+%d %T') FIN" >> $R/log.txt
