# Contrato v1: la frontera entre el motor (`app/`) y la web (`app/web/`)

- `pronostico.schema.json`: JSON Schema 2020-12. Tipos en `$defs`: `pronostico`, `pueblo`, `dia`, `hora`, `grilla`, `validacion`, `ayer`.
- `openapi.json`: la API pública estática (`/api/v1/*.json`) que publica `app/api.py`.
- `ejemplos/`: fixtures reales para la web y las pruebas. El prefijo del nombre dice el tipo (`pronostico_*`, `pueblo_*`,
  `grilla_*`, `validacion_*`, `ayer_*`). **Hora de referencia: 2026-12-08T15:00:00Z (10:00 de Lima)**; las pruebas de la web deben fijar
  ese reloj. Estados: `normal`, `sin_ventana`, `todo_rojo`, `fuera_rango`, `viejo` (14 h), `muy_viejo` (34 h), `parcial`.
  `ayer_normal` (corrida real del 8-dic, ayer = 7-dic) y `ayer_sin_metar` (n = 0: no respondió el METAR).
  `ayer.json` puede faltar (404) si la corrida no trajo las horas de ayer.
- Regenerar los ejemplos: `make demo PY=.venv/bin/python && .venv/bin/python app/contrato/generar_ejemplos.py`.
- Cambios: un campo nuevo es compatible (la web ignora lo que no conoce). Quitar o renombrar uno es versión 2 (`/api/v2`).
- Comprobación: `make test` valida el esquema, los ejemplos y una corrida real del motor.
