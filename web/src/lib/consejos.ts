// Recomendaciones que salen del pronóstico, cada una con su porqué y su fuente (ver fuentes.ts).
// Son reglas transparentes sobre la salida del modelo, no un modelo nuevo.
import type { Dia, Hora } from './contrato'
import { fechaCorta } from './texto'

export type Razon = { texto: string; fuente: string }
const coma = (x: number) => String(x).replace('.', ',')

/** Qué limita una hora (o por qué es buena), con la cifra del pronóstico. */
export function porQue(x: Hora): Razon[] {
  const r: Razon[] = []
  if (x.dT < 2)
    r.push({
      texto: `Aire muy húmedo (ΔT ${coma(x.dT)} °C, menos de 2): la gota tarda en secar, puede escurrir de la hoja o quedarse en el aire.`,
      fuente: 'grdc',
    })
  if (x.dT > 8)
    r.push({
      texto: `Aire seco (ΔT ${coma(x.dT)} °C, más de 8): las gotas finas se evaporan antes de llegar a la hoja.`,
      fuente: 'grdc',
    })
  if (x.v < 3)
    r.push({
      texto: `Casi sin viento (${x.v} km/h): con calma puede haber inversión térmica y la nube de producto se queda flotando.`,
      fuente: 'queensland',
    })
  if (x.v > 15)
    r.push({ texto: `Viento de ${x.v} km/h (más de 15): el producto se va a otra parcela.`, fuente: 'queensland' })
  if (!r.length)
    r.push({
      texto: `ΔT de ${coma(x.dT)} °C y viento de ${x.v} km/h: los dos dentro de lo recomendado (ΔT 2–8 °C, viento 3–15 km/h).`,
      fuente: 'grdc',
    })
  return r
}

export type Consejo = { id: string; texto: string; fuente?: string; tono: 'bien' | 'ojo' | 'dato' }
const largo = (d: Dia) => (d.ventana ? d.ventana[1] - d.ventana[0] : 0)

/** Recomendaciones para el día elegido, mirando los 3 días del pueblo. */
export function consejos(dias: Dia[], elegido: string, hoy: string): Consejo[] {
  const d = dias.find((x) => x.fecha === elegido)
  if (!d) return []
  const c: Consejo[] = []
  const siguiente = dias.find((x) => x.fecha > elegido && x.ventana)
  if (!d.ventana) {
    const cuando = d.fecha === hoy ? 'Hoy' : `El ${fechaCorta(d.fecha)}`
    c.push({
      id: 'hoy-no',
      tono: 'ojo',
      texto: siguiente
        ? `${cuando} no conviene fumigar. El ${fechaCorta(siguiente.fecha)} sí, ${siguiente.texto}.`
        : `${cuando} no conviene fumigar y los próximos días tampoco tienen hora buena.`,
    })
  }
  const mejor = [...dias].sort((a, b) => largo(b) - largo(a))[0]
  if (mejor?.ventana && mejor.fecha !== elegido && largo(mejor) > largo(d))
    c.push({
      id: 'mejor',
      tono: 'bien',
      texto: `El mejor momento de los 3 días es el ${fechaCorta(mejor.fecha)}, ${mejor.texto} (${largo(mejor)} horas seguidas).`,
    })
  const v = d.ventana
  if (v && v[1] <= 11) {
    const cierra = d.horas.find((x) => x.h === v[1])
    const r = cierra && porQue(cierra)[0]
    c.push({
      id: 'temprano',
      tono: 'ojo',
      texto: `Empieza a las ${v[0]}:00: a las ${v[1]} cambia. ${r ? r.texto : ''}`.trim(),
      fuente: r?.fuente,
    })
  }
  const calma = v ? d.horas.filter((x) => x.h >= v[0] && x.h < v[1] && x.v < 3) : []
  if (calma.length)
    c.push({
      id: 'calma',
      tono: 'ojo',
      texto: `Ojo con la calma a las ${calma.map((x) => x.h).join(', ')}: mira si el humo o el polvo suben antes de empezar.`,
      fuente: 'queensland',
    })
  const distintas = d.horas.filter((x) => x.c !== x.cg).length
  if (distintas)
    c.push({
      id: 'global',
      tono: 'dato',
      texto: `En ${distintas} de ${d.horas.length} horas el pronóstico global (27 km) dice otra cosa que nuestro modelo (3 km): es lo que cambia mirar el valle de cerca.`,
    })
  return c
}
