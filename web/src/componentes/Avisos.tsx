import type { ComponentChildren } from 'preact'
import type { estado } from '../lib/contrato'

/** Avisos de antigüedad y de fuera de rango alrededor del veredicto; muy viejo lo reemplaza (lab.html los muestra sueltos). */
export function Avisos({ e, children }: { e: ReturnType<typeof estado>; children: ComponentChildren }) {
  return (
    <>
      {e.frescura === 'muy_viejo' ? (
        <p class="rounded-2xl bg-suelo p-4 text-xl font-bold text-no-tx" role="alert">
          El pronóstico tiene {e.horas} h: no lo uses para decidir hoy.
        </p>
      ) : (
        children
      )}
      {e.frescura === 'viejo' && (
        <p class="mt-3 inline-block rounded-full bg-suelo px-3 py-1 font-bold text-cuidado [text-shadow:none]">
          Ojo: este pronóstico es de hace {e.horas} h.
        </p>
      )}
      {e.fueraRango && (
        <p class="mt-3 inline-block rounded-full bg-suelo px-3 py-1 font-bold text-cuidado [text-shadow:none]">
          Hoy el clima sale de lo que el modelo conoce: tómalo con más cuidado.
        </p>
      )}
    </>
  )
}
