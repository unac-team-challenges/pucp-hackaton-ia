# Ideas descartadas (no repetir)

Todo lo que se probó para mejorar el modelo y **no funcionó**, con su número y el motivo. Detalle en
`plan_mejora_gpu.md` (§ entre paréntesis).

**Cómo se midió:**
- Desde el 4-dic, con el **backtest de 4 exámenes**: 1–15 may, 16–31 may, 1–15 jun y 16–30 jun, cada uno con 15 días
  de hueco, como el test.
- Una idea entra solo si gana en **3 o 4 de los 4 exámenes**.
- Los números son el cambio en el puntaje promedio (score = 1 − media(RMSE/C)).
- Kaggle refleja entre ⅓ y ½ de esa ganancia.

---

## 1. Correcciones al final (después de mezclar)

| Idea | Resultado | Por qué falló |
|---|---|---|
| **P15**: restar el sesgo medio del mapa por hora y variable (§9) | En val +0,0047; **en Kaggle v13 = 0,50596 (−0,0019)** | El sesgo de 16–30 jun no es el de julio–agosto. Las correcciones de nivel no viajan al test. |
| **Corregir el nivel de RH del test** (sondeo en el LB con ±3, §24) | Sesgo +0,56 puntos → +0,0002 | No falló: no se envió por chico. **Entró en la v31 (§26).** |
| **P14 de U más débil** (0,85, v27, §26) | **Kaggle −0,00264** | La anomalía semanal de U es real: achicarla pierde. El óptimo es ~1,035 (v31). |
| **Quitar el recorte al rango del train** en `envio.py` (§24) | Exámenes +0,0011 (3/4), **Kaggle −0,00024** | En el test, lo que cae fuera del rango es exceso de la predicción, no estación real. |
| Restar el sesgo por píxel (§9) | −0,019 | Es el clima de esos días, no un error fijo del modelo. |
| **Patrón medio por hora** ×0,35 sobre la v32 (v33b, §27) | Exámenes +0,0005 (5/5), **Kaggle −0,00008** | Como P15: el ciclo diario del sesgo de feb–jun no viaja a julio–agosto (~10 %). |
| **Mapa por patrones (EOF) medido con el LB** (v32, §27) | Simulación +0,016 a +0,022; **Kaggle +0,00022** | No falló, entró en la v32: medido en el propio test es exacto, pero en julio el sesgo casi no va en esas direcciones. |
| **8 semillas de `super_unet_combo`** (v36, §28) | Exámenes +0,0003 (4/5), **Kaggle −0,00018** | De 3 a 5 semillas sí sumó (+0,00042); más allá ya es ruido. |
| P14 más fuerte: RH 0,8 / T 1,1 (§14) | −0,0038 | Ganaba solo en el examen 4, el único que se usaba antes. |
| P14 reajustado con el jurado nuevo (§17) | Ninguna de 13 variantes gana 4/4. RH 0,95: +0,0004, pero pierde −0,0032 en el examen 4 | P14 (0,9 / 1,15) ya está en su punto. |
| "Estirar" las predicciones (×1,05, ×1,10) para hacerlas más nítidas (§17) | −0,0010 a +0,0005, nunca 4/4 | Las predicciones son suaves porque no hay información para más detalle: la pendiente es ≈ 1. |
| **P14 de RH con un solo sondeo** (a 0,9 → 0,919, §25) | Predicho +0,00015, **Kaggle −0,00013** | Con un sondeo hay que suponer que el LB público es una muestra al azar; no lo es. RH 0,9 ya está en su punto. |
| Suavizar los mapas (§14) | Pierde | — |
| **Suavizar en el tiempo** (mezclar con ±3 h) (§23) | −0,0028 a −0,097, 0/4 | Los cambios cada 3 h son el ciclo del día, no ruido. |
| **Corregir el nivel con el GFS del propio periodo** (cuánto más frío o seco viene el GFS frente al train → cuánto cambia el WRF) (§19) | 8 variantes: −0,0028 a +0,0001, todas pierden en el examen 4 | El nivel general de la estación ya está bien (techo +0,007). El error grande es el nivel **local** de cada semana (techo +0,09), que el GFS medio no explica. |

