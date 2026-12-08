import type { ComponentChildren } from 'preact'
import type { estado } from '../lib/contrato'

/** Avisos de antigüedad y de fuera de rango alrededor del veredicto; muy viejo lo reemplaza (lab.html los muestra sueltos). */
export function Avisos({ e, children }: { e: ReturnType<typeof estado>; children: ComponentChildren }) {
  return (
    <>
      {e.frescura === 'muy_viejo' ? (
        <p class="mt-4 text-xl font-bold text-no" role="alert">
          El pronóstico tiene {e.horas} h: no lo uses para decidir hoy.
        </p>
      ) : (
        children
      )}
      {e.frescura === 'viejo' && <p class="mt-2 text-cuidado">Ojo: este pronóstico es de hace {e.horas} h.</p>}
      {e.fueraRango && (
        <p class="mt-2 text-cuidado">Hoy el clima sale de lo que el modelo conoce: tómalo con más cuidado.</p>
      )}
    </>
  )
}
