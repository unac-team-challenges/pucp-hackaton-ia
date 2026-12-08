# ADR 0002: contrato JSON Schema entre motor y web

- **Estado:** aceptada (8-dic-2026).
- **Contexto:** dos agentes trabajan en paralelo (motor y web) y no deben romperse entre sí.
- **Decisión:** `app/contrato/pronostico.schema.json` (2020-12) manda. pytest valida cada salida del motor; la web prueba con
  `app/contrato/ejemplos/` (7 estados del pronóstico). Campo nuevo = compatible; quitar o renombrar = `/api/v2`.
- **Consecuencias:** la web puede avanzar sin el modelo; los tipos TypeScript se pueden generar del esquema.
