import { describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/ayer_normal.json'
import sinMetar from '../../../contrato/ejemplos/ayer_sin_metar.json'
import { exactas, leerAyer } from './ayer'

describe('ayer.json', () => {
  it('acepta el ejemplo real (7-dic: 11 horas con METAR)', () => {
    const a = leerAyer(normal)
    expect(a?.resumen).toMatchObject({ n: 11, acierto_modelo: 11, acierto_gfs: 4 })
  })
  it('sin METAR (n=0) no hay nada que mostrar', () => {
    expect(leerAyer(sinMetar)).toBeNull()
  })
  it('otra forma o basura: null, nunca rompe', () => {
    for (const x of [null, {}, { resumen: {} }, { resumen: { n: 3 }, horas: 'x' }, 'html'])
      expect(leerAyer(x)).toBeNull()
  })
  it('clase exacta (verde, ámbar o rojo) además de la decisión', () => {
    const a = leerAyer(normal)
    if (!a) throw new Error('sin ayer')
    expect(exactas(a, 'modelo')).toBe(8)
    expect(exactas(a, 'gfs')).toBe(4)
  })
})
