import { describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import type { Dia, Pronostico, Pueblo } from './contrato'
import { csv, ics, textoCorto, textoRadio, tsv } from './exportar'

const P = normal as unknown as Pronostico
const C = P.pueblos.Carhuaz as Pueblo
const D = C.dias[0] as Dia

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

describe('ics robusto', () => {
  it('escapa comas y punto y coma y pliega líneas largas a 75 octetos', () => {
    const raro = { ...C, nombre: 'San Luis, Áncash; Perú' }
    const s =
      ics(
        raro,
        {
          ...D,
          motivo: 'viento de 20 km/h: el producto se va a otra parcela, y más texto largo para forzar el plegado',
        },
        new Date(),
      ) ?? ''
    expect(s).toContain(String.raw`SUMMARY:Fumigar en San Luis\, Áncash\; Perú`)
    for (const l of s.split('\r\n')) expect(new TextEncoder().encode(l).length).toBeLessThanOrEqual(75)
  })
})
