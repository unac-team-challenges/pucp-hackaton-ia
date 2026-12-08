// Asistente de preguntas cerradas (nivel 1): reconoce palabras clave y responde con el pronóstico cargado.
// No hay IA generativa ni red: todo se arma en el teléfono con los mismos datos que muestra la página.
import { porQue } from './consejos'
import type { Pronostico } from './contrato'
import { etiquetaHora, fechaCorta, SIGNIFICADO } from './texto'

export type Respuesta = { texto: string; fuente?: string; sugerir?: string[] }
export type Contexto = { p: Pronostico; pueblo: string; fecha: string; hoy: string }

export const SUGERENCIAS = [
  '¿A qué hora fumigo hoy?',
  '¿Y mañana?',
  '¿Cuál es el mejor día?',
  '¿Por qué no a las 3?',
  '¿Qué es ΔT?',
  '¿Cuánto puedo confiar?',
  '¿Y en Yungay?',
  '¿Va a llover?',
]
const limpio = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/δ|∆/g, 'delta ')
const tiene = (q: string, ...p: string[]) => p.some((x) => q.includes(x))

export function responder(pregunta: string, ctx: Contexto): Respuesta {
  const q = limpio(pregunta)
  const pueblos = Object.values(ctx.p.pueblos)
  const otro = pueblos.find((x) => q.includes(limpio(x.nombre)))
  const pb = otro ?? pueblos.find((x) => x.id === ctx.pueblo)
  if (!pb) return { texto: 'Todavía no hay pronóstico para este pueblo.' }
  const hoyI = Math.max(
    0,
    pb.dias.findIndex((x) => x.fecha === ctx.fecha),
  )
  // «mañana» es el día siguiente salvo en «por la mañana» / «de la mañana» / «en la mañana»
  const pide = tiene(q, 'pasado manana')
    ? 2
    : /(^|[^a-z])manana/.test(q.replace(/(por|de|en) la manana/g, ''))
      ? 1
      : null
  const i = pide ?? hoyI
  const d = pb.dias[i]
  if (pide !== null && !d) return { texto: 'No hay pronóstico para ese día.' }
  const frase = (x: typeof d) =>
    x ? (x.ventana ? `fumiga el ${fechaCorta(x.fecha)} ${x.texto}` : `el ${fechaCorta(x.fecha)} no hay hora buena`) : ''

  if (tiene(q, 'llov', 'lluvia', 'llueve'))
    return {
      texto:
        'Nuestro modelo no pronostica lluvia. Una lluvia poco después de fumigar le quita eficacia al producto: mira los avisos del SENAMHI antes de salir.',
      fuente: 'tofoli',
    }
  if (tiene(q, 'rancha', 'tizon', 'hongo'))
    return {
      texto:
        'No avisamos la rancha: eso lo publica el SENAMHI para Áncash. Nosotros decimos a qué hora el aire y el viento ayudan a que el tratamiento llegue a la hoja.',
      fuente: 'senamhi-rancha',
    }
  if (tiene(q, 'producto', 'dosis', 'cuanto echo', 'mezcla', 'fungicida'))
    return { texto: 'Qué producto y cuánto lo dicen el ingeniero agrónomo y la etiqueta. Aquí solo decimos cuándo.' }
  if (tiene(q, 'delta', 'que es dt', ' dt'))
    return {
      texto:
        'ΔT es la temperatura del aire menos la de bulbo húmedo: dice qué tan rápido se seca la gota. Entre 2 y 8 °C es bueno; con menos, la gota no seca; con más, se evapora antes de llegar.',
      fuente: 'bom',
    }
  if (tiene(q, 'confi', 'acierta', 'exact')) {
    const c = pb.confianza
    return typeof c?.acierto_modelo === 'number'
      ? {
          texto: `En ${pb.nombre}, en la prueba de junio, nuestro modelo acertó ${Math.round(c.acierto_modelo * 10)} de cada 10 horas${typeof c.acierto_gfs === 'number' ? `; el pronóstico global, ${Math.round(c.acierto_gfs * 10)}` : ''}.`,
        }
      : { texto: `Para ${pb.nombre} todavía no hay medición de acierto.` }
  }
  const hora = q.match(/\b(?:a las|las|a la)\s*(\d{1,2})\b/)
  if (hora || tiene(q, 'por que')) {
    let h = hora ? Number(hora[1]) : (d?.horas.find((x) => x.c !== 0)?.h ?? 12)
    if (h < 6) h += 12
    const x = d?.horas.find((y) => y.h === h)
    if (x && d) {
      const r = porQue(x)[0]
      return {
        texto: `El ${fechaCorta(d.fecha)} a las ${etiquetaHora(h)} en ${pb.nombre}: ${SIGNIFICADO[x.c]}. ${r?.texto ?? ''}`,
        fuente: r?.fuente,
      }
    }
    return { texto: 'Solo pronosticamos de 6 de la mañana a 6 de la tarde.' }
  }
  if (tiene(q, 'mejor', 'cual dia', 'que dia', 'semana')) {
    const m = [...pb.dias].sort(
      (a, b) => (b.ventana ? b.ventana[1] - b.ventana[0] : 0) - (a.ventana ? a.ventana[1] - a.ventana[0] : 0),
    )[0]
    return {
      texto: m?.ventana
        ? `En ${pb.nombre}, el mejor de los 3 días es el ${fechaCorta(m.fecha)}, ${m.texto}.`
        : `En ${pb.nombre} ningún día de los 3 tiene hora buena.`,
    }
  }
  if (pide !== null) return { texto: `En ${pb.nombre}, ${frase(d)}.` }
  if (tiene(q, 'viento')) {
    const max = d?.horas.length ? Math.max(...d.horas.map((x) => x.v)) : 0
    const fuerte = d?.horas.find((x) => x.v > 15)
    return {
      texto: `En ${pb.nombre} el viento llega a ${max} km/h${fuerte ? `; desde las ${fuerte.h} pasa de 15 km/h y el producto se va a otra parcela` : ', sin pasar de 15 km/h'}.`,
      fuente: 'senasa',
    }
  }
  if (otro || tiene(q, 'hoy', 'ahora', 'hora', 'fumig', 'cuando'))
    return d
      ? { texto: `En ${pb.nombre}, ${frase(d)}. ${d.motivo ? `${d.motivo}.` : ''}`.trim() }
      : { texto: `Todavía no hay pronóstico para ${pb.nombre}.` }
  return { texto: 'No entendí. Prueba con una de estas preguntas:', sugerir: SUGERENCIAS.slice(0, 5) }
}
