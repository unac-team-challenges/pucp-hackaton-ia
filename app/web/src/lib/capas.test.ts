import { describe, expect, it } from 'vitest'
import { barridoSvg, colorDe, curva, kmh, NIVELES, nivel } from './capas'
import type { Grilla } from './viento'

describe('capas del mapa', () => {
  it('la escala toma los colores de sus paradas y mezcla entre ellas', () => {
    expect(colorDe('viento', 0)).toBe('rgb(238 247 253)')
    expect(colorDe('viento', 15)).toBe('rgb(31 95 166)')
    expect(colorDe('viento', 99)).toBe('rgb(138 96 10)') // por encima del tope: el último color
    expect(colorDe('temp', 11.5)).not.toBe(colorDe('temp', 9))
  })
  it('viento en décimas de m/s a km/h', () => {
    expect(kmh(30, 40)).toBeCloseTo(18)
  })
  it('el barrido va del valor más bajo al más alto y junta celdas vecinas del mismo paso', () => {
    expect(nivel('altura', 1000)).toBe(0)
    expect(nivel('altura', 9000)).toBe(NIVELES - 1)
    expect(nivel('temp', 10)).toBeGreaterThan(nivel('temp', 0))
    // 1 fila × 3 columnas: dos celdas bajas juntas y una alta, que se ilumina después
    const g = { filas: 1, columnas: 3, dem: [2000, 2000, 5800], horas: [] } as unknown as Grilla
    const svg = barridoSvg(g, 0, 'altura')
    // el contorno de las dos celdas bajas: arriba, abajo, izquierda y el borde con la alta
    expect(curva(g, 0, 'altura', 0)).toEqual([
      [0, 0, 1, 0],
      [0, 1, 1, 1],
      [0, 0, 0, 1],
      [1, 0, 2, 0],
      [1, 1, 2, 1],
      [2, 0, 2, 1],
    ])
    expect(svg.indexOf('animation-delay:0.00s')).toBeLessThan(
      svg.indexOf(`animation-delay:${(((NIVELES - 1) * 6) / NIVELES).toFixed(2)}s`),
    )
  })
})