## 2. El jurado (cómo se combinan los modelos)

| Idea | Resultado | Por qué falló |
|---|---|---|
| **Podar el jurado** a 8, 10 o 12 miembros (§21) | −0,0047 / −0,0027 / −0,0009 | Los miembros "débiles" aportan diversidad. |
| Otro shrink (0 o 0,6), pesos iguales, un solo peso para todas las horas (§14) | Todos pierden | El jurado por hora y variable con shrink 0,3 es el óptimo. |
| **Un juego de pesos por franja de altura** (2, 3 o 4 zonas) (§16) | −0,0004 / −0,0006 / −0,0007 | Partir el mapa le quita datos a cada juego de pesos, y el jurado aprende ruido. |
| Jurado por **tipo de día** (2 o 3 tipos según el viento medio del GFS) y horas vecinas que comparten pesos (4 o 5 grupos) (§20) | −0,0011 / −0,0010 · −0,0003 / −0,0002 | Partir los datos le quita información a cada juego de pesos; juntar horas mezcla comportamientos distintos. |
| Jurado con **más peso a las semanas recientes** (τ 30, 60, 120 días) (§23) | −0,0009 / −0,0004 / −0,0001, 0/4 | Más datos gana a datos más recientes. |
| **Miembros viejos con el jurado de la v25** (lección 5; 12 candidatos con exámenes hechos, §26) | Ninguno pasa +0,0010. Los mejores, `res_bgfs_dayf_roll14` +0,0004 (3/4) y `res_bgfs_dayf_noche_roll14` +0,0003 (4/4), son los de la v21 | Ya bajaron en Kaggle (v21). Esta vez la lección 5 no se cumplió. |
| Jurado que aprende también de **1–15 abr** (examen 6) (§16) | −0,0007 (todo abril: −0,0001) | Las redes de ese examen tienen solo 27 días de train: le enseñan mal al jurado. El óptimo es exámenes 1–5 (~10 semanas). |

## 3. Cómo se entrenan las redes

| Idea | Resultado | Por qué falló |
|---|---|---|
| **Menos épocas** (10 en vez de 25) (§11, §12) | En val +0,0016 sobre la de 25; **en Kaggle v14 = 0,50620** | Falso positivo: solo ganaba en 16–30 jun. En mayo rinde mucho menos. Con las 7 redes a 10 épocas, la mezcla empeora. |
| Más o menos peso a lo reciente en `res_bgfs` (τ 15, 30, 60 con `--wmj`, 40 épocas) (§10) | −0,0001 a +0,0006 | Las redes que corrigen al GFS ya están saturadas. |
| Más semillas: `res_bgfsb`, `st_full_dayf_s1`, y la 2.ª semilla de las 3 redes del día con más peso (§8, §16, §19) | +0,0004 / +0,0001 / las 3 juntas +0,0001 (2/4) | Ruido, no información nueva. |
| ResUNet más ancha (`res_w48`) (§7) | +0,0001 | Más capacidad no ayuda: el límite es la información, no la red. |
| Otras redes que corrigen al GFS: `st_bgfs`, `unet_bgfs`, `fu_dil_bgfs` (§7, §8) | 0 / +0,0002 / −0,0002 | Repiten lo que ya hace `res_bgfs`. |
| `res_bgfs_met`, `res_bgfs_vv` (variantes de viento) (§11) | Se pisan con `res_bgfs_vw` | Misma información que la especialista en viento. |
| Versión "del día" de `unet_full`, `res_full` y `res_bgfs_t60` (§14, §16) | −0,0002 / −0,0002 / 0 (con el jurado de 10 semanas) | Ya hay 4 redes del día: no agregan nada distinto. |
| Especialista de la tarde (`--hfocus 15,18,21`) (§15) | +0,0000 | La de la noche sí entró (v17). En la tarde, el GFS no tiene la información. |
| **Atención en la súper red** (`--attn`, bloque transformer en el cuello) (§23) | +0,0001 (2/4); sola gana en 3 exámenes y pierde en 2 | Con ~100 días no hay datos para que la atención aprenda algo que la UNet no vea ya. |
| **Ruido en la entrada** de la súper red (`--noise` 0,1 y 0,2) (§23) | −0,0001 / −0,0001 (2/4, 1/4) | `drop` y `wd` ya regularizan: el ruido solo quita información. |
| **Bagging de la súper red** (3 redes, cada una sin un 20 % distinto de los días) (§23) | Juntas −0,0002 (2/4); sola la mejor +0,0002 | Quitar días cuesta más que la diversidad que agrega. Más datos siempre gana. |
| **Mega test: 24 ajustes de la súper red** (épocas, ancho, lr, drop, wd, bs, pesos, memoria, base; §25) | −0,0003 a +0,0004; ninguna llega a +0,0010 | Lo que suma es tener otra súper red en la mezcla, no el ajuste. |
| **8 súper redes en vez de 5** (v26, §25) | Exámenes +0,0012 (4/4), **Kaggle −0,00031** frente a la v25 | Pasado cierto punto, más redes parecidas sobreajustan el jurado a feb–jun. |
| Red de 24 h juntas (§14) | No se construyó | Misma información que `--day full`. |

