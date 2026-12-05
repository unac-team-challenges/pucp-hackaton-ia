#!/bin/bash
# ¿Menos épocas en TODAS las redes de la v10a? Reentrena las 6 redes (normal y _g0601) con --epochs $EP en out_e$EP/
# (los demás miembros se enlazan desde $BASE) y arma la mezcla para comparar su val con la de 25 épocas.
# Uso: cd train/bench && EP=10 [BASE=out_corrida1] bash probar_epocas.sh
set -euo pipefail
cd "$(dirname "$0")"
EP=${EP:-10}; BASE=$(realpath ${BASE:-out_corrida1}); D=$PWD/out_e$EP
mkdir -p $D/logs
REDES='^(unet_nodoy|unet_full_s0|st_full_|fu_dil_s0|res_full_s0|fu_tau60_s0|res_bgfs)'
for f in $BASE/*.np[yz]; do b=$(basename $f); [[ $b =~ $REDES || -e $D/$b ]] || ln -s $f $D/$b; done
# las _todo de las redes no se necesitan para medir: se enlazan las de 25 épocas para que la mezcla cargue
for f in $BASE/*_todo.npz; do b=$(basename $f); [[ $b =~ $REDES && ! -e $D/$b ]] && ln -s $f $D/$b; done
export BENCH_OUT=$D
G="TRN_END=2024060100 TABSUF=_g0601"; FULL="--fine fis,ini --base mos --wmj 3"
red() { local n=$1 s=$2; shift 2
  python train_nn_k.py --name $n --seeds $s --epochs $EP "$@" > $D/logs/$n.log 2>&1
  env $G python train_nn_k.py --name $n --seeds $s --epochs $EP "$@" > $D/logs/${n}_g0601.log 2>&1
  echo "  $n: $(grep -h 'score=' $D/logs/$n.log $D/logs/${n}_g0601.log | cut -c1-45 | tr '\n' ' ')"; }
red unet_nodoy 0 --arch unet --nodoy
red unet_full  0 --arch unet --nodoy $FULL
red st_full    0,1 $FULL
red fu_dil     0 --dil $FULL
red res_full   0 --arch resunet --nodoy --drop 0.1 --wd 0.05 $FULL
red fu_tau60   0 --fine fis,ini --base mos --tau 60
red res_bgfs   0 --arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3
for v in "" _g0601; do mv $D/unet_nodoy_s0$v.npz $D/unet_nodoy$v.npz; done
python maestro.py st_full_e2 st_full_s0 st_full_s1 > /dev/null
env $G python maestro.py st_full_e2_g0601 st_full_s0_g0601 st_full_s1_g0601 > /dev/null
python ext/arma_v10a.py res_bgfs_s0 2>&1 | grep val
