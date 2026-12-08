// Tipos del contrato v1 (contrato/pronostico.schema.json) y reglas de lectura de la web.
export type Clase = 0 | 1 | 2 // 0 verde (fumiga), 1 ámbar, 2 rojo
export type Ventana = [number, number] | null // [desde, hasta) en hora de Lima

export interface Hora {
  h: number
  c: Clase
  cg: Clase
  dT: number
  v: number
  d: number
  T: number
  RH: number
}
export interface Dia {
  fecha: string
  ventana: Ventana
  ventana_gfs: Ventana
  texto: string
  texto_gfs: string
  motivo: string
  horas: Hora[]
}
export interface Pueblo {
  id: string
  nombre: string
  lat: number
  lon: number
  pixel: [number, number]
  alt_pixel: number
  confianza: Record<string, number> | null
  dias: Dia[]
}
export interface Pronostico {
  version: '1'
  generado_utc: string
  descargado_utc: string
  horas_utc: [string, string]
  segundos: number
  fuera_rango: Record<'RH' | 'T' | 'U' | 'V', number>
  huellas: string[]
  modelo: Record<string, unknown>
  regla: { verde: Record<string, number>; ambar: Record<string, number>; horas_lima: number[] }
  atribucion: string
  pueblos: Record<string, Pueblo>
}

export type Frescura = 'fresco' | 'viejo' | 'muy_viejo'
// El cron corre cada 6 h: más de 12 h son dos corridas perdidas; más de 24 h ya no sirve para decidir hoy.
const FRESCO_H = 12 // 11_funcionalidades/02 #5: aviso desde 12 h
const VIEJO_H = 24
// El train es de junio: en diciembre ~16 % de T cae fuera de p1–p99 sin que el modelo falle (corrida real del 8-dic). Avisar desde 25 %.
const FUERA_RANGO = 0.25 // fracción de la entrada GFS fuera del p1–p99 del entrenamiento

const utc = (k: string) => Date.UTC(+k.slice(0, 4), +k.slice(4, 6) - 1, +k.slice(6, 8), +k.slice(8, 10))

export function estado(p: Pronostico, ahora: Date) {
  const horas = Math.floor((ahora.getTime() - utc(p.descargado_utc)) / 3_600_000)
  const frescura: Frescura = horas <= FRESCO_H ? 'fresco' : horas <= VIEJO_H ? 'viejo' : 'muy_viejo'
  return { frescura, horas, fueraRango: Object.values(p.fuera_rango).some((x) => x > FUERA_RANGO) }
}

/** Fecha (AAAA-MM-DD) y hora en Lima (UTC-5, sin horario de verano). */
export function horaLima(ahora: Date) {
  const l = new Date(ahora.getTime() - 5 * 3_600_000)
  return { fecha: l.toISOString().slice(0, 10), h: l.getUTCHours() }
}

/** Día a mostrar: hoy si está; si no, el siguiente publicado; null si no hay ninguno. */
export function diaDe(p: Pueblo, ahora: Date): Dia | null {
  const hoy = horaLima(ahora).fecha
  return p.dias.find((d) => d.fecha >= hoy) ?? null
}

export async function cargar(url = '/api/v1/pronostico.json'): Promise<Pronostico> {
  const r = await fetch(url, { cache: 'no-cache' })
  if (!r.ok) throw new Error(`El pronóstico no está disponible ahora (error ${r.status}). Prueba en unos minutos.`)
  const p = (await r.json().catch(() => null)) as Pronostico | null
  if (p?.version !== '1') throw new Error('El pronóstico llegó dañado o en un formato que esta página no conoce.')
  return p
}

/** Hora de Lima (0, 6, 12 o 18) hacia la que llega el siguiente pronóstico: cron 4:30/10:30/16:30/22:30 UTC + ~30 min. */
export const proximaCorrida = (ahora: Date) => ((Math.floor(horaLima(ahora).h / 6) + 1) * 6) % 24
