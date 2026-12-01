#!/bin/bash
# En la GPU, tras setup.sh:   cd tigers_gpu/bench && nohup bash gpu/run_gpu.sh > ../cola.log 2>&1 &
# Cola priorizada (lo que más vale en el LB va primero; si la instancia se cae, lo hecho ya está en out/):
#   1. P0: receta full con --todo (hasta el 30-jun)                    -> kfull_s<k>_todo
#   2. Receta full sin --todo (val honesta, para pesos de la mezcla)   -> kfull_s<k>
#   3. U-Net y ResUNet de la receta full, val y P0                     -> kunet_s<k>[_todo], kres_s<k>[_todo]
# Al final (y tras cada trabajo) arma ../traer.tar con los .npz, results.jsonl, logs y sha256.
# Variables: SEEDS (def. 0-15 Starter), USEEDS (def. 0-7 U-Net/ResUNet), PAR (trabajos a la vez en la GPU, def. 2),
#            SOLO="1 2" (fases a correr, def. "1 2 3"). SOLO=5: ensamble ancho tras barrido.sh, las TOP (def. 10) mejores
#            configuraciones x ESEEDS (def. 0-7) semillas, honesta y _todo -> kbz<NNN>_s<k>[_todo]. PAR se ajusta solo (gpu/cola.sh).
set -u
cd "$(dirname "$0")/.."             # -> tigers_gpu/bench
R=$(cd .. && pwd)
. $R/venv/bin/activate
export BENCH_DATA=$R/data BENCH_OUT=$PWD/out NTHREADS=2
SEEDS=${SEEDS:-0-15}; USEEDS=${USEEDS:-0-7}; PAR=${PAR:-2}; SOLO=${SOLO:-1 2 3}
FULL="--fine fis,ini --base mos --wmj 3"
mkdir -p logs

traer() {   # paquete de vuelta: solo lo producido aquí (sin tablas ni data)
    (cd out && ls k*_s*.npz results.jsonl 2>/dev/null | xargs -r sha256sum > ../logs/sha256_out.txt)
    tar -cf $R/traer.tar.$BASHPID out/k*_s*.npz out/results.jsonl logs ../cola.log 2>/dev/null; mv $R/traer.tar.$BASHPID $R/traer.tar
}

job() {   # job <nombre> <flags...>; con bf16+compile, y si falla, se repite sin compile (no perder horas pagadas)
    local n=$1; shift
    local env=(); [[ $n == *_todo ]] && env=(TABSUF=_todo)
    echo "$(date +%T) inicio $n $*"
    if ! env "${env[@]}" python train_nn_k.py --name $n --bf16 --compile "$@" > logs/$n.log 2>&1; then
        echo "$(date +%T) $n falló con --compile; reintento sin compile"; mv logs/$n.log logs/$n.fallo.log
        env "${env[@]}" python train_nn_k.py --name $n --bf16 "$@" > logs/$n.log 2>&1 || echo "$(date +%T) $n FALLÓ (ver logs/$n.log)"
    fi
    echo "$(date +%T) fin $n: $(tail -1 logs/$n.log)"; traer
}

. gpu/cola.sh

nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
[[ " $SOLO " == *" 1 "* ]] && lanzar kfull_todo --todo $FULL --seeds $SEEDS
[[ " $SOLO " == *" 2 "* ]] && lanzar kfull $FULL --seeds $SEEDS
if [[ " $SOLO " == *" 3 "* ]]; then
    lanzar kunet_todo --todo --arch unet --nodoy $FULL --seeds $USEEDS
    lanzar kunet --arch unet --nodoy $FULL --seeds $USEEDS
    lanzar kres_todo --todo --arch resunet --nodoy --drop 0.1 --wd 0.05 $FULL --seeds $USEEDS
    lanzar kres --arch resunet --nodoy --drop 0.1 --wd 0.05 $FULL --seeds $USEEDS
fi
if [[ " $SOLO " == *" 5 "* ]]; then   # 24 §10.5 fase 5; bz000 ya es kfull y no se repite
    TOPS=$(python gpu/resumen_barrido.py --top ${TOP:-10})
    echo "$(date +%T) fase 5 con: ${TOPS:-NINGUNA (¿corrió barrido.sh?)}"
    for id in $TOPS; do
        fl=$(sed -n "$((10#${id#bz} + 1))p" logs/barrido_configs.txt)
        lanzar k${id}_todo --todo $fl --seeds ${ESEEDS:-0-7}
        lanzar k$id $fl --seeds ${ESEEDS:-0-7}
    done
fi
wait; traer
echo "$(date +%T) COLA TERMINADA. Traer: $R/traer.tar"; ls -lh $R/traer.tar