## 4. Variables nuevas

| Idea | Resultado | Por qué falló |
|---|---|---|
| **Variables del valle** (`valle.py`: viento a lo largo y a través del eje del valle, ladera calentada por el sol, gradientes del GFS) en ResUNet (§13, §16) | `res_bgfs_valle` 0, `res_bgfs_vw_valle` −0,0002 | **El error del viento V no baja** (0,77 → 0,77). La física del valle no está en el GFS de 28 km. *(La versión con la starter, `st_full_valle`, sí entró en la v18: +0,0003.)* |

## 5. Modelos estadísticos

| Idea | Resultado | Por qué falló |
|---|---|---|
| **LightGBM ampliado** (`ext_lgb.py`: GFS del día, memoria lenta, relieve; §22), también con `linear_tree`, con base lineal y solo para el viento | −0,0005 (1/4) · solo viento +0,0001 (2/4) | Mira píxel por píxel: falla en la temperatura de junio (RMSE/C 0,85 frente a 0,53 de la súper red). En el viento empata con las redes, pero no aporta nada nuevo. |
| Peso a lo reciente (τ) en ridge, análogos y EOF (§11) | Ridge τ 60/30: no mejora. `analog_t30`: +0,0004 | Lo viejo no estorba: más datos ganan a datos más recientes. |
| **v21: memoria de 14 días** (`res_bgfs_dayf_roll14` + `res_bgfs_dayf_noche_roll14`) (§20) | Backtest +0,0011 (4/4), **Kaggle −0,0008** | Probable sobreajuste a los exámenes tras más de 40 pruebas, y/o ruido del LB público. |
| **v23: súper red especialista en viento** (`super_vw`) y de la noche (`super_noche`) (§21) | Backtest +0,0005 (4/4), **Kaggle −0,0001** / −0,0000 (1/4) | La súper red ya ve el día completo y el viento: especializarla no suma. |
| Memoria lenta sin día completo (`res_bgfs_roll`), en la especialista en viento (`res_bgfs_vw_dayf_roll`) y de 30 días (`res_bgfs_dayf_roll30`) (§20) | −0,0001 / +0,0003 (2/4) / −0,0001 | La memoria solo suma junto con el día completo, y hasta 14 días. |
| Memoria lenta en la ridge (`ext_linc_gf3m`, `gf3m7`: medias del GFS de 24 h, 3 y 7 días) (§20) | 0,0000 / −0,0001 | La memoria solo les sirve a las ResUNet que corrigen al GFS (v20). |
| GFS crudo y climatología como miembros del jurado (§20) | +0,0004 (irregular) / −0,0015 | Lo que aportan ya lo traen los otros miembros. |
| **Análogos del día** (`DIA=1`: buscar días con un GFS parecido de 00 a 21 UTC) (§18) | −0,0003 | Probable causa: con ~100 días de train hay pocos días "parecidos" de verdad. |
| `ext_eof_ncl10` (quitado en la v17) (§15) | −0,0003 al quitarlo | No es un descarte de idea: no está en los exámenes (su cadena es muy larga), y sin él el jurado de 8 semanas gana mucho más. |

