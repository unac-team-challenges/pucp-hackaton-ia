#!/bin/bash
# En la LAPTOP: arma el tar para la GPU con exactamente lo necesario. No sube nada a ningún lado.
#   bash gpu/empaquetar.sh            -> lista + tamaño, y crea ~/TheTigers/borrador/tigers_gpu.tar
#   bash gpu/empaquetar.sh --lista    -> solo lista y tamaño
# Contenido (dentro del tar, raíz tigers_gpu/):
#   bench/common.py, train_nn.py, train_nn_k.py, gpu/*.sh gpu/*.py   código (todo.sh, cola.sh, run_gpu.sh, barrido.sh, ...)
#   data/train.npz, test.npz, static.npz                       data oficial (sin sample_submission: no se usa al entrenar)
#   bench/out/tab_{fis,ini,mos,gfs}_{tr,te}.npy               tablas de la receta full y de --base gfs
#   bench/out/tab_{ini,mos}_todo_{tr,te}.npy                  tablas P0 (ajustadas hasta el 30-jun) para --todo
#   bench/out/tab_{ini,mos}_g0601_{tr,te}.npy                 tablas con hueco de 15 d (TRN_END=2024060100), para el barrido (fase 4)
set -euo pipefail
B=$(cd "$(dirname "$0")/.." && pwd)   # train/bench
DATA=${BENCH_DATA:-$B/../../data}
DEST=${DEST:-$B/../tigers_gpu.tar}
CODE=(common.py train_nn.py train_nn_k.py gpu/*.sh gpu/*.py)   # todo gpu/: antes faltaban barrido.sh y resumen_barrido.py
TABS=(); for t in fis ini mos gfs ini_todo mos_todo ini_g0601 mos_g0601; do TABS+=(out/tab_${t}_tr.npy out/tab_${t}_te.npy); done
DAT=(train.npz test.npz static.npz)

cd $B
for f in "${CODE[@]}" "${TABS[@]}"; do [ -f "$f" ] || { echo "FALTA $B/$f"; exit 1; }; done
for f in "${DAT[@]}"; do [ -f "$DATA/$f" ] || { echo "FALTA $DATA/$f"; exit 1; }; done
du -ch "${CODE[@]}" "${TABS[@]}" $(printf "$DATA/%s " "${DAT[@]}") | sed 's|^|  |'
[ "${1:-}" = --lista ] && exit 0

# sha256 para verificar la copia en la GPU (setup.sh lo comprueba)
(cd $B && sha256sum "${CODE[@]}" "${TABS[@]}" | sed 's|  |  bench/|'; cd $DATA && sha256sum "${DAT[@]}" | sed 's|  |  data/|') > /tmp/tigers_sha256.txt
nice -n 19 tar -cf "$DEST" --transform 's|^|tigers_gpu/bench/|' -C $B "${CODE[@]}" "${TABS[@]}"
nice -n 19 tar -rf "$DEST" --transform 's|^|tigers_gpu/data/|' -C $DATA "${DAT[@]}"
nice -n 19 tar -rf "$DEST" --transform 's|^.*|tigers_gpu/sha256.txt|' -C /tmp tigers_sha256.txt
rm /tmp/tigers_sha256.txt
ls -lh "$DEST"; sha256sum "$DEST"
