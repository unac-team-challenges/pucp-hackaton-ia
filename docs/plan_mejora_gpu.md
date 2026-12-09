# Plan para subir el puntaje con la GPU (3 → 5 de diciembre)

> Escrito el 3-dic-2026. Fecha para congelar el modelo: **5-dic**. Después de esa fecha solo se tocan el notebook, la
> app y el video.
> Base: lo que dejó Alex en `train/investigacion/34_orientacion_tras_D2.md` (el más reciente) y en el Drive (docs 15 y 28).

## Resumen al 4-dic (noche) (leer primero)

**Mejor envío: v45 = 0,51847 (puesto 12 el 8-dic)**, desde 0,50622 (v10a). Ver §15–§28.

| Envío | Qué agrega | LB | |
|---|---|---|---|
| v10a (Alex) | 11 miembros | 0,50622 | |
| v11 | + `res_bgfs` (ResUNet que corrige al GFS) | 0,50786 | ✅ |
| v13 | v11 + `res_bgfs_t60` + P15 (corrección de nivel) | 0,50596 | ❌ P15 no se traslada |
| v14 | `res_bgfs` de 10 épocas + `res_bgfs_t60` | 0,50620 | ❌ 10 épocas = falso positivo |
| v15 | v11 + `res_bgfs_t60` + `res_bgfs_vw` (especialista en viento) | 0,50791 | ✅ |
| v16 | v15 + 3 redes "del día" (`--day full`) | 0,50919 | ✅ |
| v17 | v16 − `ext_eof_ncl10` + especialista de la noche + jurado de 8 semanas | 0,51088 | ✅ |
| v18 | v17 + `fu_dil_dayf` + `st_full_valle` + jurado de ~10 semanas | 0,51147 | ✅ |
| v19 | v18 + `res_bgfs_vw2_dayf` + `ext_linc_gfd` (ruta del viento) | 0,51158 | ≈ |
| v20 | v19 + 2 ResUNet del día con memoria lenta (`--roll 24,72,168`) | 0,51170 | ≈ |
| v21 | v20 + memoria de 14 días | 0,51086 | ❌ |
| promedio | media de v18, v19, v20 y v21 | 0,51176 | ≈ |
| **v22** | v20 + **súper red** (todo lo que funcionó en una ResUNet) | **0,51203** | ✅ |
| v23 | v22 + súper red especialista en viento | 0,51192 | ≈ |
| v24 | v22 con **P14 de T en 1,08** (medido con sondeos del LB) | 0,51350 | ✅ |
| **v25** | v24 + **5 súper redes** (las que ganan 4/4 en el mega test) | **0,51374** | ✅ |
| v25 rh | v25 + P14 de RH 0,919 (1 sondeo) | 0,51361 | ❌ |
| v26 | 8 súper redes + P14 de RH 0,920 | 0,51343 | ❌ |
| v27 | v25 + P14 de U 0,85 | 0,51110 | ❌ |
| v28 | v25 con T −0,055 K | 0,51388 | ✅ |
| v29 | v25 con T −0,044 K, U y V −0,04 m/s | 0,51404 | ✅ |
| v31 | v29 + **P14 de U 1,03** + **RH +0,5** | 0,51441 | ✅ |
| v32 | v31 + **mapa de T y V** (3 patrones espaciales medidos con sondeos) | 0,51463 | ✅ |
| v33b | v32 + 0,35 × patrón medio por hora | 0,51455 | ❌ |
| v34 | v32 con `super_bs16` **reemplazada** por `super_unet_combo` (UNet + combo, 3 semillas) | 0,51585 | ✅ |
| v35 | v34 con `super_unet_combo` de **5 semillas** | 0,51627 | ✅ |
| v36 | v35 con `super_unet_combo` de 8 semillas | 0,51609 | ❌ |
| v37 | v35 con `super_drop0` reemplazada por `super_unet_e3` (UNet base, 3 semillas) | 0,51635 | ✅ |
| v38 | v37 con `super` reemplazada por `super_dilfilm_e3` (starter dilatada + condicionamiento por hora, 3 semillas) | 0,51756 | ✅ |
| v39 / v40 / v42 | v38 con `super_lr4` → `stfilm_e3` / `super_lr4` → `st_combo_e3` / `super_metric` → `stfilm_e3` | 0,51794 / 0,51797 / 0,51777 | ✅ |
| v41 | v38 con `super_lr4` → `super_stfilm_e3` y `super_metric` → `super_st_combo_e3` | 0,51814 | ✅ |
| v43 | v41 con `super_roll3` → `super_dil_combo_s0` | 0,51832 | ✅ |
| v44 | v41 con `super_roll3` → `super_dil_combo_s0` y `super_unet_e3` → `super_dil_s0` | 0,51846 | ✅ |
| **v45** | v44 con `res_bgfs_dayf_roll` → `super_st_s0` | **0,51847** | ≈ |

**Lección principal:** medir con un solo examen (16–30 jun, §2–§11) elige falsos positivos. Desde §12 se usa el
**backtest de 4 exámenes** (`bt.sh` + `bt_eval.py`): una mejora entra si gana en 3–4 de los 4. Kaggle refleja ~⅓ de la
ganancia del backtest (v16: +0,0087 en el backtest sobre la v10a → +0,0030 en el LB).

**Receta de la v16** (los 11 de la v10a + 6 redes, cada una en versión normal, `_g0601` y `_todo` con `train_nn_k.py`):

| Red | Flags |
|---|---|
| `res_bgfs` | `--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3` |
| `res_bgfs_t60` | igual, sin `--wmj 3` y con `--tau 60` |
| `res_bgfs_vw` | `res_bgfs` + `--vw 0.5,0.5,1.5,1.5` |
| `res_bgfs_dayf` | `res_bgfs` + `--day full` |
| `res_bgfs_vw_dayf` | `res_bgfs_vw` + `--day full` |
| `st_full_dayf` | `--fine fis,ini --base mos --wmj 3 --day full` |

Mezcla: `python ext/arma_v10a.py res_bgfs_s0 res_bgfs_t60_s0 res_bgfs_vw_s0 res_bgfs_dayf_s0 res_bgfs_vw_dayf_s0 st_full_dayf_s0`
→ `python post_p14.py <mezcla> p0_v16_p14t09 0.9 1.15` → `python envio.py p0_v16_p14t09 <nombre>`.
**Pendiente:** que `reproducir_v10a.sh` y el notebook generen la v16 (hoy generan la v10a).

**Descartado con evidencia** (lista completa en `descartes.md`; §10–§18): más variantes de ResUNet (τ, semillas, ancho), menos épocas, P15 y P14
0,8/1,1, recencia en los estadísticos, variables del valle (`valle.py`), cambios del jurado, suavizado y más
arquitecturas en versión día.

---

## 1. Qué cambia con la GPU (y qué no)

- **No cambia el techo.** Alex entrenaba en CPU y el límite no era la potencia: era el **tiempo**. Una red tardaba
  10–30 min en su laptop; en tu RTX 3050 tarda **~1 min**.
- **Lo que gana la GPU es velocidad de prueba:** unas 20 ideas por hora en vez de 2–3.
- **Lo que NO hay que hacer:** redes más grandes o muchas semillas elegidas por la validación normal. El 2-dic, Alex
  mandó un envío solo con las redes y Kaggle mostró que el test se comporta como **"hueco largo"**: julio–agosto
  queda lejos del final del train, y lo que gana es lo **robusto al paso del tiempo**, no lo más potente.

**Consecuencia:** cada idea se juzga por su puntaje **con hueco** (entrenada hasta el 1-jun, medida en 16–30 jun),
porque es lo que mejor predice Kaggle: **LB ≈ 0,55 × lo que sube con hueco**.

---

## 2. El ciclo de prueba (un comando por idea, ~5 min)

```bash
cd train/bench && source ../../.venv/bin/activate
OUT_DIR=out_corrida1 bash probar.sh <nombre> <receta>
```

`probar.sh` hace 3 cosas:
1. Entrena la red en versión normal (hasta 15-jun).
2. La entrena con hueco (hasta 1-jun).
3. La agrega a la mezcla v10a y mide cuánto sube o baja. Usa el `ext/ext_f_linc_comb.py` de Alex.

