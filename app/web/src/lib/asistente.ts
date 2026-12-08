// Asistente de preguntas cerradas: saca de la frase el pueblo, el día, la hora y lo que se pregunta, y responde
// con el pronóstico cargado. No hay IA generativa ni red: todo se arma en el teléfono con los mismos datos que
// muestra la página, así funciona sin señal y nadie gasta servidores ajenos.
import { porQue } from './consejos'
import type { Dia, Hora, Pronostico } from './contrato'
import { otroDia } from './recomendar'
import { etiquetaHora, fechaCorta, rumbo, SIGNIFICADO } from './texto'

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
const coma = (x: number) => String(x).replace('.', ',')
const lista = (xs: string[]) => new Intl.ListFormat('es', { type: 'conjunction' }).format(xs)
const largo = (d?: Dia) => (d?.ventana ? d.ventana[1] - d.ventana[0] : 0)
const RANGO = 'lo bueno es ΔT de 2 a 8 °C y viento de 3 a 15 km/h'

/** Distancia de edición (Levenshtein): cuántas letras hay que cambiar, poner o quitar. */
function distancia(a: string, b: string) {
  let antes = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const fila = [i]
    for (let j = 1; j <= b.length; j++)
      fila[j] = Math.min(
        (antes[j] ?? 0) + 1,
        (fila[j - 1] ?? 0) + 1,
        (antes[j - 1] ?? 0) + (a[i - 1] === b[j - 1] ? 0 : 1),
      )
    antes = fila
  }
  return antes[b.length] ?? 0
}
// Cómo suena: las faltas más comunes (b/v, s/z/c, y/ll, la h muda) no cuentan como error.
const suena = (s: string) =>
  s
    .replace(/ll/g, 'y')
    .replace(/h/g, '')
    .replace(/v/g, 'b')
    .replace(/z/g, 's')
    .replace(/c([ei])/g, 's$1')
// Palabras que vale la pena corregir; los nombres de los pueblos se suman al vuelo.
const CLAVES = [
  'fumigar',
  'fumigo',
  'viento',
  'temperatura',
  'humedad',
  'lluvia',
  'llover',
  'producto',
  'manana',
  'mediodia',
  'comparar',
  'inversion',
  'temprano',
  'confiar',
  'gracias',
]
const SEMANA = ['domingo', 'lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado']

/**
 * Cambia cada palabra mal escrita por la clave más parecida. Por sonido, igual desde 4 letras; una letra de
 * diferencia desde 5; dos desde 8. La primera letra tiene que coincidir para no confundir «partes» con «martes».
 */
function corregir(q: string, nombres: string[]) {
  const claves = [...CLAVES, ...SEMANA, ...nombres.flatMap((n) => n.split(' '))]
  return q.replace(/[a-z]+/g, (w) => {
    if (w.length < 4 || claves.includes(w)) return w
    const tope = w.length >= 8 ? 2 : w.length >= 5 ? 1 : 0
    const sw = suena(w)
    let mejor = w
    let min = tope + 1
    for (const c of claves) {
      const sc = suena(c)
      if (sc[0] !== sw[0]) continue
      const d = distancia(sw, sc)
      if (d < min) [mejor, min] = [c, d]
    }
    return mejor
  })
}

/** Hora de 0 a 23 escrita como «a las 3», «3 pm», «3 de la tarde», «15 h», «10:30» o «mediodía»; null si no hay. */
function horaDe(q: string) {
  const m =
    q.match(/\b(\d{1,2})(?::\d{2})?\s*(am|pm|de la manana|de la tarde|de la noche|del mediodia|h|hrs|horas)\b/) ??
    q.match(/\b(?:a las|las|a la|la)\s*(\d{1,2})\b/) ??
    q.match(/\b(\d{1,2}):\d{2}\b/)
  if (!m) return tiene(q, 'mediodia') ? 12 : null
  const h = Number(m[1])
  const s = m[2] ?? ''
  if (h < 12 && (s === 'pm' || tiene(s, 'tarde', 'noche'))) return h + 12
  // sin «am», de 1 a 5 se entiende de la tarde: nadie fumiga a las 3 de la madrugada
  return h < 6 && s !== 'am' ? h + 12 : h
}

