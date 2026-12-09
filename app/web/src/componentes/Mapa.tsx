import { signal } from '@preact/signals'
import { useEffect, useMemo, useRef, useState } from 'preact/hooks'
import { barridoSvg, ESCALAS, flujoSvg, pintarVariable, VARIABLES, type Variable } from '../lib/capas'
import type { Clase, Pueblo } from '../lib/contrato'
import { miles } from '../lib/grafico'
import { cambio, celdaEn, cono, sombreado } from '../lib/mapa'
import { etiquetaHora, rumbo, SIGNIFICADO, SIMBOLO } from '../lib/texto'
import { type Grilla, horaDe, type Muestra, muestreadores } from '../lib/viento'
import { irA } from './Capas'
import { fijarChacra } from './Chacra'
import { Icono, type NombreIcono } from './Icono'
import type { MapaReal } from './MapaReal'
import type { Relieve3D } from './Relieve3D'
import { sistemaOscuro, tema } from './Tema'

// WCAG 2.2.2: la animación se puede pausar.
const pausa = signal(false)

const color = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim()
const utcDe = (fecha: string, h: number) => {
  const d = new Date(`${fecha}T00:00:00Z`)
  d.setUTCHours(h + 5) // Lima = UTC-5
  return d.toISOString().slice(0, 13).replace(/[-T]/g, '')
}
const reducido = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

type Vista = 'modelo' | 'gfs'
const CAPAS = [
  ['plano', 'Mapa 3 km'],
  ['relieve', 'Relieve 3D'],
  ['real', 'Mapa real'],
] as const
type Capa = (typeof CAPAS)[number][0]
const ICONO_VAR: Record<Variable, NombreIcono> = { clase: 'diana', viento: 'viento', temp: 'termo', altura: 'montana' }
let mapas = 0
/** Las vistas 3D y real son trozos aparte (three y Leaflet pesan): se bajan la primera vez que alguien las elige. */
interface Trozos {
  relieve?: typeof Relieve3D
  real?: typeof MapaReal
  fallo?: boolean
}
const ANCHO = 600 // resolución interna del lienzo (1:2, como la grilla 35×70); se ve nítido hasta ~300 px de CSS a 2x
const ALTO = 1200

/** Relieve en un lienzo de 35×70: sombra negra y luz blanca con transparencia, sirve en claro y en oscuro. */
function lienzoRelieve(g: Grilla) {
  const s = sombreado(g.dem, g.filas, g.columnas)
  const r = document.createElement('canvas')
  r.width = g.columnas
  r.height = g.filas
  const c = r.getContext('2d')
  if (!c) return r
  for (let i = 0; i < g.filas; i++)
    for (let j = 0; j < g.columnas; j++) {
      const v = s[i * g.columnas + j] as number
      // plano ≈ 0,71: más oscuro en la sombra, un brillo suave al sol
      c.fillStyle =
        v < 0.71
          ? `rgb(0 0 0 / ${((0.71 - v) * 1.3).toFixed(3)})`
          : `rgb(255 255 255 / ${((v - 0.71) * 1.2).toFixed(3)})`
      c.fillRect(j, g.filas - 1 - i, 1, 1)
    }
  return r
}

interface Dibujo {
  g: Grilla
  clase: string
  relieve: HTMLCanvasElement
  pueblos: Pueblo[]
  pueblo: Pueblo
  deriva: ReturnType<typeof cono>
  variable: Variable
  k: number
}

