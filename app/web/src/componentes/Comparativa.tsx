import type { ComponentChildren } from 'preact'
import { ayer } from '../lib/ayer'
import type { Pronostico } from '../lib/contrato'
import { Cita } from './Cita'

type Fila = { quien: ComponentChildren; dT: string; viento: string; ademas: string; nuestra?: boolean }
const REGLAS: Fila[] = [
  {
    quien: 'Esta página',
    dT: '2–8 °C (con cuidado hasta 10)',
    viento: '3–15 km/h (con cuidado hasta 20)',
    ademas: 'Hora por hora, de 6 a 18 h, en cada pueblo a 3 km',
    nuestra: true,
  },
  {
    quien: (
      <>
        Bureau of Meteorology
        <Cita id="bom" />
      </>
    ),
    dT: '2–8 °C, nunca más de 10',
    viento: '—',
    ademas: 'ΔT dice cuánto dura la gota antes de evaporarse',
  },
  {
    quien: (
      <>
        GRDC
        <Cita id="grdc" />
      </>
    ),
    dT: '2–8 °C; cuidado < 2 o > 10; no > 12',
    viento: 'Más de 4–5 y menos de 15–20 km/h',
    ademas: 'No de noche ni con aire estable',
  },
  {
    quien: (
      <>
        FAO
        <Cita id="fao" />
      </>
    ),
    dT: '—',
    viento: 'No con menos de 3; ideal 3–7; moderado 10–15',
    ademas: 'Lluvia 2 h después no obliga a repetir (la mayoría)',
  },
  {
    quien: (
      <>
        SENASA (papa)
        <Cita id="senasa" />
      </>
    ),
    dT: '—',
    viento: 'Evitar más de 15 km/h',
    ademas: 'Horas frescas; repetir si llueve antes de 12 h',
  },
  {
    quien: (
      <>
        NDSU
        <Cita id="ndsu" />
      </>
    ),
    dT: '—',
    viento: 'Con menos de 8 km/h al atardecer, riesgo de inversión',
    ademas: 'La gota fina queda suspendida y se va de lado',
  },
]

type Resultado = {
  que: string
  antes: string
  antesNota: string
  despues: string
  despuesNota: string
  fuente: ComponentChildren
}
const pct = (x: number) => `${Math.round(x * 100)} %`

/** Qué dice cada guía frente a nuestra regla, y qué se midió decidiendo con datos frente a sin ellos. */
export function Comparativa({ p }: { p: Pronostico }) {
  const conf = Object.values(p.pueblos)
    .map((x) => x.confianza)
    .filter(
      (c): c is Record<string, number> => typeof c?.acierto_modelo === 'number' && typeof c?.acierto_gfs === 'number',
    )
  const media = (k: string) => conf.reduce((s, c) => s + (c[k] ?? 0), 0) / (conf.length || 1)
  const a = ayer.value
  const R: Resultado[] = [
    ...(conf.length
      ? [
          {
            que: 'Horas en que acertó si se podía fumigar (prueba de junio, datos que el modelo no vio)',
            antes: pct(media('acierto_gfs')),
            antesNota: 'pronóstico global (27 km)',
            despues: pct(media('acierto_modelo')),
            despuesNota: 'nuestro modelo (3 km)',
            fuente: 'Medido por el equipo, promedio de los pueblos',
          },
        ]
      : []),
    ...(a
      ? [
          {
            que: `Ayer en el aeropuerto de Anta (${a.resumen.n} horas con medición)`,
            antes: `${a.resumen.acierto_gfs} de ${a.resumen.n}`,
            antesNota: 'pronóstico global',
            despues: `${a.resumen.acierto_modelo} de ${a.resumen.n}`,
            despuesNota: 'nuestro modelo',
            fuente: 'METAR del aeropuerto, comparado cada día',
          },
        ]
      : []),
    {
      que: 'Fumigaciones contra la rancha en la campaña (ensayos en Pasco)',
      antes: '9',
      antesNota: 'una por semana',
      despues: '4–7',
      despuesNota: 'eligiendo el momento con el clima, mismo control',
      fuente: <Cita id="cip-dss" />,
    },
    {
      que: 'Días con buena hora a las 6–8 a. m. frente a las 10 a. m. en Huaraz (feb–mar, temporada de lluvias)',
      antes: '32–34 %',
      antesNota: 'temprano, como dice la costumbre',
      despues: '76 %',
      despuesNota: 'a las 10 de la mañana',
      fuente: 'Cálculo del equipo con los datos oficiales del reto (simulación WRF a 3 km, feb–mar)',
    },
    {
      que: 'Producto que se va de lado con la mochila',
      antes: '×1',
      antesNota: 'viento de 3 m/s (11 km/h)',
      despues: '×2',
      despuesNota: 'viento de 5 m/s (18 km/h)',
      fuente: <Cita id="wageningen" />,
    },
  ]
  return (
    <section aria-labelledby="t-comparativa" class="revelar">
      <h2 id="t-comparativa" class="text-2xl font-bold tracking-tight">
        Lo que dicen las fuentes, lado a lado
      </h2>
      <p class="mt-1 max-w-[62ch] text-tinta-2">
        Nuestra regla no la inventamos: junta lo que piden las guías técnicas. Y decidir con datos ya mostró resultados.
      </p>
      <div class="mt-5 overflow-x-auto rounded-2xl border border-surco">
        <table class="w-full min-w-[44rem] text-left text-sm">
          <caption class="sr-only">Umbrales de ΔT y viento para fumigar según cada fuente</caption>
          <thead class="bg-suelo-2">
            <tr>
              {['Fuente', 'ΔT bueno', 'Viento', 'Además'].map((t) => (
                <th key={t} scope="col" class={`px-3 py-2 ${t === 'Fuente' ? 'fija' : ''}`}>
                  {t}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {REGLAS.map((f, i) => (
              <tr key={i} class={`border-t border-surco ${f.nuestra ? 'bg-fumiga/10 font-bold' : ''}`}>
                <th scope="row" class="fija px-3 py-2">
                  {f.quien}
                </th>
                <td class="px-3 py-2">{f.dT}</td>
                <td class="px-3 py-2">{f.viento}</td>
                <td class="px-3 py-2 font-normal text-tinta-2">{f.ademas}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3 class="mt-8 text-lg font-bold">Sin datos frente a con datos</h3>
      <ul class="mt-3 grid gap-3 lg:grid-cols-2">
        {R.map((r) => (
          <li key={r.que} class="levanta rounded-2xl border border-surco bg-suelo p-4">
            <p class="font-bold">{r.que}</p>
            <div class="mt-3 grid grid-cols-[1fr_auto_1fr] items-center gap-3">
              <p>
                <span class="block text-2xl font-bold whitespace-nowrap text-tinta-2">{r.antes}</span>
                <span class="text-sm text-tinta-2">{r.antesNota}</span>
              </p>
              <span aria-hidden="true" class="text-2xl text-tinta-2">
                →
              </span>
              <p>
                <span class="block text-2xl font-bold whitespace-nowrap text-fumiga">{r.despues}</span>
                <span class="text-sm">{r.despuesNota}</span>
              </p>
            </div>
            <p class="mt-2 text-xs text-tinta-2">Fuente: {r.fuente}</p>
          </li>
        ))}
      </ul>
    </section>
  )
}
