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
    expect(r.texto).toMatch(/A las 3 de la tarde/)
    expect(r.fuente).toBeTruthy()
  })
  it('entiende otro pueblo, sin tildes ni mayúsculas', () => {
    expect(responder('y en yungay?', ctx).texto).toMatch(/^En Yungay/)
  })
  it('qué es ΔT', () => {
    expect(responder('que es delta T', ctx).texto).toMatch(/bulbo húmedo/)
  })
  it('cuánto confiar usa el acierto medido del pueblo', () => {
    expect(responder('¿es seguro?', ctx).texto).toMatch(/de cada 10 horas/)
  })
  it('lluvia: dice que no la pronostica y a quién mirar', () => {
    expect(responder('va a llover?', ctx).texto).toMatch(/no pronostica lluvia.*SENAMHI/)
  })
  it('si no entiende, propone preguntas', () => {
    const r = responder('asdf qwerty', ctx)
    expect(r.texto).toMatch(/No entendí/)
    expect(r.sugerir?.length).toBeGreaterThan(2)
  })
})
