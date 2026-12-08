// «Tu chacra»: el pronóstico del cuadro de 3 km donde está la chacra, sacado de grilla.json. Es lo que hace valer
// bajar de 27 km a 3 km: no solo los 10 pueblos, cualquier punto de los dos callejones.
import { haciaDe, kmh } from './capas'
import type { Pueblo } from './contrato'
import type { Grilla } from './viento'

const HORAS = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17]

/** Tramo más largo de horas buenas (clase 0) seguidas, como [primera, última + 1]; el primero si empatan. */
export function ventanaDe(c: number[]): [number, number] | null {
  let mejor: [number, number] | null = null
  for (let i = 0; i < c.length; ) {
    if (c[i] !== 0) {
      i++
      continue
    }
    let j = i
    while (c[j] === 0) j++
    if (!mejor || j - i > mejor[1] - mejor[0]) mejor = [HORAS[i] as number, (HORAS[j - 1] as number) + 1]
    i = j
  }
  return mejor
}

/** Índice del cuadro que contiene la coordenada; null si cae fuera de la zona del pronóstico. */
export function celdaCercana(g: Grilla, lat: number, lon: number): number | null {
  const cerca = (eje: number[], x: number) => {
    const paso = Math.abs((eje[1] as number) - (eje[0] as number))
    let k = 0
    for (let n = 1; n < eje.length; n++) if (Math.abs((eje[n] as number) - x) < Math.abs((eje[k] as number) - x)) k = n
    return Math.abs((eje[k] as number) - x) <= paso / 2 + 1e-6 ? k : null
  }
  const i = cerca(g.lat, lat),
    j = cerca(g.lon, lon)
  return i === null || j === null ? null : i * g.columnas + j
}

/** Hora UTC de la grilla («AAAAMMDDHH») para una fecha y hora de Lima (UTC−5). */
const horaUtc = (fecha: string, h: number) => {
  const [a, m, d] = fecha.split('-').map(Number) as [number, number, number]
  return new Date(Date.UTC(a, m - 1, d, h + 5)).toISOString().slice(0, 13).replace(/\D/g, '')
}

/** Las 12 horas de un día en un cuadro: clase del modelo y del global (−1 si falta la hora), ventana y viento. */
export function diaDeCelda(g: Grilla, idx: number, fecha: string) {
  const horas = HORAS.map((h) => g.horas.find((x) => x.t === horaUtc(fecha, h)))
  const c = horas.map((x) => (x ? Number(x.clase[idx] ?? -1) : -1))
  const cg = horas.map((x) => (x?.clase_gfs ? Number(x.clase_gfs[idx] ?? -1) : -1))
  const ventana = ventanaDe(c)
  const x = horas[ventana ? HORAS.indexOf(ventana[0]) : 0]
  const u = x?.u[idx] ?? 0,
    v = x?.v[idx] ?? 0
  return { fecha, c, cg, ventana, viento: x ? { kmh: Math.round(kmh(u, v)), hacia: haciaDe(u, v) } : null }
}

/** Pueblo más cercano a la coordenada y a cuántos km (distancia sobre la esfera). */
export function masCercano(pueblos: Pueblo[], lat: number, lon: number) {
  const rad = Math.PI / 180
  const km = (p: Pueblo) => {
    const a =
      Math.sin(((p.lat - lat) * rad) / 2) ** 2 +
      Math.cos(lat * rad) * Math.cos(p.lat * rad) * Math.sin(((p.lon - lon) * rad) / 2) ** 2
    return 12742 * Math.asin(Math.sqrt(a))
  }
  return pueblos.map((p) => ({ pueblo: p, km: km(p) })).reduce((a, b) => (b.km < a.km ? b : a))
}
