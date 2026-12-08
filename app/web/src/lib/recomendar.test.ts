import { describe, expect, it } from 'vitest'
import type { Dia, Ventana } from './contrato'
import { otroDia } from './recomendar'

const d = (fecha: string, ventana: Ventana) =>
  ({ fecha, ventana, texto: ventana ? `de ${ventana[0]}:00 a ${ventana[1]}:00` : '' }) as Dia

describe('otroDia', () => {
  it('hoy sin hora buena: propone el primer día con la ventana más larga', () => {
    const r = otroDia([d('2026-12-08', null), d('2026-12-09', [9, 11]), d('2026-12-10', [8, 12])], '2026-12-08')
    expect(r).toEqual({ fecha: '2026-12-10', texto: 'de 8:00 a 12:00', motivo: 'no_hoy' })
  })
  it('hoy hay ventana pero otro día da al menos 2 h más', () => {
    const r = otroDia([d('2026-12-08', [9, 10]), d('2026-12-09', [8, 12])], '2026-12-08')
    expect(r?.motivo).toBe('mas_largo')
  })
  it('nunca propone un día que ya pasó (pronóstico de ayer aún publicado)', () => {
    const r = otroDia(
      [d('2026-12-08', [9, 18]), d('2026-12-09', [9, 12]), d('2026-12-10', [9, 12])],
      '2026-12-09',
      '2026-12-09',
    )
    expect(r).toBeNull()
  })
  it('una hora más no justifica esperar', () => {
    expect(otroDia([d('2026-12-08', [9, 11]), d('2026-12-09', [8, 11])], '2026-12-08')).toBeNull()
  })
  it('ningún día con hora buena', () => {
    expect(otroDia([d('2026-12-08', null), d('2026-12-09', null)], '2026-12-08')).toEqual({
      fecha: '',
      texto: '',
      motivo: 'ninguno',
    })
  })
  it('empate: el más cercano', () => {
    expect(
      otroDia([d('2026-12-08', null), d('2026-12-09', [8, 10]), d('2026-12-10', [8, 10])], '2026-12-08')?.fecha,
    ).toBe('2026-12-09')
  })
})
