#!/bin/bash
# Rehace el envío final desde la data oficial (data/): los miembros y sus recetas están en final_miembros.txt (por
# omisión la v35, LB público 0,51627). Generaliza reproducir_v32.sh (que queda como estaba) a promedios de semillas.
#   tablas        tablas derivadas de los exámenes 1-5 y de la versión final (_todo), con las variables del valle
#   redes         cada red de la lista × (5 exámenes + _todo) en GPU, semillas fijas; X_eN = promedio de sus semillas
#   estadisticos  analog, eof y las ridge gf3 y gfd, en cada examen y en su versión final (CPU)
#   modelos       redes y estadisticos a la vez (GPU y CPU en paralelo, como bt.sh)
#   mezcla        jurado de los exámenes 1-5 (arma_v17.py) -> P14 0,9 / 1,08 / 1,03 (post_p14.py) -> SESGO y MAPA
#                 (envio.py) -> submits/tigers_final.csv(.zip), comparado con submits/<REF>.csv (REF en la lista)
# Uso: cd train/bench && bash reproducir_final.sh [etapa ...]          (sin etapa = tablas modelos mezcla)
#   REP=out_final   carpeta de salida: exámenes en $REP/bt/<k> (como out_bt/<k>), versiones finales en $REP/final
#   REUSA=1         en vez de calcular una salida que falta, la ENLAZA (solo lectura) si ya la dejaron los scripts
#                   originales (out_bt/<k>/; out_v11_alex/ y out_corrida1/ para las finales): con todo enlazado, la
#                   mezcla da el CSV enviado byte a byte. Lo que no esté se calcula igual. Por omisión 0 (desde cero).
#   MIEMBROS=final_miembros.txt; KS="1 2 3 4 5"; SOLO="miembro ...": solo esas redes; PRUEBA="--limit 64 --epochs 1"
# Reanudable: lo que ya tiene su .npz no se rehace (si se corta a mitad de un guardado, borrar ese .npz).
# Las recetas son las de bt.sh, bt_dia*.sh, bt_valle.sh, bt_viento.sh, bt_memoria*.sh, bt_super.sh y mega*_cola.txt;
# esos scripts escriben fijo en out_bt/, así que aquí se llaman directo los mismos .py.
set -uo pipefail
shopt -s nullglob
cd "$(dirname "$0")"; B=$PWD
unset VAL_START VAL_END TRN_END TABSUF TODO TAU GUARDAR NAME DIA BENCH_OUT SESGO MAPA SIN_RANGO POOL NOMBRE TOP
REP=$(realpath -m "${REP:-out_final}"); BT=$REP/bt; FIN=$REP/final; KS=${KS:-1 2 3 4 5}; REUSA=${REUSA:-0}
LISTA=$(realpath "${MIEMBROS:-final_miembros.txt}")
# examen: VAL_START VAL_END TRN_END (bt.sh)
declare -A EX=([1]="2024050100 2024051600 2024041600" [2]="2024051600 2024060100 2024050100"
               [3]="2024060100 2024061600 2024051600" [4]="2024061600 9999 2024060100"
               [5]="2024041600 2024050100 2024040100")
FULL="--fine fis,ini --base mos --wmj 3"
RB="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs"
SR="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini,valle --base gfs --wmj 3 --day full --roll 24,72,168,336 --width 48 --epochs 35"
lineas() { grep -v -e '^\s*#' -e '^\s*$' -e '^REF=' "$LISTA" | sed "s|\$FULL|$FULL|g; s|\$RB|$RB|g; s|\$SR|$SR|g"; }
V16="unet_nodoy_s0 unet_full_s0 st_full_e2 fu_dil_s0 res_full_s0 fu_tau60_s0 analog eof mos_h_t60 ext_linc_gf3 res_bgfs_s0 res_bgfs_t60_s0 res_bgfs_vw_s0 res_bgfs_dayf_s0 res_bgfs_vw_dayf_s0 st_full_dayf_s0 "
[ "$(lineas | awk 'NR <= 16 {printf "%s ", $1}')" = "$V16" ] || { echo "las 16 primeras líneas de $LISTA deben ser la base de arma_v17.py"; exit 1; }
mkdir -p $FIN/logs; for k in $KS; do mkdir -p $BT/$k/logs; done