/** Relieve + clases (con trama en rojo) + cono de deriva + pueblos con nombre. Fila 0 = sur, abajo. */
function dibujarMapa(cv: HTMLCanvasElement, d: Dibujo) {
  const c = cv.getContext('2d')
  if (!c) return
  const { g } = d
  const w = cv.width / g.columnas,
    a = cv.height / g.filas
  const k = cv.width / (cv.clientWidth || 300) // px internos por px de CSS: textos y trazos legibles
  c.globalAlpha = 1
  c.fillStyle = color('--suelo')
  c.fillRect(0, 0, cv.width, cv.height)
  // clases: celdas nítidas
  const rayas = document.createElement('canvas')
  rayas.width = rayas.height = Math.round(6 * k)
  const r = rayas.getContext('2d')
  if (r) {
    r.fillStyle = color('--no')
    r.fillRect(0, 0, rayas.width, rayas.height)
    r.strokeStyle = 'rgb(0 0 0 / 0.4)'
    r.lineWidth = k
    r.beginPath()
    r.moveTo(0, rayas.height)
    r.lineTo(rayas.width, 0)
    r.stroke()
  }
  const tinta = [color('--fumiga'), color('--cuidado'), c.createPattern(rayas, 'repeat') ?? color('--no')]
  c.globalAlpha = 0.72
  // bordes en píxeles enteros: sin solaparse, la transparencia no deja costuras de cuadrícula
  const X = (j: number) => Math.round(j * w),
    Y = (i: number) => Math.round(cv.height - i * a)
  if (d.variable !== 'clase') pintarVariable(c, g, d.k, d.variable, { alfa: 0.85, flechas: false })
  else
    for (let i = 0; i < g.filas; i++)
      for (let j = 0; j < g.columnas; j++) {
        c.fillStyle = tinta[Number(d.clase[i * g.columnas + j])] ?? 'transparent'
        c.fillRect(X(j), Y(i + 1), X(j + 1) - X(j), Y(i) - Y(i + 1))
      }
  // relieve encima, suavizado: las quebradas se leen a través del color
  c.globalAlpha = 1
  c.imageSmoothingEnabled = true
  c.imageSmoothingQuality = 'high'
  c.drawImage(d.relieve, 0, 0, cv.width, cv.height)
  const px = (p: Pueblo): [number, number] => [(p.pixel[1] + 0.5) * w, cv.height - (p.pixel[0] + 0.5) * a]
  // cono de deriva desde el pueblo elegido (orientativo)
  const [x0, y0] = px(d.pueblo)
  if (d.deriva) {
    const rad = d.deriva.largo * cv.width * 0.3
    const centro = ((d.deriva.hacia - 90) * Math.PI) / 180 // rumbo (0 = norte, horario) a ángulo del lienzo
    const ab = ((d.deriva.apertura / 2) * Math.PI) / 180
    c.beginPath()
    c.moveTo(x0, y0)
    c.arc(x0, y0, rad, centro - ab, centro + ab)
    c.closePath()
    c.fillStyle = color('--hielo')
    c.globalAlpha = 0.45
    c.fill()
    c.globalAlpha = 1
    c.lineWidth = 2 * k
    c.strokeStyle = color('--hielo')
    c.stroke()
  }
  // pueblos: punto, anillo en el elegido y nombre con halo; si el nombre choca con otro, se prueba a la izquierda
  c.font = `700 ${Math.round(13 * k)}px "Atkinson Hyperlegible Next", system-ui, sans-serif`
  c.textBaseline = 'middle'
  const ocupados: [number, number, number, number][] = []
  const libre = (b: [number, number, number, number]) =>
    b[0] >= 0 && b[2] <= cv.width && !ocupados.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])
  const orden = [d.pueblo, ...d.pueblos.filter((p) => p.id !== d.pueblo.id)]
  for (const p of orden) {
    const [x, y] = px(p)
    const el = p.id === d.pueblo.id
    c.beginPath()
    c.arc(x, y, (el ? 6 : 4) * k, 0, 2 * Math.PI)
    c.fillStyle = color('--tinta')
    c.fill()
    c.lineWidth = 2 * k
    c.strokeStyle = color('--suelo')
    c.stroke()
    if (el) {
      c.beginPath()
      c.arc(x, y, 11 * k, 0, 2 * Math.PI)
      c.lineWidth = 3 * k
      c.strokeStyle = color('--tinta')
      c.stroke()
    }
    const tw = c.measureText(p.nombre).width,
      th = 16 * k
    const der: [number, number, number, number] = [x + 14 * k, y - th / 2, x + 14 * k + tw, y + th / 2]
    const izq: [number, number, number, number] = [x - 14 * k - tw, y - th / 2, x - 14 * k, y + th / 2]
    const caja = libre(der) ? der : libre(izq) ? izq : el ? der : null
    if (!caja) continue
    ocupados.push(caja)
    c.lineJoin = 'round'
    c.lineWidth = 4 * k
    c.strokeStyle = color('--suelo')
    c.strokeText(p.nombre, caja[0], y)
    c.fillStyle = color('--tinta')
    c.fillText(p.nombre, caja[0], y)
  }
}

