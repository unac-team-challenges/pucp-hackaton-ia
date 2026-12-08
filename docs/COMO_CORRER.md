# Cómo correr

```bash
make instalar                       # venv .venv con torch CPU, pytest, jsonschema
make demo PY=.venv/bin/python       # sin internet: GFS de ejemplo -> api/v1 en app/salidas/api
make live PY=.venv/bin/python       # GFS de hoy (Open-Meteo)
make test PY=.venv/bin/python       # pytest: esquema, ejemplos, corrida real (20 pruebas)
make bruno PY=.venv/bin/python      # Bruno contra api/v1 servida en 127.0.0.1:8765
make imagen && make contenedor      # motor dentro de Podman (como CI)
make web-contenedor                 # E2E de la web dentro de Podman (imagen oficial de Playwright)
make ejemplos PY=.venv/bin/python   # rehace app/contrato/ejemplos
```

Requisito: `data/static.npz` de Kaggle (competencia hackathon-ia-pucp-2026). Para CI: `base64 -w0 data/static.npz` como secreto `STATIC_NPZ_B64`.
