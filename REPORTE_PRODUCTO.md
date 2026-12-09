# Reporte del producto · Alli (TheTigers)

**Integrantes:** [Nombre 1], [Nombre 2], [Nombre 3], [Nombre 4]
**Producto:** https://a-que-hora-fumigo.vercel.app · también corre en local sin internet: ver «Cómo correrlo» en el README
**Video pitch:** [link de YouTube, no listado]

---

## 1. ¿Qué modelo o arquitectura usaron?

Una mezcla de modelos que se equivocan de forma distinta. Siete redes convolucionales (U-Net, ResNet y variantes de la
CNN del starter) reciben las 4 variables del GFS, el relieve, tablas físicas derivadas y el estado a las 00 UTC, y
predicen la diferencia con un modelo lineal por píxel y hora. A eso se suman ese modelo lineal y dos modelos EOF/PCA con
ridge. Una capa final combina todo con pesos no negativos por hora UTC y por variable, aprendidos en validación.

Validamos con un corte temporal que imita al test: entrenamos hasta el 1 de junio y medimos del 16 al 30 de junio
(con hueco, como el test, que empieza días después del fin del train). Nunca usamos separación aleatoria. Para el envío,
cada modelo se reentrena con todo el periodo de entrenamiento sin cambiar los pesos de la mezcla.

| | |
|---|---|
| Arquitectura | Mezcla de 7 redes convolucionales (U-Net/ResNet/CNN) + modelo lineal por píxel y hora + 2 EOF con ridge |
| Parámetros / tamaño de los pesos | 91 MB en total en `models/`, con su huella SHA-256 en `models/SHA256SUMS` |
| Score en el leaderboard público | 0,50622 (v10a, envío 10: el que reproduce el notebook y carga el producto) |
| Score en tu validación local | 0,4592 la mezcla completa; 0,4517 la parte que usa el producto (val 16–30 jun, con hueco) |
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

La parte de la mezcla que viaja al producto son 9 de los 11 miembros: los análogos y un modelo lineal dual necesitan las
muestras del entrenamiento al predecir y esa data no se redistribuye. Su score en validación está en la tabla de arriba.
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

Con más tiempo: corregir el sesgo con las estaciones, avisos por Telegram por pueblo sin datos personales, textos en
quechua revisados por hablantes y probarlo con productores de Carhuaz junto con la agencia agraria.
