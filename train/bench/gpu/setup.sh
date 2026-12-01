#!/bin/bash
# En la GPU, una sola vez, desde la carpeta donde quedó tigers_gpu.tar:   bash tigers_gpu/bench/gpu/setup.sh
# (o primero: tar -xf tigers_gpu.tar). Crea el venv, instala torch con CUDA, verifica la copia y la GPU, y hace
# una prueba de humo: equivalencia agrupada == sueltas en CUDA y 1 época de K=8 con bf16 + compile (mide s/época).
set -euo pipefail
cd "$(dirname "$0")/../.."           # -> tigers_gpu/
R=$PWD
echo "== 1. Copia íntegra"; sha256sum -c --quiet sha256.txt && echo "sha256 OK"

echo "== 2. GPU y driver"; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
nvidia-smi | grep -o 'CUDA Version: [0-9.]*'

echo "== 3. venv"
python3 -m venv $R/venv
. $R/venv/bin/activate
pip install -q --upgrade pip
# Las ruedas de torch en PyPI para Linux traen CUDA incluido; el driver del host debe ser igual o más nuevo
# (ver 'CUDA Version' arriba). Si torch.cuda.is_available() sale False: pip install torch --index-url
# https://download.pytorch.org/whl/cu126 (o la cuXYZ <= a la del driver).
pip install -q "torch==2.15.*" "numpy==2.5.*" "pandas==3.1.*"
python -c "import torch, numpy, pandas; print('torch', torch.__version__, 'cuda', torch.version.cuda, 'disponible', torch.cuda.is_available(), torch.cuda.get_device_name(0)); print('numpy', numpy.__version__, 'pandas', pandas.__version__)"

echo "== 4. Humo"
export BENCH_DATA=$R/data BENCH_OUT=$R/humo NTHREADS=2
mkdir -p $BENCH_OUT; ln -sf $R/bench/out/tab_*.npy $BENCH_OUT/
cd $R/bench
python train_nn_k.py --name humo --seeds 0,1,2 --check --fine fis,ini --base mos --wmj 3
python train_nn_k.py --name humo --seeds 0,1,2 --check --arch resunet --nodoy --drop 0.1 --fine fis,ini --base mos
SECONDS=0
python train_nn_k.py --name humo --seeds 0-7 --epochs 1 --bf16 --compile --fine fis,ini --base mos --wmj 3 | tail -3
echo "humo K=8, 1 época con compilación incluida: ${SECONDS}s"
nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv
echo "LISTO. Siguiente: cd $R/bench && nohup bash gpu/run_gpu.sh > ../cola.log 2>&1 &"