/** Partículas que siguen el viento en la caja del modelo; con movimiento reducido, flechas quietas. */
function animarViento(cv: HTMLCanvasElement, g: Grilla, muestra: Muestra) {
  const c = cv.getContext('2d')
  if (!c) return () => {}
  const [la0, la1] = [g.lat[0] as number, g.lat[g.lat.length - 1] as number]
  const [lo0, lo1] = [g.lon[0] as number, g.lon[g.lon.length - 1] as number]
  const aPx = (la: number, lo: number): [number, number] => [
    ((lo - lo0) / (lo1 - lo0)) * cv.width,
    ((la1 - la) / (la1 - la0)) * cv.height,
  ]
  const fondo = color('--suelo'),
    trazo = color('--tinta')
  c.fillStyle = fondo
  c.fillRect(0, 0, cv.width, cv.height)
  if (reducido()) {
    c.strokeStyle = trazo
    for (let la = la0 + 0.1; la < la1; la += 0.2)
      for (let lo = lo0 + 0.08; lo < lo1; lo += 0.15) {
        const uv = muestra(la, lo)
        if (!uv) continue
        const [x, y] = aPx(la, lo),
          s = 2.2
        c.beginPath()
        c.moveTo(x, y)
        c.lineTo(x + uv[0] * s, y - uv[1] * s)
        c.stroke()
        c.fillRect(x + uv[0] * s - 1.5, y - uv[1] * s - 1.5, 3, 3)
      }
    return () => {}
  }
  const nuevo = () => ({
    la: la0 + Math.random() * (la1 - la0),
    lo: lo0 + Math.random() * (lo1 - lo0),
    vida: 40 + Math.random() * 60,
  })
  const ps = Array.from({ length: 900 }, nuevo)
  const paso = 0.0009 // grados por (m/s · cuadro): exagera la velocidad para que se vea en 3 s
  let id = 0,
    visible = false,
    activo = true
  const io = new IntersectionObserver(([e]) => {
    const antes = visible
    visible = !!e?.isIntersecting
    if (visible && !antes && activo) id = requestAnimationFrame(cuadro)
  })
  io.observe(cv)
  function cuadro() {
    if (!c || !visible || !activo || pausa.value) return
    c.globalAlpha = 0.12
    c.fillStyle = fondo
    c.fillRect(0, 0, cv.width, cv.height)
    c.globalAlpha = 0.8
    c.strokeStyle = trazo
    c.lineWidth = 1.2
    c.beginPath()
    for (const p of ps) {
      const uv = muestra(p.la, p.lo)
      if (!uv || --p.vida < 0) {
        Object.assign(p, nuevo())
        continue
      }
      const [x, y] = aPx(p.la, p.lo)
      p.lo += (uv[0] * paso) / Math.cos((p.la * Math.PI) / 180)
      p.la += uv[1] * paso
      const [x2, y2] = aPx(p.la, p.lo)
      c.moveTo(x, y)
      c.lineTo(x2, y2)
    }
    c.stroke()
    c.globalAlpha = 1
    id = requestAnimationFrame(cuadro)
  }
  const quitar = pausa.subscribe((p) => {
    if (!p && visible && activo) id = requestAnimationFrame(cuadro)
  })
  return () => {
    activo = false
    quitar()
    cancelAnimationFrame(id)
    io.disconnect()
  }
}

const kmh = (u: number, v: number) => Math.round((Math.hypot(u, v) / 10) * 3.6) // décimas de m/s → km/h
const haciaDe = (u: number, v: number) => (Math.atan2(u, v) * 180) / Math.PI // rumbo hacia donde va
const verdes = (clase: string) => (clase.length ? [...clase].filter((x) => x === '0').length / clase.length : 0)
const pct = (x: number) => `${Math.round(x * 100)}\u00a0%`

