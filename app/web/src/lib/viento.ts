// Viento de grilla.json (contrato v1): u, v en décimas de m/s. Modelo: fila 0 = sur. GFS: fila 0 = norte.
export interface Grilla {
  filas: number
  columnas: number
  lat: number[]
  lon: number[]
  dem: number[]
  horas: { t: string; clase: string; clase_gfs?: string; u: number[]; v: number[]; T: number[] }[]
  gfs: {
    filas: number
    columnas: number
    lat: number[]
    lon: number[]
    horas: { t: string; u: number[]; v: number[] }[]
  }
}
export type Muestra = (lat: number, lon: number) => [number, number] | null

/** Posición fraccional de x en un eje regular (creciente o decreciente); null si cae fuera. */
function pos(eje: number[], x: number) {
  if (eje.length < 2 || eje[0] === eje[eje.length - 1]) return null
  const a = eje[0] as number,
    b = eje[eje.length - 1] as number
  const f = ((x - a) / (b - a)) * (eje.length - 1)
  return f < 0 || f > eje.length - 1 ? null : f
}

export function bilineal(lat: number[], lon: number[], val: number[], la: number, lo: number): number | null {
  const fi = pos(lat, la),
    fj = pos(lon, lo)
  if (fi === null || fj === null) return null
  const n = lon.length
  const i = Math.min(Math.floor(fi), lat.length - 2),
    j = Math.min(Math.floor(fj), n - 2)
  const di = fi - i,
    dj = fj - j
  const at = (r: number, c: number) => val[r * n + c] as number
  return (
    at(i, j) * (1 - di) * (1 - dj) +
    at(i, j + 1) * (1 - di) * dj +
    at(i + 1, j) * di * (1 - dj) +
    at(i + 1, j + 1) * di * dj
  )
}

export const horaDe = (g: Grilla, t: string) => g.horas.findIndex((h) => h.t === t)

export function muestreadores(g: Grilla, k: number): { modelo: Muestra; gfs: Muestra } {
  const m = g.horas[k],
    s = g.gfs.horas[k]
  const de =
    (lat: number[], lon: number[], u?: number[], v?: number[]): Muestra =>
    (la, lo) => {
      if (!u || !v) return null
      const a = bilineal(lat, lon, u, la, lo),
        b = bilineal(lat, lon, v, la, lo)
      return a === null || b === null ? null : [a / 10, b / 10]
    }
  return { modelo: de(g.lat, g.lon, m?.u, m?.v), gfs: de(g.gfs.lat, g.gfs.lon, s?.u, s?.v) }
}
