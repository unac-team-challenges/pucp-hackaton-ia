# train/bench — código del modelo de TheTigers (envío 10, LB público 0,50622)

Código con el que se entrenaron los miembros y se armó el envío de Kaggle. Solo usa la data oficial de la competencia
(`train.npz`, `test.npz`, `static.npz`, `sample_submission.csv`), que se baja a `data/` en la raíz del repo.

## Envíos y modelo vigente

| Envío | Archivo | Qué cambia | LB público |
|---|---|---|---|
| 7 | `tigers_p0_r12_p14` | R12 (12 miembros), pesos con la val normal, P14 RH 0,9 | 0,50258 |
| 8 | `tigers_p0_r12_man_p14t09` | R12 con pesos F2 y P14 RH 0,9 / T 1,15 | 0,50451 |
| 9 | `tigers_p0_v9_p14t09` | v9: R12 sin 4 miembros redundantes, más `res_full_s0` (ResUNet) | 0,50519 |
| **10** | **`tigers_p0_v10a_p14t09`** | **v10 A: v9 + `ext_linc_gf3` + `ext_eof_ncl10`** | **0,50622** |

**Miembros de la v10 A (11):**

- Redes (7 archivos de pesos en `models/`): `unet_nodoy`, `unet_full_s0`, `st_full_e2` (promedio simple de `st_full_s0` y
  `st_full_s1`, `maestro.py`), `fu_tau60_s0`, `fu_dil_s0`, `res_full_s0`.
- Estadísticos: `analog` (`analogos.py`), `eof` (`micro_estad.py`), `mos_h_t60` (MOS por hora, `tablas.py`/`mos_hora.py`),
  `ext_linc_gf3` (ridge del campo GFS completo en t, t−1 y t−2, residuo sobre el GFS bilineal; `ext/ext_f_linc*.py`) y
  `ext_eof_ncl10` (EOF con objetivo de correlación negativa; `ext/ext_f_eof.py`).

## Cómo se arma el envío (sin etiquetas del test en ningún paso)

1. Cada miembro se entrena en 3 versiones:
   - normal: hasta el 15-jun; val del 16 al 30-jun;
   - `_g0601`: hasta el 1-jun, misma val; simula el hueco de 15 o más días que hay hasta el test;
   - `_todo` (P0): hasta el 30-jun; es la que predice el test.
2. **F2:** pesos NNLS por hora UTC 3-horaria y variable, ajustados con la val normal y la `_g0601` apiladas, normalizados y
   encogidos 0,3 hacia el promedio (`ext/fus.py`, `pesos_mancomunados`). Se aplican a las predicciones `_todo`.
   - `python ext/ext_arma.py v10a ext_linc_gf3 ext_eof_ncl10` lo hace con dos implementaciones independientes, que
     deben coincidir (diferencia 0,0), y guarda `out/p0_v10a.npz`.
3. **P14:** `python post_p14.py p0_v10a p0_v10a_p14t09 0.9 1.15` escala la anomalía media semanal: RH × 0,9 y T × 1,15.
4. `python envio.py p0_v10a_p14t09 tigers_p0_v10a_p14t09` escribe el CSV y el zip en `submits/`.

Controles (val del 16 al 30-jun, CV por bloques de 7 + 7 días):

| Modelo | Sin hueco | Con hueco |
|---|---|---|
| v9 | 0,4921 | 0,4566 |
| v10 A | 0,4945 | 0,4613 |

sha256 del zip del envío 10: `da0bd997d4ae3b57d29312ba84f18def940418fa5d80f67b721b3e3286692654`.

## Avance del 2-dic-2026 (después del envío 10)

La final sigue siendo la **v10 A (LB 0,50622)**. Notas completas en `train/investigacion/` (empezar por `34`).

- **Envío diagnóstico D2** (solo las 6 redes de la v10 A, mismos pesos F2 y P14): LB 0,49560. El test se comporta como
  "hueco largo": la medida local con hueco predice el LB (LB ≈ 0,55 × Δ con hueco) y la medida sin hueco sobreestima a
  las redes. Desde ahora un miembro entra solo si suma ≥ +0,001 **con hueco**.
- **Scripts nuevos** (`ext/`):
  - `ext_bosque.py`: apilado con árboles sobre la val (contraste, rf, regularizado y el control P15). Todo negativo.
  - `ext_bosque_tab.py`: bosque LightGBM entrenado en el train sobre tablas fuera de pliegue (stk, linc, GFS); el mejor
    miembro suelto (0,4584) pero redundante en la mezcla (±0,0001).
  - `diag_redes.py` / `diag_arma.py`: mezclas de subconjuntos (solo estadísticos / solo redes) y armado de los envíos
    D1/D2 con autocontrol (reproduce `p0_v10a` con diferencia 0,0).
  - `triaje_sin.py`: descarte rápido de una red sin su versión `_g0601` (solo descarta; no aprueba).
