# 32 · "Data forest": apilar los modelos con bosques de árboles (2-dic)

Pedido del usuario: probar el "dataforest" para combinar los modelos de forma compleja y subir el LB.
Se interpretó como **apilado (stacking) con bosques de árboles** (Random Forest / LightGBM) sobre los miembros de la
mezcla. Base de comparación: **v10 A** (LB 0.50622; val 0.4945 sin hueco, 0.4613 con hueco, tras F2 + P14).
Vara: `ext/fus.py` (sin / con hueco, bloques 7 + 7 días); puerta de envío: Δ ≥ +0.001 en ambas y en los 2 bloques.

## Resumen

| # | Variante | Dónde aprende | Δ sin hueco | Δ con hueco | Estado |
|---|---|---|---|---|---|
| B1 | Bosque de contraste gbdt (a = 0.5) | 7 días de val | −0.0054 | −0.0064 | **Cerrada** |
| B2 | Bosque de contraste rf (a = 0.5) | 7 días de val | −0.0028 | −0.0028 | **Cerrada** |
| B3 | Control "nivel" = P15 tal cual (a = 0.5) | 7 días de val | −0.0044 | −0.0016 | **Cerrada** (A +0.000/+0.002, B −0.009/−0.005) |
| B4 | Bosque de contraste muy regularizado (4 hojas, ≥ 30 000 por hoja) | 7 días de val | −0.0019 | −0.0017 | **Cerrada** (negativa en los 2 bloques) |
| B5 | **Bosque tabular** (miembro nuevo; solo: 0.4584 / 0.4197) | ~110 días de train | −0.0001 | +0.0001 | **Cerrada**: el mejor miembro suelto, pero redundante con stk + linc |
| B6 | Bosque tabular NCL λ = 1 (solo: 0.4155 / 0.3595) | ~110 días de train | −0.0004 | −0.0002 | **Cerrada** |

**Veredicto:** el apilado con árboles no sube el score de v10 A en ninguna forma. No entra en la versión final.
Para el investigador: el margen no está en cómo se combinan los miembros (la NNLS por hora ya es casi óptima con 14 días
de val), sino en miembros nuevos con **otro objetivo** (NCL, residuo sobre el GFS).

## 1. Por qué el apilado de árboles sobre la val no sirve aquí

- P15 (`25` §P15) ya lo había probado: ganaba +0.009, pero solo porque aprendía el sesgo fijo píxel·hora de una
  semana y lo copiaba a la siguiente. Sobre v10 A, que ya trae P14 (corrige el nivel del periodo), ese truco
  ahora **pierde** (B3).
- B1/B2 quitan el nivel (objetivo y entradas sin la media por píxel·hora del bloque; salida igual), así que solo
  pueden aprender "qué miembro acierta según la situación del día". Pierden en los 2 bloques y en las 2 medidas.
- Causa: la val tiene 14 días (7 por bloque). Los 2450 píxeles de un mapa están muy correlacionados, así que la
  muestra efectiva es de ~56 mapas por bloque (7 días × 8 horas). Un bosque memoriza esos mapas.
  La mezcla actual (NNLS por hora y variable, encogida 0.3) funciona justo porque tiene muy pocos grados de libertad.
- Código: `borrador/bench/ext/ext_bosque.py` (salida en `ext_bosque.out`).

## 2. B4 · bosque muy regularizado

`ext_bosque.py reg` → `ext_bosque_reg.out`: a = 0.5 −0.0019 / −0.0017; a = 1 −0.0051 / −0.0045. Ni con árboles de 4 hojas gana.

## 3. B5 · bosque tabular: el bosque aprende en el train, no en la val

Idea: que el bosque tenga datos de verdad. Se entrena con las ~2575 horas del train (las 24 h, 1/6 de los píxeles)
sobre **tablas fuera de pliegue** de los miembros estadísticos, que existen para todo el train:
`ext_tab_stk` (mezcla estadística), `tab_linc` (ridge de campo completo), GFS bilineal (`tab_gfs`), más la media
5×5 del GFS y la hora. Objetivo: Y − linc. Así la val queda limpia y el bosque entra como **miembro** nuevo de la mezcla.
Código: `borrador/bench/ext/ext_bosque_tab.py` → `out/ext_bosq_tab{,_g0601}.npz` (NCL=1 → `ext_bosq_tab_ncl10*`).
Medida: `EXTRA='ext_linc_gf3 ext_eof_ncl10' python ext/ext_f_linc_comb.py 'ext_bosq_tab'` (salidas `ext_bosque_tab_comb.out`, `ext_bosque_tab_ncl.out`).

- Solo: **0.4584** sin hueco y **0.4197** con hueco (`res_full_s0`: 0.3855 con hueco). Es el mejor miembro suelto medido.
- Dentro de v10 A: −0.0001 [−0.0004, +0.0001] / +0.0001 [−0.0002, +0.0004]. No aporta: sus entradas (stk, linc, GFS) ya están en la mezcla.
- Con NCL λ = 1 (objetivo que castiga parecerse a stk): −0.0004 / −0.0002.
- Uso posible fuera de la mezcla: como **base** de una red (`--base`), igual que se probó con linc. No se prioriza.
