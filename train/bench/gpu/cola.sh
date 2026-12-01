# Lanzador compartido de las colas en la GPU (run_gpu.sh, barrido.sh). Uso: '. gpu/cola.sh', definir job() y llamar
# 'lanzar <args de job>'; al final, 'wait'. PAR es el punto de partida. Con PAR_AUTO=1 (def.) se ajusta solo (28 §3.2):
#   sube 1 (hasta PAR_MAX, def. 6) si desde el último lanzamiento la GPU promedió SM < 85 % y la VRAM nunca pasó el 80 %
#   (ventana de PAR_VENTANA muestras cada PAR_TIC s, def. 10 x 30 s = 5 min, para no medir la compilación);
#   baja 1 (hasta 1) si un trabajo tardó más de 1.5 veces la mediana de los anteriores de esta cola.
#   Tras cada cambio espera PAR_PAUSA s (def. 300) antes del siguiente.
# shortcut: en el barrido la mediana mezcla configuraciones de tamaño distinto; si PAR oscila, fijar PAR_AUTO=0 y PAR a mano.
PAR=${PAR:-2}; PAR_MAX=${PAR_MAX:-6}; PAR_AUTO=${PAR_AUTO:-1}
PAR_TIC=${PAR_TIC:-30}; PAR_VENTANA=${PAR_VENTANA:-10}; PAR_PAUSA=${PAR_PAUSA:-300}
_DUR=$(mktemp); _NDUR=0; _ULT=$SECONDS; _SM=(); _VR=()

_muestra() {   # una lectura de nvidia-smi: SM % y VRAM % de la GPU 0; sin nvidia-smi no mide (y PAR no sube)
    local l; l=$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null |
        awk -F', *' 'NR==1 && $3 > 0 {print int($1), int(100 * $2 / $3)}')
    [[ $l =~ ^[0-9]+\ [0-9]+$ ]] || return 0
    _SM+=(${l% *}); _VR+=(${l#* })
}

_ajusta() {
    [[ $PAR_AUTO == 1 ]] || return 0
    local n x sm=0 vr=0 ult med
    n=$(wc -l < $_DUR)
    if (( n > _NDUR )); then   # terminó al menos un trabajo desde la última vez: ¿tardó demasiado?
        _NDUR=$n
        if (( n >= 3 && PAR > 1 && SECONDS - _ULT >= PAR_PAUSA )); then
            ult=$(tail -1 $_DUR); med=$(head -n -1 $_DUR | sort -n | awk '{a[NR] = $1} END {print a[int((NR + 1) / 2)]}')
            if (( 2 * ult > 3 * med )); then
                PAR=$((PAR - 1)); _ULT=$SECONDS
                echo "$(date +%T) PAR baja a $PAR (un trabajo tardó ${ult}s; mediana ${med}s)"; return 0
            fi
        fi
    fi
    (( ${#_SM[@]} >= PAR_VENTANA && PAR < PAR_MAX && SECONDS - _ULT >= PAR_PAUSA )) || return 0
    for x in "${_SM[@]}"; do sm=$((sm + x)); done; sm=$((sm / ${#_SM[@]}))
    for x in "${_VR[@]}"; do (( x > vr )) && vr=$x; done
    if (( sm < 85 && vr < 80 )); then
        PAR=$((PAR + 1)); _ULT=$SECONDS
        echo "$(date +%T) PAR sube a $PAR (SM medio ${sm} %, VRAM máx ${vr} %)"
    fi
}

lanzar() {
    while (( $(jobs -rp | wc -l) >= PAR )); do sleep $PAR_TIC; _muestra; _ajusta; done
    _SM=(); _VR=()   # la ventana de medición empieza con cada lanzamiento
    { local t0=$SECONDS; job "$@"; echo $((SECONDS - t0)) >> $_DUR; } &
}
