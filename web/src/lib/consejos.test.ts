import { describe, expect, it } from 'vitest'
import { consejos, porQue } from './consejos'
import type { Dia, Hora } from './contrato'

const h = (hh: number, o: Partial<Hora> = {}): Hora => ({ h: hh, c: 0, cg: 0, dT: 4, v: 8, d: 0, T: 12, RH: 60, ...o })
const dia = (fecha: string, ventana: [number, number] | null, horas: Hora[] = []): Dia => ({
  fecha,
  ventana,
  ventana_gfs: null,
  texto: ventana ? `de ${ventana[0]}:00 a ${ventana[1]}:00` : '',
  texto_gfs: '',
  motivo: '',
  horas: horas.length ? horas : Array.from({ length: 12 }, (_, i) => h(6 + i)),
})

describe('porQue', () => {
  it('dice qué limita la hora, con la cifra y la fuente', () => {
    expect(porQue(h(7, { dT: 1.2, c: 1 }))[0]).toMatchObject({ fuente: 'grdc' })
    expect(porQue(h(7, { dT: 1.2 }))[0]?.texto).toMatch(/1,2 °C/)
    expect(porQue(h(14, { v: 22, c: 2 }))[0]?.texto).toMatch(/22 km\/h/)
    expect(porQue(h(6, { v: 1, c: 1 }))[0]?.texto).toMatch(/sin viento/)
    expect(porQue(h(13, { dT: 9.5, c: 1 }))[0]?.texto).toMatch(/seco/)
  })
  it('una hora buena explica por qué es buena', () => {
    const r = porQue(h(9))
    expect(r).toHaveLength(1)
    expect(r[0]?.texto).toMatch(/dentro de lo recomendado/)
  })
})

describe('consejos', () => {
  const hoy = '2026-12-08'
  it('hoy no conviene: manda al próximo día con hora buena', () => {
    const c = consejos([dia(hoy, null), dia('2026-12-09', [8, 11])], hoy, hoy)
    expect(c.map((x) => x.id)).toContain('hoy-no')
    expect(c.find((x) => x.id === 'hoy-no')?.texto).toMatch(/miércoles 9.*8:00 a 11:00/)
  })
  it('el mejor momento de los 3 días, si no es el elegido', () => {
    const c = consejos([dia(hoy, [8, 9]), dia('2026-12-09', [7, 12])], hoy, hoy)
    expect(c.find((x) => x.id === 'mejor')?.texto).toMatch(/miércoles 9.*5 horas/)
  })
  it('empieza temprano si la ventana cierra antes de las 11, con la razón de la hora que cierra', () => {
    const horas = Array.from({ length: 12 }, (_, i) => h(6 + i, 6 + i >= 10 ? { v: 19, c: 2 } : {}))
    const c = consejos([dia(hoy, [7, 10], horas)], hoy, hoy)
    expect(c.find((x) => x.id === 'temprano')?.texto).toMatch(/a las 10.*19 km\/h/)
  })
  it('avisa de la calma dentro de la ventana', () => {
    const horas = Array.from({ length: 12 }, (_, i) => h(6 + i, 6 + i === 8 ? { v: 2 } : {}))
    expect(consejos([dia(hoy, [7, 12], horas)], hoy, hoy).map((x) => x.id)).toContain('calma')
  })
  it('cuenta en cuántas horas el global dice otra cosa que el modelo', () => {
    const horas = Array.from({ length: 12 }, (_, i) => h(6 + i, i < 4 ? { cg: 2 } : {}))
    expect(consejos([dia(hoy, [6, 18], horas)], hoy, hoy).find((x) => x.id === 'global')?.texto).toMatch(/4 de 12/)
  })
})
