# Reporte del producto · Alli (TheTigers)

**Integrantes:** Alex Josue Ynocencio Callirgos (líder), Sebastian Rodrigo Rabanal Francia, Leandro Zahir Rojas Ortega, Favio Enrique Brañez Choquemamani
**Producto:** https://a-que-hora-fumigo.vercel.app · también corre en local sin internet: ver «Cómo correrlo» en el README
**Video pitch:** https://www.youtube.com/watch?v=aF7u3dvFoUc

---

## 1. ¿Qué modelo o arquitectura usaron?

Una mezcla de modelos que se equivocan de forma distinta: 29 miembros. 24 son redes convolucionales (U-Net, ResUNet,
variantes de la CNN del starter y una red que junta todas las recetas que funcionaron). Reciben las 4 variables del GFS,
el relieve, tablas físicas derivadas, el estado a las 00 UTC y, en las más nuevas, la corrida del día completo y
promedios del GFS de 1 a 14 días; casi todas predicen la corrección de un modelo lineal por píxel y hora o del GFS
interpolado. Los otros 5 son estadísticos: ese modelo lineal, análogos, EOF/PCA con ridge y dos lineales. Un jurado
combina todo con pesos no negativos por hora UTC y por variable, aprendidos en los exámenes de práctica.

Validamos con un corte temporal que imita al test: 5 exámenes de 15 días dentro del train (16-abr a 30-jun), cada uno
con un hueco antes, como el test, que empieza días después del fin del train. Un cambio entraba solo si ganaba en la
mayoría de los exámenes. Nunca usamos separación aleatoria. Para el envío, cada modelo se reentrena con todo el train
sin cambiar los pesos del jurado.

| | |
|---|---|
| Arquitectura | Mezcla de 29 miembros: 24 redes convolucionales (U-Net/ResUNet/CNN) + 5 estadísticos, con jurado por hora y variable |
| Parámetros / tamaño de los pesos | Base de la mezcla, la que corre el producto: 91 MB en `models/`, con huella SHA-256 en `models/SHA256SUMS`. Pesos de las 19 redes restantes no están en el repo; el notebook las regenera con `REUSA = 0` |
| Score en el leaderboard público | 0,51847 (v45, envío final: el que reproduce el notebook). La base que corre el producto (v10a): 0,50622 |
| Score en tu validación local | 0,4592 la base (v10a) completa; 0,4517 la parte que usa el producto (val 16–30 jun, con hueco) |
| Tiempo de inferencia (24 horas de pronóstico) y hardware | ~1,6 s en una laptop sin GPU (112 horas en 7,4 s, CPU, 2 hilos) |

## 2. ¿Para quién es y qué problema le resuelve?

Para el productor de papa del Callejón de Huaylas y Conchucos, y para quien le fumiga. La rancha obliga a aplicar
fungicida unas seis veces por campaña. Si se fumiga con mucho viento, el producto se va a otra parcela; si el aire está
muy seco, la gota se evapora antes de llegar a la hoja. Hoy esa persona decide la hora mirando el cielo o un pronóstico
gratuito de 27 km, que le da la misma hora a todo el valle.

Con el producto abre una página, elige su pueblo y lee una frase: «Fumiga de 9:00 a 12:00». Debajo ve la hora por hora,
hacia dónde lleva el viento lo que aplica y qué tanto acertó esa misma frase en la prueba. Si su chacra está más arriba
o en otra quebrada, marca su ubicación y recibe la hora de ese cuadro de 3 km.

## 3. ¿Cuál es la propuesta de valor del producto?

La hora de fumigar para su ladera y no para un cuadro de 27 km, gratis y en una sola frase. Cada aplicación que se
hace con el viento o el aire equivocados se pierde en parte (deriva o evaporación) y hay que repetirla. En 15 días que el modelo no
vio, la hora verde coincidió con la del modelo físico WRF 9 de cada 10 horas en Carhuaz; el pronóstico global, 3 de cada
10. En toda la sierra de la región: 72 % contra 51 %.

