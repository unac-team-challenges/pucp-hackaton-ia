import type { Dia } from '../lib/contrato'
import { fechaCorta } from '../lib/texto'
import { Previa } from './Previa'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const

/** Los 3 días; al pasar el ratón (o con el teclado) cada uno adelanta su respuesta y su cinta en miniatura. */
export function Dias({ dias, elegido, elegir }: { dias: Dia[]; elegido: string; elegir: (f: string) => void }) {
  return (
    <fieldset class="flex min-w-0 gap-1.5">
      <legend class="sr-only">Día</legend>
      {dias.map((d, i) => (
        <Previa
          key={d.fecha}
          id={`previa-dia-${d.fecha}`}
          class="flex-1"
          lado={i === 0 ? 'inicio' : i === dias.length - 1 ? 'fin' : 'centro'}
          tarjeta={
            <>
              <span class="block font-bold capitalize">{fechaCorta(d.fecha)}</span>
              <span class={`block ${d.ventana ? 'text-fumiga' : 'text-no-tx'}`}>
                {d.ventana ? `Hora buena: ${d.texto}` : 'Sin hora buena'}
              </span>
              <span aria-hidden="true" class="mt-2 grid w-48 grid-cols-12 gap-px">
                {d.horas.map((x) => (
                  <span key={x.h} class={`h-3 rounded-[2px] ${FONDO[x.c]}`} />
                ))}
              </span>
            </>
          }
        >
          <button
            type="button"
            aria-pressed={d.fecha === elegido}
            aria-describedby={`previa-dia-${d.fecha}`}
            onClick={() => elegir(d.fecha)}
            class="boton min-h-12 w-full rounded-full border border-surco bg-suelo px-1 text-sm font-bold capitalize sm:text-base aria-pressed:border-tinta aria-pressed:bg-tinta aria-pressed:text-suelo"
          >
            {fechaCorta(d.fecha)}
          </button>
        </Previa>
      ))}
    </fieldset>
  )
}
