import type { Clase } from './contrato'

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