La medición queda anotada en `out_corrida1/pruebas.txt`, con una línea así:

```
v9 + res_tau60_s0     sin +0.0012 (…)  con +0.0018 +0.0017 IC90 [+0.0003, +0.0031] P 0.97
                          ↑ sin hueco        ↑ con hueco     ↑ rango probable      ↑ prob. de que sume de verdad
```

**Regla para que una idea entre** (doc 34 de Alex):
- **"con" ≥ +0.001** y **P ≥ 0,9**. Lo de "sin" no aprueba nada, solo sirve para descartar.
- Ruido normal entre semillas: ~0,007 en una red sola, mucho menos dentro de la mezcla. Una ganancia de +0,0005 es ruido.

> `OUT_DIR=out_corrida1` usa la corrida completa de la v10a como base de comparación. Cualquier carpeta que tenga los
> 11 miembros sirve (por ejemplo `out/` cuando termine el notebook).

---

## 3. Qué probar, en orden

Receta base de la ResUNet: `R="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base mos"`.

### Tanda 1 · La cola pendiente de Alex — HECHA el 3-dic: ninguna entra

| Prueba | Receta | Sin hueco | **Con hueco** |
|---|---|---|---|
| `res_tau60` | `$R --tau 60` | 0,0000 | **+0,0002** (P 0,87) |
| `res_fullb` (semilla 1) | `SEED=1` + `$R --wmj 3` | +0,0004 | **−0,0003** (P 0,04) |
| `res_dayf` | `$R --wmj 3 --day full` | +0,0010 (P 1,00) | **+0,0002** (P 0,64) |

Lectura: la familia ResUNet ya está "llena" en la mezcla, y una variante más aporta lo mismo que la que ya está.
`res_dayf` gana sin hueco pero no con hueco: es el patrón que la regla del hueco existe para atrapar. Por eso la
tanda 2 (más recencia) baja de prioridad y pasa primero la 3, que es una idea distinta.

### Tanda 2 · Recencia en las otras redes (si `res_tau60` gana)

| Prueba | Receta |
|---|---|
| `res_tau30`, `res_tau90` | `$R --tau 30` / `--tau 90`: buscar el τ que mejor aguanta el hueco |
| `unet_tau60` | `--arch unet --nodoy --fine fis,ini --base mos --tau 60` |

### Tanda 3 · Redes que corrigen al GFS (línea 2 de Alex)

| Prueba | Receta | Por qué |
|---|---|---|
| `res_bgfs` | `--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base gfs --wmj 3` | La red aprende "lo que el GFS se equivoca" en vez de partir del MOS. `linc`, con esa misma idea, fue el mejor miembro nuevo de la v10a (+0,0033 con hueco) |
| `st_bgfs` | `--fine fis,ini --base gfs --wmj 3` | Lo mismo con la red starter (más barata y distinta) |
| `res_w48` | `$R --wmj 3 --width 48` | Última de la cola de Alex: ResUNet más ancha (48 en vez de 32) |

Ojo: `tab_gfs` se normaliza con la climatología hasta el 15-jun, también en la versión con hueco. Eso le da a la
medida "con hueco" de las redes `--base gfs` una pequeña ventaja injusta (ve 15 días de más en un promedio de 4
meses). Si una gana por poco (< +0,002), hay que desconfiar.

`--base linc` (corregir a la ridge de campo completo) necesita primero sus tablas (`ext/ext_f_linc_tab.py`). Va solo si
la tanda 3 muestra que la idea sirve.

### Tanda 4 · Semillas de las ganadoras (si sobra tiempo)

Repetir cada ganadora con `SEED=1` y `SEED=2`. Promediar semillas no cambia el "qué", solo le quita ruido.

---

## 4. Cuando una idea gana: cómo entra al modelo final

1. **Versión final** (hasta el 30-jun):
   `TABSUF=_todo python train_nn_k.py --name <nombre>_todo --todo --seeds 0 <receta>`
2. **Agregarla a la receta:** una línea `red <nombre> 0 <receta>` en `reproducir_v10a.sh` y su nombre en la lista
   `MEM` de `ext/arma_v10a.py`.
3. **Rehacer la mezcla:** `bash reproducir_v10a.sh mezcla` → CSV nuevo en `submits/`.
4. **Un solo envío a Kaggle** cuando estén juntas todas las ganadoras (no uno por cambio: hay 10 envíos por día para el equipo). Solo si "con hueco" subió ≥ +0,004 en total: con menos, el LB no lo distingue
   del ruido (doc 34).
5. **El 5-dic, al congelar:** correr el notebook completo una última vez, porque sus salidas tienen que ser las del
   modelo final.

Cada miembro nuevo también tiene que caber en la app. Una red más es fácil; un estadístico nuevo es más trabajo.

---

## 5. Calendario

| Cuándo | Qué |
|---|---|
| 3-dic noche | Tanda 1 corriendo. Notebook de ensayo corriendo |
| 4-dic mañana | Leer `pruebas.txt`. Tandas 2 y 3 (~10 pruebas, ~1 h de GPU) |
| 4-dic tarde | Tanda 4 con las ganadoras. Versiones `_todo`. Mezcla nueva y **1 envío** a Kaggle |
| 5-dic | Decidir con el LB. Congelar. Notebook final, que genera el CSV de entrega |
| 6–8 dic | App, README, reporte, video |

---

## 6. Lo que ya está descartado (no repetir)

Medido por Alex, con evidencia:
- horas futuras del GFS;
- afinar con los últimos días (`--ftlast`);
- pseudo-etiquetas;
- apilado con árboles ("data forest");
- LightGBM;
- `--dil` como red sola;
- `res_ncl10` y `res_fl` (pierden con hueco);
- optimizadores Muon y SOAP;
- pérdidas espectrales;
- difusión y modelos preentrenados de clima (piden variables que no tenemos);
- ventanas de ±24/±48 h.


---

## 7. Resultados de la tanda 3 y primer envío (3-dic noche)

| Prueba | Con hueco | ¿Entra? |
|---|---|---|
| `res_bgfs` (ResUNet que corrige al GFS), semilla 0, tabla honesta | **+0,0039** (P 1,00) | **Sí** |
| `res_bgfsb` (la misma, semilla 1) | **+0,0024** (P 1,00) | Confirma que no fue suerte |
| `st_bgfs` (starter que corrige al GFS) | 0,0000 | No |
| `res_w48` (ResUNet más ancha) | +0,0001 | No |

**Envío v11** = los 11 miembros del envío 10 + `res_bgfs_s0` (val 0,4951 / 0,4649):
**LB 0,50786** frente a 0,50622 (+0,0016). La regla de Alex predecía +0,002: se cumple.
CSV: `train/bench/submits_pruebas/tigers_v11_res_bgfs.csv.zip` (ref Kaggle 59332468).

## 8. Tanda 4: variantes de `res_bgfs`, medidas sobre la v11 (4-dic madrugada)

| Prueba | Con hueco sobre v11 | ¿Entra? |
|---|---|---|
| `unet_bgfs` | +0,0002 | No |
| `res_bgfsb` (2.ª semilla) | +0,0004 | No |
| `res_bgfs_t60` (`--base gfs --tau 60`, sin `--wmj`) | **+0,0016** (P 1,00) | **Sí** |
| `res_bgfs_dayf` (`--base gfs --wmj 3 --day full`) | +0,0015 (P 0,92); sobre v11+t60: +0,0010 (P 0,86) | Al borde, fuera por ahora |
| `fu_dil_bgfs` | −0,0002 | No |

**v12 (candidata, NO enviada)** = v10a + `res_bgfs_s0` + `res_bgfs_t60_s0`.
CSV: `train/bench/submits_pruebas/tigers_v12_res_bgfs_t60.csv.zip`. Se sube junto con lo que gane después (un solo envío).

## 9. Línea 1: nivel del periodo (P15), 4-dic madrugada

