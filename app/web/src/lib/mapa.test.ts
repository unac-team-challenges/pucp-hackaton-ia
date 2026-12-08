import { describe, expect, it } from 'vitest'
import { cambio, celdaEn, cono, sombreado } from './mapa'

describe('sombreado (relieve)', () => {
  it('terreno plano: luz pareja', () => {
    const s = sombreado(Array(4 * 3).fill(1000), 4, 3)
    expect(new Set(Array.from(s, (x) => x.toFixed(3))).size).toBe(1)
  })
  it('la ladera que mira al noroeste (al sol del mapa) es más clara que la que mira al sureste', () => {
    // 5×5, fila 0 = sur. Cerro en el centro.
    const f = 5,
      c = 5
    const dem = Array.from({ length: f * c }, (_, k) => 3000 - 400 * Math.hypot(Math.floor(k / c) - 2, (k % c) - 2))
    const s = sombreado(dem, f, c)
    const noroeste = s[3 * c + 1] as number // fila 3 (norte del centro), columna 1 (oeste)
    const sureste = s[1 * c + 3] as number
    expect(noroeste).toBeGreaterThan(sureste)
    for (const x of s) expect(x >= 0 && x <= 1).toBe(true)
  })
})

describe('cambio', () => {
  it('fracción de celdas con clase distinta', () => {
    expect(cambio('012', '010')).toBeCloseTo(1 / 3)
    expect(cambio('', '')).toBe(0)
  })
})

describe('celdaEn', () => {
  it('fila 0 abajo; fuera del lienzo → null', () => {
    expect(celdaEn(0.5, 99.5, 50, 100, 70, 35)).toBe(0)
    expect(celdaEn(49.9, 0.1, 50, 100, 70, 35)).toBe(69 * 35 + 34)
    expect(celdaEn(-1, 10, 50, 100, 70, 35)).toBeNull()
    expect(celdaEn(10, 100, 50, 100, 70, 35)).toBeNull()
  })
})

describe('cono de deriva', () => {
  it('sin cono en calma; largo con tope; apertura fija', () => {
    expect(cono(90, 2)).toBeNull()
    const c = cono(90, 30)
    expect(c?.largo).toBeLessThanOrEqual(1)
    expect(c?.apertura).toBe(30)
    expect(c?.hacia).toBe(270) // viento del este (90°) lleva el producto al oeste
    expect((cono(90, 6)?.largo ?? 0) < (cono(90, 12)?.largo ?? 0)).toBe(true)
  })
})
