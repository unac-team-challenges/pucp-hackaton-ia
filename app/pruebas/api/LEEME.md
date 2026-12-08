# Pruebas de la API estática con Bruno

Colección en texto plano (se abre también en la app de escritorio de Bruno). Corre contra `app/salidas/api` servida en local.

```bash
make demo PY=.venv/bin/python   # genera app/salidas/api/v1
make bruno                      # sirve en 127.0.0.1:8765 y corre la colección (@usebruno/cli 4.4.0)
```

Reporte JUnit: `app/pruebas/api/resultados.xml` (no se sube).