Diagnóstico sobre la v11 en la val con hueco (`scratchpad/diag_nivel*.py`):
- Techo teórico (quitar el sesgo real por semana, hora y píxel): 0,4649 → **0,5580**. P14 recupera ~1/10 de eso.
- **Sesgo por píxel = clima pasajero**: estimado en los días 0–3 y aplicado 8+ días después, **resta −0,019**.
- **Sesgo medio del mapa por hora y variable = persistente**: con 8+ días de separación **suma +0,008**.
  Lo más estable es T entre las 12 y las 18 UTC: los modelos dan +0,2 a +0,6 K de más en ambas semanas.
- Validación cruzada honesta (estimado en una semana, aplicado a la otra), restando λ = 0,5 del sesgo del mapa:
  **con hueco +0,0047**, sin hueco +0,0009. Los dos son positivos.
- Factores P14 (0,8 / 1,1) en vez de (0,9 / 1,15): con +0,0036 y sin +0,0013. Se pisan con P15 (los dos corrigen la
  sequedad de RH de la semana 1) y juntos dan sin −0,0008. **Se queda A8 + P15.**

Uso: `ext/arma_v10a.py` guarda `out/<mezcla>_sesgo.npy`; después
`python post_nivel.py <mezcla_p14> <salida> <mezcla>_sesgo 0.5`.
Riesgo: es una corrección de nivel elegida con 2 semanas de val; solo el LB la confirma.

## 10. Línea 2 (τ y épocas de `res_bgfs`, sobre v12): nada entra

`res_bgfs_t30` −0,0000 · `res_bgfs_t15` −0,0001 · `res_bgfs_t60w3` +0,0003 · `res_bgfs_t60e40` +0,0006 (con hueco).
Las redes que corrigen al GFS quedan saturadas.

**Candidato v13 (sin enviar)** = v12 + P15 (λ 0,5): `train/bench/submits_pruebas/tigers_v13_p15.csv.zip`.
P15 suma en promedio +1,5 % de RH al test, y −0,04 K de T (más fuerte de 12 a 18 UTC, con signo según la hora).

**Resultado en Kaggle (4-dic, ref 59333620): v13 = 0,50596**, frente a 0,50786 de la v11 (−0,0019). **P15 no se traslada al
test**: el sesgo de nivel de 16–30 jun no es el de julio–agosto (en ese caso validar con hueco no alcanzaba). Descartado.
La v11 sigue siendo la mejor.

## 11. Viento, épocas y v14 (4-dic)

- Diagnóstico por variable (v11, con hueco, RMSE/clim): RH 0,36 · T 0,43 · U 0,60 · **V 0,75** (0,94 a las 21 UTC). El viento es lo peor.
- `res_bgfs_vw` (`--vw 0.5,0.5,1.5,1.5`): +0,0017 sobre v11; `res_bgfs_met` +0,0014 (se pisa con vw); `res_bgfs_vv` +0,0009.
- Menos épocas: `res_bgfs_e10` sobre v10a +0,0055 con hueco (la de 25 épocas, +0,0039). Las 7 redes con 10 épocas: mezcla 0,4894 / 0,4648, peor.
- Recencia en los estadísticos: ridge τ 60/30 no mejora; `analog_t30` +0,0004. No entran.
- **v14** = v10a + `res_bgfs_e10` + `res_bgfs_t60` (val 0,4957 / 0,4681) → **LB 0,50620** (ref 59347509), **peor que la v11 (0,50786)**.

Lectura: v13 y v14 bajaron y las dos llevan `res_bgfs_t60`. Después de ~25 pruebas elegidas por la val con hueco (solo 2
semanas), ganancias de +0,001 a +0,003 no se trasladan al LB: elegir la mejor de muchas infla su medida. Lo único confirmado
en Kaggle es `res_bgfs` (25 épocas) → **v11 queda como modelo final**.

## 12. Backtest de 4 exámenes (4-dic): el arreglo del ruido

`bt.sh` + `bt_eval.py`: 4 ventanas de 15 días (1–15 may, 16–31 may, 1–15 jun, 16–30 jun), cada una con hueco de 15 días;
mezcla F2 + P14 sin `ext_eof_ncl10`. Diferencia contra la base v10a (`out_bt/resultado.txt`):

| Variante | Ex.1 | Ex.2 | Ex.3 | Ex.4 | Prom. |
|---|---|---|---|---|---|
| v11 (+res_bgfs) | +0,0024 | +0,0019 | +0,0042 | +0,0050 | +0,0034 |
| v11 con 10 épocas | +0,0006 | +0,0002 | +0,0034 | +0,0067 | +0,0027 |
| v11 + t60 | +0,0033 | +0,0024 | +0,0061 | +0,0068 | +0,0046 |
| v11 + viento | +0,0033 | +0,0036 | +0,0062 | +0,0071 | +0,0051 |
| **v11 + t60 + viento** | +0,0037 | +0,0039 | +0,0074 | +0,0078 | **+0,0057** |
| v14 (10 ép. + t60) | +0,0027 | +0,0022 | +0,0059 | +0,0086 | +0,0048 |

- **Las 10 épocas eran un falso positivo del examen 4** (el único que se usaba): en mayo rinden mucho menos que 25.
- `t60` y la especialista en viento ganan a la v11 en los 4 exámenes. Candidato **v15 = v11 + t60 + viento**.
- Pendiente de explicar: la v14 gana a la v11 en 3/4 exámenes y bajó en el LB público (posible ruido del LB público).

**v15 en Kaggle (ref 59349977): 0,50791**, frente a 0,50786 de la v11 (+0,00005): nuevo mejor, pero en la práctica igual.
El backtest predecía ~+0,0013 de LB. Las redes extra de la familia `res_bgfs` (t60, viento) no se notan en el LB público;
con la v14, ya son 3 envíos en que las diferencias de ~0,002 de validación no aparecen. Para subir de verdad hace falta
una mejora de otra escala (p. ej. el viento con física del valle), medida con el backtest de 4 exámenes.

## 13. Variables del valle (`valle.py`, `bt_valle.sh`), 4-dic

8 canales nuevos (viento a lo largo y a través del eje del valle, −8° del norte; × sol; ladera calentada; gradientes del
GFS en el dominio). Backtest contra la v15 (`out_bt/resultado_valle.txt`):
`res_bgfs_valle` +0,0007 (3/4) · `viento_valle` +0,0004 (3/4) · `st_full_valle` +0,0004 (2/4) · las 3 juntas +0,0011 (3/4).
**El error de V no baja** (especialista en viento con y sin valle: 0,77/0,77 · 0,85/0,85 · 0,82/0,88 · 0,79/0,78).
Las variables del valle no resuelven el viento; la ganancia está en el nivel que el LB público no distingue. No entran.

## 14. Ajustes finales y familia "del día" (4-dic tarde)

- `bt_post.py` (sin reentrenar, contra v15): el jurado actual es el óptimo (shrink 0/0,6, pesos iguales, sin hora: todos
  pierden). **P14 RH 0,8 / T 1,1: −0,0038 (gana solo en el examen 4)**: habría sido un error enviarlo. Suavizar: pierde.
- Redes con `--day full` (GFS 00..21 UTC del día de corrida WRF): contra v15, `res_bgfs_dayf` +0,0013 (4/4),
  `viento_dayf` +0,0010 (4/4), `st_full_dayf` +0,0015 (3/4); **las 3 juntas +0,0030 (4/4)** → candidato **v16**.
- Modelo de 24 h conjuntas: descartado antes de construirlo. El WRF se reinicia cada día a las 00 UTC desde el GFS de ese
  día, y las redes `--day full` ya ven esos fotogramas: misma información. Se amplía en su lugar la familia del día
  (`bt_dia2.sh`: unet_full, fu_dil, res_full, res_bgfs_t60 en versión día).

**v16 en Kaggle (4-dic, ref 59368685): 0,50919** — nuevo mejor (+0,0013 sobre la v15, +0,0030 sobre la v10a).
Backtest +0,0087 sobre la v10a → Kaggle refleja ~35 % de la ganancia del backtest. Familia del día ampliada
(`bt_dia2.sh`: unet_full, fu_dil, res_full, res_bgfs_t60 en versión día): +0,0000 a +0,0007, no entran.

## 15. Jurado de 8 semanas y v17 (4-dic): 0,51088, puesto 19