## 4. ¿Por qué tu producto es diferente a algo usual?

Una app de clima da temperatura y viento; el productor tiene que traducirlos a una decisión. Nosotros damos la decisión,
con la regla de fumigación (diferencia psicrométrica ΔT de 2 a 8 °C y viento de 3 a 15 km/h) ya aplicada, y mostramos al
lado lo que diría el pronóstico global sin ajustar, para que se vea qué cambia el modelo.

Lo que una app común no puede dar es la hora de una chacra concreta: «Tu chacra» usa el cuadro de 3 km de la parcela
(por la ubicación del teléfono, que no sale del teléfono) y muestra el corte del terreno entre el pueblo y la chacra.
Ahí se ve por qué la hora cambia unos cientos de metros más arriba: es justo lo que agrega el downscaling.

Además, la confianza se mide y se muestra: comparamos la regla contra 5 estaciones reales del SENAMHI y del aeropuerto de
Anta de julio de 2024 a marzo de 2025 (13 216 horas fuera del entrenamiento): el modelo acertó 64,6 % de las horas y el
pronóstico global 51,8 %. Cada día la página repasa el día anterior contra el METAR del aeropuerto. Funciona sin señal
una vez abierta, se puede instalar en el teléfono, leer en voz alta, imprimir como afiche con QR para la agencia agraria
y copiar como texto para la radio.

## 5. ¿Cómo usa el producto la salida de tu modelo?

Cuatro veces al día un workflow de GitHub Actions baja el GFS de Open-Meteo (la misma fuente y el mismo formato que la X
de Kaggle; lo comprobamos con diferencia 0,000), lo pasa por los mismos pesos del envío (el producto reproduce las
predicciones de Kaggle de cada miembro con diferencia máxima de 3e-5) y obtiene mapas de 3 km de humedad, temperatura y
viento para las próximas 72 horas. Con T y humedad calcula ΔT (bulbo húmedo de Stull, corregido por altitud); con U y V,
la velocidad y la dirección del viento. Aplica la regla en la celda de cada uno de los 10 pueblos y en toda la grilla, y
publica JSON estáticos (`api/v1`, con contrato JSON Schema y OpenAPI). La página solo lee esos JSON: no hay servidor.

El producto corre la base de la v45 con los mismos pesos de `models/`: 8 de sus 10 primeros miembros (6 redes, el
modelo lineal y el EOF). Los análogos y el lineal dual no viajan porque al predecir necesitan las muestras del train, y
esa data no se redistribuye. Las 19 redes que la v45 sumó después necesitan 14 días de historia del GFS y tablas del
valle; llevarlas al producto es el primer paso pendiente. Su score en validación está en la tabla de arriba.
No usamos LLM: los textos salen de plantillas sobre las cifras del modelo. El asistente de la página interpreta la
pregunta con reglas en el navegador (corrige faltas de ortografía, reconoce pueblo, día, hora e intención) y responde con
esas mismas cifras; si no entiende, lo dice en vez de inventar. Así no hay costo por consulta ni riesgo de respuestas
falsas. Los consejos enlazan las guías en las que se basan (SENASA, GRDC, CIP y otras).

## 6. Limitaciones y próximos pasos

- El modelo aprende a imitar al WRF, no a la estación: hereda su sesgo, sobre todo un sesgo frío.
- El viento es la variable más difícil en montaña. Cuando la hora está en el límite, la página la marca «con cuidado».
- La validación es de junio (temporada seca) y de la región del reto. En lluvias, y más allá de 72 horas, baja la
  confianza. La lluvia no sale de nuestro modelo.
- Es un pronóstico experimental hecho por estudiantes: complementa los avisos del SENAMHI, no los reemplaza.

Con más tiempo: llevar al producto las 19 redes de la v45 que aún no corre, corregir el sesgo con las estaciones, avisos por Telegram por pueblo sin datos personales, textos en
quechua revisados por hablantes y probarlo con productores de Carhuaz junto con la agencia agraria.
