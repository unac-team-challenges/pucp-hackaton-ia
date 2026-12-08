import { describe, expect, it } from 'vitest'
import { etiquetaHora, fechaCorta, horaCorta, SIMBOLO } from './texto'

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