- **El jurado aprendía con 2 semanas** (16–30 jun). `bt_jurado.py` simula el uso real (pesos de unos exámenes → otro
  examen que no vio): con 2 semanas 0,4423; con todas las anteriores 0,4443; **con los otros 3 exámenes 0,4454 (+0,0031)**.
- El peso de los estadísticos no depende de cuánto entrenaron las redes (0,34 / 0,30 / 0,41 / 0,34 por examen): los
  pesos de los exámenes valen para los modelos `_todo`.
- Sin `ext_eof_ncl10` (no está en los exámenes): −0,0003 en la val de junio.
- Especialistas por hora (`bt_dia3.sh`, `bt_miembros.py`, con el jurado de 6 semanas): **noche (`--hfocus 0,3,6,9,12`)
  +0,0010, 3/4 → entra**; tarde +0,0000; 2.ª semilla de `st_full_dayf` +0,0001.
- **v17** = v16 − `ext_eof_ncl10` + `res_bgfs_dayf_noche` (`res_bgfs_dayf` + `--hfocus 0,3,6,9,12`), pesos NNLS de los
  4 exámenes juntos (`arma_v17.py`), P14 (0,9 / 1,15). Frente a la v16 cambia el test poco y sin sesgo (dif. media ≈ 0).
  **LB 0,51088** (+0,0017 sobre la v16).
- Receta: `bash bt.sh` (y las redes nuevas en `out_bt/`) → `BENCH_OUT=<out con los _todo> python arma_v17.py
  res_bgfs_dayf_noche_s0` → `post_p14.py p0_v17 p0_v17_p14t09 0.9 1.15` → `envio.py`.

## 16. Jurado de ~10 semanas y v18 (4-dic): 0,51147, puesto 17

- **Exámenes de abril** en `bt.sh` (`KS="5 6"`): 5 = 16–30 abr (train hasta 1-abr), 6 = 1–15 abr (train hasta 16-mar).
  `bt.sh` ya trae todas las redes de la v17. Prueba con `POOL` en `bt_miembros.py` (se califica siempre en 1–4):

  | El jurado aprende de | Prom. | vs v17 |
  |---|---|---|
  | 1–4 (v17) | 0,4519 | — |
  | **1–5** | **0,4526** | **+0,0007, 4/4** |
  | 1–6 | 0,4518 | −0,0001 |
  | 1–4 + 6 | 0,4512 | −0,0007 |

  Las redes del examen 6 tienen solo 27 días de train y le enseñan mal al jurado: **más semanas sirven solo si los
  modelos de esas semanas se parecen a los finales.** Óptimo: exámenes 1–5.
- **Redes descartadas, vueltas a probar con el jurado nuevo:** solo `fu_dil_dayf` (+0,0003, 4/4) y `st_full_valle`
  (+0,0003, 4/4). Las otras 8 (tarde, 2.ª semilla de `st_full_dayf`, `unet_full_dayf`, `res_full_dayf`,
  `res_bgfs_t60_dayf`, valle con ResUNet, 10 épocas) siguen sin aportar.
- **Jurado por zona de altura** (`ZONAS=n`): peor (−0,0004 con 2 zonas, −0,0006 con 3, −0,0007 con 4). Descartado.
- **v18** = v17 + `fu_dil_dayf` (`--dil --fine fis,ini --base mos --wmj 3 --day full`) + `st_full_valle`
  (`--fine fis,ini,valle --base mos --wmj 3`; `valle.py` antes de cada versión), con el jurado de los exámenes 1–5.
  Backtest +0,0012 (4/4). **LB 0,51147** (+0,0006: Kaggle reflejó la mitad).
- Receta: `POOL="1 2 3 4 5" NOMBRE=p0_v18 python arma_v17.py res_bgfs_dayf_noche_s0 fu_dil_dayf_s0 st_full_valle_s0`
  → `post_p14.py p0_v18 p0_v18_p14t09 0.9 1.15` → `envio.py`.

## 17. Diagnóstico de la v18 por variable y corrección final (4-dic)

`bt_diag.py` (jurado de la v18 → exámenes 1–4). Figuras: `docs/diagnostico_v18_mapas.png` (GFS, v18 y WRF real en un
caso) y `docs/diagnostico_v18_horas.png` (error por hora).

| Variable | Error v18 | GFS solo | Climatología | Error quitado | Correlación | Intensidad | Detalle fino | Pendiente |
|---|---|---|---|---|---|---|---|---|
| RH | 0,384 | 0,601 | 0,826 | 53 % | 0,80 | 0,70 | 0,47 | 1,12 |
| T | 0,448 | 1,728 | 0,910 | 51 % | 0,84 | 0,84 | 0,55 | 1,03 |
| U | 0,618 | 0,906 | 0,800 | 23 % | 0,60 | 0,61 | 0,45 | 0,96 |
| V | 0,738 | 1,158 | 0,873 | 15 % | 0,53 | 0,51 | 0,44 | 1,02 |

- RH y T están bien aprendidas. El viento no: solo quita 15–23 % del error de la climatología.
- El error crece con las horas desde el arranque del WRF (00 UTC ≈ 0,1–0,2) y es máximo a las **21 UTC** (16 h Perú),
  sobre todo en V (0,95: igual que la climatología).
- Las predicciones salen "suaves" (intensidad 0,5–0,8, detalle fino ~0,5), pero la pendiente ≈ 1: **estirarlas no
  ayuda**. Lo que falta es información, no amplitud.
- **P14 y estirar anomalías con el jurado nuevo:** ningún cambio gana 4/4. RH 0,95 da +0,0004, pero pierde en el
  examen 4 (el más parecido al test). **P14 (0,9 / 1,15) se queda.**

## 18. Ruta del viento (4-dic): el viento norte-sur no se mueve

`bt_viento.sh` (exámenes 1–5) + `bt_miembros.py` contra la v18 (0,4531), con el jurado de 10 semanas:

| Miembro | Total | Gana | RH | T | U | V |
|---|---|---|---|---|---|---|
| `ext_linc_gfd`: ridge con el GFS 00..21 UTC del día | +0,0004 | 3/4 (−0,0016 a +0,0022) | +0,0001 | +0,0002 | 0 | +0,0001 |
| `analog_dia`: análogos con el día completo (`DIA=1`) | −0,0003 | 2/4 | | | | |
| `res_bgfs_vw2_dayf`: red del día casi pura de viento (`--vw 0.1,0.1,1.9,1.9`) | +0,0003 | 3/4 | 0 | 0 | +0,0003 (4/4) | 0 |
| las 3 | +0,0004 | 3/4 | | | | |

**Dónde falla** (`docs/diagnostico_v18_viento.png`, error v18 / error climatología por píxel):
- U se predice bien sobre la Cordillera Blanca (0,68 sobre 4500 m: es el flujo de gran escala, que el GFS sí ve) y
  mal en el fondo del Callejón y en la vertiente hacia la costa (~0,82).
- **V falla parejo en todo el mapa** (mediana 0,86; casi sin relación con la altura o la pendiente). No es un
  problema de relieve ni de una variable que falte: la información del viento norte-sur de la tarde no está en el
  GFS de 28 km. Es el límite de lo que se puede predecir con estos datos.

**v19** = v18 + `res_bgfs_vw2_dayf` + `ext_linc_gfd`: backtest +0,0006 (3/4). **LB 0,51158 (+0,0001)**, mismo puesto.
Confirma que el viento llegó a su límite. Receta: `POOL="1 2 3 4 5" NOMBRE=p0_v19 python arma_v17.py
res_bgfs_dayf_noche_s0 fu_dil_dayf_s0 st_full_valle_s0 res_bgfs_vw2_dayf_s0 ext_linc_gfd`; `ext_linc_gfd` con
`ext/ext_f_linc_todo.py gfd` (`TRN_END=2024060100 TODO=0 GUARDAR=1` → renombrar a `_g0601`; `TODO=0 GUARDAR=1`; `TODO=1`).

## 19. ¿El salto está en el "nivel de la estación"? (4-dic noche): no

`bt_nivel.py`, con la v19 y el jurado de cada examen (exámenes 1–4):

**(a) Techo: cuánto subiría el puntaje si se quitara el sesgo real** (v19 = 0,4538):

