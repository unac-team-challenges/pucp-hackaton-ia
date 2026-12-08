import { FUENTES, numero } from '../lib/fuentes'

/** Llamada a una fuente: [n], que lleva a la lista del final de la página. */
export function Cita({ id }: { id?: string }) {
  if (!id) return null
  const n = numero(id)
  const f = FUENTES[n - 1]
  if (!f) return null
  return (
    <a
      href={`#fuente-${id}`}
      class="ml-0.5 align-super text-xs font-bold text-hielo no-underline hover:underline"
      title={`${f.quien}: ${f.titulo}`}
      aria-label={`Fuente ${n}: ${f.quien}`}
    >
      [{n}]
    </a>
  )
}
