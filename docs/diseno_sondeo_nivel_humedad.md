# Sondeo del nivel de humedad en el LB (6-dic)

## Para qué

Subir el puntaje de Kaggle desde la v22 (0,51203). Lo que no estábamos viendo es que **el test es la temporada seca**:
la climatología se equivoca 25 puntos de RH (`C_TEST`), y la v22 lo predice 17 puntos más seco que el promedio del
train. Los exámenes (feb–jun) no pueden medir ese nivel. El WRF se seca frente al GFS a medida que avanza la estación
(may −1,8, jun −5,0), pero la v22 en julio da −4,0. Si sigue la tendencia, la v22 está 2–4 puntos demasiado húmeda.
Corregir ese sesgo vale +0,002 a +0,008, mucho más que las mejoras de ±0,0005 de los modelos.

## Objetivos

- Medir con el LB el sesgo medio de RH de la v22 en el test público (β = media(Y − P)).
- Corregirlo si es grande.

**No objetivos:** reentrenar o agregar miembros; tocar T, U o V (no muestran nada raro; quedan para después, si RH sale).

**Anti-objetivo:** sobreajustar el LB público con muchos sondeos. Máximo 2 sondeos más 1 envío final para RH.

## Enfoques considerados

| Enfoque | Costo | Elegido |
|---|---|---|
| **A. Medir el sesgo con el LB** (v22 con RH −δ y +δ) | 3 envíos | **Sí** (lo eligió Leandro) |
| B. Extrapolar la tendencia jun → jul sin el LB | gratis | No: adivina, y "las correcciones de nivel no viajan" |
| C. Como A, para las 4 variables | 9 envíos | No por ahora: T, U y V se ven coherentes con el train |

## Diseño

1. **Sondeos:** sobre `p0_v22_p14t09` (el test de la v22, con P14), se suma δ = ±3 a RH en todo el test, **sin recortar**
   a [0, 100] para que la cuenta sea exacta. Son 2 CSV: `tigers_sondeo_rh_m3`, `tigers_sondeo_rh_p3`.
2. **Cuenta exacta** (solo cambia RH; C = 25,36; s0 = 0,51203; Δ± = s± − s0; a± = 4·C·Δ±):
   - error de RH de la v22: r = (a+² + a−² − 2δ²) / (2·(a+ + a−))
   - sesgo: β = ((r − a−)² − (r − a+)²) / (4δ)   (con r±² = r² ∓ 2δβ + δ²)
   - el LB da 5 decimales: β sale con una precisión de ~0,01 puntos de RH.
3. **Decisión:**
   - si |β| ≥ 1: **v24** = v22 + 0,6·β en RH, recortado a [0, 100]. Se usa el 60 % porque el LB público puede ser otro
     periodo que el privado. Ganancia esperada: de r a √(r² − 0,84·β²).
   - si |β| < 1: no hay nada que ganar. Se documenta y se descarta.
4. Si RH tiene un sesgo grande, proponer lo mismo para T (otros 2 sondeos, con su propio OK).

## Restricciones

- Cada envío necesita el **OK explícito** de Leandro (memoria `envios-kaggle-agrupados`). Hoy quedan 7 envíos; se
  renuevan a las 19:00 de Lima.
- Confirmar que las bases no prohíben usar el LB para medir. P14 se eligió con envíos A/B, de la misma forma.
- Reproducibilidad: la corrección queda como una constante en el notebook (igual que P14), con su origen explicado.

## Queda para el que lo construya

- Script de sondeo y de cuenta (scratch o `train/bench/sondeo_nivel.py`).
- Documentarlo en `plan_mejora_gpu.md` §24 y en el resumen.
