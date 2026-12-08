import { describe, expect, it } from 'vitest'
import grilla from '../../../contrato/ejemplos/grilla_normal.json'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import { diferencia } from '../componentes/Chacra'
import { celdaCercana, diaDeCelda, masCercano, ventanaDe } from './chacra'
import type { Pronostico } from './contrato'
import type { Grilla } from './viento'

const g = grilla as unknown as Grilla
const p = normal as unknown as Pronostico

describe('tu chacra', () => {
  it('la ventana es el tramo más largo de horas buenas seguidas (el primero si empatan)', () => {
    expect(ventanaDe([1, 0, 0, 1, 0, 0, 0, 2, 2, 2, 2, 2])).toEqual([10, 13])
    expect(ventanaDe([0, 0, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1])).toEqual([6, 8])
    expect(ventanaDe(Array(12).fill(2))).toBeNull()
  })
  it('en el cuadro de un pueblo da lo mismo que el pronóstico del pueblo', () => {
    let comparados = 0
    for (const pb of Object.values(p.pueblos)) {
      const [i, j] = pb.pixel
      const idx = i * g.columnas + j
      for (const dia of pb.dias) {
        const d = diaDeCelda(g, idx, dia.fecha)
        if (d.c.includes(-1)) continue // la grilla de ejemplo no trae todas las horas
        expect(d.c).toEqual(dia.horas.map((h) => h.c))
        expect(d.ventana).toEqual(dia.ventana)
        comparados++
      }
    }
    expect(comparados).toBeGreaterThan(0)
  })
  it('ubica el cuadro de una coordenada y el pueblo más cercano; fuera de la zona, null', () => {
    const pb = Object.values(p.pueblos)[0]
    if (!pb) throw new Error('sin pueblos')
    const idx = celdaCercana(g, pb.lat, pb.lon)
    expect(idx).toBe(pb.pixel[0] * g.columnas + pb.pixel[1])
    expect(celdaCercana(g, -12.05, -77.04)).toBeNull() // Lima
    const m = masCercano(Object.values(p.pueblos), pb.lat, pb.lon)
    expect(m.pueblo.id).toBe(pb.id)
    expect(m.km).toBeLessThan(3)
  })
  it('dice en palabras cómo cambia la hora frente al pueblo', () => {
    expect(diferencia([7, 15], [9, 12], 'Carhuaz')).toBe('empieza 2 h antes y dura 5 h más que en Carhuaz')
    expect(diferencia([6, 8], [6, 8], 'Caraz')).toBe('igual que en Caraz')
    expect(diferencia(null, [6, 8], 'Caraz')).toBe('en Caraz sí hay (6:00 a 8:00)')
  })
})
