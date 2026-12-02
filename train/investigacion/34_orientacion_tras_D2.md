# 34 · Orientación de la investigación tras el envío D2 (2-dic, 13:00)

**Empieza aquí** si retomas la investigación del modelo. Reemplaza los criterios de selección de `30` y `31`.

## 1. El hecho

| Envío | LB | Lectura |
|---|---|---|
| v10 A (final vigente) | **0.50622** | — |
| D2 = solo las redes de v10 A (mismos pesos F2, mismo P14) | 0.49560 (−0.0106) | caída/Δ local sin hueco = **1.22**; caída/Δ local con hueco = **0.55** |

El test (2-jul a 4-ago, 2–35 días después del fin del train) se comporta como **"hueco largo"**.
La medida local **con hueco** (`_g0601`: entrenado hasta el 31-may, medido en la val 16–30 jun) predice el LB;
la medida **sin hueco** sobreestima a las redes. Detalle: `33_envios_diagnosticos.md` §6.

## 2. Reglas nuevas (obligatorias)

1. **Puerta de un miembro o receta:** Δ **con hueco** ≥ +0.001 sobre v10 A, positivo en los 2 bloques. La medida
   sin hueco solo descarta (si es muy negativa); ya no aprueba nada.
2. **Ranking de redes:** por su aporte con hueco a la mezcla, no por su score suelto en val.
3. **Para predecir el LB:** LB ≈ 0.55 × Δ con hueco.
4. Ningún envío para "v10 A + un miembro" con Δ < +0.004 con hueco: se pierde en el ruido. Envíos solo para preguntas
   (como D2) o para una versión con Δ con hueco claro.

## 3. Hacia dónde investigar (ordenado por evidencia)

| Prioridad | Línea | Evidencia | Qué hacer |
|---|---|---|---|
| 1 | **Cercanía en el tiempo** | P0 (entrenar hasta 30-jun) dio +0.027 LB; es la mayor ganancia de la historia | Todo miembro final se reentrena hasta el 30-jun (`_todo`). Probar peso de recencia τ en las redes (`res_tau60_s0` en curso) y en los estadísticos (τ = 60 ya suma +0.009 al MOS) |
| 2 | **Objetivo residual sobre el GFS** | `linc` (ridge de campo completo, objetivo Y − GFS) +0.0033 con hueco; con objetivo sobre la clim solo +0.0018 | Más miembros con objetivo "Y − GFS" (o sobre linc): variante por variable con su ventana; red con `--base linc` (`res_bl_s0`, sin probar) |
| 3 | **Corrección de nivel del periodo (P14)** | +0.002 LB; el sesgo fijo es el 22–32 % del MSE con hueco | Ya en v10 A. No ajustar con el LB |
| 4 | **Redes entrenadas para el hueco** | D2: las redes solas pierden más de lo esperado en el test | En la GPU: elegir época/semilla/receta por la medida con hueco; probar entrenar con los últimos días con más peso; no buscar redes más grandes ni más semillas por su val normal |

## 4. Cerrado hoy (no repetir)

- **Apilado con árboles ("data forest")**, 6 variantes: `32_bosque_apilado.md`.
- **Pesos de la mezcla cargados a la val con hueco** (wG 0.65–1.0): +0.0000 a −0.0007 con hueco (`ext/wg_v10a.out`).
- **Redes:** `res_ncl10_s0` −0.0016 con hueco; `res_fl_s0` −0.0003; `fu_dayf_s0` −0.0001 (`30` §12.3).

## 5. Estado de la laptop al pausar (2-dic 13:00)

- Cola detenida (2-dic 13:20) porque el usuario necesitó la laptop. Terminadas y guardadas en `borrador/bench/out/`:
  `res_full_s1` (13:09) y `res_dayf_s0` (13:18, sola 0.4446). `res_tau60_s0` se cortó en la época 16/25 (log en
  `out/res_tau60_s0.cortada_ep16_2dic.log`) y volvió al frente de la cola: se reentrena desde cero.
- Pendiente en `borrador/bench/out/cola_viva.txt` (en este orden): `res_tau60_s0`, `res_tau60_s0_g0601` (prioridad 1 de §3),
  `res_full_s1_g0601`, `res_dayf_s0_g0601`, `res_w48_s0`, `res_w48_s0_g0601`. `res_full_s1` y `res_dayf_s0` solo se miden
  cuando exista su `_g0601`.
- Relanzar:
  ```bash
  cd ~/TheTigers/borrador/bench && rm out/cola_viva.stop
  CORES=0-11 PAR=2 NICE=5 NTHREADS=5 setsid nohup ./cola_viva.sh > /dev/null 2>&1 < /dev/null &
  ```
  (Opcional, tercer trabajador: `CORES=12-14 PAR=1 NTHREADS=3`, con el núcleo 15 libre para análisis.)
- Medir una red cuando tenga su par `_g0601`:
  ```bash
  cd ~/TheTigers/borrador/bench/ext && EXTRA='ext_linc_gf3 ext_eof_ncl10' ../../../extras/venv-ml/bin/python ext_f_linc_comb.py res_tau60_s0
  ```
  Triaje rápido sin el par: `python triaje_sin.py <red>` (solo descarta).