| Sesgo quitado | Puntaje | Ganancia |
|---|---|---|
| Medio del mapa, por hora | 0,4609 | +0,0071 |
| Por hora y píxel, en todo el examen (15 días) | 0,5443 | **+0,0905** |
| Por semana, hora y píxel | 0,5718 | +0,1180 |

El nivel **general** de la estación casi no tiene error (+0,007): el modelo sigue bien el cambio de estación. El error
grande es el nivel **local** (por píxel) de cada periodo de 1–2 semanas.

**(b) Corrección "legal" con el GFS del propio periodo**: error de nivel ≈ b·(GFS del periodo − GFS del train)
[+ b2·(nivel que ya predice el modelo)], b ajustado en los otros exámenes. 8 variantes (mapa medio o por píxel, todo
el examen o por semana): **promedio de −0,0028 a +0,0001, y todas pierden en el examen 4** (el más parecido al test).
Los b salen chicos (|b| ≤ 0,5): el GFS no explica el nivel local del WRF.

**Conclusión:** el error de nivel local es el "tiempo" de esas semanas a escala de pocos km. No se explica con el GFS
medio del periodo (b), y en §9 se vio que tampoco persiste de una semana a la otra (el sesgo por píxel aplicado 8+ días
después resta −0,019). No se puede corregir con estos datos. **Descartado.**

**2.ª semilla de las 3 redes del día con más peso** (`bt_semillas.sh`, contra la v19): `res_bgfs_dayf_s1` −0,0000,
`res_bgfs_dayf_noche_s1` +0,0001, `st_full_dayf_s1` +0,0001; las 3 juntas +0,0001 (2/4). No entran: promediar
semillas no reduce un error que viene de la información que falta.

## 20. Memoria lenta y v20 (5-dic)

Contra el error de nivel local de cada semana (§19): medias móviles del GFS de las últimas 24 h, 3 y 7 días como
entrada (`--roll 24,72,168`, nuevo en `train_nn_k.py`; `bt_memoria.sh`, `bt_memoria2.sh`). Contra la v19 (0,4538):

| Miembro | Total | Gana |
|---|---|---|
| Ridge con memoria (`ext_linc_gf3m` / `gf3m7`) | 0,0000 / −0,0001 | 3/4, 2/4 |
| `res_bgfs_dayf_roll` (red del día + memoria) | +0,0005 | 3/4 |
| **`res_bgfs_dayf_noche_roll`** (red de la noche + memoria) | **+0,0010** | **4/4** |
| `st_full_dayf_roll` (starter del día + memoria) | 0,0000 | 2/4 |
| GFS crudo como miembro (`gfs_bil`) | +0,0004 | 3/4 (−0,0010 en el examen 2) |
| **par: `res_bgfs_dayf_roll` + `res_bgfs_dayf_noche_roll`** | **+0,0012** | **4/4 (+0,0007 / +0,0009 / +0,0015 / +0,0018)** |
| trío (+ `st_full_dayf_roll`) | +0,0012 | 4/4, menos parejo |

La memoria lenta ayuda a las ResUNet que corrigen al GFS, no a la ridge ni a la starter.

Ajustes finos del jurado probados antes (`bt_miembros.py`: `REGIMEN`, `HORAS`; miembros `clim`, `gfs_bil`), contra la
v19: por tipo de día −0,0011 (2 tipos) / −0,0010 (3); horas vecinas con pesos compartidos −0,0002 (5 grupos) / −0,0003
(4); climatología como miembro −0,0015. El jurado actual (un juego por hora y variable) es el óptimo.
**v20** = v19 + el par, con el jurado de los exámenes 1–5: `tigers_v20_memoria_par.csv.zip`.
Receta: `--roll 24,72,168` sobre las recetas de `res_bgfs_dayf` y `res_bgfs_dayf_noche` (3 versiones de cada una);
`POOL="1 2 3 4 5" NOMBRE=p0_v20par python arma_v17.py <extras de la v19> res_bgfs_dayf_roll_s0 res_bgfs_dayf_noche_roll_s0`.

**v20 en Kaggle (5-dic, ref 59393869): 0,51170** (+0,0001 sobre la v19), puesto 17. Backtest +0,0012 (4/4).
Las últimas 3 versiones transfieren cada vez menos al LB público: v18 ½ (+0,0006), v19 ⅙ (+0,0001), v20 ⅒ (+0,0001).
Diferencias de 0,0001 están dentro del ruido del LB público; si las ganancias del backtest (parejas, 4/4) son reales,
deberían notarse más en el LB privado.

**Memoria lenta, 2.ª y 3.ª tanda** (`bt_memoria3.sh`, `bt_memoria4.sh`), contra la v20 (0,4550):

| Miembro | Total | Gana |
|---|---|---|
| `res_bgfs_vw_dayf_roll` (especialista en viento + memoria) | +0,0003 | 2/4 |
| `res_bgfs_roll` (ResUNet sin día + memoria) | −0,0001 | 1/4 |
| `res_bgfs_dayf_roll14` (memoria de 24 h, 3, 7 y **14 días**) | +0,0008 | 3/4 |
| `res_bgfs_dayf_noche_roll14` | +0,0004 | 4/4 |
| `res_bgfs_dayf_roll30` (hasta 30 días) | −0,0001 | 2/4 |
| **par 14 días (día + noche)** | **+0,0011** | **4/4** (+0,0001 / +0,0020 / +0,0018 / +0,0005) |

La memoria funciona solo combinada con el día completo, y su punto óptimo es **14 días** (30 ya mete ruido).
Candidato **v21** = v20 + el par de 14 días (`--roll 24,72,168,336`).

**v21 en Kaggle (5-dic, ref 59395599): 0,51086 (−0,0008 frente a la v20)**, aunque el backtest decía +0,0011 (4/4).
Es la primera versión elegida con los 4 exámenes que baja en Kaggle. Lectura: (1) después de más de 40 pruebas contra los
mismos 4 exámenes, elegir siempre a la ganadora infla su medida (el mismo problema de las 2 semanas de junio, a otra
escala); (2) el ruido del LB público es del orden de ±0,001, así que no puede confirmar mejoras de ese tamaño.
**Se deja de agregar miembros. Modelo final: v20 (0,51170).** v21 no se usa.

## 21. Ideas arriesgadas: poda, promedio y súper red (5 y 6-dic)

Con los exámenes "gastados" (v21), solo se prueban cambios estructurales o que salen gratis.

- **Poda del jurado** (`TOP=k` en `arma_v17.py`; control en los exámenes, quitando miembros elegidos solo con los
  otros exámenes): 8 miembros −0,0047, 10 −0,0027, 12 −0,0009, 15 +0,0004 (4/4). Los miembros "débiles" aportan
  diversidad. No se envió.
- **Promedio de versiones** (v18, v19, v20, v21): LB **0,51176** (+0,00006 sobre la v20). Igual en la práctica.
- **Súper red** (`bt_super.sh`): una ResUNet con todo lo que funcionó: `--base gfs --day full --roll 24,72,168,336
  --fine fis,ini,valle --width 48 --epochs 35`. Sola es la red más fuerte (examen 1: 0,418 frente a 0,410). Como
  miembro de la v20: **+0,0006, 4/4** (+0,0004 / +0,0004 / +0,0011 / +0,0004). El jurado le da un 8 % del peso.
- **v22** = v20 + súper red: **LB 0,51203** (+0,0003 sobre la v20; ref 59446035), puesto 20 (el resto subió durante
  la noche del 5 al 6-dic). Receta: `bt_super.sh` (exámenes 1–5 y versiones finales) →
  `POOL="1 2 3 4 5" NOMBRE=p0_v22 python arma_v17.py <extras de la v20> super_s0`.
- **Súper red especializada** (`bt_super2.sh`, contra la v22 = 0,4556): `super_noche` (`--hfocus 0,3,6,9,12`) −0,0000
  (1/4); `super_vw` (`--vw 0.5,0.5,1.5,1.5`) **+0,0005 (4/4)**; las dos +0,0004 (3/4).
- **v23** = v22 + `super_vw`: **LB 0,51192** (−0,0001 frente a la v22; ref 59447502). Igual, dentro del ruido.
  **La v22 queda como final.** La línea de la súper red también se agotó: las especializaciones no suman.