export function Mapa({
  pueblo,
  pueblos,
  fecha,
  elegir,
  url = '/api/v1/grilla.json',
  nivel = 'h2',
}: {
  pueblo: Pueblo
  pueblos: Pueblo[]
  fecha: string
  elegir: (id: string) => void
  url?: string
  /** El nivel de los títulos: en la portada cuelga de «Tu zona en el mapa» (h4). */
  nivel?: 'h2' | 'h5'
}) {
  const Titulo = nivel
  const Subtitulo = nivel === 'h2' ? 'h3' : 'h5'
  const [g, setG] = useState<Grilla | null>(null)
  const [fallo, setFallo] = useState(false)
  const [h, setH] = useState(10)
  // «Ver el día»: la hora del mapa avanza sola de la que esté hasta las 5 de la tarde
  const [jugando, setJugando] = useState(false)
  useEffect(() => {
    if (!jugando) return
    if (h >= 17) {
      setJugando(false)
      return
    }
    const t = setTimeout(() => setH(h + 1), 900)
    return () => clearTimeout(t)
  }, [jugando, h])
  const [vista, setVista] = useState<Vista>('modelo')
  const [capa, setCapa] = useState<Capa>('plano')
  const [variable, setVariable] = useState<Variable>('clase')
  const [trozos, setTrozos] = useState<Trozos>({})
  const [id] = useState(() => `vistas-mapa-${++mapas}`) // ids únicos si hay dos mapas (lab.html); sin useId, que agranda la portada
  const [celda, setCelda] = useState<number | null>(null) // celda tocada; null = la del pueblo
  const [flota, setFlota] = useState<{
    x: number
    y: number
    lado: string
    titulo: string
    filas: string[]
    c?: Clase
  } | null>(null)
  const mapa = useRef<HTMLCanvasElement>(null),
    vm = useRef<HTMLCanvasElement>(null),
    vg = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setG, () => setFallo(true))
  }, [url])
  const relieve = useMemo(() => (g ? lienzoRelieve(g) : null), [g])
  const k = g ? horaDe(g, utcDe(fecha, h)) : -1
  const hora = k >= 0 ? g?.horas[k] : undefined
  const hayGfs = !!hora?.clase_gfs
  const verGlobal = vista === 'gfs' && hayGfs // una hora sin clase_gfs muestra (y rotula) el modelo
  const clase = (verGlobal && hora?.clase_gfs) || hora?.clase || ''
  const iPueblo = pueblo.pixel[0] * (g?.columnas ?? 35) + pueblo.pixel[1]
  // el viento del pueblo sale del contrato, como en la cinta (redondeado a km/h); la grilla, para el resto de celdas
  const hp = pueblo.dias.find((x) => x.fecha === fecha)?.horas.find((x) => x.h === h)
  const vientoDe = (i: number) =>
    i === iPueblo && hp
      ? { kmh: hp.v, hacia: hp.d + 180 }
      : { kmh: kmh(hora?.u[i] ?? 0, hora?.v[i] ?? 0), hacia: haciaDe(hora?.u[i] ?? 0, hora?.v[i] ?? 0) }
  const deriva = hora ? cono(vientoDe(iPueblo).hacia, vientoDe(iPueblo).kmh) : null

  useEffect(() => setCelda(null), [pueblo.id])
  useEffect(() => {
    if (!g || !hora || !relieve || !mapa.current) return
    dibujarMapa(mapa.current, { g, clase, relieve, pueblos, pueblo, deriva, variable, k })
    // capa: al volver de otra vista el lienzo es nuevo y está en blanco
  }, [
    g,
    hora,
    clase,
    relieve,
    pueblos,
    pueblo,
    deriva?.hacia,
    deriva?.largo,
    tema.value,
    sistemaOscuro.value,
    capa,
    variable,
    k,
  ])
  useEffect(() => {
    if (!g || k < 0) return
    const m = muestreadores(g, k)
    const fin = [vm.current && animarViento(vm.current, g, m.modelo), vg.current && animarViento(vg.current, g, m.gfs)]
    return () => {
      for (const f of fin) if (f) f()
    }
    // tema: los colores del lienzo se leen de los tokens, hay que redibujar al cambiarlo
  }, [g, k, tema.value, sistemaOscuro.value])

  const elegirCapa = (c: Capa) => {
    setCapa(c)
    setTrozos((t) => ({ ...t, fallo: false }))
    const sinRed = () => setTrozos((t) => ({ ...t, fallo: true }))
    if (c === 'relieve' && !trozos.relieve)
      import('./Relieve3D').then((m) => setTrozos((t) => ({ ...t, relieve: m.Relieve3D })), sinRed)
    if (c === 'real' && !trozos.real)
      import('./MapaReal').then((m) => setTrozos((t) => ({ ...t, real: m.MapaReal })), sinRed)
  }
  // patrón de pestañas WAI-ARIA: flechas, Inicio y Fin mueven el foco y eligen
  const teclas = (e: KeyboardEvent) => {
    const i = CAPAS.findIndex(([c]) => c === capa)
    const n = ({ ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: CAPAS.length - 1 } as Record<string, number>)[e.key]
    if (n === undefined) return
    e.preventDefault()
    const k = (n + CAPAS.length) % CAPAS.length
    elegirCapa((CAPAS[k] as (typeof CAPAS)[number])[0])
    ;(e.currentTarget as HTMLElement).querySelectorAll<HTMLElement>('[role="tab"]')[k]?.focus()
  }

  if (fallo) return <p class="mt-4">No se pudo cargar el mapa ahora.</p>
  if (!g)
    return (
      <p class="mt-4" aria-busy="true">
        Cargando el mapa…
      </p>
    )

  /** Qué hay bajo el puntero: un pueblo (a menos de 14 px en pantalla) o una celda (null fuera de la grilla). */
  const bajo = (e: MouseEvent) => {
    const cv = e.currentTarget as HTMLCanvasElement
    const x = (e.offsetX / cv.clientWidth) * cv.width,
      y = (e.offsetY / cv.clientHeight) * cv.height
    const w = cv.width / g.columnas,
      a = cv.height / g.filas
    const cerca = pueblos.find(
      (p) =>
        Math.hypot((p.pixel[1] + 0.5) * w - x, cv.height - (p.pixel[0] + 0.5) * a - y) <
        14 * (cv.width / cv.clientWidth),
    )
    return { cerca, celda: celdaEn(x, y, cv.width, cv.height, g.filas, g.columnas) }
  }
  const tocar = (e: MouseEvent) => {
    const { cerca, celda } = bajo(e)
    if (cerca && cerca.id !== pueblo.id) return elegir(cerca.id)
    setCelda(celda)
  }
  // Vista previa con el ratón (el dedo usa «tocar»; la lectura accesible sigue en el párrafo aria-live de abajo).
  const pasar = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse' || !hora) return
    const { cerca, celda } = bajo(e)
    const ancho = (e.currentTarget as HTMLElement).clientWidth
    const lado = e.offsetX < ancho / 3 ? 'inicio' : e.offsetX > (2 * ancho) / 3 ? 'fin' : 'centro'
    if (cerca) {
      const d = cerca.dias.find((x) => x.fecha === fecha)
      const ac = cerca.confianza?.acierto_modelo
      return setFlota({
        x: e.offsetX,
        y: e.offsetY,
        lado,
        titulo: cerca.nombre,
        c: d ? (d.ventana ? 0 : 2) : undefined,
        filas: [
          d ? (d.ventana ? `✔ Fumiga ${d.texto}` : '✕ Sin hora buena este día') : 'Sin pronóstico',
          `Celda a ${miles(cerca.alt_pixel)} m`,
          ...(typeof ac === 'number' ? [`Acertó ${Math.round(ac * 10)} de cada 10 horas en junio`] : []),
          cerca.id === pueblo.id ? 'Es el pueblo elegido' : 'Toca para elegirlo',
        ],
      })
    }
    if (celda === null) return setFlota(null)
    const c = Number(clase[celda]) as Clase
    const vi = vientoDe(celda)
    const cg = hora.clase_gfs && !verGlobal ? (Number(hora.clase_gfs[celda]) as Clase) : null
    setFlota({
      x: e.offsetX,
      y: e.offsetY,
      lado,
      titulo: `Cuadro de 3 km a ${miles(Math.round(g.dem[celda] ?? 0))} m`,
      c,
      filas: [
        `${SIMBOLO[c]} ${SIGNIFICADO[c]}${verGlobal ? ' (pronóstico global)' : ''}`,
        `${((hora.T[celda] ?? 0) / 10).toFixed(0)} °C`,
        `Viento: ${vi.kmh < 3 ? 'casi nulo' : `${vi.kmh} km/h hacia el ${rumbo(vi.hacia)}`}`,
        ...(cg !== null && cg !== c ? [`El global decía: ${SIMBOLO[cg]} ${SIGNIFICADO[cg]}`] : []),
      ],
    })
  }
  const ic = celda ?? iPueblo
  const cl = Number(clase[ic]) as Clase
  const lectura =
    hora &&
    `${celda === null ? pueblo.nombre : 'Celda tocada'}: a ${miles(Math.round(g.dem[ic] ?? 0))} m, ${SIMBOLO[cl]} ${SIGNIFICADO[cl]}${verGlobal ? ' según el pronóstico global' : ''}; ${((hora.T[ic] ?? 0) / 10).toFixed(0)} °C del modelo; viento ${vientoDe(ic).kmh} km/h${vientoDe(ic).kmh >= 3 ? ` hacia el ${rumbo(vientoDe(ic).hacia)}` : ''}.`
  const quien = verGlobal ? 'pronóstico global' : 'nuestro modelo'
  const aqui = hora ? (Number(clase[iPueblo]) as Clase) : null
  const dato = aqui === null ? 'sin dato' : SIGNIFICADO[aqui]
  const esc = variable === 'clase' ? null : ESCALAS[variable]
  const leyendaVar = esc && (
    <span class="flex flex-wrap items-center gap-2">
      <span>
        {esc.paradas[0]?.[0]} {esc.unidad}
      </span>
      <span
        aria-hidden="true"
        class="relative h-3 w-48 rounded-full border border-surco"
        style={{ background: `linear-gradient(90deg, ${esc.paradas.map((p) => p[1]).join(', ')})` }}
      >
        {variable !== 'viento' && <span key={`${variable}-${k}`} class="marcador-barrido" />}
      </span>
      <span>
        {esc.paradas.at(-1)?.[0]} {esc.unidad}
      </span>
      {variable === 'viento' && (
        <span>· los trazos corren hacia donde sopla, más rápido con más viento; dorado: más de 15 km/h</span>
      )}
      {variable === 'temp' && (
        <span>
          · la línea blanca encierra cada temperatura, de la más fría a la más cálida; el marcador de la escala dice
          cuál
        </span>
      )}
      {variable === 'altura' && (
        <span>· la línea blanca es una curva de nivel: sube del valle a la cumbre, al paso del marcador</span>
      )}
    </span>
  )
  const leyenda =
    leyendaVar ??
    ([0, 1, 2] as const).map((c) => (
      <span key={c} class="inline-flex items-center gap-1">
        <span
          aria-hidden="true"
          class={`inline-block h-3.5 w-3.5 rounded-[2px] ${['bg-fumiga', 'bg-cuidado', 'bg-no trama'][c]}`}
        />
        {SIGNIFICADO[c]}
      </span>
    ))
  const Relieve = trozos.relieve,
    Real = trozos.real
  const otraVista = trozos.fallo ? (
    <p class="mt-2">Sin señal: no se pudo abrir esta vista. Prueba otra vez.</p>
  ) : capa === 'relieve' && Relieve ? (
    <Relieve
      g={g}
      clase={clase}
      pueblo={pueblo}
      pueblos={pueblos}
      variable={variable}
      k={k}
      etiqueta={`Relieve 3D: ${pueblo.nombre} a las ${etiquetaHora(h)}, ${dato} (${quien}).`}
    />
  ) : capa === 'real' && Real ? (
    <Real g={g} clase={clase} pueblo={pueblo} pueblos={pueblos} elegir={elegir} variable={variable} k={k} />
  ) : (
    <p class="mt-2" aria-busy="true">
      Cargando esta vista…
    </p>
  )
  return (
    <section aria-labelledby="t-mapa" class="entrar mt-6">
      <Titulo id="t-mapa" class="text-base font-bold">
        Dónde se puede fumigar a las {etiquetaHora(h)}
      </Titulo>
      <div class="mt-2 flex items-center gap-3">
        <button
          type="button"
          aria-pressed={jugando}
          class="boton min-h-11 shrink-0 rounded-full border border-surco bg-suelo px-4 font-bold"
          onClick={() => {
            if (!jugando && h >= 17) setH(6)
            setJugando(!jugando)
          }}
        >
          <span aria-hidden="true">{jugando ? '❚❚ ' : '▶ '}</span>
          {jugando ? 'Pausa' : 'Ver el día'}
        </button>
        <label class="flex flex-1 items-center">
          <span class="sr-only">Hora del mapa</span>
          <input
            type="range"
            min={6}
            max={17}
            value={h}
            class="min-h-11 flex-1 accent-hielo"
            onInput={(e) => {
              setJugando(false)
              setH(Number((e.target as HTMLInputElement).value))
            }}
            aria-label="Hora del mapa"
            aria-valuetext={etiquetaHora(h)}
          />
        </label>
      </div>
      {hayGfs && (
        <fieldset class="mt-2 flex flex-wrap gap-1.5">
          <legend class="sr-only">Qué pronóstico ver en el mapa</legend>
          {(
            [
              ['modelo', 'Nuestro modelo (3 km)'],
              ['gfs', 'Pronóstico global (27 km)'],
            ] as const
          ).map(([v, t]) => (
            <label
              key={v}
              class={`flex min-h-11 cursor-pointer items-center rounded-full border bg-suelo px-4 font-bold has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-hielo ${vista === v ? 'border-tinta bg-tinta text-suelo' : 'border-surco'}`}
            >
              <input
                type="radio"
                name="vista-mapa"
                value={v}
                checked={vista === v}
                onChange={() => setVista(v)}
                class="sr-only"
              />
              {t}
            </label>
          ))}
        </fieldset>
      )}
      <div role="tablist" aria-label="Cómo ver el mapa" class="mt-3 flex flex-wrap gap-1.5" onKeyDown={teclas}>
        {CAPAS.map(([c, t]) => (
          <button
            key={c}
            type="button"
            role="tab"
            id={`${id}-${c}`}
            aria-selected={capa === c}
            aria-controls={`${id}-panel`}
            tabIndex={capa === c ? 0 : -1}
            onClick={() => elegirCapa(c)}
            class={`min-h-11 rounded-full border bg-suelo px-4 font-bold ${capa === c ? 'border-tinta bg-tinta text-suelo' : 'border-surco'}`}
          >
            {t}
          </button>
        ))}
      </div>
      <fieldset class="mt-3 flex flex-wrap items-center gap-1.5">
        <legend class="mb-1 text-sm font-bold">Qué ver encima del mapa</legend>
        {VARIABLES.map(([v, t]) => (
          <label
            key={v}
            class={`boton flex min-h-11 cursor-pointer items-center gap-1.5 rounded-full border px-3 text-sm font-bold has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-hielo ${variable === v ? 'border-fumiga bg-fumiga text-suelo' : 'border-surco bg-suelo'}`}
          >
            <input
              type="radio"
              name={`${id}-variable`}
              value={v}
              checked={variable === v}
              onChange={() => setVariable(v)}
              class="sr-only"
            />
            <Icono n={ICONO_VAR[v]} />
            {t}
          </label>
        ))}
      </fieldset>
      <div role="tabpanel" id={`${id}-panel`} aria-labelledby={`${id}-${capa}`}>
        {!hora ? (
          <p class="mt-2">No hay datos del mapa para esa hora.</p>
        ) : (
          <>
            <p class="mt-2 text-sm text-tinta-2">
              Se puede fumigar en el {pct(verdes(clase))} de la región según {quien}.
              {hayGfs &&
                hora.clase_gfs &&
                ` A esta hora, el modelo cambia la clase en el ${pct(cambio(hora.clase, hora.clase_gfs))} de las celdas.`}
            </p>
            {capa !== 'plano' ? (
              <>
                {otraVista}
                <p class="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-sm text-tinta-2">{leyenda}</p>
              </>
            ) : (
              <figure class="relative mx-auto mt-2 max-w-[36rem]">
                {flota && (
                  <span
                    aria-hidden="true"
                    class="previa-tarjeta pointer-events-none"
                    style={{
                      display: 'block',
                      opacity: 1,
                      bottom: 'auto',
                      left: `${flota.x}px`,
                      top: `${flota.y - 12}px`,
                      translate: `${flota.lado === 'inicio' ? '0%' : flota.lado === 'fin' ? '-100%' : '-50%'} -100%`,
                      transition: 'none',
                    }}
                  >
                    <b
                      class={`block ${flota.c === undefined ? '' : ['text-fumiga', 'text-cuidado', 'text-tinta'][flota.c]}`}
                    >
                      {flota.titulo}
                    </b>
                    {flota.filas.map((f) => (
                      <span key={f} class="block whitespace-nowrap">
                        {f}
                      </span>
                    ))}
                  </span>
                )}
                <canvas
                  ref={mapa}
                  width={ANCHO}
                  height={ALTO}
                  onClick={tocar}
                  onPointerMove={pasar}
                  onPointerLeave={() => setFlota(null)}
                  class="aspect-[1/2] h-auto w-full cursor-crosshair rounded-sm border border-surco"
                  role="img"
                  aria-label={`Mapa de 3 km: en ${pueblo.nombre} a las ${etiquetaHora(h)}, ${dato} (${quien}).`}
                />
                {variable === 'viento' && g && (
                  <svg
                    aria-hidden="true"
                    class="flujo pointer-events-none absolute inset-x-0 top-0 aspect-[1/2] w-full"
                    viewBox={`0 0 ${g.columnas} ${g.filas}`}
                    preserveAspectRatio="none"
                    dangerouslySetInnerHTML={{ __html: flujoSvg(g, k) }}
                  />
                )}
                {(variable === 'temp' || variable === 'altura') && g && (
                  <svg
                    key={`${variable}-${k}`}
                    aria-hidden="true"
                    class="barrido pointer-events-none absolute inset-x-0 top-0 aspect-[1/2] w-full"
                    viewBox={`0 0 ${g.columnas} ${g.filas}`}
                    preserveAspectRatio="none"
                    dangerouslySetInnerHTML={{ __html: barridoSvg(g, k, variable) }}
                  />
                )}
                <figcaption class="mt-2 text-sm text-tinta-2">
                  <span class="flex flex-wrap gap-x-3 gap-y-1">
                    {leyenda}
                    <span class="inline-flex items-center gap-1">
                      <span aria-hidden="true" class="inline-block h-3.5 w-3.5 rounded-[2px] bg-hielo/60" />
                      hacia dónde va el viento (orientativo)
                    </span>
                  </span>
                  <span class="mt-1 block">
                    Relieve iluminado desde el noroeste. Toca un pueblo para elegirlo o una zona para ver su dato.
                  </span>
                </figcaption>
              </figure>
            )}
            <p aria-live="polite" class="mt-2 min-h-11 rounded-md border border-surco p-2 text-sm">
              {lectura}
            </p>
            {celda !== null && (
              <button
                type="button"
                class="boton mt-2 min-h-11 rounded-full bg-tinta px-5 font-bold text-suelo"
                onClick={() => {
                  fijarChacra(celda)
                  irA('t-chacra')
                }}
              >
                Ver las horas de esta chacra en los 3 días
              </button>
            )}
            {capa === 'plano' && !deriva && (
              <p class="text-sm text-tinta-2">
                En {pueblo.nombre} casi no hay viento a esa hora: no se dibuja el cono.
              </p>
            )}
          </>
        )}
      </div>

      <Subtitulo class="mt-8 font-bold">El viento: 27 km frente a 3 km</Subtitulo>
      <p class="text-sm text-tinta-2">
        El pronóstico global ve el valle borroso; nuestro modelo sigue las quebradas. Misma hora, misma región.
      </p>
      <button
        type="button"
        class="mt-2 min-h-11 rounded-full border border-surco bg-suelo px-4 font-bold"
        aria-pressed={pausa.value}
        onClick={() => (pausa.value = !pausa.value)}
      >
        {pausa.value ? 'Mover el viento' : 'Pausar el viento'}
      </button>
      {k >= 0 && (
        <div class="mt-3 grid grid-cols-2 gap-3">
          <figure>
            <canvas
              ref={vg}
              width={300}
              height={600}
              class="h-auto w-full rounded-sm border border-surco"
              role="img"
              aria-label="Viento del pronóstico global (27 km)"
            />
            <figcaption class="mt-1 text-center text-sm text-tinta-2">Pronóstico global (27 km)</figcaption>
          </figure>
          <figure>
            <canvas
              ref={vm}
              width={300}
              height={600}
              class="h-auto w-full rounded-sm border border-surco"
              role="img"
              aria-label="Viento de nuestro modelo (3 km)"
            />
            <figcaption class="mt-1 text-center text-sm text-tinta-2">Nuestro modelo (3 km)</figcaption>
          </figure>
        </div>
      )}
    </section>
  )
}
