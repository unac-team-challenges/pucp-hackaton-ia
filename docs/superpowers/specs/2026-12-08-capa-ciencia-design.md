# Capa «Cómo lo sabemos» y mapa a detalle (diseño, 8-dic-2026)

## Intención

La página es lo que más puntos da (20 valor/UX + 15 uso del modelo). El jurado (docentes de IA) debe ver, sin buscar,
que el modelo existe, de dónde nace (paper PUCP) y qué cambia frente al pronóstico global. El agricultor no debe
perder su lectura de 5 segundos.

## Enfoque elegido: A (decidido por el usuario)

| Enfoque | Qué es | Por qué sí / no |
|---|---|---|
| **A. Portada del agricultor + capa de ciencia debajo** | Frase y cinta arriba; franja «Cómo lo sabemos» y mapa grande debajo | **Elegido.** Respeta «la frase manda» (10_stack/05) y el jurado llega con un scroll |
| B. Mapa como portada | El mapa primero | Rompe la lectura de 5 s y pesa en teléfonos baratos |
| C. Página aparte «Para el jurado» | Todo en otra ruta | Queda escondida |

## Qué se construye

1. **Franja «Cómo lo sabemos»** (debajo de las acciones): tres hechos con su cifra y su fuente, cada uno enlazado:
   - Comparado con 5 estaciones reales (jul-2024 a mar-2025): acierto del modelo frente al GFS (de `validacion.json`).
   - En este pueblo, en la prueba de junio: n de 10 frente a m de 10 (de `confianza`).
   - El mismo modelo del envío a Kaggle: huella SHA-256 corta del archivo de la mezcla → `/estado`.
   - Botón **«Leer el paper»** con la cita (Carhuancho, Villanueva, Yarlequé y Príncipe, 2025, *AI in Geosciences* 6,
     100143) → `https://doi.org/10.1016/j.aiig.2025.100143` (DOI verificado en Crossref, `investigacion/`).
2. **Mapa a detalle** (reemplaza los 3 paneles chicos):
   - Un panel grande: **relieve sombreado** del DEM (calculado una vez en el navegador) y encima las clases con
     transparencia; los **10 pueblos con nombre**; el elegido resaltado; tocar un pueblo lo elige.
   - Conmutador **«Nuestro modelo (3 km) | Pronóstico global (27 km)»** sobre la misma grilla y colores: el argumento
     del downscaling se ve. Línea con la cifra: «a esta hora, el modelo cambia la clase en X % de la región».
   - **Cono de deriva** desde el pueblo elegido a la hora elegida (orientativo; texto «dirección del viento»).
   - Lectura de la celda al pasar o tocar: cota, clase, T y viento. Teclado y lector de pantalla con la misma info.
   - Deslizador de hora con la hora hablada; las partículas de viento 27 km vs 3 km quedan debajo, más grandes.
3. **Motor:** `grilla.json` suma `clase_gfs` por hora (opcional en el esquema v1, mismo patrón que `clase`), con
   la clase del GFS interpolado a 3 km y la misma regla y cota que usa el pueblo (`cg`).

## No-objetivos y anti-objetivos

- Sin 3D, sin imagen satelital, sin teselas (MapLibre) en esta ronda.
- Fallaría si: el mapa tapa la frase en la primera pantalla, pesa > 30 KB extra de JS en la portada, o usa frases
  prohibidas («validado con estaciones», «más preciso que SENAMHI», «alerta oficial», «predecimos lluvia»).

## Restricciones

Contrato v1 compatible hacia atrás; WCAG 2.2 AA (axe), 320 px sin scroll, movimiento reducido, tema claro y oscuro;
`grilla.json` se sigue bajando solo al pedir el mapa.

## Queda al constructor

Paleta del relieve (grises de `--surco` a `--tinta-2`), alfa de las clases, tamaño de etiquetas y posición del
conmutador, siempre dentro de los tokens de `tokens.css`.
