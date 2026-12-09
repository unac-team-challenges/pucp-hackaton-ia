# Alli · ¿A qué hora fumigo hoy?

*Alli* quiere decir «bueno» en el quechua de Áncash: lo que el productor espera oír antes de fumigar.

La hora para fumigar papa en el Callejón de Huaylas y Conchucos, calculada para cada ladera y no para un cuadro de
27 km. Un modelo de IA lleva el pronóstico global GFS (27 km) a 3 km, hora por hora. Con la temperatura, la humedad y
el viento a 3 km aplicamos la regla de fumigación y la página la dice en una frase: «Fumiga de 9:00 a 12:00».

- **Producto:** https://a-que-hora-fumigo.vercel.app (también corre en local, ver «Cómo correrlo»)
- **Video pitch:** [link de YouTube]
- **Reporte del producto:** [`REPORTE_PRODUCTO.md`](REPORTE_PRODUCTO.md)
- **Equipo TheTigers:** [Nombre 1], [Nombre 2], [Nombre 3], [Nombre 4]

Hackathon IA PUCP 2026 · downscaling GFS → WRF de humedad, temperatura y viento en la Cordillera Blanca.

## Para quién y qué hace

Para el productor de papa (o quien le fumiga) en 10 pueblos de Áncash: Huaraz, Carhuaz, Yungay, Caraz, Recuay, Chacas,
San Luis, Huari, Pomabamba y Piscobamba. Para cada uno, en los próximos 3 días:

- la ventana para fumigar (verde), con cuidado (ámbar) o no (rojo), con ΔT de 2 a 8 °C y viento de 3 a 15 km/h;
- lo que diría el pronóstico global sin ajustar, al lado;
- hacia dónde lleva el viento lo que se aplica;
- qué tanto acertó esa misma regla en la prueba: 9 de cada 10 horas en Carhuaz, frente a 3 de cada 10 del pronóstico
  global (val 16–30 jun 2024).

Y para quien no vive en el pueblo:

- **Tu chacra:** con la ubicación del teléfono o un toque en el mapa, la hora del cuadro de 3 km donde está la parcela,
  con el corte del terreno entre el pueblo y la chacra y en qué cambia la hora frente a la del pueblo;
- **mapa de 3 km** de la clase, la temperatura, el viento y la altura, también en relieve 3D;
- **un asistente** que responde preguntas escritas a su manera («¿puedo fumijar el jueves en yungai?») con las cifras
  del modelo, sin servidor y sin inventar: lo que no sabe, lo dice.

Funciona sin señal una vez abierta, se instala en el teléfono, se lee en voz alta y se imprime como afiche con QR.

## Cómo correrlo

Necesitas Python 3.12, `make` y el archivo `static.npz` de la competencia (Kaggle → pestaña Data).

```bash
git clone https://github.com/unac-team-challenges/pucp-hackaton-ia && cd pucp-hackaton-ia
cp ~/Descargas/static.npz data/            # o donde lo hayas bajado
make instalar                              # venv .venv con torch para CPU (~1 min)
make demo PY=.venv/bin/python              # sin internet: GFS de ejemplo → modelo → regla → página
```

`make demo` verifica la huella SHA-256 de los pesos, corre el modelo y escribe la API en `app/salidas/api/v1/`.
Con `make live PY=.venv/bin/python` hace lo mismo con el GFS de hoy desde Open-Meteo (72 h, ~20 s en una laptop sin GPU).

La página completa (necesita Node 24 y pnpm):

```bash
cd app/web && pnpm install && pnpm api:local && pnpm dev    # http://127.0.0.1:5173
```

Pruebas: `make test PY=.venv/bin/python` (motor y contrato) y, en `app/web/`, `pnpm test` y `pnpm e2e` (Playwright + axe).
Más detalle de cada parte en [`app/README.md`](app/README.md).

## El modelo y la submission de Kaggle

| | |
|---|---|
| Arquitectura | Mezcla de 7 redes convolucionales (U-Net/ResNet/CNN) + modelo lineal por píxel y hora + 2 EOF con ridge; pesos por hora UTC y variable |
| Notebook | `train/submission_notebook.ipynb`: solo data oficial, semillas fijas, rutas relativas, salidas guardadas |
| Submission que reproduce | v10a (envío 10) · LB público 0,50622 |
| Pesos | `models/` (91 MB), huellas en `models/SHA256SUMS`; el producto carga estos mismos archivos |
| Validación | corte temporal: entrena hasta el 1-jun, mide del 16 al 30-jun (con hueco, como el test) |

El producto usa 9 de los 11 miembros de la mezcla: los análogos y un modelo lineal dual necesitan las muestras del
entrenamiento al predecir, y esa data no se redistribuye. Score en validación: 0,4592 la mezcla completa y 0,4517 la
parte del producto. La entrada de Open-Meteo es la misma que la X de Kaggle (diferencia 0,000) y el producto reproduce
las predicciones del test de cada miembro con diferencia máxima de 3e-5 (medido sobre `test.npz` completo).

**Cómputo y variabilidad.** Entre semillas de la misma red el score varía ~0,007. [Hardware del entrenamiento: completar.]
La inferencia del producto corre en CPU: 112 horas en 7,4 s con 2 hilos.

## Estructura

| Carpeta | Qué hay |
|---|---|
| `train/` | notebook de la submission y código de entrenamiento |
| `models/` | pesos de la v10a y su huella SHA-256 |
| `app/` | el producto: baja el GFS, corre el modelo, aplica la regla y publica `api/v1/*.json` (ver `app/README.md`) |
| `app/web/` | la página (Preact + Vite), sin servidor: solo lee `api/v1` |
| `app/contrato/` | JSON Schema y OpenAPI de la API estática, con ejemplos |
| `app/tests/`, `app/pruebas/` | pytest del motor y del contrato; colección Bruno de la API |
| `docs/` | arquitectura, decisiones (ADR) y cómo correr cada parte |
| `.github/workflows/` | CI y la corrida 4 veces al día (04:30, 10:30, 16:30 y 22:30 UTC) |

## Datos, licencias y aviso

- Pronóstico experimental hecho por estudiantes. Complementa los avisos del SENAMHI, no los reemplaza.
- No guardamos datos personales: la página no tiene cuentas ni formularios.
- Datos del pronóstico: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), modelo GFS de NOAA. Comparación diaria con el
  METAR del aeropuerto de Anta (SPHZ).
- Data de entrenamiento: la de la competencia (no se redistribuye en este repositorio).
- Código: [licencia elegida por el equipo, ver `LICENSE`].

Referencia: Carhuancho, C., Villanueva, E., Yarlequé, C., Principe, R. E., & Castromonte, M. (2025). *Generating
high-resolution climate data in the Andes using artificial intelligence: A lightweight alternative to the WRF model.*
Artificial Intelligence in Geosciences, 6, 100143. https://doi.org/10.1016/j.aiig.2025.100143
