import { describe, expect, it } from 'vitest'
import fueraRango from '../../../contrato/ejemplos/pronostico_fuera_rango.json'
import muyViejo from '../../../contrato/ejemplos/pronostico_muy_viejo.json'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import parcial from '../../../contrato/ejemplos/pronostico_parcial.json'
import viejo from '../../../contrato/ejemplos/pronostico_viejo.json'
import { diaDe, estado, horaLima, type Pronostico, type Pueblo, proximaCorrida } from './contrato'

const P = (x: unknown) => x as Pronostico
const AHORA = new Date('2026-12-08T15:00:00Z') // reloj fijo de contrato/LEEME.md

describe('estado del pronóstico', () => {
  it('normal: fresco y dentro de rango', () => {
    expect(estado(P(normal), AHORA)).toEqual({ frescura: 'fresco', horas: 2, fueraRango: false })
  })
  it('viejo a las 14 h y muy viejo a las 34 h', () => {
    expect(estado(P(viejo), AHORA).frescura).toBe('viejo')
    expect(estado(P(muyViejo), AHORA).frescura).toBe('muy_viejo')
  })
  it('avisa si la entrada salió del rango del entrenamiento', () => {
    expect(estado(P(fueraRango), AHORA).fueraRango).toBe(true)
  })
})

describe('día que se muestra', () => {
  it('hoy en hora de Lima', () => {
    expect(horaLima(AHORA)).toEqual({ fecha: '2026-12-08', h: 10 })
    expect(diaDe(P(normal).pueblos.Carhuaz as Pueblo, AHORA)?.fecha).toBe('2026-12-08')
  })
  it('pueblo sin días: null, sin romper', () => {
    const sinDias = Object.values(P(parcial).pueblos).find((p) => p.dias.length === 0) as Pueblo
    expect(diaDe(sinDias, AHORA)).toBeNull()
  })
})

describe('proximaCorrida', () => {
  it('el cron corre 4:30, 10:30, 16:30 y 22:30 UTC: en Lima el dato nuevo llega hacia las 0, 6, 12 y 18 h', () => {
    expect(proximaCorrida(new Date('2026-12-08T15:00:00Z'))).toBe(12) // 10:00 Lima
    expect(proximaCorrida(new Date('2026-12-08T17:00:00Z'))).toBe(18) // 12:00 Lima en punto: la siguiente
    expect(proximaCorrida(new Date('2026-12-09T04:00:00Z'))).toBe(0) // 23:00 Lima
  })
})
