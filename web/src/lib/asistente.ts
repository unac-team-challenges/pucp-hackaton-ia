// Asistente de preguntas cerradas (nivel 1): reconoce palabras clave y responde con el pronóstico cargado.
// No hay IA generativa ni red: todo se arma en el teléfono con los mismos datos que muestra la página.
import { porQue } from './consejos'
import type { Pronostico } from './contrato'
import { etiquetaHora, fechaCorta, SIGNIFICADO } from './texto'

/** ir: sección de la página a la que lleva la respuesta; ya = el asistente baja solo hasta allí. */
export type Respuesta = {
  texto: string
  fuente?: string
  sugerir?: string[]
  ir?: { id: string; nombre: string; ya?: boolean }
}
export type Contexto = { p: Pronostico; pueblo: string; fecha: string; hoy: string }

/** Preguntas sugeridas, agrupadas por lo que resuelven. */
export const GRUPOS: [string, string[]][] = [
  ['¿Cuándo?', ['¿A qué hora fumigo hoy?', '¿Y mañana?', '¿Cuál es el mejor día?', '¿Y en Yungay?']],
  ['¿Por qué?', ['¿Por qué no a las 3?', '¿Qué es ΔT?', '¿Cuánto puedo confiar?', '¿Va a llover?']],
  ['Llévame a…', ['Llévame al mapa', 'Comparar pueblos', 'Ver las fuentes']],
]
export const SUGERENCIAS = GRUPOS.flatMap(([, q]) => q)

// palabras que piden ir a una parte de la página, y a cuál
const LUGARES: [string[], string, string][] = [
  [['mapa', 'relieve', '3d', 'satelite'], 't-zona', 'el mapa'],
  [['comparar', 'pueblos', 'tabla', 'csv', 'excel', 'informe', 'pdf'], 't-comparar', 'la tabla de pueblos'],
  [['fuente', 'estudio', 'referencia'], 't-fuentes', 'las fuentes'],
  [['grafico', '3 dias', 'tres dias', 'tendencia'], 't-tendencia', 'los 3 días'],
  [['hora por hora', 'cinta'], 't-cinta', 'hora por hora'],
  [['consejo', 'recomend'], 't-consejos', 'los consejos'],
  [['compart', 'whatsapp', 'radio', 'qr', 'calendario', 'afiche', 'imprim'], 't-acciones', 'compartir'],
  [['senamhi', 'senasa', 'conect', 'api'], 't-conecta', 'Conéctalo'],
  [['pregunta', 'faq', 'dudas'], 't-preguntas', 'las preguntas frecuentes'],
  [['como lo saben', 'como lo sabemos', 'paper', 'kaggle', 'estacion'], 't-ciencia', 'cómo lo sabemos'],
  [['arriba', 'inicio', 'portada'], 't-hoy', 'el inicio'],
]
const limpio = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/δ|∆/g, 'delta ')
const tiene = (q: string, ...p: string[]) => p.some((x) => q.includes(x))

export function responder(pregunta: string, ctx: Contexto): Respuesta {
  const q = limpio(pregunta)
  // «llévame al mapa», «dónde está la tabla», «ver las fuentes»: baja hasta esa parte
  if (tiene(q, 'llevame', 'ir a', 'ir al', 'vamos', 'donde esta', 'donde veo', 'muestrame', 'ver ', 'abre', 'ensen')) {
    const l = LUGARES.find(([p]) => tiene(q, ...p))
    if (l) return { texto: `Te llevo a ${l[2]}.`, ir: { id: l[1], nombre: l[2], ya: true } }
  }
  const lugar = LUGARES.find(([p]) => p.some((x) => q === x || q === `${x}s`))
  if (lugar) return { texto: `Te llevo a ${lugar[2]}.`, ir: { id: lugar[1], nombre: lugar[2], ya: true } }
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
      ir: { id: 't-conecta', nombre: 'los avisos del SENAMHI' },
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
      ir: { id: 't-tendencia', nombre: 'los 3 días' },
    }
  }
  if (pide !== null) return { texto: `En ${pb.nombre}, ${frase(d)}.` }
  if (tiene(q, 'viento')) {
    const max = d?.horas.length ? Math.max(...d.horas.map((x) => x.v)) : 0
    const fuerte = d?.horas.find((x) => x.v > 15)
    return {
      texto: `En ${pb.nombre} el viento llega a ${max} km/h${fuerte ? `; desde las ${fuerte.h} pasa de 15 km/h y el producto se va a otra parcela` : ', sin pasar de 15 km/h'}.`,
      fuente: 'senasa',
      ir: { id: 't-cinta', nombre: 'el viento hora por hora' },
    }
  }
  if (otro || tiene(q, 'hoy', 'ahora', 'hora', 'fumig', 'cuando'))
    return d
      ? { texto: `En ${pb.nombre}, ${frase(d)}. ${d.motivo ? `${d.motivo}.` : ''}`.trim() }
      : { texto: `Todavía no hay pronóstico para ${pb.nombre}.` }
  return { texto: 'No entendí. Prueba con una de estas preguntas:', sugerir: SUGERENCIAS.slice(0, 4) }
}
