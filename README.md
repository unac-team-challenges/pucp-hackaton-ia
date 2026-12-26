# Alli: pronóstico para fumigar papa en Áncash, Perú

**¿A qué hora fumigo hoy?**

*Alli* quiere decir «bueno» en el quechua de Áncash: lo que el productor espera oír antes de fumigar.

La hora para fumigar papa en el Callejón de Huaylas y Conchucos, calculada para cada ladera y no para un cuadro de
27 km. Un modelo de IA lleva el pronóstico global GFS (27 km) a 3 km, hora por hora. Con la temperatura, la humedad y
el viento a 3 km aplicamos la regla de fumigación y la página la dice en una frase: «Fumiga de 9:00 a 12:00».

- **Producto:** https://a-que-hora-fumigo.vercel.app (también corre en local, ver «Cómo correrlo»)
- **Video pitch:** https://www.youtube.com/watch?v=aF7u3dvFoUc
- **Reporte del producto:** [`REPORTE_PRODUCTO.md`](REPORTE_PRODUCTO.md)
- **Equipo TheTigers:** Alex Josue Ynocencio Callirgos (líder), Sebastian Rodrigo Rabanal Francia, Leandro Zahir Rojas Ortega, Favio Enrique Brañez Choquemamani

Proyecto presentado al Hackathon IA PUCP 2026 · downscaling GFS → WRF de humedad, temperatura y viento en la Cordillera Blanca.

> **English:** Alli tells potato farmers in Áncash, Peru, when it is safe to spray. A deep learning ensemble (U-Net, ResUNet) downscales the GFS weather forecast from 27 km to 3 km, hour by hour. Python, PyTorch, Preact and an offline-ready web app.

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
| Arquitectura | Mezcla de 29 miembros: 24 redes convolucionales (U-Net, ResUNet, la CNN del starter y una red que junta todas las recetas) + 5 estadísticos (modelo lineal por píxel y hora, análogos, EOF con ridge y 2 lineales); un jurado les da pesos no negativos por hora UTC y variable |
| Notebook | `train/submission_notebook.ipynb`: solo data oficial, semillas fijas, rutas relativas, salidas guardadas. Miembros y recetas en `train/bench/final_miembros.txt` |
| Submission que reproduce | v45 (envío final) · LB público 0,51847. El CSV del notebook es idéntico byte a byte al enviado |
| Pesos | Base de la mezcla en `models/` (91 MB, huellas en `models/SHA256SUMS`): es la que carga el producto. Pesos de las 19 redes restantes no están en el repo; el notebook las regenera con `REUSA = 0` |
| Validación | corte temporal con 5 exámenes de 15 días dentro del train (16-abr a 30-jun), cada uno con hueco antes, como el test. Nunca separación aleatoria |

**Qué parte del modelo usa el producto.** La v45 creció por capas desde la v10a (envío 10, LB 0,50622). Sus 10
primeros miembros son la v10a. El producto corre 8 de esos 10 con los mismos pesos de `models/`: 6 redes (7 archivos
`.pt`), el modelo lineal por píxel y el EOF. No viajan los análogos ni el lineal dual, porque al predecir necesitan las
muestras del train y esa data no se redistribuye. Las 19 redes que se sumaron después necesitan además 14 días de
historia del GFS y tablas del valle; llevarlas al producto es el siguiente paso. Score en validación (16–30 jun): 0,4592
la v10a completa y 0,4517 la parte del producto. La entrada de Open-Meteo es la misma que la X de Kaggle (diferencia
0,000) y el producto reproduce las predicciones del test de cada miembro con diferencia máxima de 3e-5 (medido sobre
`test.npz` completo).

**Cómo llegamos a la v45.** Cada envío reemplaza o suma miembros a la mezcla anterior y entra solo si gana en la
mayoría de los exámenes. Los 57 envíos, con fecha y score, están en [`docs/envios_kaggle.md`](docs/envios_kaggle.md); el detalle de cada prueba, en [`docs/resumen_mejoras.md`](docs/resumen_mejoras.md) y
[`docs/plan_mejora_gpu.md`](docs/plan_mejora_gpu.md); lo que no funcionó, en [`docs/descartes.md`](docs/descartes.md).

| Envío | Qué agregó | LB público |
|---|---|---|
| v10a | Base: 6 redes + 4 estadísticos + jurado (es lo que corre hoy el producto) | 0,50622 |
| v11 | Red que corrige el error del GFS | 0,50786 |
| v16 | 3 redes que ven la corrida del día completo | 0,50919 |
| v18 | Jurado que aprende con ~10 semanas | 0,51147 |
| v22 | Súper red con todas las recetas que funcionaron | 0,51203 |
| v35 | Súper U-Net, promedio de 5 semillas | 0,51627 |
| v38 | Súper red dilatada con FiLM | 0,51756 |
| v41 | Variantes FiLM y combo de la red del starter | 0,51814 |
| v45 | Envío final: red del starter con la receta súper | 0,51847 |

**El despliegue va un paso atrás del envío.** La página publicada corre la base v10a (8 de sus 10 miembros, que también
son los 10 primeros de la v45). Las 19 redes que la v45 suma piden 14 días de historia del GFS y las tablas del valle;
conectarlas al pronóstico diario es el primer paso pendiente. Hasta entonces, la mejora de la v45 se ve en el LB y en el
notebook, no todavía en la página.

**Cómputo y variabilidad.** El notebook entrena todo desde cero en ~5 h en una laptop con RTX 3050 (`REUSA = 0`; en
Kaggle o Colab es el modo que corre, porque las carpetas con los modelos ya entrenados pesan ~20 GB y no están en el
repo). Entre semillas de la misma red el score varía ~0,007; por eso varias redes de la v45 son promedios de 3, 5 u 8
semillas. La inferencia del producto corre en CPU: 112 horas en 7,4 s con 2 hilos.

## Estructura

| Carpeta | Qué hay |
|---|---|
| `train/` | notebook de la submission (v45) y código de entrenamiento (`train/bench/`) |
| `models/` | pesos de la base de la mezcla (la que corre el producto) y su huella SHA-256 |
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
- Código: licencia MIT, ver [`LICENSE`](LICENSE).

Referencia: Carhuancho, C., Villanueva, E., Yarlequé, C., Principe, R. E., & Castromonte, M. (2025). *Generating
high-resolution climate data in the Andes using artificial intelligence: A lightweight alternative to the WRF model.*
Artificial Intelligence in Geosciences, 6, 100143. https://doi.org/10.1016/j.aiig.2025.100143