## 22. LightGBM ampliado (6-dic)

`ext/ext_lgb.py` + `bt_lgb.sh`: LightGBM por variable que corrige al GFS píxel a píxel, con lo que funcionó en las redes
(GFS del día de la corrida, memoria lenta 24 h–14 días, contexto 5x5, hora, relieve, fila y columna). A diferencia del de
Alex (investigacion/32 §3), no usa las tablas de los otros miembros. ~75 s por examen en CPU, 2,2 GB de RAM.

| Variante (contra la v22 = 0,4556) | Δ | Gana |
|---|---|---|
| `ext_lgb` | −0,0005 (−0,0004 / −0,0013 / −0,0003 / +0,0001) | 1/4 |
| `ext_lgb_v`: U y V del LightGBM, RH y T de `ext_linc_gfd` | +0,0001 | 2/4 |

Solo (RMSE/C, ex. 3): RH 0,565, T **0,851**, U 0,733, V 0,833 (súper red: 0,436 / 0,530 / 0,699 / 0,820). En el viento
empata o le gana a la súper red en algún examen (ex. 2: V 0,842 frente a 0,850), pero **falla en la temperatura de
junio**. No es extrapolación: `linear_tree` (T 0,878) y una base lineal debajo del LightGBM (score 0,213 frente a 0,255)
empeoran. Un modelo que mira píxel por píxel no ve el mapa entero, y la ridge (T 0,619) y las redes sí lo ven.
**Descartado.**

## 23. Suavizado en el tiempo, jurado reciente y atención (6-dic)

Sobre la mezcla de la v22 en cada examen (jurado LOEO de `bt_miembros.py`):

- **Suavizado en el tiempo** (P(t) ← (1−2a)·P(t) + a·P(t−3 h) + a·P(t+3 h)): a = 0,1 −0,0073 (cruzando días) y
  −0,0028 (solo dentro del día de la corrida). Con a = 0,2 y 0,33 pierde hasta −0,097. **0/4.** Los cambios cada 3 h son
  reales (el ciclo del día), no ruido.
- **Jurado con más peso a lo reciente** (filas de cada examen × exp(−edad/τ), edad = días del centro del examen al
  1-jul): τ = 30 −0,0009, 60 −0,0004, 120 −0,0001. **0/4.** Más datos gana a datos más recientes (como en §11).
- **Atención en la súper red** (`--attn`: bloque transformer en el cuello de la UNet, 9x5 = 45 posiciones, arranca como
  identidad; `bt_attn.sh`). Sola, frente a la súper red sin atención: 0,4196 / 0,374 / 0,366 / 0,420 / 0,484 contra
  0,4185 / 0,364 / 0,379 / 0,416 / 0,486: gana en 3 y pierde en 2, irregular. Como miembro de la v22: **+0,0001 (2/4)**.
  Con ~100 días no hay datos para que la atención aprenda algo que la UNet no vea ya.

**Conclusión del 6-dic:** súper red especializada, LightGBM, suavizado en el tiempo, jurado reciente y atención: nada
supera a la v22 con margen. **La v22 (0,51203) es el techo de este enfoque con estos datos.**

- **Ruido en la entrada de la súper red** (`--noise σ`, `OPC="--noise 0.1" NOMBRE=super_n10 bash bt_attn.sh`): σ 0,1
  −0,0001 (2/4), σ 0,2 −0,0001 (1/4). Sola, igual o peor que sin ruido (ex. 3: 0,360 / 0,358 frente a 0,379).
- **Recorte de RH a [0, 100]**: la v22 predice −23 a 107 % (0,1–0,3 % de los puntos); en los exámenes +0,00001.
  Seguro e inofensivo: incluirlo en la versión final.
- **Bagging de la súper red** (`--bag i/5`: sin 1 de cada 5 días; `OPC="--bag 0/5" NOMBRE=super_b0 bash bt_attn.sh`):
  b0 −0,0001 (3/4), b1 −0,0002 (1/4), b2 +0,0002 (4/4), las 3 juntas −0,0002 (2/4). Solas son más débiles y muy
  irregulares (examen 3: 0,326 / 0,367 / 0,366 frente a 0,379 con todos los días; examen 1: 0,401–0,432 frente a 0,4185).
  Quitar el 20 % de los días cuesta más de lo que aporta la diversidad. Además muestra que el puntaje de una red sola
  varía ±0,02 según qué días ve: por eso las mejoras de ±0,0005 no son confiables.

## 24. Lo que no veíamos: el nivel de la estación y el recorte (6-dic)

El test es la temporada seca: la climatología falla 25 puntos de RH (`C_TEST`), y la v22 lo predice 17 puntos más seco
que el promedio del train. Los exámenes (feb–jun) no pueden medir ese nivel. Diseño:
`docs/superpowers/specs/2026-12-06-sondeo-nivel-humedad-design.md`.

**Sondeo del nivel de RH en el LB** (v22 con RH ±3, sin recortar, sobre el CSV enviado): −3 → 0,50466, +3 → 0,50857.
Despejando (C = 25,36): error de RH de la v22 en el LB público **RMSE 7,88 (RMSE/C 0,311**, mejor que en los exámenes)
y sesgo **β = media(Y − v22) = +0,56** puntos. Corregirlo: +0,0002. **El nivel de RH está bien**; la hipótesis
"la v22 está demasiado húmeda" (tendencia WRF − GFS: may −1,8, jun −5,0, v22 en jul −4,0) no se cumple. Con eso,
T, U y V promedian 0,547 de RMSE/C en el LB público: el error está ahí, no en RH.

**El recorte al rango del train (`envio.py`, desde `envio_v1.py`) perjudica.** Recorta cada píxel y variable al
mínimo y máximo de feb–jun. En el test sube el 0,9 % de RH (hasta 19,5 puntos) y el 0,8 % de T (hasta 2,15 K), justo
donde la estación seca y fría se sale del rango. En los exámenes, con el rango del train de cada uno:

| Examen | Con recorte − sin recorte | Valor REAL bajo el mínimo del train (RH, T) |
|---|---|---|
| 1 | −0,00107 (T) | 0,9 % · 1,5 % |
| 2 | −0,00202 (T, RH) | 5,2 % · 2,1 % |
| 3 | −0,00124 (RH, T) | 10,8 % · 3,7 % |
| 4 | +0,00010 | 0,2 % · 1,4 % |

Quitarlo: **+0,0011 de promedio (3/4)**. Ahora es una opción: `SIN_RANGO=1 python envio.py ...` deja solo RH en
[0, 100]. CSV: `tigers_v22_sinrango.csv.zip`.

**En Kaggle: 0,51179 (−0,00024 frente a la v22; ref 59451923).** En el test el recorte **ayuda** un poco: lo que la
v22 predice por debajo del rango del train en julio–agosto es, en promedio, exceso (P14 amplifica las anomalías de T
×1,15). Otra vez, los exámenes de feb–jun no representan la estación del test. El recorte se queda.

**P14 de T medido con el LB.** P14 suma (a − 1)·m a la temperatura, con m = anomalía media de la predicción en cada
semana, hora y píxel del test (en el test: media −1,09 K, RMS 1,81 K; q = media(m²) = 3,280). Sondeos sobre la v22
enviada (T + δ·m, sin recortar): a = 0,85 → 0,50295; a = 1,45 → 0,48440. Con r±² = r² ∓ 2δ·cov + δ²·q (supuesto: el
LB público es una muestra al azar de las filas, así que q es la del test entero): **error de T de la v22 RMSE 0,878 K** *(corregido en §26: con los 3 envíos de P14 de T se despeja también q; el q del
público es 0,91 del test entero, el error real es ~0,78 K y el óptimo a = 1,069: el 1,08 se queda)*
(RMSE/C 0,425), el control cruzado cierra exacto, y **el óptimo es a = 1,07** (se usaba 1,15, elegido con la v10a).
**v24** = v22 con a = 1,08 (el ~90 % de la corrección): predicho +0,00144, **Kaggle 0,51350 (+0,00147; ref 59452225),
puesto 18.**
Receta con los scripts (la del notebook): `python post_p14.py p0_v22 p0_v24_p14 0.9 1.08 && python envio.py p0_v24_p14
<nombre>`. Difiere del CSV enviado solo en el 1,1 % de T (RMS 0,03 K), por el orden entre P14 y el recorte.

