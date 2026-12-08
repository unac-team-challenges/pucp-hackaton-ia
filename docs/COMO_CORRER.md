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

## Publicar en Vercel

La página y la API son archivos estáticos: no hace falta servidor (ni Render ni otro). El workflow `pronostico.yml` arma `api/v1` con el GFS del momento cuatro veces al día, la copia en `app/web/public/api/v1` y despliega en Vercel. Por eso `app/web/vercel.json` apaga los despliegues automáticos por Git: sin el workflow, la web saldría sin datos.

Una sola vez:

1. Crear y enlazar el proyecto desde `app/web` con `vercel link`. El Root Directory del proyecto queda vacío, porque el workflow corre la CLI dentro de `app/web`.
2. En GitHub, *Settings → Secrets and variables → Actions*:
   - secreto `STATIC_NPZ_B64`: `base64 -w0 data/static.npz`;
   - secretos `VERCEL_ORG_ID` y `VERCEL_PROJECT_ID`: los de `app/web/.vercel/project.json`;
   - secreto `VERCEL_TOKEN`: un token creado en vercel.com, *Account Settings → Tokens*;
   - variable `VERCEL_LISTO` = `1`.
3. Correr el workflow a mano la primera vez: `gh workflow run pronostico.yml`. Después corre solo a las 04:30, 10:30, 16:30 y 22:30 UTC.

Para publicar a mano desde la máquina: `make demo` (o `make live`), luego en `app/web` `pnpm api:local`, `vercel build --prod` y `vercel deploy --prebuilt --prod`.
