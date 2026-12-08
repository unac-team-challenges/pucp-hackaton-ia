# Producto "¿A qué hora fumigo hoy?" con los pesos de models/ (los del envío de Kaggle v10a).
# Necesita data/static.npz (Kaggle, pestaña Data). PY = intérprete con requirements.txt instalado.
PY ?= python3
GFS ?= app/datos_demo/gfs_demo.npz
export OMP_NUM_THREADS ?= 2

.PHONY: instalar demo live test ejemplos

instalar:  ## venv solo del producto, torch para CPU
	$(PY) -m venv .venv && .venv/bin/pip install -r app/requirements.txt -r app/requirements-dev.txt --extra-index-url https://download.pytorch.org/whl/cpu
	@echo "Luego: make demo PY=.venv/bin/python"

demo:  ## sin internet: caché GFS de ejemplo -> modelo -> regla de fumigación -> página
	cd models && sha256sum -c SHA256SUMS
	$(PY) app/pronosticar.py --gfs $(GFS)
	$(PY) app/reglas.py
	@echo "Página lista: file://$(CURDIR)/app/web/index.html"

live:  ## GFS de hoy desde Open-Meteo (72 h), luego lo mismo que demo
	$(PY) app/bajar_gfs.py app/salidas/gfs_hoy.npz
	$(MAKE) demo GFS=app/salidas/gfs_hoy.npz

test:  ## esquema, ejemplos del contrato, motor y API (pytest)
	$(PY) -m pytest

ejemplos:  ## regenera contrato/ejemplos desde la última corrida
	$(PY) contrato/generar_ejemplos.py app/salidas/api/v1