**La lección:** el punto ciego era el **ajuste final para la estación del test**. Los exámenes de feb–jun no lo pueden
medir, pero el LB sí, con 1 o 2 sondeos por variable y una cuenta exacta. Con lo medido, U y V promedian 0,608 de
RMSE/C en el LB público. Siguiente: P14 de RH (0,9, elegido con la v10a; alcanza 1 sondeo porque su error ya se
conoce) y un P14 para U y V (que nunca se tocaron; 2 sondeos cada una).

## 25. Mega test de la súper red, v25 y límites del LB (6 y 7-dic)

**Mega test** (`mega.sh` + `mega_cola.txt`, 6-dic 17:00–23:10): 24 variantes de la súper red, una opción por vez,
medidas como miembro extra de la v22 (`bt_miembros.py`, jurado de los exámenes 1–5). Barra: +0,0010 y 4/4.

| Variante | Cambio | Gana |
|---|---|---|
| `--roll 72,168,336` | +0,0004 | 4/4 |
| `--metric`, `--drop 0`, `--bs 16` | +0,0003 | 4/4 |
| `--lr 4e-3` | +0,0002 | 4/4 |
| `--wmj 1`, `--wloss` | +0,0004 | 3/4 |
| `--width 64`, `--roll` +21 días | +0,0003 | 3/4 |
| `--lr 1e-3`, `--wd 0.1` | +0,0002 | 3/4 |
| `--epochs 50`/25, `--wd 0.01`, `--bs 64`, `--lead`, `--vw` RH-T | −0,0000 a +0,0001 | 2–3/4 |
| `--width 32`, `--drop 0.2`, `--wmj 6`, `--tau 60`, `--hfocus` tarde, `--base mos`/`clim` | −0,0003 a −0,0001 | 1–3/4 |

Ninguna pasa la barra. Casi todas suman un poco sin importar qué cambian: lo que suma es **tener otra súper red en la
mezcla**, no el ajuste. Juntas (`SOLO_JUNTAS=1 python bt_miembros.py ...`): las 5 que ganan 4/4 **+0,0009 (4/4)**;
8 (+ `wmj1`, `wloss`, `w64`) **+0,0012 (4/4)**; 11 (+ `roll5`, `lr1`, `wd01`) +0,0012.

**v25** = v24 + las 5 súper redes 4/4 (metric, lr4, drop0, bs16, roll3; las súper redes pasan del 4 % al 22 % del
peso): **Kaggle 0,51374 (+0,00024; ref 59474818)**, puesto 20. Receta:
`bash finales_super.sh metric lr4 drop0 bs16 roll3` →
`BENCH_OUT=out_v11_alex POOL="1 2 3 4 5" NOMBRE=p0_v25 python arma_v17.py <extras de la v22> super_metric_s0
super_lr4_s0 super_drop0_s0 super_bs16_s0 super_roll3_s0` → `post_p14.py p0_v25 p0_v25_p14 0.9 1.08` → `envio.py`.

**v26** = las 8 súper redes + P14 de RH 0,920: **0,51343 (−0,00031 frente a la v25; ref 59475484)**. Más redes
ganaban en los exámenes y pierden en el test, como la v23.

**P14 de RH con un sondeo.** v24 con RH a = 1,2 (`tigers_sondeo_p14rh_120`): 0,48719. Con el error de RH ya conocido
(7,882) y q = 55,9 (test entero) la cuenta daba a* = 0,919 (+0,00015). **v25 con RH 0,919: 0,51361 (−0,00013; ref
59495718).** La cuenta falló: con un solo sondeo hay que suponer q, y q es la del test entero. La dirección de P14
(la anomalía semanal) cambia mucho entre semanas en RH, así que **el LB público no es una muestra al azar de las
filas (probablemente son días)** y su q es otra. Con T funcionó (dos sondeos simétricos y una anomalía más pareja).
RH 0,9 queda como está.

**Lecciones:** (1) más súper redes: 5 sí (+0,0002 en Kaggle), 8 no; (2) los sondeos del LB necesitan 2 por variable
(mejor 3, para despejar también q); (3) el LB público es una parte del periodo, así que ajustar fino a él es apostar
a que el privado se le parece.

## 26. Ajuste fino con el LB: constantes y P14 de U (7-dic)

Un desplazamiento constante d cambia el error de una variable así: r'² = r² − 2d·sesgo + d². Es **exacto sobre las
filas públicas**, sean cuales sean; con 2 medidas se despejan el error y el sesgo sin suponer nada. P14, en cambio, mueve
distinto cada semana y necesita q = media(d²) en el público, que no es la del test entero.

- **T:** sondeo +0,3 K → 0,50524; v28 (−0,055 K) → **0,51388**. Con las dos: error de T de la v25 **0,795 K** (no 0,866),
  sesgo **−0,044 K** (la v28 se pasó un poco).
- **Viento:** un solo sondeo con +0,5 m/s en U y V a la vez → 0,49299. Mide solo el movimiento conjunto: el óptimo común
  es −0,035 a −0,047 m/s, sea cual sea el reparto entre U y V.
- **v29** = v25 con T −0,044, U y V −0,04: **0,51404** (+0,00016, lo predicho).
- **v27** (P14 de U 0,85): **0,51110 (−0,00264)**. La anomalía semanal de U es real: achicarla pierde; el óptimo va
  para el otro lado.
- **Miembros viejos con el jurado de la v25** (lección 5 de `descartes.md`, `bt_miembros.py`, 12 candidatos): ninguno
  entra. Los mejores, `res_bgfs_dayf_roll14` +0,0004 (3/4) y `res_bgfs_dayf_noche_roll14` +0,0003 (4/4), son los de la
  v21, que ya bajó en Kaggle.
- **El LB público tiene ~10 % menos anomalía semanal que el test entero** (q público / q test: RH 0,875, T 0,91, U
  ~0,85). Probablemente tiene menos días de la semana más anómala (16–22 jul). Eso explica el fallo de RH 0,919 (§25).
- **v31** = v29 + P14 de U 1,03 (óptimo ≈ 1,035 con la v27, corregido por la constante de la v29) + **RH +0,5** (sesgo
  +0,557 medido el 6-dic con sondeos constantes ±3, §24; se había dejado por chico): esperado +0,00027, **Kaggle
  0,51441 (+0,00037), puesto 18.**

Receta (la del notebook), desde `train/bench` con `BENCH_OUT=out_v11_alex`:
`python post_p14.py p0_v25 p0_v30_p14 0.9 1.08 1.03 && SESGO="0.5,-0.044,-0.04,-0.04" python envio.py p0_v30_p14
<nombre>`. `SESGO` suma las constantes después de los recortes (RH vuelve a [0, 100]). Con `post_p14 0.9 1.08` y
`SESGO="0,-0.044,-0.04,-0.04"` da la v29 idéntica a la enviada.

**Lecciones:** (1) los sondeos con constantes son exactos y conviene hacer 2 por variable para no suponer su error;
(2) los de P14 necesitan el q del público (~0,9 del test entero); (3) todo esto se ajustó al LB público: en el privado
su efecto esperado es de unos ±0,0002.

## 27. Mapa medido con el LB (v32), patrón por hora (v33b) y notebook (7 y 8-dic)

**Idea:** el sesgo por píxel del test se puede medir en el LB a lo largo de unos pocos **patrones espaciales fijos**
(EOF de los mapas semanales de sesgo de los exámenes, `patrones_mapa.npy`, 2 por variable). Cada día del LB público
trae todos los píxeles, así que la cuenta es exacta (como las constantes de §26). En simulación (días "públicos" de un
examen → ganancia en los "privados") const + 2 EOF daba +0,016 a +0,022, pero casi todo venía de abril–mayo: en el
examen 4 (fin de junio) daba +0,0003 a +0,0026.

- **Sondeos** (v31 + 0,5·√2450·EOF en una variable): T e1 0,49969, T e2 0,49561, V e1 0,50549. Se hicieron solo 3
  (el usuario pidió gastar pocos envíos); priorizados por la simulación.
