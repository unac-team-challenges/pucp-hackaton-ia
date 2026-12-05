# Guía para Leandro: qué es el proyecto, cómo está el modelo y qué falta

> Escrita el 3-dic-2026. Cierre de Kaggle y entregables: **martes 8-dic, 23:59**.
> Está en palabras simples: cada término técnico viene con su explicación.
> Las cifras salen del repo y del Drive del equipo. Las que son **estimadas** lo dicen.

---

## 1. La idea del reto

Hay dos "fotos" del clima sobre la Cordillera Blanca:

| | Mapa **borroso** (GFS) | Mapa **nítido** (WRF) |
|---|---|---|
| Qué es | Pronóstico global, gratis, para todo el planeta | Simulación física detallada, muy cara de calcular |
| Tamaño | 17 × 13 = 221 puntos | 70 × 35 = 2450 puntos |
| Distancia entre puntos | ~27 km | ~3 km |
| Qué mide en cada punto | Humedad (RH), temperatura (T), viento este-oeste (U), viento norte-sur (V) | Lo mismo |

**El trabajo del modelo:** recibir el mapa borroso y dibujar el nítido. Es como pasar de una foto pixelada a una en alta
resolución, pero "adivinando" con criterio: por ejemplo, que arriba en el nevado hace más frío que en el valle, aunque el
mapa borroso no lo muestre.

**¿Contra qué se compara?** El mapa nítido es la **respuesta correcta**:

- De **febrero a junio** lo tenemos → sirve para que el modelo **aprenda** (ve el borroso y la respuesta).
- De **julio a agosto** está **escondido** → el modelo dibuja su versión y **Kaggle la compara** con la real, que solo
  ellos tienen. Eso da el puntaje del leaderboard.

**El puntaje:** 0 = tan bueno como "usar el promedio histórico de cada hora", 1 = perfecto. Más alto es mejor.
Hoy: el starter da ~0.40, nuestro mejor envío **0.50622**, el primero del ranking ~0.534 (al 1-dic).

**Lo que vale cada cosa** (rúbrica de 100 puntos): modelo en Kaggle 35 · valor para el usuario 20 · que el producto use
el modelo de punta a punta 15 · originalidad 10 · **reproducibilidad 10** · video 10. Cada +0.01 de score vale
~0.65 puntos. **El producto y la reproducibilidad valen más que las últimas milésimas.**

---

## 2. Cómo están los datos

Todo es de **un solo año: 2024**. Una muestra = una hora.

| Archivo | Qué trae | Periodo | Cantidad |
|---|---|---|---|
| `train.npz` | `X` (borroso), `Y` (nítido), `times` | **18-feb → 30-jun 2024** (~4,5 meses) | 2935 horas |
| `test.npz` | Solo `X` y `times` (sin respuesta) | **2-jul → 4-ago 2024** (~33 días) | 792 horas |
| `static.npz` | `dem`: altura del terreno de cada punto de 3 km | — | 70 × 35 |
| `sample_submission.csv` | El formato que Kaggle espera | — | — |

Detalles que importan:

- **Hay huecos:** faltan algunas horas (por eso son 2935 y no ~3190).
- **Kaggle solo puntúa cada 3 horas** (00, 03, 06 … 21 UTC). Hora de Perú = UTC − 5.
- **Orientación distinta:** en el borroso la fila 0 es el norte; en el nítido, la fila 0 es el sur.
- **Las 3 últimas horas:** el modelo no mira solo la hora `t`, sino `t-2`, `t-1` y `t` del borroso.

### ¿Cómo sabemos si un cambio mejora sin gastar envíos?

Se guardan las **últimas 2 semanas de junio (16–30 jun)** como "examen de práctica": el modelo aprende hasta el 15-jun y
se mide en esas 2 semanas. A eso le llamamos **validación** ("val").

¿Por qué no elegir horas al azar? Porque una hora se parece muchísimo a la siguiente: sería como estudiar con las
preguntas del examen. Saldría un puntaje inflado que no se repite en Kaggle.

### Dos ideas propias del equipo que vas a ver en los nombres de archivo

- **"Hueco" (`_g0601`):** el test está entre 2 y 35 días *después* del último dato de entrenamiento, y el clima va
  cambiando (julio es más seco). Para simularlo, se entrena solo **hasta el 1-jun** y se mide en 16–30 jun: hay
  15 días de distancia, como en el test. **Una idea solo se acepta si gana también con hueco.** Muchas que ganaban sin
  hueco perdieron con hueco.
- **"P0" (`_todo`):** una vez decidido todo, se **reentrena cada modelo con todos los datos hasta el 30-jun**, para que
  esté lo más cerca posible del test. Fue la mejora más grande medida: **+0.016** en Kaggle.

