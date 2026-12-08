import { describe, expect, it } from 'vitest'
import val from '../../../contrato/ejemplos/validacion_estaciones.json'
import { filas, miles, svgPesas } from './grafico'

describe('gráfico de la comparación con estaciones', () => {
  it('una fila por estación, de mayor a menor acierto del modelo', () => {
    const f = filas(val)
    expect(f).toHaveLength(5)
    expect(f[0]?.modelo).toBeGreaterThanOrEqual(f[4]?.modelo ?? 0)
  })
  it('SVG accesible con un punto por serie y etiqueta directa', () => {
    const s = svgPesas(filas(val))
    expect(s).toMatch(/role="img"/)
    expect(s.match(/class="p-modelo"/g)).toHaveLength(5)
    expect(s.match(/class="p-gfs"/g)).toHaveLength(5)
    expect(s).toContain('71,6\u00a0%')
  })
  it('miles con espacio fino, sin chocar con la coma decimal', () => {
    expect(miles(13216)).toBe('13\u202f216')
    expect(miles(999)).toBe('999')
  })
})
