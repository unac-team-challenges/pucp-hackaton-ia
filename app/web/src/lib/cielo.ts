import type { Dia } from './contrato'

/** Arco del sol en el lienzo del cielo (viewBox 0 0 1000 420): de las 6:00 (izquierda) a las 18:00 (derecha). */
export const ARCO = { cx: 500, cy: 360, rx: 430, ry: 290 } as const
export function enArco(h: number): [number, number] {
  const t = Math.min(Math.max((h - 6) / 12, 0), 1)
  const a = Math.PI * (1 - t)
  return [ARCO.cx + ARCO.rx * Math.cos(a), ARCO.cy - ARCO.ry * Math.sin(a)]
}

/** Tramo del arco entre dos horas, como `d` de un <path>. */
export function tramo(h0: number, h1: number) {
  const [x0, y0] = enArco(h0)
  const [x1, y1] = enArco(h1)
  return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${ARCO.rx} ${ARCO.ry} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`
}

// Color del cielo de la sierra a lo largo del día: [arriba, horizonte] en RGB.
const CIELO: [number, [number, number, number], [number, number, number]][] = [
  [6, [86, 112, 168], [246, 176, 120]],
  [8, [74, 132, 196], [178, 210, 236]],
  [12, [38, 104, 184], [160, 206, 242]],
  [15, [52, 112, 182], [176, 212, 238]],
  [17, [88, 104, 160], [244, 166, 104]],
  [18, [64, 70, 128], [226, 128, 96]],
]
const rgb = (c: number[]) => `rgb(${c.map((x) => Math.round(x)).join(' ')})`
/** Colores del cielo para una hora (interpolados entre las horas de la tabla). */
export function cielo(h: number): [string, string] {
  const i = CIELO.findIndex(([hh]) => hh >= h)
  if (i <= 0) {
    const [, a, b] = CIELO[i === 0 ? 0 : CIELO.length - 1] as (typeof CIELO)[number]
    return [rgb(a), rgb(b)]
  }
  const [h0, a0, b0] = CIELO[i - 1] as (typeof CIELO)[number]
  const [h1, a1, b1] = CIELO[i] as (typeof CIELO)[number]
  const t = (h - h0) / (h1 - h0)
  const mezcla = (x: number[], y: number[]) => x.map((v, k) => v + ((y[k] ?? v) - v) * t)
  return [rgb(mezcla(a0, a1)), rgb(mezcla(b0, b1))]
}

const duracion = (min: number) => {
  const h = Math.floor(min / 60)
  const m = min % 60
  return [h && `${h} h`, m && `${m} min`].filter(Boolean).join(' ')
}
/** Cuánto falta (o cuánto queda) de la ventana de hoy, con la hora de Lima. null si el día no es hoy o no hay ventana. */
export function cuentaAtras(ahora: Date, dia: Pick<Dia, 'fecha' | 'ventana'>) {
  const l = new Date(ahora.getTime() - 5 * 3_600_000)
  if (!dia.ventana || l.toISOString().slice(0, 10) !== dia.fecha) return null
  const min = l.getUTCHours() * 60 + l.getUTCMinutes()
  const [ini, fin] = dia.ventana.map((h) => h * 60) as [number, number]
  if (min < ini) return { estado: 'antes', texto: `Empieza en ${duracion(ini - min)}` } as const
  if (min < fin) return { estado: 'ahora', texto: `Ahora es buena hora: quedan ${duracion(fin - min)}` } as const
  return { estado: 'paso', texto: 'La hora buena de hoy ya pasó' } as const
}

let ultimo = ''
/**
 * ¿El ratón se movió de verdad? Al bajar la página con el ratón quieto, el navegador manda eventos de puntero sobre lo
 * que pasa por debajo, con la misma posición en pantalla: esos no deben cambiar la hora elegida (movería la página).
 */
export function movioDeVerdad(e: PointerEvent) {
  if (e.pointerType !== 'mouse') return false
  const k = `${e.clientX},${e.clientY}`
  if (k === ultimo) return false
  ultimo = k
  return true
}
