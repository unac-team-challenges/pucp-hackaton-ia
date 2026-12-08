import { describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import { responder } from './asistente'
import type { Pronostico } from './contrato'

const p = normal as unknown as Pronostico
const ctx = { p, pueblo: 'huaraz', fecha: '2026-12-08', hoy: '2026-12-08' }

describe('responder', () => {
  it('¿y mañana? da la hora buena del día siguiente', () => {
    expect(responder('¿y mañana?', ctx).texto).toMatch(/miércoles 9.*6:00 a 8:00/)
  })
  it('¿por qué no a las 3? explica esa hora con la cifra', () => {
    const r = responder('por qué no a las 3', ctx)
    expect(r.texto).toMatch(/martes 8 a las 3 de la tarde/)
    expect(r.fuente).toBeTruthy()
  })
  it('entiende otro pueblo, sin tildes ni mayúsculas', () => {
    expect(responder('y en yungay?', ctx).texto).toMatch(/^En Yungay/)
  })
  it('«mañana a las 9» mira la hora de mañana, no la de hoy', () => {
    expect(responder('¿y mañana a las 9?', ctx).texto).toMatch(/miércoles 9.*9 de la mañana/)
  })
  it('«por la mañana» no es «mañana» (el día siguiente)', () => {
    expect(responder('¿a qué hora fumigo por la mañana?', ctx).texto).toMatch(/martes 8/)
  })
  it('día que no existe: lo dice, no repite el de hoy', () => {
    const corto = {
      ...ctx,
      p: {
        ...p,
        pueblos: { x: { ...Object.values(p.pueblos)[0], dias: Object.values(p.pueblos)[0]?.dias.slice(0, 1) } },
      },
    } as typeof ctx
    expect(responder('pasado mañana', { ...corto, pueblo: 'huaraz' }).texto).toMatch(/No hay pronóstico para ese día/)
  })
  it('qué es ΔT', () => {
    expect(responder('que es delta T', ctx).texto).toMatch(/bulbo húmedo/)
  })
  it('cuánto confiar usa el acierto medido del pueblo', () => {
    expect(responder('¿cuánto puedo confiar?', ctx).texto).toMatch(/de cada 10 horas/)
  })
  it('lluvia: dice que no la pronostica y a quién mirar', () => {
    expect(responder('va a llover?', ctx).texto).toMatch(/no pronostica lluvia.*SENAMHI/)
  })
  it('si no entiende, propone preguntas', () => {
    const r = responder('asdf qwerty', ctx)
    expect(r.texto).toMatch(/No entendí/)
    expect(r.sugerir?.length).toBeGreaterThan(2)
  })
  it('lleva a una parte de la página cuando se le pide', () => {
    expect(responder('llévame al mapa', ctx).ir).toEqual({ id: 't-zona', nombre: 'el mapa', ya: true })
    expect(responder('¿dónde está la tabla?', ctx).ir?.id).toBe('t-comparar')
    expect(responder('fuentes', ctx).ir?.id).toBe('t-fuentes')
    expect(responder('¿por qué no a las 3?', ctx).ir).toBeUndefined()
  })
})
