import { signal } from '@preact/signals'
import type { Clase } from './contrato'

// «¿Cómo le fue ayer?» (contrato v1, $defs/ayer): el METAR del aeropuerto de Anta (SPHZ) contra el modelo y el GFS.
export interface HoraAyer {
  h: number
  obs: { T: number; HR: number; v: number; d: number | null; clase: Clase } | null
  modelo: Clase
  gfs: Clase
}
export interface Ayer {
  fecha: string
  estacion: { id: string; nombre: string; alt: number }
  horas: HoraAyer[]
  resumen: { n: number; acierto_modelo: number; acierto_gfs: number; criterio: string }
  fuente: string
  nota: string
}

/** null si no vino, vino con otra forma o sin ninguna hora con METAR (n=0): entonces no se muestra nada. */
export function leerAyer(x: unknown): Ayer | null {
  const a = x as Ayer | null
  if (!a || typeof a !== 'object' || !Array.isArray(a.horas) || typeof a.resumen?.n !== 'number') return null
  if (typeof a.resumen.acierto_modelo !== 'number' || typeof a.resumen.acierto_gfs !== 'number') return null
  return a.resumen.n > 0 ? a : null
}

/** Horas en que coincide la clase exacta (verde, ámbar o rojo), más estricto que «fumigar o no». */
export const exactas = (a: Ayer, quien: 'modelo' | 'gfs') =>
  a.horas.filter((x) => x.obs && x.obs.clase === x[quien]).length

export const ayer = signal<Ayer | null>(null)
let pedido: Promise<void> | null = null
/** Una sola petición por página; si falla (404 antes de la primera corrida, sin señal), queda en null. */
export function cargarAyer(url = '/api/v1/ayer.json') {
  pedido ??= fetch(url)
    .then((r) => (r.ok ? r.json() : null))
    .then(
      (x) => {
        ayer.value = leerAyer(x)
      },
      () => {
        ayer.value = null
      },
    )
  return pedido
}