toma() {   # toma ARCHIVO: 0 si ya está; con REUSA=1, si falta lo enlaza desde los originales (si existe allí)
    local f=$1 o= b c; [ -e "$f" ] && return 0; [ "$REUSA" = 1 ] || return 1
    case $f in
        $BT/*) o=$B/out_bt/$(basename "$(dirname "$f")")/$(basename "$f");;
        *) b=$(basename "$f"); c=${b/#unet_nodoy_s0/unet_nodoy}   # los originales guardan unet_nodoy sin semilla
           for o in $B/out_v11_alex/$b $B/out_corrida1/$b $B/out_corrida1/$c; do [ -e "$o" ] && break; done;;
    esac
    [ -e "$o" ] && ln -s "$(readlink -f "$o")" "$f"
}
corre() {   # corre SALIDA LOG comando...: salta si SALIDA ya está (o se toma); falla si el comando no la deja
    local out=$1 log=$2; shift 2
    toma "$out" && return 0
    "$@" > "$log" 2>&1 < /dev/null
    [ -f "$out" ] || { echo "  FALLÓ $(basename "$out") (ver $log)"; return 1; }
}
corridas() {   # miembro -> "nombre semillas" de cada entrenamiento (vacío si no es una red)
    local X=${1%_*}
    case $1 in
        *_e2) echo "$X 0,1";;
        *_e3|*_e5|*_e8) echo "$X 0"; echo "${X}_x 1,2"; [[ $1 == *_e[58] ]] && echo "${X}_y 3,4"; [[ $1 == *_e8 ]] && echo "${X}_z 5,6,7";;
        *_s[0-9]*) echo "$X ${1##*_s}";;
    esac
    return 0
}
promedia() {   # SALIDA ENTRADA...: promedio simple de val y test (como mega3.sh y arma_v35.sh), en ese orden
    python - "$@" <<'EOF'
import sys, numpy as np
zs = [np.load(f) for f in sys.argv[2:]]
np.savez_compressed(sys.argv[1], **{k: np.mean([z[k] for z in zs], 0) for k in ('val', 'test')})
EOF
}

tablas() {
    local k D G o
    for k in $KS; do   # tablas() de bt.sh + valle.py de bt_valle.sh
        read VS VE TE <<< "${EX[$k]}"; D=$BT/$k; G=_g${TE:4:4}
        if [ "$REUSA" = 1 ]; then for o in $B/out_bt/$k/tab_*.npy; do toma $D/$(basename $o); done; fi
        [ -f $D/tab_valle_te.npy ] && continue
        find $D -maxdepth 1 -type l -name 'tab_*' -delete   # nunca escribir a través de un enlace a los originales
        ( export VAL_START=$VS VAL_END=$VE BENCH_OUT=$D
          python tablas.py && TRN_END=$TE python tablas.py && TAU=60 TRN_END=$TE python tablas.py &&
          TRN_END=$TE python tab_gfs.py && cp $D/tab_gfs${G}_tr.npy $D/tab_gfs_tr.npy && cp $D/tab_gfs${G}_te.npy $D/tab_gfs_te.npy &&
          TRN_END=$TE python valle.py ) > $D/logs/tablas.log 2>&1 < /dev/null || { echo "FALLÓ tablas del examen $k (ver $D/logs/tablas.log)"; return 1; }
        echo "$(date +%T) examen $k: tablas"
    done
    if [ "$REUSA" = 1 ]; then
        for o in $B/out_corrida1/tab_*.npy $B/out_v11_alex/tab_*.npy $B/out_v11_alex/mos_h_t60_g0601_npz.npz; do toma $FIN/$(basename $o); done
    fi
    [ -f $FIN/tab_valle_te.npy ] && [ -e $FIN/mos_h_t60_g0601_npz.npz ] && return 0
    find $FIN -maxdepth 1 -type l \( -name 'tab_*' -o -name 'mos_h_*' \) -delete
    ( export BENCH_OUT=$FIN   # tablas() de reproducir_v10a.sh (normal, _g0601 y _todo), mos_h_t60 con hueco y valle de finales_super.sh
      bash reproducir_v10a.sh tablas && TRN_END=2024060100 python maestro.py mos_h_t60_g0601_npz mos_h_t60_g0601 &&
      VAL_START=9999 python valle.py ) > $FIN/logs/tablas.log 2>&1 < /dev/null || { echo "FALLÓ tablas finales (ver $FIN/logs/tablas.log)"; return 1; }
    echo "$(date +%T) tablas finales"
}

redes() {
    local m opc n s x k D G f=0 S
    while read -r m opc; do
        [ -z "$opc" ] && continue
        [ -n "${SOLO:-}" ] && [[ " $SOLO " != *" $m "* ]] && continue
        while read -r n s; do
            for k in $KS; do
                read VS VE TE <<< "${EX[$k]}"; D=$BT/$k; G=_g${TE:4:4}
                for x in ${s//,/ }; do toma $D/${n}_s$x$G.npz; done   # con REUSA, cada semilla de la corrida
                corre $D/${n}_s${s##*,}$G.npz $D/logs/$n.log env VAL_START=$VS VAL_END=$VE BENCH_OUT=$D TRN_END=$TE TABSUF=$G \
                    python train_nn_k.py --name $n --seeds $s $opc ${PRUEBA:-} || f=1
            done
            for x in ${s//,/ }; do toma $FIN/${n}_s${x}_todo.npz; done
            corre $FIN/${n}_s${s##*,}_todo.npz $FIN/logs/${n}_todo.log env BENCH_OUT=$FIN TABSUF=_todo \
                python train_nn_k.py --name ${n}_todo --todo --seeds $s $opc ${PRUEBA:-} || f=1
        done < <(corridas $m)
        if [[ $m == *_e[358] ]]; then   # el promedio de sus semillas = un miembro, en cada examen y en la _todo
            S=$(corridas $m | while read -r n s; do for s in ${s//,/ }; do printf '%s_s%s ' $n $s; done; done)
            for k in $KS; do
                read VS VE TE <<< "${EX[$k]}"; D=$BT/$k; G=_g${TE:4:4}
                toma $D/$m$G.npz || promedia $D/$m$G.npz $(printf "$D/%s$G.npz " $S) || f=1
            done
            toma $FIN/${m}_todo.npz || promedia $FIN/${m}_todo.npz $(printf "$FIN/%s_todo.npz " $S) || f=1
        fi
        echo "$(date +%T) $m listo $(grep -h 'score=' $BT/*/logs/${m%_*}.log < /dev/null 2>/dev/null | awk '{printf "%s ", $2}')"
    done < <(lineas)
    return $f
}

