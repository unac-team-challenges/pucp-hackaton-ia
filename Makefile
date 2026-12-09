# Producto Alli ("¿A qué hora fumigo hoy?") con los pesos de models/ (los del envío de Kaggle v10a).
# Necesita data/static.npz (Kaggle, pestaña Data). PY = intérprete con requirements.txt instalado.
PY ?= python3
GFS ?= app/datos_demo/gfs_demo.npz
export OMP_NUM_THREADS ?= 2

.PHONY: instalar demo live test ejemplos bruno imagen contenedor web-contenedor

instalar:  ## venv solo del producto, torch para CPU
	$(PY) -m venv .venv && .venv/bin/pip install -r app/requirements.txt -r app/requirements-dev.txt --extra-index-url https://download.pytorch.org/whl/cpu
	@echo "Luego: make demo PY=.venv/bin/python"

demo:  ## sin internet: caché GFS de ejemplo -> modelo -> regla de fumigación -> página
	cd models && sha256sum -c SHA256SUMS
	$(PY) app/pronosticar.py --gfs $(GFS)
	$(PY) app/reglas.py
	@echo "Página simple lista: file://$(CURDIR)/app/pagina_simple/index.html (la web completa: app/web)"

live:  ## GFS de hoy desde Open-Meteo (72 h), luego lo mismo que demo y api/v1/ayer.json (METAR de SPHZ)
	$(PY) app/bajar_gfs.py app/salidas/gfs_hoy.npz
	$(MAKE) demo GFS=app/salidas/gfs_hoy.npz
	$(PY) app/ayer.py app/salidas/pronostico.npz app/salidas/api/v1 || echo "::warning::ayer.json no se generó (el pronóstico sí)"

test:  ## esquema, ejemplos del contrato, motor y API (pytest)
	$(PY) -m pytest -c app/pytest.ini --rootdir app app/tests app/test_producto.py

ejemplos:  ## regenera app/contrato/ejemplos desde la última corrida
	$(PY) app/contrato/generar_ejemplos.py app/salidas/api/v1

bruno:  ## Bruno contra api/v1 servida en local (necesita make demo antes)
	@$(PY) -m http.server 8765 -b 127.0.0.1 -d app/salidas/api >/dev/null 2>&1 & pid=$$!; trap "kill $$pid 2>/dev/null" EXIT INT TERM; \
	for i in 1 2 3 4 5 6 7 8 9 10; do curl -sf -o /dev/null http://127.0.0.1:8765/v1/pronostico.json && break; sleep 0.5; done; \
	kill -0 $$pid 2>/dev/null || { echo "no arrancó el servidor en 8765 (¿puerto ocupado?)"; exit 1; }; \
	cd app/pruebas/api && pnpm dlx @usebruno/cli@4.4.0 run --env local --reporter-junit resultados.xml

IMAGEN ?= localhost/fumigo-motor:dev
imagen:  ## imagen Podman del motor (app/infra/Containerfile)
	podman build -f app/infra/Containerfile -t $(IMAGEN) --label proyecto=thetigers .

contenedor:  ## demo + pytest dentro del contenedor, igual que en CI
	podman run --rm --init --cpuset-cpus 0-1 --memory 3g --label proyecto=thetigers -v $(CURDIR)/data:/app/data:ro,Z $(IMAGEN)

PLAYWRIGHT ?= mcr.microsoft.com/playwright:v1.65.2-noble
web-contenedor:  ## E2E de la web (Playwright + axe) dentro de Podman, con la misma versión que app/web/package.json
	# node_modules y el store de pnpm van en volúmenes propios del contenedor: no tocan los del host ni entran al repo
	podman run --rm --init --cpuset-cpus 0-3 --memory 3g --ipc=host --label proyecto=thetigers -v $(CURDIR):/repo:Z \
	  -v /repo/app/web/node_modules -w /repo/app/web $(PLAYWRIGHT) \
	  bash -c "npm i -g -s pnpm@12.23.0 && pnpm install --frozen-lockfile --store-dir /tmp/pnpm-store && pnpm exec playwright test"