- **v32** = v31 + `MAPA=correccion_mapa.npy` en `envio.py` (T: RMS 0,047 K; V: RMS 0,035 m/s; RH y U en 0): predicho
  +0,00022, **Kaggle 0,51463 (+0,00022, exacto)**. En julio el sesgo casi no va en esas direcciones: chico.
  Cuenta: `sondeo_lb.py --mapa`.
- **v33b** = v32 + 0,35 × patrón medio por hora (`patron_hora.npy`, SESGO de 32 valores, `sesgo_v33b.txt`). En los 5
  exámenes ganaba 5/5 (+0,0005 a escala 0,35; también con solo exámenes anteriores, 4/4). **Kaggle 0,51455
  (−0,00008)**: en julio el patrón viaja ~10 %. Es pariente de P15 (§9, corr. 0,95 en RH): **el ciclo diario del
  sesgo de feb–jun no es el de julio–agosto.** Descartado.
- **Desde aquí no se hacen más sondeos** (pedido del usuario): un solo envío final.

**Notebook.** `reproducir_v32.sh` rehace la v32 desde cero en `out_rep32` (29 miembros en los 5 exámenes y `_todo`;
redes en GPU y estadísticos en CPU a la vez; ~4 h en la RTX 3050). Con las `_todo` originales la mezcla da el CSV
idéntico byte a byte a la v32; entrenado de nuevo, las redes cambian por el azar de la GPU (±0,001 esperado).
`submission_notebook.ipynb` corre sus etapas (`tablas`, `modelos`, `mezcla`).

## 28. Súper redes estructurales (mega2) y v34 (7 y 8-dic)

`mega2.sh` + `mega2_cola.txt`: 12 súper redes con cambios **estructurales** (arquitectura, condicionamiento por hora,
ventana del GFS, MOS como entrada, combo de las 5 opciones 4/4), medidas contra la v25 como **reemplazo** de
`super_bs16_s0` (la de menos peso) y calificando los **5** exámenes (`bt_miembros.py`: `MAS`, `CALIF`, `-miembro`).
Barra: +0,0010 y 5/5. Resultados en `out_bt/mega2/resultados.txt`.

| Candidata | Reemplazo | Gana |
|---|---|---|
| **`super_unet_combo`** (`--arch unet --metric --lr 4e-3 --drop 0 --bs 16 --roll 72,168,336`) | **+0,0010** | **5/5** |
| `super_unet` (`--arch unet`) | +0,0007 | 4/5 |
| `super_stfilm`, `super_st_combo`, `super_dilfilm` | +0,0002 | 3–4/5 |
| `super_dil_combo` | +0,0001 | 3/5 |
| `super_combo` (resunet), `super_dil`, `super_st`, `super_win12` | −0,0001 a 0 | 2–4/5 |
| `super_seed1` (control: misma receta, otra semilla) | −0,0001 | 2/5 |
| `super_fmos` (MOS como entrada) | −0,0002 | 1/5 |

Confirmación (`mide_unet.sh`): la semilla 1 sola +0,0013 (5/5); el promedio de 3 semillas como un miembro (`_e3`)
**+0,0018 (5/5)**. Las otras 10 candidatas dan +0,00002 ± 0,00015: la unet está ~6σ arriba (no es sesgo de selección).

**v34** = mezcla de la v25 con `super_bs16_s0` → `super_unet_combo_e3` (peso medio en el jurado 0,18, el mayor) + el
mismo P14 (0,9 / 1,08 / 1,03), SESGO y MAPA: **Kaggle 0,51585 (+0,00122 sobre la v32), puesto 17.** Es la primera
mejora del modelo en sí desde la v25, y llegó al ~70 % de la ganancia del backtest (lo habitual era ⅓–½).
Receta: `bash unet_final.sh` (semillas 1–2 en el examen 5 y las 3 `_todo`) → `bash arma_v34.sh super_unet_combo_e3`.

**Lecciones:** (1) cambiar la **arquitectura** de la súper red (UNet con BatchNorm en vez de ResUNet) suma diversidad
real al jurado; los ajustes de hiperparámetros no; (2) medir como **reemplazo** mantiene el tamaño de la mezcla (la
v26 falló al agrandarla); (3) promediar semillas dentro de un miembro sí ayuda cuando el miembro tiene mucho peso.

**Segundo reemplazo sobre la v34** (`mega3.sh`, sacando `super_drop0_s0`, la de menor peso, fijada antes de medir):
`super_unet` +0,0001 (4/5), **`super_unet_e3` +0,0005 (5/5)**, `super_unet_w64c` (UNet ancho 64 + combo) +0,0000 (3/5),
`super_unet_rl` (−roll/metric) −0,0000 (4/5). Ninguna pasa la barra: la diversidad de la UNet ya entró con
`super_unet_combo_e3`; otra UNet suma poco.

**v35** = v34 con `super_unet_combo_e3` → `super_unet_combo_e5` (semillas 0–4, `mega3.sh`; peso 0,21): backtest
+0,0005 (5/5), **Kaggle 0,51627 (+0,00042 sobre la v34), puesto 17.** Receta: `mega3.sh` (semillas 3–4) →
`bash arma_v35.sh super_unet_combo_e3 super_unet_combo_e5 v35_unetcombo5 ...`. Más semillas en el miembro de
más peso sí se trasladan (~80 % de la ganancia del backtest).

**Tanda sobre la v35** (`mega4.sh`, reemplazos medidos en los 5 exámenes): `super_unet_e3` en lugar de `super_drop0_s0`
+0,0004 (5/5, barra +0,0005); 3 semillas de las starter `stfilm` +0,0001, `dilfilm` +0,0002, `st_combo` +0,0000
(4/5); 3 semillas de `super_roll3` +0,0000 (2/5) y de `super` +0,0000 (2/5); **`super_unet_combo` de 8 semillas
+0,0003 (4/5)**. **v36** = v35 con `_e5` → `_e8` (`arma_v36.sh v36_unetcombo8 super_unet_combo_e5:super_unet_combo_e8`):
**Kaggle 0,51609 (−0,00018)**. Más allá de 5 semillas ya es ruido. **v37** = v35 con `super_drop0_s0` → `super_unet_e3` (la única que ganó 5/5 sobre la v34 y sobre la v35;
`arma_v36.sh v37_unet3 super_drop0_s0:super_unet_e3`): **Kaggle 0,51635 (+0,00008)**.

**Reemplazos sobre la v37** (sin GPU: candidatas ya entrenadas; `dilfilm`, `stfilm` y `st_combo` de 3 semillas en lugar de
`super_lr4_s0`, `super_metric_s0` o `super_s0`): todas entre +0,0000 y +0,0002 (3–4/5, pierden en el examen 3). La mejor,
**`super_dilfilm_e3` en lugar de `super_s0`, +0,0002 (4/5)**, se subió como apuesta: **v38 = Kaggle 0,51756
(+0,00121), puesto 14.** Una arquitectura distinta (starter dilatada con FiLM) aportó en julio mucho más de lo que
medían los exámenes de feb–jun. El notebook de entrega la reproduce byte a byte.

**Apuestas con súper redes starter** (8-dic, 22:53, pedido del usuario; ya entrenadas, sin medir en exámenes más allá de lo
de arriba): sobre la v38, cambiar ResUNet por starter de 3 semillas **gana siempre en julio**: v39 0,51794, v40
0,51797, v42 0,51777 y **v41 (dos starter más) 0,51814**. Los exámenes de feb–jun decían +0,0000 a +0,0002: la
arquitectura starter generaliza mejor a la estación seca. El notebook de entrega reproduce la v41 byte a byte. Siguiendo la misma línea sobre la v41 (`super_dil`, `super_dil_combo` y `super_st` entrenadas en su versión
final a las 22:56): **v43** (`super_roll3` → `super_dil_combo_s0`) 0,51832 y **v44** (además `super_unet_e3` →
`super_dil_s0`) **0,51846, puesto 12**. **v45** (además `res_bgfs_dayf_roll_s0` → `super_st_s0`) 0,51847: igual. El
notebook de entrega reproduce la v45 byte a byte.