estadisticos() {
    local k D G E t f=0
    for k in $KS; do   # estad() de bt.sh y la ridge gfd de bt_viento.sh
        read VS VE TE <<< "${EX[$k]}"; D=$BT/$k; G=_g${TE:4:4}; E="env VAL_START=$VS VAL_END=$VE BENCH_OUT=$D TRN_END=$TE"
        corre $D/analog$G.npz $D/logs/analog.log $E python analogos.py st_full_s0$G || f=1   # su informe final puede fallar: ya guardó
        corre $D/eof$G.npz $D/logs/eof.log $E python micro_estad.py --model eof || f=1
        for t in gf3 gfd; do corre $D/ext_linc_$t.npz $D/logs/linc_$t.log $E TODO=0 GUARDAR=1 python ext/ext_f_linc_todo.py $t || f=1; done
        echo "$(date +%T) examen $k: estadísticos"
    done
    E="env BENCH_OUT=$FIN"   # versiones finales, como reproducir_v10a.sh y §18 del plan
    corre $FIN/analog_todo.npz $FIN/logs/analog_todo.log $E TODO=1 python analogos.py st_full_e2 || f=1
    corre $FIN/eof_todo.npz $FIN/logs/eof_todo.log $E TODO=1 python micro_estad.py --model eof || f=1
    for t in gf3 gfd; do
        corre $FIN/ext_linc_$t.npz $FIN/logs/linc_$t.log $E TODO=0 GUARDAR=1 python ext/ext_f_linc_todo.py $t || f=1
        corre $FIN/ext_linc_${t}_todo.npz $FIN/logs/linc_${t}_todo.log $E TODO=1 python ext/ext_f_linc_todo.py $t || f=1
    done
    echo "$(date +%T) estadísticos finales"; return $f
}

