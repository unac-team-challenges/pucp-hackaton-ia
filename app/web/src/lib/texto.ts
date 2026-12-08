import type { Clase, Dia } from './contrato'

export const SIMBOLO = ['✔', '!', '✕'] as const
export const SIGNIFICADO: Record<Clase, string> = { 0: 'sí, fumiga', 1: 'con cuidado', 2: 'no fumigues' }

/** «9 de la mañana», «12 del mediodía», «3 de la tarde» (05 §5: TalkBack). */
export function etiquetaHora(h: number) {
  if (h < 12) return `${h} de la mañana`
  if (h === 12) return '12 del mediodía'
  return `${h - 12} de la ${h < 19 ? 'tarde' : 'noche'}`
}

export const horaCorta = (h: number) => String(h > 12 ? h - 12 : h)

const FECHA = new Intl.DateTimeFormat('es-PE', { weekday: 'long', day: 'numeric', timeZone: 'UTC' })
/** «martes 8» a partir de AAAA-MM-DD (UTC para que la zona del teléfono no corra el día). */
export const fechaCorta = (iso: string) => FECHA.format(new Date(`${iso}T12:00:00Z`)).replace(',', '')

const RUMBOS = ['norte', 'noreste', 'este', 'sureste', 'sur', 'suroeste', 'oeste', 'noroeste'] as const
/** Rumbo de 8 puntos para un ángulo en grados (0 = norte, 90 = este). */
export const rumbo = (g: number) => RUMBOS[Math.round((((g % 360) + 360) % 360) / 45) % 8] as string

const QUIETO_KMH = 3 // por debajo, el rumbo medio no dice nada útil
/**
 * Hacia dónde lleva el viento lo que se aplica: media vectorial de las horas de la ventana (o del día si no hay).
 * `d` del contrato es de dónde viene el viento; la deriva va al lado opuesto. Orientativo, no un modelo de dispersión.
 */
export function deriva(dia: Pick<Dia, 'ventana' | 'horas'>) {
  const v = dia.ventana
  const hs = v ? dia.horas.filter((x) => x.h >= v[0] && x.h < v[1]) : dia.horas
  if (!hs.length) return null
  let e = 0
  let n = 0
  for (const x of hs) {
    const a = ((x.d + 180) * Math.PI) / 180
    e += x.v * Math.sin(a)
    n += x.v * Math.cos(a)
  }
  const grados = Math.round(((Math.atan2(e, n) * 180) / Math.PI + 360) % 360)
  const media = hs.reduce((s, x) => s + x.v, 0) / hs.length
  // calma se decide con la media sin redondear: 2,5 km/h se muestra «~3» pero sigue siendo casi sin viento
  return {
    hacia: Math.hypot(e, n) / hs.length < QUIETO_KMH ? null : rumbo(grados),
    grados,
    kmh: Math.round(media),
    calma: media < QUIETO_KMH,
  }
}
