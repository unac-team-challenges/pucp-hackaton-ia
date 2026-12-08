# Pruebas de la API estática con Bruno

1. `make demo PY=.venv/bin/python`
2. `python3 -m http.server 8765 -b 127.0.0.1 -d app/salidas/api`
3. En otra terminal: `cd pruebas/api && pnpm dlx @usebruno/cli@4.4.0 run --env local --reporter-junit resultados.xml`

Pendiente: target `make bruno` y ejecución en Podman/CI (A2).
