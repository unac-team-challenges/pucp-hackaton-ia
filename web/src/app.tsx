import { signal } from '@preact/signals'
import { useEffect } from 'preact/hooks'
import { cargar, diaDe, estado, type Pronostico } from './lib/contrato'

// Estado global mínimo (04_stack: solo pueblo y día; sin router).
export const pronostico = signal<Pronostico | null>(null)
export const error = signal<string | null>(null)
export const pueblo = signal('Huaraz')

export function App({ ahora = new Date() }: { ahora?: Date }) {
  useEffect(() => {
    cargar().then(
      (p) => (pronostico.value = p),
      (e: Error) => (error.value = e.message),
    )
  }, [])

  const p = pronostico.value
  if (error.value)
    return (
      <main class="p-4">
        <p role="alert">{error.value}</p>
      </main>
    )
  if (!p)
    return (
      <main class="p-4" aria-busy="true">
        Cargando el pronóstico…
      </main>
    )

  const pb = p.pueblos[pueblo.value]
  const dia = pb ? diaDe(pb, ahora) : null
  const e = estado(p, ahora)
  return (
    <main class="mx-auto max-w-xl p-4">
      <h1 class="text-2xl font-bold">¿A qué hora fumigo hoy?</h1>
      <label class="mt-4 block">
        Pueblo{' '}
        <select
          class="min-h-12 rounded border border-surco bg-suelo px-2"
          value={pueblo.value}
          onChange={(ev) => (pueblo.value = (ev.target as HTMLSelectElement).value)}
        >
          {Object.keys(p.pueblos).map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      {e.frescura === 'muy_viejo' ? (
        <p class="mt-4 text-no" role="alert">
          El pronóstico tiene {e.horas} h: no lo uses para decidir hoy.
        </p>
      ) : (
        <p class={`mt-4 text-xl font-bold ${dia?.ventana ? 'text-fumiga' : 'text-no'}`}>
          {dia ? (dia.ventana ? `✔ Fumiga ${dia.texto}` : '✕ Hoy no hay hora buena') : 'Sin datos para este pueblo'}
        </p>
      )}
      {e.frescura === 'viejo' && <p class="text-cuidado">Pronóstico de hace {e.horas} h.</p>}
      {e.fueraRango && (
        <p class="text-cuidado">Hoy el clima sale de lo que el modelo conoce: tómalo con más cuidado.</p>
      )}
      <p class="mt-8 text-sm text-tinta-2">{p.atribucion}</p>
    </main>
  )
}
