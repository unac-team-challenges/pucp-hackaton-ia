import { consejos } from '../lib/consejos'
import type { Dia } from '../lib/contrato'
import { Cita } from './Cita'

const ICONO = { bien: '✔', ojo: '!', dato: 'i' } as const
const COLOR = { bien: 'bg-fumiga', ojo: 'bg-cuidado', dato: 'bg-hielo' } as const

/** Lo que conviene hacer con el pronóstico de los 3 días, cada consejo con su porqué. */
export function Consejos({ dias, fecha, hoy }: { dias: Dia[]; fecha: string; hoy: string }) {
  const c = consejos(dias, fecha, hoy)
  if (!c.length) return null
  return (
    <section aria-labelledby="t-consejos" data-guia="consejos" class="revelar">
      <h2 id="t-consejos" class="text-xl font-bold">
        Lo que te recomendamos
      </h2>
      <ul class="mt-3 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
        {c.map((x) => (
          <li key={x.id} class="flex gap-3 levanta rounded-2xl border border-surco bg-suelo p-3">
            <span
              aria-hidden="true"
              class={`grid size-7 shrink-0 place-items-center rounded-full text-sm font-bold text-suelo ${COLOR[x.tono]}`}
            >
              {ICONO[x.tono]}
            </span>
            <p>
              {x.texto}
              <Cita id={x.fuente} />
            </p>
          </li>
        ))}
      </ul>
    </section>
  )
}
