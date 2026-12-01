#!/bin/bash
# Fase 4 (24 §10.5): barrido de hiperparámetros de la receta full en la GPU. Tras run_gpu.sh, o en paralelo con PAR.
#   cd tigers_gpu/bench && nohup bash gpu/barrido.sh > ../barrido.log 2>&1 &
# Cada configuración bz<NNN> se entrena 2 veces con SEEDS semillas agrupadas: sin hueco (val 16-30 jun) y con hueco de
# 15 días (TRN_END=2024060100 -> nombres *_g0601). bz000 = receta full tal cual (referencia).
# Ranking: python gpu/resumen_barrido.py  (gana solo lo que mejora la media de semillas en los dos cortes).
# Variables: N (configuraciones, def. 100), SEEDS (def. 0-3), PAR (trabajos a la vez al inicio, def. 3; se ajusta solo: gpu/cola.sh), DESDE (def. 0, para retomar).
set -u
cd "$(dirname "$0")/.."
R=$(cd .. && pwd)
. $R/venv/bin/activate
export BENCH_DATA=$R/data BENCH_OUT=$PWD/out NTHREADS=2
N=${N:-100}; SEEDS=${SEEDS:-0-3}; PAR=${PAR:-3}; DESDE=${DESDE:-0}
mkdir -p logs
python - "$N" > logs/barrido_configs.txt <<'PY'
import sys, random
r = random.Random(2026); N = int(sys.argv[1]); seen = set(); out = ['--fine fis,ini --base mos --wmj 3']
space = dict(arch=['starter', 'starter', 'unet', 'resunet'], swidth=[64, 96, 128], width=[32, 48, 64], epochs=[20, 25, 30],
             lr=['1e-3', '2e-3', '3e-3'], wd=['1e-4', '1e-2', '5e-2'], drop=['0', '0.1', '0.2'],
             peso=['--wmj 3', '--wmj 5', '--tau 60', '--tau 30'], dil=['', '--dil'])
while len(out) < N:
    c = {k: r.choice(v) for k, v in space.items()}
    f = f"--fine fis,ini --base mos {c['peso']} --arch {c['arch']} --epochs {c['epochs']} --lr {c['lr']} --wd {c['wd']} --drop {c['drop']}"
    f += f" --swidth {c['swidth']} {c['dil']}" if c['arch'] == 'starter' else f" --width {c['width']} --nodoy"
    if f not in seen: seen.add(f); out.append(' '.join(f.split()))
print('\n'.join(out))
PY
traer() { tar -cf $R/traer_bz.tar.$BASHPID out/bz*.npz out/results.jsonl logs 2>/dev/null; mv $R/traer_bz.tar.$BASHPID $R/traer_bz.tar; }
job() {   # job <nombre> <env...> -- <flags...>
    local n=$1; shift; local env=(); while [ "$1" != "--" ]; do env+=("$1"); shift; done; shift
    echo "$(date +%T) inicio $n $*"
    if ! env "${env[@]}" python train_nn_k.py --name $n --seeds $SEEDS --bf16 --compile "$@" > logs/$n.log 2>&1; then
        mv logs/$n.log logs/$n.fallo.log
        env "${env[@]}" python train_nn_k.py --name $n --seeds $SEEDS --bf16 "$@" > logs/$n.log 2>&1 || echo "$(date +%T) $n FALLÓ"
    fi
    echo "$(date +%T) fin $n: $(tail -1 logs/$n.log)"; traer
}
. gpu/cola.sh
i=0
while read -r flags; do
    id=$(printf 'bz%03d' $i)
    if (( i >= DESDE )); then
        lanzar $id -- $flags
        lanzar ${id}_g0601 TRN_END=2024060100 TABSUF=_g0601 -- $flags
    fi
    i=$((i+1))
done < logs/barrido_configs.txt
wait; traer; echo "$(date +%T) BARRIDO TERMINADO"; python gpu/resumen_barrido.py | tee logs/barrido_ranking.txt
