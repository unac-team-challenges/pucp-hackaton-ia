import { describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import { responder, SUGERENCIAS } from './asistente'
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

  it('«puedo fumigar» en otro pueblo mal escrito, a una hora de la tarde: veredicto con ΔT, viento y rango', () => {
    const t = responder('puedo fumigar en carhuas a las 3 de la tarde', ctx).texto
    expect(t).toMatch(/martes 8 a las 3 de la tarde en Carhuaz: no fumigues/)
    expect(t).toMatch(/22 km\/h/)
    expect(t).toMatch(/ΔT 6,4 °C/)
    expect(t).toMatch(/2 a 8 °C.*3 a 15 km\/h/)
    expect(t).toMatch(/de 9:00 a 12:00/)
  })
  it('entiende la hora escrita de varias formas', () => {
    expect(responder('se puede fumigar a las 10:30 en huaraz', ctx).texto).toMatch(/10 de la mañana en Huaraz: sí/)
    expect(responder('fumigo 3 pm', ctx).texto).toMatch(/3 de la tarde/)
    expect(responder('y a las 15 h?', ctx).texto).toMatch(/3 de la tarde/)
    expect(responder('10 am en yungai', ctx).texto).toMatch(/10 de la mañana en Yungay/)
    expect(responder('al mediodia se puede?', ctx).texto).toMatch(/12 del mediodía/)
  })
  it('día por su nombre o por su número', () => {
    expect(responder('puedo fumigar el jueves en yungay', ctx).texto).toMatch(/jueves 10.*8:00 a 13:00/)
    expect(responder('y el 10?', ctx).texto).toMatch(/jueves 10/)
    expect(responder('miercoles a las 9', ctx).texto).toMatch(/miércoles 9 a las 9 de la mañana/)
    expect(responder('el domingo?', ctx).texto).toMatch(/No hay pronóstico para ese día.*martes 8.*jueves 10/)
  })
  it('«en la mañana» es una franja de hoy; «mañana en la tarde» es la tarde del día siguiente', () => {
    const t = responder('puedo fumigar en la mañana en carhuaz?', ctx).texto
    expect(t).toMatch(/martes 8 en la mañana/)
    expect(t).toMatch(/7:00, 9:00, 10:00 y 11:00/)
    expect(responder('mañana en la tarde en carhuaz', ctx).texto).toMatch(/miércoles 9 en la tarde/)
  })
  it('producto o dosis: no recomienda, manda a la etiqueta y al técnico', () => {
    for (const q of ['que fungicida le echo', 'cuanto le pongo por mochila', 'puedo mezclar dos productos?']) {
      const t = responder(q, ctx).texto
      expect(t).toMatch(/etiqueta/)
      expect(t).toMatch(/agencia agraria/)
    }
  })
  it('lluvia, aunque esté mal escrita', () => {
    expect(responder('va a yover el jueves?', ctx).texto).toMatch(/no pronostica lluvia.*SENAMHI/)
  })
  it('fuera de tema: lo dice y ofrece preguntas parecidas, sin inventar', () => {
    const r = responder('quien gano el partido de futbol', ctx)
    expect(r.texto).toMatch(/No entendí/)
    expect(r.texto).not.toMatch(/\d/)
    expect(r.sugerir).toHaveLength(3)
    expect(responder('cuanto cuesta la papa en el mercado', ctx).texto).toMatch(/No entendí/)
  })
  it('si no entiende, sugiere las preguntas que más se parecen', () => {
    expect(responder('explicame lo de las fuentes', ctx).sugerir?.[0]).toBe('Ver las fuentes')
    expect(responder('el mapa no carga', ctx).sugerir?.[0]).toBe('Llévame al mapa')
  })
  it('¿dónde es mejor hoy? ordena los pueblos por horas buenas', () => {
    const t = responder('donde es mejor fumigar hoy', ctx).texto
    expect(t).toMatch(/martes 8/)
    expect(t.indexOf('Pomabamba')).toBeLessThan(t.indexOf('Chacas'))
    expect(t).toMatch(/San Luis/)
    expect(responder('yungay o caraz?', ctx).texto).toMatch(/Yungay.*Caraz/)
    expect(responder('Comparar pueblos', ctx).ir?.id).toBe('t-comparar')
  })
  it('viento, temperatura y humedad a una hora o en el día', () => {
    expect(responder('como esta el viento a las 12 en caraz', ctx).texto).toMatch(
      /12 del mediodía en Caraz: viento de \d+ km\/h/,
    )
    expect(responder('bientos hoy', ctx).texto).toMatch(/el viento va de 1 a 23 km\/h/)
    expect(responder('temperatura mañana en recuay', ctx).texto).toMatch(/miércoles 9.*°C/)
    expect(responder('umedad a las 6', ctx).texto).toMatch(/humedad de 77 %/)
    expect(responder('delta t a las 3', ctx).texto).toMatch(/ΔT de 5,8 °C/)
  })
  it('explica la inversión térmica, el viento y el modelo de 3 km', () => {
    expect(responder('por que no fumigar sin viento', ctx).texto).toMatch(/inversión térmica/)
    expect(responder('por que importa el viento', ctx).texto).toMatch(/15 km\/h/)
    expect(responder('que es el modelo de 3 km', ctx).texto).toMatch(/27 km/)
  })
  it('saludo, gracias y ayuda', () => {
    expect(responder('hola', ctx).sugerir?.length).toBeGreaterThan(1)
    expect(responder('buenos dias', ctx).texto).toMatch(/^Hola/)
    expect(responder('gracias!', ctx).texto).toMatch(/De nada/)
    expect(responder('ayuda', ctx).sugerir?.length).toBeGreaterThan(1)
  })
  it('las preguntas sugeridas siguen respondiendo algo útil', () => {
    for (const q of SUGERENCIAS) expect(responder(q, ctx).texto).not.toMatch(/No entendí/)
  })
})