## 6. El viento norte-sur (V): la ruta está agotada (§17, §18)

Es la variable peor predicha: le quita apenas el 15 % del error a la climatología, y a las 16 h de Perú no le gana. Se
probó todo esto:

- Especialista en viento (`--vw`) → entró (v15), pero mejora más a U que a V.
- Red casi pura de viento (`--vw 0.1,0.1,1.9,1.9`) → U +0,0003, **V 0**.
- Variables del valle → V no baja.
- Especialista de la tarde → 0.
- Análogos del día → −0,0003.
- Ridge del día (`ext_linc_gfd`) → ayuda a RH y T, no a V.
- Jurado por zona → peor.
- Horas futuras del GFS → descartado por Alex.

**Dónde falla** (`diagnostico_v18_viento.png`): V falla **parejo en todo el mapa**, sin importar la altura ni la
pendiente. El viento norte-sur de la tarde lo generan circulaciones locales de pocos km (laderas calentadas, brisas
del valle) que el GFS no trae. **Es el límite de estos datos, no del modelo.** La v19 (ridge del día + red de viento)
subió apenas +0,0001 en Kaggle y lo confirma.

## 7. Descartado por Alex antes del 3-dic (`train/investigacion/34_orientacion_tras_D2.md`)

- Horas futuras del GFS.
- Afinar con los últimos días (`--ftlast`).
- Pseudo-etiquetas.
- Apilado con árboles ("data forest") y LightGBM.
- `--dil` como red sola.
- `res_ncl10` y `res_fl`: pierden con hueco.
- Optimizadores Muon y SOAP.
- Pérdidas espectrales.
- Difusión y modelos preentrenados de clima: piden variables que no tenemos.
- Ventanas de ±24/±48 h.

---

## Lecciones (para no volver a caer)

0. **Los exámenes también se gastan.** La v21 ganaba +0,0011 en los 4 exámenes y bajó −0,0008 en Kaggle. Después de
   más de 40 pruebas contra los mismos exámenes, mejoras de +0,001 ya no son confiables. Para seguir habría que
   usar exámenes nuevos que nunca se hayan mirado.

1. **Medir con 2 semanas engaña.** Así se eligieron la v13 y la v14, y las dos bajaron en Kaggle. Con 4 exámenes, todo
   lo que se eligió subió.
2. **Las correcciones de "nivel" no viajan.** El sesgo de junio no es el de julio–agosto (P15, P14 más fuerte, sesgo
   por píxel). Vale para niveles **estimados en feb–jun**: los medidos en el propio test con el LB (v24, v28, v29, v31)
   sí funcionaron en el LB público.
6. **Los sondeos con constantes son exactos; los de P14 no.** Una constante cambia el error igual en cualquier grupo de
   filas. P14 cambia distinto cada semana, y el LB público tiene ~10 % menos anomalía semanal que el test entero (§26).
3. **Lo que no gana en 3–4 de 4 exámenes es ruido**, aunque el promedio sea positivo (10 épocas, P14 0,8/1,1).
4. **Más capacidad o más semillas no ayudan.** El límite es la información que trae el GFS, no el tamaño de la red.
5. **Una idea descartada puede volver si cambia el jurado.** `fu_dil_dayf` y `st_full_valle` no entraban con el jurado
   de 2 semanas y sí con el de 10 (v18). Si el jurado vuelve a cambiar, vale la pena reprobarlas con `bt_miembros.py`.