Por eso cada modelo existe en **3 versiones**:

| Versión | Aprende hasta | Para qué sirve |
|---|---|---|
| normal (sin sufijo) | 15-jun | Medir en val y decidir los pesos de la mezcla |
| `_g0601` | 1-jun | Medir "con hueco" (se parece más al test real) |
| `_todo` | 30-jun | La que **predice el test** que se sube a Kaggle |

---

## 3. El modelo que ya tenemos (v10a)

No es un modelo: son **11 "opinadores"** y un **"jurado"** que decide cuánto creerle a cada uno.

```
 mapa borroso (GFS) + relieve
        │
        ├─► 7 redes neuronales  ─────┐   (aprenden "formas" del mapa: valles, laderas, viento)
        │                            │
        ├─► 4 modelos estadísticos ──┤   (reglas más simples: buscar días parecidos, patrones típicos, rectas por punto)
        │                            ▼
        │                   JURADO (mezcla F2): para cada hora y cada variable,
        │                   un peso por opinador ("a las 00 UTC, créele más al lineal")
        │                            ▼
        │                   Corrección de humedad y temperatura (P14)
        │                            ▼
        └──────────────────► submission.csv  → Kaggle
```

**Por qué mezclar:** cada opinador se equivoca distinto. Promediar con buenos pesos cancela errores. La mezcla ganó
+0.021 a la mejor red sola en Kaggle.

**Glosario mínimo:**

- **Red neuronal:** una función con miles de "perillas". Entrenar = mostrarle ejemplos y girar las perillas para que se
  equivoque menos.
- **Época:** una pasada completa por todos los ejemplos. Se hacen ~25.
- **Semilla:** el "dado" inicial. La misma red con otra semilla da otro resultado (diferencia típica ~0.007). Por eso un
  cambio que mejora menos que eso puede ser pura suerte.
- **Pesos (`.pt`):** las perillas ya ajustadas, guardadas en un archivo. Es "el modelo entrenado".

### Los 11 miembros

| Miembro | Tipo | Script que lo crea |
|---|---|---|
| `unet_nodoy` | Red U-Net (mira el mapa a varias escalas) | `train_nn.py --arch unet --nodoy` |
| `unet_full_s0` | U-Net con la "receta full" | `train_nn.py --arch unet …` |
| `st_full_e2` | Promedio de 2 redes starter con receta full (semillas 0 y 1) | `train_nn.py` + `maestro.py` |
| `fu_tau60_s0` | Starter full, da más peso a los días recientes | `train_nn.py --tau 60` |
| `fu_dil_s0` | Starter full con "visión más amplia" | `train_nn.py --dil` |
| `res_full_s0` | ResUNet (U-Net más robusta) | `train_nn.py --arch resunet …` |
| `analog` | Busca horas del pasado parecidas y copia lo que pasó | `analogos.py` |
| `eof` | Resume el mapa en sus "patrones típicos" | `micro_estad.py` |
| `mos_h_t60` | Una recta por punto y por hora (lo más simple) | `tablas.py` / `mos_hora.py` |
| `ext_linc_gf3` | Recta que mira todo el mapa borroso a la vez | `ext/ext_f_linc*.py` |
| `ext_eof_ncl10` | Variante de `eof` | `ext/ext_f_eof.py` |

**"Receta full"** (`--fine fis,ini --base mos --wmj 3`): la red recibe datos de física (temperatura corregida por la
altura, sol sobre la ladera…), no predice desde cero sino que **corrige al modelo lineal**, y da 3 veces más
importancia a mayo y junio.

### Los scripts, en orden de uso

| Archivo | Qué hace |
|---|---|
| `train/bench/common.py` | Carga la data, separa train/val, calcula el puntaje. Todos los demás lo usan |
| `train/bench/tablas.py` | Prepara datos derivados (física, lineal por punto, estado a las 00 UTC) → `out/tab_*.npy` |
| `train/bench/train_nn.py` | Entrena **una** red en CPU. Guarda predicciones (`.npz`) y pesos (`.pt`) en `out/` |
| `train/bench/train_nn_k.py` | Lo mismo pero en **GPU**, y varias semillas a la vez |
| `analogos.py`, `micro_estad.py`, `mos_hora.py`, `ext/ext_f_*.py` | Los miembros estadísticos |
| `train/bench/ext/ext_arma.py` | El jurado: calcula los pesos y arma la mezcla → `out/p0_v10a.npz` |
| `train/bench/post_p14.py` | Corrección de humedad (×0,9) y temperatura (×1,15) |
| `train/bench/envio.py` | Escribe el CSV/zip para Kaggle y revisa el formato |

