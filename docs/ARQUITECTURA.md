# Arquitectura

```text
Open-Meteo (GFS 0,25°) ──► app/bajar_gfs.py ──► app/pronosticar.py ──► app/reglas.py ──► app/api.py ──► api/v1/*.json ──► app/web/ (Vercel)
                              caché npz          modelo v10a (CPU)       regla ΔT/viento      contrato v1     estáticos       Preact + Vite
```

| Capa | Carpeta | Dueño | Qué hace |
|---|---|---|---|
| Motor | `app/` | agente A | baja el GFS, corre el modelo de 9 miembros (pesos en `models/`, SHA-256 verificado), aplica la regla y publica la API |
| Contrato | `app/contrato/` | agente A | JSON Schema 2020-12 + OpenAPI 3.1 + ejemplos; la única frontera entre motor y web |
| Web | `app/web/` | agente B | lee solo `api/v1` (o `app/contrato/ejemplos` en pruebas) |
| Pruebas | `app/tests/`, `app/pruebas/api/` | A | pytest (contrato, regla, corrida real) y Bruno (API servida) |
| Infra | `app/infra/`, `.github/` | A | imagen Podman = entorno de CI; cron 4×/día con atestación |

Decisiones: `docs/adr/`. Cómo correr: `docs/COMO_CORRER.md`.
