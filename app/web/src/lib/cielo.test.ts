import { describe, expect, it } from 'vitest'
import { cielo, cuentaAtras, enArco, movioDeVerdad } from './cielo'

// 2026-12-08 15:00 UTC = 10:00 en Lima
const a = (hhmm: string) => new Date(`2026-12-08T${hhmm}:00Z`)

describe('cuentaAtras', () => {
  const dia = { fecha: '2026-12-08', ventana: [11, 14] as [number, number] }
  it('antes de la ventana: cuánto falta, en horas y minutos', () => {
    expect(cuentaAtras(a('14:20'), dia)).toEqual({ estado: 'antes', texto: 'Empieza en 1 h 40 min' })
    expect(cuentaAtras(a('15:45'), dia)).toEqual({ estado: 'antes', texto: 'Empieza en 15 min' })
  })
  it('dentro de la ventana: cuánto queda', () => {
    expect(cuentaAtras(a('16:00'), dia)).toEqual({ estado: 'ahora', texto: 'Ahora es buena hora: quedan 3 h' })
    expect(cuentaAtras(a('18:30'), dia)).toEqual({ estado: 'ahora', texto: 'Ahora es buena hora: quedan 30 min' })
  })
  it('después: la de hoy ya pasó', () => {
    expect(cuentaAtras(a('19:00'), dia)).toEqual({ estado: 'paso', texto: 'La hora buena de hoy ya pasó' })
  })
  it('otro día o sin ventana: nada', () => {
    expect(cuentaAtras(a('14:00'), { fecha: '2026-12-09', ventana: [11, 14] })).toBeNull()
    expect(cuentaAtras(a('14:00'), { fecha: '2026-12-08', ventana: null })).toBeNull()
  })
})

describe('enArco', () => {
  it('6:00 a la izquierda abajo, mediodía arriba, 18:00 a la derecha abajo', () => {
    const [x6, y6] = enArco(6)
    const [x12, y12] = enArco(12)
    const [x18, y18] = enArco(18)
    expect(x6).toBeLessThan(x12)
    expect(x12).toBeLessThan(x18)
    expect(y12).toBeLessThan(y6) // en SVG, arriba es y menor
    expect(y6).toBeCloseTo(y18)
  })
})

describe('cielo', () => {
  it('amanecer cálido, mediodía azul, y entre dos horas un color intermedio', () => {
    const [arriba6, abajo6] = cielo(6)
    const [arriba12] = cielo(12)
    expect(abajo6).not.toBe(arriba6)
    expect(arriba12).not.toBe(arriba6)
    expect(cielo(7.5)[0]).toMatch(/^rgb\(\d+ \d+ \d+\)$/)
  })
})

describe('movioDeVerdad', () => {
  const ev = (x: number, y: number, pointerType = 'mouse') => ({ clientX: x, clientY: y, pointerType }) as PointerEvent
  it('un movimiento nuevo cuenta; el mismo punto (la página bajó bajo el ratón quieto) no; el dedo no', () => {
    expect(movioDeVerdad(ev(10, 10))).toBe(true)
    expect(movioDeVerdad(ev(10, 10))).toBe(false)
    expect(movioDeVerdad(ev(12, 10))).toBe(true)
    expect(movioDeVerdad(ev(40, 40, 'touch'))).toBe(false)
  })
})