---

## 4. Cómo se mejora poco a poco (el ciclo)

Esto es lo que hace un "investigador de modelos". Siempre **una sola cosa a la vez**:

```
1. Elegir UNA idea           (ej.: la U-Net con 14 épocas en vez de 25)
2. Entrenar versión normal   → ¿sube en val frente a su referencia?
3. Entrenar versión _g0601   → ¿sube también CON HUECO?   ← si no, se descarta
4. Meterla en la mezcla      → ¿la mezcla sube? (un buen miembro solo no siempre suma)
5. Entrenar su versión _todo → armar el envío → subir a Kaggle
6. Anotar el resultado (gane o pierda) para no repetirlo
```

**Reglas para no engañarte:**

- Si la mejora es menor que ~0.007, puede ser la semilla. Repite con otra semilla antes de creerlo.
- Juzga con hueco: es lo que más se parece al test.
- Kaggle permite 10 envíos por día **por equipo** (se renuevan a las 19:00 de Lima). No los gastes en ideas sin pasar
  por los pasos 2–4.

**Qué probar primero** (pendientes del Drive, doc 29):

| Idea | Por qué | Qué falta |
|---|---|---|
| `unet_full_e14` (U-Net full con 14 épocas) | Dio +0.011 sin hueco frente a `unet_full_s0` | Su versión `_g0601` y su `_todo` |
| Más semillas de las redes que ya están | Promediar semillas estabiliza la mezcla | Solo tiempo de GPU |
| Pesos del jurado calculados "con hueco" (J2) | Los miembros se degradan distinto con el hueco | Ya está en la v10a (F2 usa ambas) |

**Ya descartado (no repetir):** horas futuras del GFS, afinar con los últimos días (`--ftlast`), pseudo-etiquetas,
LightGBM apilado, suavizar la mezcla, `--dil` como red sola, cambiar el optimizador (Muon, SOAP), pérdidas
"espectrales". Detalle en el Drive: `05_Estado_actual/03_que_funciona_y_que_no.md`.

> **Ojo con el calendario:** el plan del equipo decía congelar el modelo el 5-dic. Las mejoras van **después** de los
> obligatorios (sección 8).

---

## 5. El notebook de entrega (`train/submission_notebook.ipynb`)

### Qué piden las bases

1. Que corra **de principio a fin** usando **solo la data oficial**.
2. Que **entrene** el modelo y genere el `submission.csv` de **tu envío final**.
3. Semillas fijas, rutas relativas, **salidas guardadas** (que se vea lo que imprimió).
4. Que corra en **Kaggle o Colab**.
5. Nombre exacto: `submission_notebook.ipynb`, dentro de `train/`.

**No hay una "forma oficial" de entrenar.** Lo que hizo quien entrenó el modelo es válido; solo faltó empaquetarlo
en un notebook.

### ¿Mezcla completa o reducida? → Completa

Antes sugerí una versión reducida por miedo al tiempo. Me corrijo: la completa **sí cabe**:

- Son 7 redes × 3 versiones ≈ **21 entrenamientos de red** + estadísticos + tablas.
- En una GPU T4 de Kaggle, con `train_nn_k.py`, estimo **1 a 3 horas** en total (estimado, sin medir). El límite de una
  sesión de Kaggle es 12 h.
- Reproduce exactamente **la receta** que nos dio 0.50622.

### El punto que más importa

En GPU los números **no salen idénticos al bit** a los que se calcularon en la laptop (CPU). El score va a quedar muy
cerca (~0.50x), pero no exactamente 0.50622. Por eso:

> **El envío final que elijamos en Kaggle debe ser el CSV que genera el notebook**, no el zip viejo. Así lo que
> entregamos y lo que se reproduce es lo mismo.

### Cómo se va a armar

El notebook **no reescribe** la lógica: llama a los scripts de `train/bench/` en orden, con celdas claras:

1. Instalar dependencias y verificar la data.
2. `tablas.py` (datos derivados) en sus 3 versiones.
3. Las 7 redes × 3 versiones.
4. Los 4 estadísticos × 3 versiones.
5. `ext/ext_arma.py` (jurado) → `post_p14.py` → `envio.py` → `submission.csv`.
6. Guardar los pesos `_todo` y las estadísticas que necesita la app (ver sección 6).

---

## 6. Riesgos del producto y cómo se cierran

**La regla:** la app debe usar **el mismo modelo** que compitió en Kaggle, alimentado con el GFS de hoy (Open-Meteo).
Hoy no puede, por 3 motivos:

