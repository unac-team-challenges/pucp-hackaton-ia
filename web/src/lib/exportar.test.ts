import { describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import type { Pronostico, Pueblo } from './contrato'
import { csv, ics, textoCorto, textoRadio, tsv } from './exportar'

const P = normal as unknown as Pronostico
const C = P.pueblos.Carhuaz as Pueblo
const D = C.dias[0]!

describe('textos para compartir', () => {
  it('corto, con pueblo, día y hora', () => {
    expect(textoCorto(C, D)).toBe('Carhuaz, martes 8: fumiga de 9:00 a 12:00.')
  })
  it('para radio: dos frases y la fuente', () => {
    const t = textoRadio(C, D)
    expect(t).toMatch(/^Para Carhuaz, este martes 8, la mejor hora para fumigar es de 9:00 a 12:00\./)
    expect(t).toContain('no oficial')
  })
})

describe('archivos', () => {
  it('ics con la ventana en hora de Lima y aviso 30 min antes', () => {
    const s = ics(C, D, new Date('2026-12-08T15:00:00Z')) ?? ''
    expect(s).toContain('DTSTART:20261208T140000Z') // 9:00 Lima
    expect(s).toContain('DTEND:20261208T170000Z')
    expect(s).toContain('TRIGGER:-PT30M')
    expect(s.split('\r\n')[0]).toBe('BEGIN:VCALENDAR')
  })
  it('sin ventana no hay evento', () => {
    expect(ics(C, { ...D, ventana: null }, new Date())).toBeNull()
  })
  it('csv con BOM y ; para Excel en español; tsv para pegar', () => {
    const c = csv(P)
    expect(c.startsWith('﻿pueblo;fecha;')).toBe(true)
    expect(c.split('\r\n').filter(Boolean)).toHaveLength(1 + 10 * 3)
    expect(tsv(P).split('\n')[0]).toBe('pueblo\tfecha\tnuestro_modelo\tglobal_gfs\tmotivo')
  })
})
