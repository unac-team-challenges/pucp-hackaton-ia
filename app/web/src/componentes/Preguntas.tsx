import type { ComponentChildren } from 'preact'
import type { Pronostico } from '../lib/contrato'
import { Cita } from './Cita'

const pct = (x: number) => `${Math.round(x * 100)} %`

/** Las preguntas que hace quien la usa por primera vez (y el jurado), con respuestas que salen de los datos. */
export function Preguntas({ p }: { p: Pronostico }) {
  const pueblos = Object.values(p.pueblos)
  const conf = pueblos
    .map((x) => x.confianza)
    .filter(
      (c): c is Record<string, number> => typeof c?.acierto_modelo === 'number' && typeof c?.acierto_gfs === 'number',
    )
  const media = (k: string) => conf.reduce((s, c) => s + (c[k] ?? 0), 0) / (conf.length || 1)
  const horas = pueblos.flatMap((x) => x.dias.flatMap((d) => d.horas))
  const distintas = horas.filter((x) => x.c !== x.cg).length
  const P: [string, ComponentChildren][] = [
    [
      '¿De dónde sale la hora buena?',
      <>
        Del pronóstico global (GFS, cuadros de 27 km). Nuestro modelo de inteligencia artificial lo afina a cuadros de 3
        km con el relieve de la Cordillera Blanca y calcula, hora por hora, la temperatura, la humedad y el viento de tu
        pueblo. Con eso aplicamos una regla pública: ΔT entre 2 y 8 °C
        <Cita id="bom" />
        <Cita id="grdc" /> y viento entre 3 y 15 km/h: por debajo de 3 la FAO dice no pulverizar
        <Cita id="fao" /> y por encima de 15 lo desaconseja el SENASA
        <Cita id="senasa" />.
      </>,
    ],
    [
      '¿Por qué no basta el pronóstico global?',
      <>
        Un cuadro de 27 km mezcla el valle, la ladera y el nevado. Ahora mismo, en {distintas} de las {horas.length}{' '}
        horas pronosticadas para los {pueblos.length} pueblos, el global y nuestro modelo dan una respuesta distinta. El
        clima cambia mucho de un valle a otro en la Cordillera Blanca
        <Cita id="mateo" />.
      </>,
    ],
    [
      '¿Cuánto acierta?',
      conf.length ? (
        <>
          En la prueba con datos de junio que el modelo no vio al entrenar, acertó si se podía fumigar en el{' '}
          {pct(media('acierto_modelo'))} de las horas, en promedio de los pueblos. El pronóstico global, en el{' '}
          {pct(media('acierto_gfs'))}. Cada día lo comparamos además con lo que midió el aeropuerto de Anta.
        </>
      ) : (
        'Todavía no hay medición publicada para estos pueblos.'
      ),
    ],
    [
      '¿Y si llueve?',
      <>
        Nuestro modelo no pronostica lluvia. La lluvia lava el producto, así que antes de salir mira el cielo y los
        avisos del SENAMHI (enlace abajo, en «Conéctalo»).
      </>,
    ],
    [
      '¿Me dice si viene la rancha?',
      <>
        No. El SENAMHI publica el riesgo de rancha para Áncash
        <Cita id="senamhi-rancha" />. Nosotros decimos a qué hora conviene aplicar el tratamiento en tu pueblo.
      </>,
    ],
    [
      '¿Qué producto y cuánto uso?',
      'Eso lo dicen el ingeniero agrónomo y la etiqueta del producto. La página solo dice cuándo el aire y el viento ayudan.',
    ],
    [
      '¿Funciona sin señal?',
      'Sí. La página guarda el último pronóstico en el teléfono. También puedes imprimir el afiche o leer el texto para la radio.',
    ],
    [
      '¿Cada cuánto se actualiza?',
      'Cada 6 horas, con cada corrida del pronóstico global. Arriba siempre dice hace cuánto llegó el último.',
    ],
    [
      '¿Por qué ΔT y no solo la humedad?',
      <>
        ΔT junta la temperatura y la humedad en un solo número: dice qué tan rápido se evapora la gota. Con ΔT menor de
        2 la gota no seca; con más de 8 se evapora antes de llegar
        <Cita id="bom" />. Lo calculamos con la fórmula de bulbo húmedo de Stull
        <Cita id="stull" />.
      </>,
    ],
    [
      '¿Sirve en otro valle?',
      'El modelo está entrenado para la Cordillera Blanca y sus valles (Callejón de Huaylas y Conchucos). Fuera de esa zona no lo recomendamos.',
    ],
    [
      '¿Qué datos míos usa?',
      'No pide cuenta, ni ubicación, ni teléfono, y lo que eliges se queda en tu teléfono. Solo si abres el relieve 3D o el mapa real, las imágenes de satélite y del mapa topográfico se piden a Esri y a OpenTopoMap, que ven tu dirección de internet.',
    ],
  ]
  return (
    <section aria-labelledby="t-preguntas" class="revelar">
      <h2 id="t-preguntas" class="text-2xl font-bold tracking-tight">
        Preguntas frecuentes
      </h2>
      <div class="mt-4 gap-2 md:columns-2">
        {P.map(([q, r]) => (
          <details key={q} class="mb-2 break-inside-avoid rounded-2xl border border-surco bg-suelo open:bg-suelo-2">
            <summary class="min-h-11 cursor-pointer px-4 py-3 font-bold">{q}</summary>
            <p class="px-4 pb-4 text-tinta-2">{r}</p>
          </details>
        ))}
      </div>
    </section>
  )
}
