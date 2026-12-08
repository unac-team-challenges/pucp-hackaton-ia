import { describe, expect, it } from 'vitest'
import { deriva, etiquetaHora, fechaCorta, horaCorta, rumbo, SIMBOLO } from './texto'

describe('textos', () => {
  it('hora hablada para lectores de pantalla', () => {
    expect(etiquetaHora(6)).toBe('6 de la mañana')
    expect(etiquetaHora(12)).toBe('12 del mediodía')
    expect(etiquetaHora(15)).toBe('3 de la tarde')
  })
  it('hora corta en la cinta', () => {
    expect(horaCorta(9)).toBe('9')
    expect(horaCorta(13)).toBe('1')
  })
  it('fecha en castellano de Perú, sin desfase de zona', () => {
    expect(fechaCorta('2026-12-08')).toBe('martes 8')
  })
  it('símbolo por clase (no solo color)', () => {
    expect(SIMBOLO).toEqual(['✔', '!', '✕'])
  })
})

describe('deriva', () => {
  const h = (hh: number, d: number, v: number, c: 0 | 1 | 2 = 0) => ({ h: hh, c, cg: c, dT: 4, v, d, T: 15, RH: 60 })
  it('rumbo de 8 puntos hacia donde va el viento', () => {
    expect(rumbo(0)).toBe('norte')
    expect(rumbo(135)).toBe('sureste')
    expect(rumbo(337.6)).toBe('norte')
    expect(rumbo(-90)).toBe('oeste')
  })
  it('viento del noroeste (315°) lleva el producto al sureste, con la media de la ventana', () => {
    const dia = { ventana: [8, 10] as [number, number], horas: [h(7, 90, 9), h(8, 315, 6), h(9, 315, 8), h(10, 0, 20)] }
    expect(deriva(dia)).toEqual({ hacia: 'sureste', grados: 135, kmh: 7, calma: false })
  })
  it('sin ventana usa todas las horas; viento casi quieto no da rumbo', () => {
    expect(deriva({ ventana: null, horas: [h(8, 180, 2), h(9, 180, 2)] })).toEqual({
      hacia: null,
      grados: 0,
      kmh: 2,
      calma: true,
    })
    expect(deriva({ ventana: null, horas: [h(8, 180, 8), h(9, 180, 10)] })?.hacia).toBe('norte')
  })
  it('2,5 km/h de media es calma aunque se redondee a 3 (no «cambia de rumbo»)', () => {
    expect(deriva({ ventana: null, horas: [h(8, 180, 2), h(9, 180, 3)] })).toMatchObject({
      hacia: null,
      kmh: 3,
      calma: true,
    })
  })
  it('direcciones opuestas se anulan: sin rumbo claro', () => {
    expect(deriva({ ventana: null, horas: [h(8, 0, 10), h(9, 180, 10)] })).toMatchObject({ hacia: null, calma: false })
  })
  it('sin horas: null', () => {
    expect(deriva({ ventana: null, horas: [] })).toBeNull()
  })
})
