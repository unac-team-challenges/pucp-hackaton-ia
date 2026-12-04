# 33 · Envíos diagnósticos: usar el LB para orientar la investigación (2-dic)

Decisión del usuario (2-dic): **los envíos se reservan para preguntas concretas** cuya respuesta cambie hacia dónde
investigar. No se gastan en "v10 A + un miembro" (+0.001 local ≈ +0.0005 LB: se pierde en el ruido).

## 1. Lo que ya respondió el LB (historial)

| Envío | LB | Lección |
|---|---|---|
| cal1 R10 (miembros hasta 15-jun) | 0.47329 | — |
| cal2 R10 con estadísticos reentrenados hasta 30-jun | 0.48426 | +0.011 solo por acercar el fin del train al test |
| P0 R12 completo (todo hasta 30-jun) | 0.50069 | +0.016 más: **la cercanía en el tiempo es la palanca mayor** |
| P14 a_RH 0.9 | 0.50258 | +0.002: corregir el nivel del periodo |
| F2 + T×1.15 / v9 / v10 A | 0.50451 / 0.50519 / 0.50622 | +0.0005–0.002 por paso; LB ≈ 0.47 × Δ local sin hueco |

## 2. Pregunta abierta que decide el plan de la GPU

**¿El test se comporta como "sin hueco" (manda la calidad de la red) o como "hueco largo" (manda la robustez al
paso del tiempo)?** El test está 2–35 días después del fin del train. Localmente las dos familias de miembros
pesan distinto según el hueco (`borrador/bench/ext/diag_redes.py`, F2 + P14):

| Mezcla | sin hueco | con hueco |
|---|---|---|
| v10 A completa | 0.4945 | 0.4613 |
| D1 · solo estadísticos (analog, eof, mos_h_t60, linc_gf3, eof_ncl10) | 0.4750 (−0.0195) | 0.4486 (−0.0127) |
| D2 · solo redes (unet_nodoy, unet_full_s0, st_full_e2, fu_tau60_s0, fu_dil_s0, res_full_s0) | 0.4858 (−0.0087) | 0.4420 (−0.0193) |

Sin hueco ganan las redes; con hueco ganan los estadísticos. El LB dice cuál de los dos mundos es el test.

## 3. Envíos listos (NO subidos: falta el OK del usuario)

Armados con `ext/diag_arma.py` (autocontrol: el mismo procedimiento con v10 A reproduce `p0_v10a` con |dif| 0.0),
P14 [0.9, 1.15] con `post_p14.py` (control contra `p0_v10a_p14t09`: |dif| 0.0) y `envio.py` (ids y orden verificados).

| Envío | Archivo | LB esperado si el test es "sin hueco" | si es "hueco largo" |
|---|---|---|---|
| D1 solo estadísticos | `submits/tigers_diag_est_p14t09.csv.zip` | ≈ 0.497 | ≈ 0.501 |
| D2 solo redes | `submits/tigers_diag_red_p14t09.csv.zip` | ≈ 0.502 | ≈ 0.498 |

Cálculo: 0.50622 − razón × Δ local (razón 0.47 sin hueco, 0.42 con hueco; `30` §12).

## 4. Regla de decisión (fijada ANTES de ver el LB)

- **D2 > D1 por ≥ 0.002** → el test se parece a "sin hueco". Para el investigador: invertir la GPU en las redes
  (más semillas, ResUNet más ancha, NCL en red, receta G1–G5 de `31`).
- **D1 > D2 por ≥ 0.002** → el test se parece a "hueco largo". Invertir en robustez temporal: reentrenar todo hasta el
  30-jun (ya se hace), peso de recencia (τ), miembros con objetivo sobre el GFS (linc), corrección de nivel (P14),
  y redes entrenadas con la vara "con hueco" (`_g0601`) como criterio de selección.
- **|D1 − D2| < 0.002** → las dos familias transfieren parecido; la mezcla equilibrada actual es correcta y el margen
  está en miembros nuevos de las dos familias por igual.
- La suma de las dos caídas frente a v10 A también se lee: si es mucho menor que la local, la mezcla local
  sobreestima la ganancia de combinar (pesos sobreajustados a la val).

Costo: 2 envíos (cupo del 2-dic: 4; se renueva a las 19:00 Lima). No cambian la versión final: es información.

## 5. Revisión (2-dic 12:50): basta con D2

Con la razón LB/local real (0.34–0.58 en 4 envíos), los rangos esperados quedan:

| Envío | Caída si "sin hueco" | Caída si "hueco largo" | ¿Decide solo? |
|---|---|---|---|
| D1 | −0.0066 a −0.0113 | −0.0043 a −0.0074 | No (se solapan) |
| **D2** | −0.0030 a −0.0050 | −0.0066 a −0.0112 | **Sí** |

Regla final: D2 ≥ 0.501 → el test premia a las redes; D2 ≤ 0.499 → premia la robustez temporal; entre medio, empate.
Límites: no explica el porqué (D1 y D2 difieren en varias cosas a la vez); orienta dónde gastar la GPU, no qué
fórmula crear. Indicio previo: `st_full_e2` sola dio val 0.4503 y LB 0.4520 (las redes no se desploman en el test).

## 6. Resultado de D2 (subido 2-dic con OK del usuario; ref 59264847, sha 338b799d)

**LB 0.49560** (v10 A 0.50622): caída **−0.0106**. Cae en la zona "hueco largo" (≤ 0.499), cerca de su extremo bajo.

| Lectura | Valor | Qué significa |
|---|---|---|
| Caída LB / caída local sin hueco (−0.0087) | **1.22** | Imposible si el test fuera "sin hueco" (ahí la razón es 0.34–0.58): sin los estadísticos, las redes pierden en el test más de lo que la val normal predice |
| Caída LB / caída local con hueco (−0.0193) | 0.55 | Dentro del rango de siempre: **la vara "con hueco" predice bien el test** |

**Conclusión para el investigador:**
1. El test premia la **robustez al paso del tiempo**. La métrica que manda es la medida **con hueco** (`_g0601`);
   la "sin hueco" sobreestima a las redes. Toda selección de miembros, recetas y pesos debe decidirse con hueco.
2. Los miembros estadísticos (analog, eof, mos_h_t60, linc, eof_ncl10) son los que sostienen el LB en el test.
   Prioridad: objetivos sobre el GFS (linc), memoria reciente (τ), reentrenar con lo último (P0), corrección de nivel (P14).
3. En la GPU: no buscar redes más grandes o más semillas por su val normal. Buscar redes que ganen **con hueco**
   (entrenar con hueco, recencia, objetivos residuales sobre el GFS o sobre los estadísticos).
4. Pesos de la mezcla más cargados a la val con hueco (F2 con wG 0.65–1.0): medido, **no mejora** (con hueco +0.0000 a −0.0007; `ext/wg_v10a.out`). F2 con wG 0.5 ya es lo correcto: el margen está en los miembros, no en los pesos.
