import { useState } from 'preact/hooks'
import type { Pronostico, Pueblo } from '../lib/contrato'
import { bajar, csv, tsv } from '../lib/exportar'
import { miles } from '../lib/grafico'
import { fechaCorta, SIGNIFICADO } from '../lib/texto'
import { Icono } from './Icono'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const BOTON = 'boton min-h-11 rounded-full border border-surco bg-suelo px-4 font-bold'
type Orden = 'horas' | 'temprano' | 'viento' | 'nombre'
const ORDEN: Record<Orden, string> = {
  horas: 'Más horas buenas',
  temprano: 'Empieza más temprano',
  viento: 'Menos viento',
  nombre: 'Nombre',
}

/** Los 10 pueblos lado a lado, con filtros por día y por si hay hora buena: para técnicos y agencias agrarias. */
/** El informe lleva solo la comparación de pueblos, no la página entera. */
function imprimirTabla() {
  const raiz = document.documentElement
  raiz.dataset.imprimir = 'comparar'
  addEventListener('afterprint', () => delete raiz.dataset.imprimir, { once: true })
  print()
}

export function Comparar({
  p,
  fecha,
  elegir,
  nivel = 'h2',
}: {
  p: Pronostico
  fecha: string
  elegir: (id: string) => void
  /** El nivel del título: dentro de «Para saber más» cuelga de un h3. */
  nivel?: 'h2' | 'h4'
}) {
  const Titulo = nivel
  const pueblos = Object.values(p.pueblos)
  const fechas = [...new Set(pueblos.flatMap((x) => x.dias.map((d) => d.fecha)))].sort()
  const [dia, setDia] = useState(fechas.includes(fecha) ? fecha : (fechas[0] ?? ''))
  const [solo, setSolo] = useState<'todos' | 'si' | 'no'>('todos')
  const [orden, setOrden] = useState<Orden>('horas')
  const [aviso, setAviso] = useState('')
  const filas = pueblos
    .map((x: Pueblo) => {
      const d = x.dias.find((y) => y.fecha === dia)
      const buenas = d ? d.horas.filter((h) => h.c === 0).length : 0
      const vmax = d?.horas.length ? Math.max(...d.horas.map((h) => h.v)) : 0
      return { x, d, buenas, vmax }
    })
    .filter((f) => solo === 'todos' || (solo === 'si' ? f.d?.ventana : !f.d?.ventana))
    .sort((a, b) =>
      orden === 'horas'
        ? b.buenas - a.buenas
        : orden === 'temprano'
          ? (a.d?.ventana?.[0] ?? 99) - (b.d?.ventana?.[0] ?? 99)
          : orden === 'viento'
            ? a.vmax - b.vmax
            : a.x.nombre.localeCompare(b.x.nombre),
    )
  const con = pueblos.filter((x) => x.dias.find((y) => y.fecha === dia)?.ventana).length
  return (
    <section aria-labelledby="t-comparar" class="revelar">
      <Titulo id="t-comparar" class="titulo-seccion">
        Compara los {pueblos.length} pueblos
      </Titulo>
      <p class="mt-1 max-w-[60ch] text-tinta-2">
        Para técnicos y agencias agrarias: {con} de {pueblos.length} pueblos tienen hora buena el {fechaCorta(dia)}.
        Toca un pueblo para verlo arriba.
      </p>
      <div class="mt-4 flex flex-wrap items-end gap-3">
        <label class="grid gap-1 text-sm font-bold">
          Día
          <select
            class="min-h-11 rounded-full border border-surco bg-suelo px-4 capitalize"
            value={dia}
            onChange={(e) => setDia((e.target as HTMLSelectElement).value)}
          >
            {fechas.map((f) => (
              <option key={f} value={f}>
                {fechaCorta(f)}
              </option>
            ))}
          </select>
        </label>
        <label class="grid gap-1 text-sm font-bold">
          Mostrar
          <select
            class="min-h-11 rounded-full border border-surco bg-suelo px-4"
            value={solo}
            onChange={(e) => setSolo((e.target as HTMLSelectElement).value as typeof solo)}
          >
            <option value="todos">Todos</option>
            <option value="si">Con hora buena</option>
            <option value="no">Sin hora buena</option>
          </select>
        </label>
        <label class="grid gap-1 text-sm font-bold">
          Ordenar por
          <select
            class="min-h-11 rounded-full border border-surco bg-suelo px-4"
            value={orden}
            onChange={(e) => setOrden((e.target as HTMLSelectElement).value as Orden)}
          >
            {(Object.keys(ORDEN) as Orden[]).map((k) => (
              <option key={k} value={k}>
                {ORDEN[k]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div class="mt-4 overflow-x-auto rounded-2xl border border-surco">
        <table class="w-full min-w-[40rem] text-left text-sm">
          <caption class="sr-only">Hora buena para fumigar por pueblo, según nuestro modelo</caption>
          <thead class="bg-suelo-2">
            <tr>
              {(
                [
                  ['Pueblo', 'pueblo'],
                  ['Altura', 'montana'],
                  ['Hora buena', 'reloj'],
                  ['Horas buenas', 'cuenta'],
                  ['De 6 a 18 h', 'cinta'],
                  ['Viento máximo', 'viento'],
                  ['Acierto en junio', 'diana'],
                ] as const
              ).map(([t, n]) => (
                <th key={t} scope="col" class={`px-3 py-2 ${n === 'pueblo' ? 'fija' : ''}`}>
                  <span class="flex items-center gap-1.5 whitespace-nowrap">
                    <Icono n={n} class="size-4 text-fumiga" />
                    {t}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filas.map(({ x, d, buenas, vmax }) => (
              <tr key={x.id} class="border-t border-surco">
                <th scope="row" class="fija px-3 py-2">
                  <button
                    type="button"
                    aria-label={`Ver ${x.nombre} arriba`}
                    class="min-h-11 min-w-11 text-left font-bold underline"
                    onClick={() => elegir(x.id)}
                  >
                    {x.nombre}
                  </button>
                </th>
                <td class="px-3 py-2 whitespace-nowrap">{miles(x.alt_pixel)} m</td>
                <td class={`px-3 py-2 font-bold whitespace-nowrap ${d?.ventana ? 'text-fumiga' : 'text-tinta-2'}`}>
                  {d ? (d.ventana ? `✔ ${d.ventana[0]}:00–${d.ventana[1]}:00` : '✕ ninguna') : '—'}
                </td>
                <td class="px-3 py-2">{d ? `${buenas} de 12` : '—'}</td>
                <td class="px-3 py-2">
                  {d && (
                    <span
                      role="img"
                      aria-label={d.horas.map((h) => `${h.h}: ${SIGNIFICADO[h.c]}`).join(', ')}
                      class="grid w-40 grid-cols-12 gap-px"
                    >
                      {d.horas.map((h) => (
                        <span key={h.h} class={`h-4 rounded-[2px] ${FONDO[h.c]}`} />
                      ))}
                    </span>
                  )}
                </td>
                <td class={`px-3 py-2 whitespace-nowrap ${vmax > 15 ? 'font-bold' : ''}`}>
                  {d ? `${vmax} km/h` : '—'}
                </td>
                <td class="px-3 py-2 whitespace-nowrap">
                  {typeof x.confianza?.acierto_modelo === 'number'
                    ? `${Math.round(x.confianza.acierto_modelo * 10)} de 10 horas`
                    : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div class="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          class={BOTON}
          onClick={() =>
            navigator.clipboard.writeText(tsv(p)).then(
              () => setAviso('Tabla copiada: pégala en Excel o Sheets.'),
              () => setAviso('No se pudo copiar.'),
            )
          }
        >
          Copiar tabla
        </button>
        <button type="button" class={BOTON} onClick={() => bajar('alli-pueblos.csv', csv(p), 'text/csv;charset=utf-8')}>
          Bajar CSV
        </button>
        <button type="button" class={BOTON} onClick={imprimirTabla}>
          Informe en PDF
        </button>
      </div>
      <p role="status" class="mt-1 min-h-6 text-sm text-tinta-2">
        {aviso}
      </p>
    </section>
  )
}
