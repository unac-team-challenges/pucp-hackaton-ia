import { type Ayer, ayer, exactas } from '../lib/ayer'
import type { Clase } from '../lib/contrato'
import { fechaCorta, horaCorta } from '../lib/texto'
import { Previa } from './Previa'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const

/** Medido / modelo / global, hora por hora (visual; el texto de al lado dice lo mismo en palabras). */
export function FilasAyer({ a }: { a: Ayer }) {
  const fila = (nombre: string, clase: (x: Ayer['horas'][number]) => Clase | null) => (
    <span class="contents">
      <span class="pr-2 text-xs text-tinta-2">{nombre}</span>
      {a.horas.map((x) => {
        const c = clase(x)
        return (
          <span
            key={x.h}
            class={`h-3.5 rounded-[2px] ${c === null ? 'border border-dashed border-surco' : FONDO[c]}`}
          />
        )
      })}
    </span>
  )
  return (
    <span aria-hidden="true" class="mt-2 grid grid-cols-[auto_repeat(12,minmax(0,1fr))] items-center gap-px">
      <span />
      {a.horas.map((x) => (
        <span key={x.h} class="text-center text-[10px] leading-3 text-tinta-2">
          {horaCorta(x.h)}
        </span>
      ))}
      {fila('Medido', (x) => x.obs?.clase ?? null)}
      {fila('Modelo', (x) => x.modelo)}
      {fila('Global', (x) => x.gfs)}
    </span>
  )
}

const lugar = 'el aeropuerto de Anta'

/** Sello bajo la respuesta: cómo le fue ayer contra una estación real; al pasar el ratón, hora por hora. */
export function SelloAyer({ a = ayer.value }: { a?: Ayer | null }) {
  if (!a) return null
  const r = a.resumen
  return (
    <p class="entrar mt-3 text-sm" style={{ '--retraso': '300ms' }}>
      <Previa
        id="previa-ayer"
        lado="inicio"
        tarjeta={
          <>
            <b class="block">
              Ayer, {fechaCorta(a.fecha)}, en {lugar}
            </b>
            <FilasAyer a={a} />
            <span class="mt-2 block text-tinta-2">
              Acierto = misma decisión que lo medido (fumigar o no). Clase exacta: modelo {exactas(a, 'modelo')}, global{' '}
              {exactas(a, 'gfs')} de {r.n}.
            </span>
          </>
        }
      >
        <a href="#ayer" class="inline-flex min-h-6 items-center gap-1.5 underline" aria-describedby="previa-ayer">
          <span aria-hidden="true" class="inline-block size-2.5 rounded-full bg-fumiga" />
          Ayer en {lugar}: acertó {r.acierto_modelo} de {r.n} horas (el global, {r.acierto_gfs})
        </a>
      </Previa>
    </p>
  )
}

/** El hecho vivo de «Cómo lo sabemos»: cambia cada día, con la letra chica a la vista. */
export function HechoAyer({ a = ayer.value }: { a?: Ayer | null }) {
  if (!a) return null
  const r = a.resumen
  return (
    <li id="ayer" class="revelar scroll-mt-4 border-l-2 border-cuidado pl-3">
      <p class="text-3xl font-bold">
        {r.acierto_modelo} de {r.n}
      </p>
      <p class="mt-1">
        horas de ayer ({fechaCorta(a.fecha)}) en que la decisión del modelo (fumigar o no) coincidió con lo medido en{' '}
        {lugar}. El pronóstico global: {r.acierto_gfs} de {r.n}. Con la clase exacta (fumiga, con cuidado o no):{' '}
        {exactas(a, 'modelo')} y {exactas(a, 'gfs')}.
      </p>
      <FilasAyer a={a} />
      <p class="mt-2 text-sm text-tinta-2">
        Se repasa cada día con el METAR del aeropuerto. Es un repaso con el pronóstico global de esas mismas horas, no
        el pronóstico publicado el día anterior; una sola estación y un solo día.
      </p>
    </li>
  )
}
