# Producto "¿A qué hora fumigo hoy?" con los pesos de models/ (los del envío de Kaggle v10a).
# Necesita data/static.npz (Kaggle, pestaña Data). PY = intérprete con requirements.txt instalado.
PY ?= python3
GFS ?= app/datos_demo/gfs_demo.npz
export OMP_NUM_THREADS ?= 2

.PHONY: instalar demo live test

instalar:  ## venv solo del producto, torch para CPU
	$(PY) -m venv .venv && .venv/bin/pip install -r app/requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
	@echo "Luego: make demo PY=.venv/bin/python"

demo:  ## sin internet: caché GFS de ejemplo -> modelo -> regla de fumigación -> página
	cd models && sha256sum -c SHA256SUMS
	$(PY) app/pronosticar.py --gfs $(GFS)
	$(PY) app/reglas.py
	@echo "Página simple lista: file://$(CURDIR)/app/pagina_simple/index.html (la web completa: app/web)"

live:  ## GFS de hoy desde Open-Meteo (72 h), luego lo mismo que demo
	$(PY) app/bajar_gfs.py app/salidas/gfs_hoy.npz
	$(MAKE) demo GFS=app/salidas/gfs_hoy.npz

test:
	$(PY) app/test_producto.py
