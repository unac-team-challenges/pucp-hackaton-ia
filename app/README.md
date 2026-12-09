# app/: el producto Alli («¿A qué hora fumigo hoy?»)

Página para productores de papa de los callejones de Huaylas y Conchucos. Dice a qué hora del día el aire deja fumigar
en cada uno de los 10 pueblos y en cualquier cuadro de 3 km de la región, para los próximos 3 días. Usa los pesos del
modelo que están en `../models/` (los del envío de Kaggle v10a), alimentados con el GFS de Open-Meteo.

La regla viene de las guías de aplicación: diferencia entre temperatura seca y de bulbo húmedo (ΔT) de 2 a 8 °C y
viento de 3 a 15 km/h. Fuera de eso, la gota se evapora, se queda flotando o el viento la lleva a otra parcela.

## Cómo correrlo

Desde la raíz del repositorio, con `data/static.npz` de la competencia descargado:

```bash
make instalar                    # entorno .venv con torch para CPU
make demo PY=.venv/bin/python    # sin internet: GFS de ejemplo -> modelo -> regla -> app/salidas/api/v1
make test PY=.venv/bin/python    # pruebas del contrato, la regla y una corrida real del motor
```

`make live` hace lo mismo con el GFS de hoy. Después, la web:

```bash
cd app/web
pnpm install
pnpm api:local                   # copia app/salidas/api/v1 a la web
pnpm build && pnpm preview       # abre http://localhost:4173
```

Sin Node, `app/pagina_simple/index.html` muestra lo esencial abriéndola directo en el navegador después de `make demo`.

## Qué hay en cada carpeta

| Ruta | Qué es |
|---|---|
| `gfs_forecast.py`, `ejemplo_producto.py` | Lo que trae la plantilla del evento, sin cambios. |
| `bajar_gfs.py` | Descarga el GFS de hoy (72 h) con caché. |
| `pronosticar.py` | GFS 27 km -> 3 km con los pesos de `models/` (verifica sus SHA-256 antes). |
| `reglas.py` | Aplica la regla de fumigación por hora y por pueblo. |
| `api.py` | Publica la API estática `salidas/api/v1/*.json`, la única entrada de la web. |
| `ayer.py` | Compara el día anterior con el METAR del aeropuerto de Anta (SPHZ). |
| `contrato/` | Esquema JSON y OpenAPI de la API, con ejemplos que usan las pruebas de la web. |
| `web/` | La página (Vite + Preact, funciona sin señal como PWA). Ver `web/LEEME.md`. |
| `pagina_simple/` | Versión mínima en un solo HTML. |
| `tests/`, `test_producto.py` | Pruebas con pytest. |
| `pruebas/api/` | Pruebas de la API servida, con Bruno. |
| `infra/` | Imagen de Podman, el mismo entorno que usa CI. |
| `datos_demo/` | Un GFS guardado para correr la demo sin internet. |
| `salidas/` | Lo que genera el motor (no se sube, salvo `confianza.json`). |
| `validacion/` | Comparación del modelo y del GFS contra 5 estaciones reales. |

Más detalle en `../docs/ARQUITECTURA.md` y `../docs/COMO_CORRER.md`.
