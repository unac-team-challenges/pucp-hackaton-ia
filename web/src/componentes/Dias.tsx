import type { Dia } from '../lib/contrato'
import { fechaCorta } from '../lib/texto'

export function Dias({ dias, elegido, elegir }: { dias: Dia[]; elegido: string; elegir: (f: string) => void }) {
  return (
    <fieldset class="mt-4 flex gap-1.5">
      <legend class="sr-only">Día</legend>
      {dias.map((d) => (
        <button
          type="button"
          key={d.fecha}
          aria-pressed={d.fecha === elegido}
          onClick={() => elegir(d.fecha)}
          class="min-h-12 flex-1 rounded-md border border-surco px-1 capitalize aria-pressed:border-tinta aria-pressed:bg-tinta aria-pressed:text-suelo"
        >
          {fechaCorta(d.fecha)}
        </button>
      ))}
    </fieldset>
  )
}