| Falta | En simple | Cómo se cierra |
|---|---|---|
| Estadísticas de normalización (`mu_x`, `sd_x`, `clim`, `anom_sd`) | Las redes aprendieron con los datos "escalados" de cierta forma (restar el promedio, dividir por la variación). Esa regla no se guardó: sin ella, la red recibe números en otra escala y dibuja basura | `train_nn.py` / `train_nn_k.py` guardan un `.npz` al lado de cada `.pt` |
| Tablas derivadas para el GFS nuevo | La receta full necesita las tablas de física, lineal y 00 UTC, calculadas para el pronóstico de hoy | Una función que haga lo de `tablas.py` sobre el GFS de Open-Meteo |
| Los 4 estadísticos | `analog` y `ext_linc_gf3` necesitan consultar el train cada vez que predicen, y la data **no se puede subir** al repo | **Decidido:** la app pide bajar la data de Kaggle a `data/` (como ya exige hoy con `static.npz`) y los recalcula |

Con eso, `predecir()` de `app/ejemplo_producto.py` se reemplaza por la mezcla real: 7 redes + 4 estadísticos + pesos del
jurado (`models/mezcla_v10a.npz`) + corrección P14.

**Además:** `train/bench/envio.py` tiene un error: usa `os.makedirs` sin `import os`, y va a fallar al escribir el CSV.
Es un arreglo de una línea.

---

## 7. Entrenar en tu PC

Tu equipo: **RTX 3050 (8 GB de memoria de video)**, 12 hilos, 14 GB de RAM (con ~4 libres al revisarla).

- `train_nn.py` usa **solo CPU** (~40 s por época con la máquina libre, ~15 min por red en la laptop de tu compañero).
- `train_nn_k.py` usa la **GPU** (`--device cuda`) y puede entrenar varias semillas a la vez (`--seeds 0,1`).
- 8 GB de VRAM alcanzan para varias semillas a la vez; empieza con **2** y sube mirando `nvidia-smi`.
- Cierra programas pesados antes de entrenar: la RAM libre es justa.

### Pasos

```bash
cd ~/Escritorio/Github/pucp-hackaton-ia
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt kaggle
python -c "import torch; print(torch.cuda.is_available())"   # debe decir True
# Si dice False: pip install torch --index-url https://download.pytorch.org/whl/cu126

# Token de Kaggle: kaggle.com → Settings → Create New Token → guardar en ~/.kaggle/kaggle.json
kaggle competitions download -c hackathon-ia-pucp-2026
unzip hackathon-ia-pucp-2026.zip -d data/

cd train/bench
python common.py                                   # 1.ª verificación: carga la data
python tablas.py                                   # genera out/tab_*.npy
python train_nn_k.py --name prueba --seeds 0 --epochs 2 --device cuda   # prueba corta
```

Si la prueba corta termina bien, ya puedes entrenar en serio (quita `--epochs 2`).

> Las versiones `_g0601` se entrenan con `TRN_END=2024060100 TABSUF=_g0601`, y las `_todo` con `--todo` y
> `TABSUF=_todo`. Cada una necesita antes sus tablas de esa misma versión. El notebook lo dejará escrito celda por celda.

---

## 8. Orden sugerido hasta el 8-dic

**Obligatorios primero** (sin ellos no pasamos la preselección):

| # | Qué | Quién | Para cuándo |
|---|---|---|---|
| 1 | Entorno local + data + prueba corta (sección 7) | Leandro | 3–4 dic |
| 2 | Arreglos chicos: `import os` en `envio.py`, guardar estadísticas, semillas en los estadísticos | Leandro | 4 dic |
| 3 | `submission_notebook.ipynb` corriendo en Kaggle, subir su CSV | Leandro + Josue | 5–6 dic |
| 4 | App con la mezcla real (`predecir()`) | Leandro + Sebastian | 6–7 dic |
| 5 | **Repo público** (hoy está privado), README, `REPORTE_PRODUCTO.md` | Leandro + Favio | 7 dic |
| 6 | Elegir las 2 submissions finales (una debe ser la del notebook) y llenar el formulario | Leandro | 8 dic, antes del mediodía |

**Mejoras, solo si sobra tiempo:** el ciclo de la sección 4 con `unet_full_e14` y más semillas.

---

## Dónde está cada cosa

- Código del modelo: `train/bench/` (mapa en `train/bench/README.md`).
- Pesos: `models/` (lista y huellas en `models/README.md`).
- Drive del equipo: `05_Estado_actual/00_LEEME_PRIMERO.md` (cómo vamos), `06_Modelo/01_como_funciona.md` (el modelo),
  `01_Bases/` (reglas oficiales).
