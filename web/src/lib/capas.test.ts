import { describe, expect, it } from 'vitest'
import { colorDe, kmh } from './capas'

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
})