modelos() {   # redes en GPU y estadísticos en CPU a la vez
    estadisticos > $REP/estadisticos.txt 2>&1 & local p=$! r=0
    redes || r=1
    wait $p || r=1; cat $REP/estadisticos.txt; return $r
}

mezcla() {
    local m b g v s S=${BENCH_SUBMITS:-$B/submits} REF; REF=$(sed -n 's/^REF=//p' "$LISTA")
    # Banco (ext/fus.py) carga también la versión normal y la _g0601 de cada miembro. Solo dan la val que se imprime (el
    # test sale de las _todo y los pesos del jurado de los exámenes): si faltan, se enlazan las del examen 4 (mismo corte
    # que la _g0601), como en finales_super.sh.
    for m in $(lineas | awk '{print $1}'); do
        b=${m/#unet_nodoy_s0/unet_nodoy}   # Banco la llama sin semilla
        case $m in mos_h_t60|st_full_e2) continue;; ext_linc_*) g=$BT/4/$m.npz;; *) g=$BT/4/${m}_g0601.npz;; esac
        for v in "" _g0601; do toma $FIN/$b$v.npz || ln -s $g $FIN/$b$v.npz; done
    done
    toma $FIN/unet_nodoy_todo.npz || ln -s unet_nodoy_s0_todo.npz $FIN/unet_nodoy_todo.npz
    for v in "" _g0601 _todo; do   # st_full_e2 = promedio de las semillas 0 y 1 (como reproducir_v10a.sh)
        toma $FIN/st_full_e2$v.npz && continue
        [ $v = _todo ] || for s in 0 1; do toma $FIN/st_full_s$s$v.npz || ln -s $BT/4/st_full_s${s}_g0601.npz $FIN/st_full_s$s$v.npz; done
        env BENCH_OUT=$FIN python maestro.py st_full_e2$v st_full_s0$v st_full_s1$v || return 1
    done
    env BENCH_OUT=$FIN BENCH_BT=$BT POOL="1 2 3 4 5" NOMBRE=p0_final python arma_v17.py $(lineas | awk 'NR > 16 {print $1}') &&
    env BENCH_OUT=$FIN python post_p14.py p0_final p0_final_p14 0.9 1.08 1.03 &&
    env BENCH_OUT=$FIN SESGO="0.5,-0.044,-0.04,-0.04" MAPA=$B/correccion_mapa.npy python envio.py p0_final_p14 tigers_final || return 1
    local R=$B/submits/$REF.csv; [ -f $R ] || R=$R.zip
    [ -f $R ] || { echo "(sin submits/$REF.csv: no se compara)"; return 0; }
    python - $S/tigers_final.csv $R <<'EOF'
import hashlib, sys, numpy as np, pandas as pd
from common import C_TEST, VARS
f, r = sys.argv[1:]
if r.endswith('.csv') and hashlib.sha256(open(f, 'rb').read()).digest() == hashlib.sha256(open(r, 'rb').read()).digest():
    print(f'tigers_final.csv es IDÉNTICO byte a byte a {r.split("/")[-1]}'); raise SystemExit
a, b = pd.read_csv(f), pd.read_csv(r)
assert (a['id'] == b['id']).all(), 'ids distintos'
dif = a[VARS].values - b[VARS].values; e = np.sqrt((dif ** 2).mean(0))
print(f'tigers_final vs {r.split("/")[-1]}: RMSE (RH, T, U, V) =', e.round(4).tolist(), '| máx |dif| =', np.abs(dif).max(0).round(3).tolist())
print(f'sus scores no pueden diferir en más de {(e / C_TEST).mean():.5f} (desigualdad triangular, por variable)')
EOF
}

for etapa in ${*:-tablas modelos mezcla}; do
    echo "$(date +%T) == $etapa ($REP$([ "$REUSA" = 1 ] && echo ', reutiliza lo ya entrenado'))"; $etapa || { echo "$(date +%T) FALLÓ la etapa $etapa"; exit 1; }
done
echo "$(date +%T) LISTO"