/** Lo que dice una hora del día sobre una variable: «viento de 9 km/h, viene del norte (…)». */
function dato(x: Hora, que: 'v' | 'T' | 'RH' | 'dT') {
  if (que === 'v') return `viento de ${x.v} km/h, viene del ${rumbo(x.d)} (lo bueno: de 3 a 15 km/h)`
  if (que === 'T') return `temperatura de ${coma(x.T)} °C`
  if (que === 'RH') return `humedad de ${x.RH} %`
  return `ΔT de ${coma(x.dT)} °C (lo bueno: de 2 a 8 °C)`
}

export function responder(pregunta: string, ctx: Contexto): Respuesta {
  const crudo = limpio(pregunta.slice(0, 300))
  // «llévame al mapa», «dónde está la tabla», «ver las fuentes»: baja hasta esa parte
  if (
    tiene(crudo, 'llevame', 'ir a', 'ir al', 'vamos', 'donde esta', 'donde veo', 'muestrame', 'ver ', 'abre', 'ensen')
  ) {
    const l = LUGARES.find(([p]) => tiene(crudo, ...p))
    if (l) return { texto: `Te llevo a ${l[2]}.`, ir: { id: l[1], nombre: l[2], ya: true } }
  }
  const lugar = LUGARES.find(([p]) => p.some((x) => crudo === x || crudo === `${x}s`))
  if (lugar) return { texto: `Te llevo a ${lugar[2]}.`, ir: { id: lugar[1], nombre: lugar[2], ya: true } }

  const pueblos = Object.values(ctx.p.pueblos)
  const q = corregir(
    crudo.replace(/([ap])\.\s?m\.?/g, '$1m'),
    pueblos.map((x) => limpio(x.nombre)),
  )
  const palabras = q.split(/[^a-z0-9]+/).filter(Boolean)

  if (palabras.length <= 4 && tiene(q, 'gracias'))
    return { texto: 'De nada. Antes de salir, vuelve a mirar: el pronóstico se actualiza cada 6 horas.' }
  if (palabras.length <= 3 && ['hola', 'buenas', 'buenos', 'buen', 'alo', 'saludos'].includes(palabras[0] ?? ''))
    return {
      texto: 'Hola. Pregúntame con tus palabras a qué hora fumigar. Por ejemplo:',
      sugerir: SUGERENCIAS.slice(0, 3),
    }
  if (tiene(q, 'ayuda', 'que puedes', 'que sabes', 'como funciona', 'como te uso', 'que puedo preguntar'))
    return {
      texto:
        'Pregúntame si puedes fumigar en tu pueblo a una hora o un día, cuál es la mejor hora, cómo estará el viento, la temperatura o la humedad, o en qué pueblo conviene más. Por ejemplo:',
      sugerir: ['¿A qué hora fumigo hoy?', '¿Puedo fumigar mañana a las 10?', '¿Dónde es mejor hoy?'],
    }
  // de productos y dosis no opinamos, aunque pregunte por la rancha
  if (
    tiene(
      q,
      'dosis',
      'mezcl',
      'cuanto echo',
      'cuanto le echo',
      'cuanto pongo',
      'cuanto le pongo',
      'que producto',
      'cual producto',
      'que fungicida',
      'cual fungicida',
      'que insecticida',
      'que veneno',
      'que le echo',
      'que echo',
      'por mochila',
      'por litro',
      'por cilindro',
    )
  )
    return {
      texto:
        'No recomendamos productos, dosis ni mezclas. Lee la etiqueta del producto y consulta al técnico o a la agencia agraria de tu zona. Aquí solo decimos a qué hora el aire ayuda.',
    }
  if (tiene(q, 'llov', 'lluvia', 'llueve', 'garua', 'aguacero'))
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
  if (tiene(q, 'modelo', ' km', 'global', 'gfs', 'resolucion'))
    return {
      texto:
        'El pronóstico global mira la región en cuadros de 27 km: ve el valle borroso. Nuestro modelo, experimental, lo afina a cuadros de 3 km y sigue las quebradas; por eso cambia de un pueblo a otro.',
      ir: { id: 't-ciencia', nombre: 'cómo lo sabemos' },
    }
  // pueblos que nombra, en el orden en que los nombra
  const nombrados = pueblos
    .map((x) => ({ x, en: q.search(new RegExp(`\\b${limpio(x.nombre)}\\b`)) }))
    .filter((y) => y.en >= 0)
    .sort((a, b) => a.en - b.en)
    .map((y) => y.x)
  const otro = nombrados[0]
  const pb = otro ?? pueblos.find((x) => x.id === ctx.pueblo)
  if (!pb) return { texto: 'Todavía no hay pronóstico para este pueblo.' }

  if (tiene(q, 'confi', 'acierta', 'exact')) {
    const c = pb.confianza
    return typeof c?.acierto_modelo === 'number'
      ? {
          texto: `En ${pb.nombre}, en la prueba de junio, nuestro modelo acertó ${Math.round(c.acierto_modelo * 10)} de cada 10 horas${typeof c.acierto_gfs === 'number' ? `; el pronóstico global, ${Math.round(c.acierto_gfs * 10)}` : ''}.`,
        }
      : { texto: `Para ${pb.nombre} todavía no hay medición de acierto.` }
  }

  // día: número («el 10»), nombre («jueves»), pasado mañana, mañana u hoy; si no dice, el que mira en la página
  const hoyI = Math.max(
    0,
    pb.dias.findIndex((x) => x.fecha >= ctx.hoy),
  )
  const num = q.match(
    new RegExp(`\\b(?:el|dia|${SEMANA.join('|')})\\s+(\\d{1,2})\\b(?!\\s*(?::|am|pm|h\\b|hrs|hora|de la|del|km))`),
  )
  const sem = SEMANA.findIndex((n) => new RegExp(`\\b${n}\\b`).test(q))
  let pide: number | null = null
  if (num) pide = pb.dias.findIndex((x) => Number(x.fecha.slice(8)) === Number(num[1]))
  else if (sem >= 0) pide = pb.dias.findIndex((x) => new Date(`${x.fecha}T12:00:00Z`).getUTCDay() === sem)
  else if (tiene(q, 'pasado manana')) pide = hoyI + 2
  // «mañana» es el día siguiente salvo en «por la mañana» / «de la mañana» / «en la mañana»
  else if (/(^|[^a-z])manana/.test(q.replace(/(por|de|en|a) la manana/g, ''))) pide = hoyI + 1
  else if (/\bhoy\b/.test(q)) pide = hoyI
  const elegido = pb.dias.findIndex((x) => x.fecha === ctx.fecha)
  const d = pb.dias[pide ?? (elegido >= 0 ? elegido : hoyI)]
  if (pide !== null && !d) {
    const [a, z] = [pb.dias[0], pb.dias.at(-1)]
    return {
      texto: `No hay pronóstico para ese día.${a && z ? ` Tenemos del ${fechaCorta(a.fecha)} al ${fechaCorta(z.fecha)}.` : ''}`,
    }
  }
  if (!d) return { texto: `Todavía no hay pronóstico para ${pb.nombre}.` }
  const fecha = fechaCorta(d.fecha)
  const hora = horaDe(q)
  const franja: [number, number, string] | null =
    hora !== null
      ? null
      : /(por|de|en|a) la manana|temprano/.test(q)
        ? [6, 12, 'en la mañana']
        : /(por|de|en|a) la tarde/.test(q)
          ? [12, 18, 'en la tarde']
          : null
  const horas = franja ? d.horas.filter((x) => x.h >= franja[0] && x.h < franja[1]) : d.horas
  const fuera = { texto: 'Solo pronosticamos de 6 de la mañana a 6 de la tarde.' }
  const porque = tiene(q, 'por que', 'para que', 'importa', 'que pasa')

  if (tiene(q, 'inversion') || (porque && tiene(q, 'calma', 'sin viento', 'no hay viento')))
    return {
      texto:
        'Sin viento no conviene: con calma, sobre todo temprano y al atardecer, puede haber inversión térmica. El aire frío queda abajo, la nube de gotas finas se queda flotando y se va lejos sin que lo notes. Lo bueno es viento de 3 a 15 km/h.',
      fuente: 'ndsu',
    }

  // ¿dónde es mejor? o dos pueblos nombrados: ordena por horas seguidas buenas ese día
  if (nombrados.length > 1 || tiene(q, 'donde', 'compar', 'que pueblo', 'cual pueblo', 'otros pueblos')) {
    const filas = (nombrados.length > 1 ? nombrados : pueblos)
      .map((x) => ({ x, dia: x.dias.find((y) => y.fecha === d.fecha) }))
      .sort((a, b) => largo(b.dia) - largo(a.dia))
      .slice(0, nombrados.length > 1 ? undefined : 3)
      .map(({ x, dia }) => `${x.nombre}, ${dia?.ventana ? dia.texto : 'sin hora buena'}`)
    return {
      texto: `El ${fecha}, donde hay más horas seguidas para fumigar: ${filas.join('; ')}.`,
      ir: { id: 't-comparar', nombre: 'la tabla de pueblos', ya: tiene(q, 'compar') },
    }
  }

  const que = tiene(q, 'viento', 'ventea', 'sopla', 'brisa')
    ? 'v'
    : tiene(q, 'temperatura', 'calor', 'frio', 'grados', 'helada')
      ? 'T'
      : tiene(q, 'humedad', 'humedo')
        ? 'RH'
        : tiene(` ${q}`, 'delta', ' dt', 'bulbo')
          ? 'dT'
          : null
  if (que === 'dT' && (tiene(q, 'que es', 'significa') || (hora === null && pide === null && !franja)))
    return {
      texto:
        'ΔT es la temperatura del aire menos la de bulbo húmedo: dice qué tan rápido se seca la gota. Entre 2 y 8 °C es bueno; con menos, la gota no seca; con más, se evapora antes de llegar.',
      fuente: 'bom',
    }
  if (que === 'v' && porque && hora === null)
    return {
      texto:
        'El viento lleva el producto. Con más de 15 km/h se va a la parcela del vecino, a la casa o al agua. Con menos de 3 km/h tampoco conviene: con calma la nube se queda flotando. Lo bueno es de 3 a 15 km/h.',
      fuente: 'senasa',
    }
  if (que) {
    if (hora !== null) {
      const x = d.horas.find((y) => y.h === hora)
      return x ? { texto: `El ${fecha} a las ${etiquetaHora(hora)} en ${pb.nombre}: ${dato(x, que)}.` } : fuera
    }
    if (!horas.length) return fuera
    const vs = horas.map((x) => x[que])
    const [min, max] = [coma(Math.min(...vs)), coma(Math.max(...vs))]
    const cuando = `En ${pb.nombre}, el ${fecha}${franja ? ` ${franja[2]}` : ''},`
    if (que === 'v') {
      const fuerte = horas.find((x) => x.v > 15)
      return {
        texto: `${cuando} el viento va de ${min} a ${max} km/h${fuerte ? `; desde las ${etiquetaHora(fuerte.h)} pasa de 15 km/h y el producto se va a otra parcela` : ', sin pasar de 15 km/h'}.`,
        fuente: 'senasa',
        ir: { id: 't-cinta', nombre: 'el viento hora por hora' },
      }
    }
    if (que === 'T') return { texto: `${cuando} la temperatura va de ${min} a ${max} °C.` }
    if (que === 'RH') return { texto: `${cuando} la humedad va de ${min} a ${max} %.` }
    return { texto: `${cuando} ΔT va de ${min} a ${max} °C; lo bueno es de 2 a 8 °C.`, fuente: 'bom' }
  }

  // ¿puedo a tal hora? (o «¿por qué no?» sin hora: la primera hora que no conviene)
  if (hora !== null || tiene(q, 'por que')) {
    const h = hora ?? d.horas.find((x) => x.c !== 0)?.h ?? 12
    const x = d.horas.find((y) => y.h === h)
    if (!x) return fuera
    const r = porQue(x)
    const extra =
      x.c === 0
        ? ''
        : ` A esa hora: ΔT ${coma(x.dT)} °C y viento ${x.v} km/h; ${RANGO}.${d.ventana ? ` Mejor fumiga ${d.texto}.` : ''}`
    return {
      texto: `El ${fecha} a las ${etiquetaHora(h)} en ${pb.nombre}: ${SIGNIFICADO[x.c]}. ${r.map((y) => y.texto).join(' ')}${extra}`,
      fuente: r[0]?.fuente,
    }
  }
  if (
    tiene(q, 'mejor dia', 'que dia', 'cual dia', 'semana', 'que fecha') ||
    (tiene(q, 'mejor') && pide === null && !franja && !tiene(q, 'hora'))
  ) {
    const m = [...pb.dias].sort((a, b) => largo(b) - largo(a))[0]
    return {
      texto: m?.ventana
        ? `En ${pb.nombre}, el mejor de los 3 días es el ${fechaCorta(m.fecha)}, ${m.texto}.`
        : `En ${pb.nombre} ningún día de los 3 tiene hora buena.`,
      ir: { id: 't-tendencia', nombre: 'los 3 días' },
    }
  }
  if (franja) {
    const buenas = horas.filter((x) => x.c === 0).map((x) => `${x.h}:00`)
    return {
      texto: buenas.length
        ? `En ${pb.nombre}, el ${fecha} ${franja[2]}, puedes fumigar a las ${lista(buenas)}.`
        : `En ${pb.nombre}, el ${fecha} ${franja[2]} no hay hora buena.${d.ventana ? ` Fumiga ${d.texto}.` : ''}`,
    }
  }
  if (otro || pide !== null || tiene(q, 'hora', 'fumi', 'cuando', 'puedo', 'se puede', 'conviene', 'aplic', 'echar')) {
    const o = otroDia(pb.dias, d.fecha, ctx.hoy)
    const luego = !o
      ? ''
      : o.motivo === 'ninguno'
        ? ' Los otros días tampoco tienen hora buena.'
        : ` El ${fechaCorta(o.fecha)} ${o.motivo === 'no_hoy' ? 'sí' : 'tienes más tiempo'}: ${o.texto}.`
    const frase = d.ventana ? `fumiga el ${fecha} ${d.texto}` : `el ${fecha} no hay hora buena`
    return {
      texto: `En ${pb.nombre}, ${frase}.${d.motivo ? ` ${d.motivo.charAt(0).toUpperCase()}${d.motivo.slice(1)}.` : ''}${luego}`,
    }
  }

  // no la entendió: lo dice y ofrece las sugeridas que comparten más palabras con la pregunta
  const vacias = ['que', 'por', 'para', 'los', 'las', 'una', 'como', 'hay', 'del', 'con', 'esta', 'son']
  const claves = (s: string) =>
    limpio(s)
      .split(/[^a-z0-9]+/)
      .filter((w) => w.length > 2 && !vacias.includes(w))
  const mias = claves(q)
  const parecido = (s: string) => claves(s).filter((w) => mias.includes(w)).length
  return {
    texto:
      'No entendí esa pregunta y prefiero no inventar. Sé de horas para fumigar, viento, ΔT, temperatura y humedad. Prueba con una de estas:',
    sugerir: [...SUGERENCIAS].sort((a, b) => parecido(b) - parecido(a)).slice(0, 3),
  }
}
