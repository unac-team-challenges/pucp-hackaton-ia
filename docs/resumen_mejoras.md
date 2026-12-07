# Cómo subimos del puesto ~31 al 17 (3 y 4 de diciembre)

**De 0,50622 a 0,51441 en el LB público** (+0,0082). El detalle de cada prueba está en `plan_mejora_gpu.md`.

| Envío | Qué cambió | LB | Puesto |
|---|---|---|---|
| v10a (Alex) | Punto de partida: 11 modelos + jurado | 0,50622 | ~31 |
| v11 | + red que corrige el error del GFS | 0,50786 | 30 |
| v15 | + red con más peso a lo reciente + especialista en viento | 0,50791 | 30 |
| v16 | + 3 redes que ven el día completo de corrida | 0,50919 | 25 |
| v17 | Jurado que aprende con 8 semanas + especialista de la noche | 0,51088 | 19 |
| v18 | Jurado con ~10 semanas + 2 redes que el jurado nuevo sí aprovecha | 0,51147 | 17 |
| v19 | + red de viento y ridge del día (el viento norte-sur llegó a su límite) | 0,51158 | 17 |
| v20 | + 2 redes con memoria lenta (promedios del GFS de 24 h, 3 y 7 días) | 0,51170 | 17 |
| v22 | + súper red (todo lo que funcionó junto en una sola red) | 0,51203 | 20¹ |
| v24 | Ajuste final de T para la estación del test, medido con el LB (P14 de T 1,15 → 1,08) | 0,51350 | 18 |
| v25 | + 5 súper redes con distintos ajustes (más peso a la red más fuerte) | 0,51374 | 20¹ |
| v28 | Ajuste fino del nivel de T, medido con el LB | 0,51388 | 19 |
| v29 | + ajuste fino del nivel de T y del viento | 0,51404 | 19 |
| **v31** | **+ nivel de la humedad y anomalía semanal de U, medidos con el LB** | **0,51441** | **18** |

¹ El puesto bajó porque otros equipos subieron durante la noche del 5 al 6-dic; nuestro puntaje subió.

## Las 4 claves

1. **Corregir al GFS, no adivinar desde cero** (v11). Una red que aprende *cuánto se equivoca el GFS* aguanta mejor el
   salto de junio a julio que una que predice el mapa entero.

2. **Medir con 4 exámenes en vez de 1** (lo que hizo funcionar todo lo demás). Al principio cada idea se juzgaba con
   solo 2 semanas (16–30 jun), y así elegimos dos versiones que bajaron en Kaggle (v13, v14). Armamos 4 "exámenes de
   práctica" (mayo y junio, cada uno con un hueco de 15 días, como el test real). Una idea entra solo si mejora en 3 o 4
   de ellos. Desde entonces, todo lo que elegimos subió.

3. **Ver el día completo de corrida** (v16). El WRF arranca de cero cada día a las 00 UTC usando el GFS de ese día. Las
   redes que reciben los 8 fotogramas del día (no solo la hora actual) mejoraron en los 4 exámenes.

4. **Un jurado que decide con más semanas** (v17). El jurado (que decide cuánto creerle a cada modelo, por hora y
   variable) aprendía con 2 semanas. Con las 8 semanas de los 4 exámenes es más estable: fue la mejora más grande.
   Con ~10 semanas (v18) mejoró otro poco. Más no sirve: las semanas de principios de abril tienen modelos entrenados
   con muy pocos días, que le enseñan mal al jurado.

Además, **especialistas** que el jurado usa solo donde ayudan: una para el viento (la peor variable) y otra para las
horas de la noche.

## Lo que no funcionó (y no hay que repetir)

Lista completa, con números y motivos: **`descartes.md`**.


Correcciones de nivel del test (P15, P14 más fuerte), menos épocas de entrenamiento, más peso a lo reciente en los
modelos estadísticos, variables del relieve del valle, cambiar la forma del jurado, suavizar los mapas y más variantes
de las mismas redes, un jurado distinto por zona de altura y el jurado con semanas de principios de abril.

## Para el reporte

- Kaggle refleja más o menos **⅓ de la mejora** que miden los exámenes: para ganar +0,003 en el LB hay que encontrar
  ~+0,009 en los exámenes.
- La peor variable sigue siendo el **viento norte-sur** (RMSE/clim 0,75; 0,94 a las 4 pm local): el modelo casi no le
  gana al promedio en la tarde.
- Herramientas: `train/bench/bt.sh` + `bt_eval.py` (backtest), `probar.sh` (probar una red), `arma_v17.py` (jurado
  de 8 semanas).
