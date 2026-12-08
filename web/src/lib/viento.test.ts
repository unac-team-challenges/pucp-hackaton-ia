import { describe, expect, it } from 'vitest'
import g from '../../../contrato/ejemplos/grilla_normal.json'
import { bilineal, type Grilla, horaDe, muestreadores } from './viento'

const G = g as unknown as Grilla

describe('interpolación bilineal', () => {
  const lat = [0, 1],
    lon = [0, 1],
    val = [0, 10, 20, 30] // fila 0 = lat 0
  it('en un nodo da el valor del nodo y en el centro el promedio', () => {
    expect(bilineal(lat, lon, val, 0, 1)).toBe(10)
    expect(bilineal(lat, lon, val, 1, 0)).toBe(20)
    expect(bilineal(lat, lon, val, 0.5, 0.5)).toBe(15)
  })
  it('acepta latitudes decrecientes (GFS: fila 0 = norte)', () => {
    expect(bilineal([1, 0], lon, val, 1, 0)).toBe(0)
    expect(bilineal([1, 0], lon, val, 0, 0)).toBe(20)
  })
  it('fuera de la grilla: null', () => {
    expect(bilineal(lat, lon, val, 2, 0)).toBeNull()
  })
})

describe('viento de la grilla del contrato', () => {
  it('modelo y GFS dan viento (m/s) en la misma hora y punto', () => {
    const h = horaDe(G, G.horas[3]?.t ?? '')
    expect(h).toBe(3)
    const m = muestreadores(G, 3)
    const a = m.modelo(-9.28, -77.65),
      b = m.gfs(-9.28, -77.65)
    expect(a && Math.abs(a[0]) < 40 && Math.abs(a[1]) < 40).toBe(true)
    expect(b && Math.abs(b[0]) < 40).toBe(true)
  })
})

describe('bordes', () => {
  it('eje de un punto: null, no NaN', () => {
    expect(bilineal([5], [0, 1], [1, 2], 5, 0.5)).toBeNull()
  })
})