- **Redes medidas y cerradas:** `res_ncl10_s0` (−0,0016 con hueco), `res_fl_s0` (−0,0003), `fu_dayf_s0` (−0,0001).

## Avance del 3-dic-2026

- `models/mezcla_v10a.npz` ya está en git (antes lo excluía el `*.npz` del `.gitignore`; se agregó con `git add -f`).
- `envio.py`: arreglado el `import os` que faltaba (fallaba con `NameError` al escribir el CSV).
- **Comandos de las 3 versiones de cada miembro y comprobación de punta a punta:** `COMANDOS_v10a.md`. Desde una copia
  limpia de esta rama más el paquete `out/` del Drive: la mezcla se regenera idéntica byte a byte, el CSV sale idéntico
  al del envío 10 (sha256 del CSV `81e9da24…`; el zip cambia de hash solo por la fecha) y la val da 0,4945 / 0,4613.
- LB público al 3-dic 21:40 (Lima): v10 A sigue en 0,50622, puesto 30 de 69 (20.º: 0,50996).

## Rutas

`common.py` toma las rutas de variables de entorno; si no existen, usa rutas relativas al repo:

| Variable | Por defecto | Contenido |
|---|---|---|
| `BENCH_DATA` | `data/` de la raíz del repo | data oficial de Kaggle |
| `BENCH_OUT` | `train/bench/out/` | todo lo generado: predicciones `.npz`, pesos `.pt`, tablas `tab_*.npy`, `results.jsonl` |
| `BENCH_SUBMITS` | `train/bench/submits/` | CSV de envío |

No quedan rutas absolutas en ningún `.py` ni `.sh` de esta carpeta. Los scripts `.sh` de orquestación local
(lotes, carriles y control térmico de la laptop) no se incluyen: fijaban núcleos de esa máquina y no cambian resultados.

## Respuestas al prompt de Leandro (1-dic-2026)

**Tarea 1. Versión del código**

- Hay un solo `train_nn.py`; no existe `ext/train_nn.py`. Acepta `--base clim|mos|gfs|linc` (no `stk`).
- El 1-dic por la tarde se le agregaron flags nuevos, apagados por defecto (`--ncl`, `--nclm`, `--base linc`, y `linc` en
  `--fine`), con los parches `ext/ncl_train_nn.patch` y `ext/linc_train_nn.patch`. Sin esos flags calcula lo mismo que
  la versión que entrenó a los miembros del envío.
- `train_nn_k.py` es la versión para GPU, que entrena varias semillas a la vez. El 1-dic recibió `--day`, `--ncl` y `--nclm`.
- Versiones: Python 3.12.15, torch 2.15.0 (CPU), numpy 2.5.5, pandas 3.1.1 y scipy 1.18.1 (ver `requirements.txt`).

**Tarea 2. Código**

- Rutas relativas: hecho, ver la sección "Rutas".
- Semillas: `train_nn.py` fija `torch.manual_seed` y `np.random.seed` desde `--seed`.
- Pendiente:
  - revisar `random.seed` y el azar en `analogos.py`, `micro_estad.py` y `tablas.py`;
  - correr las 3 verificaciones (`python common.py`, `train_nn.py --epochs 2` y la reproducción de 0,4945 / 0,4613)
    desde esta copia con rutas relativas.

**Tarea 3. Pesos y artefactos (`models/`)**

- Ver `models/README.md`: lista, tamaños y sha256.
- `models/mezcla_v10a.npz` guarda los pesos F2 y los parámetros de P14. Aplicarlo a las predicciones `_todo` reproduce
  `out/p0_v10a.npz`.
- Pendiente:
  - las estadísticas de normalización de cada red (`mu_x`, `sd_x`, `CLIM`, `anom_sd`): `train_nn.py` las calcula al
    arrancar a partir de `train.npz` y no las guarda;
  - los artefactos para predecir con un GFS nuevo con los 5 miembros estadísticos. `analog` y la forma dual de
    `ext_linc_gf3` usan muestras del train en tiempo de predicción, y eso es data oficial que no se puede
    redistribuir: hay que pasarlos a coeficientes (forma primal) o decidir otra salida.

**Tarea 4. Tiempos**

- Están en `out/results.jsonl` (`params`, `epoch_s`, `total_s`, mejor época y score), medidos en CPU (laptop de 16 hilos,
  3 hilos por red). Ejemplo: `fu_dayf_s0`, 175 060 parámetros, 46,8 s por época, 1212 s en total.
- No se ha medido en GPU.

**Tarea 5. Secretos y data**

- Búsqueda de `api_key`, `token`, `secret`, `password`, `kaggle.json` y `Bearer` en todo el código: sin resultados.
- Nada de data oficial en el repo: no hay `.npz` ni `.csv`, y el `.gitignore` de la plantilla los excluye.
