// Variables que se pueden poner encima de cualquiera de los tres mapas (3 km, relieve 3D y mapa real), con la misma
// escala de color en los tres. La grilla guarda u, v y T en décimas (m/s y °C) y la altura en metros.
import type { Grilla } from './viento'

export type Variable = 'clase' | 'viento' | 'temp' | 'altura'
export const VARIABLES = [
  ['clase', 'Cuándo fumigar'],
  ['viento', 'Viento'],
  ['temp', 'Temperatura'],
  ['altura', 'Altura'],
] as const

type Parada = [number, string]
/** Escalas de un tono o de dos tonos con centro claro (temperatura); viento de más de 15 km/h en dorado: ya no conviene. */
export const ESCALAS: Record<Exclude<Variable, 'clase'>, { unidad: string; paradas: Parada[] }> = {
  viento: {
    unidad: 'km/h',
    paradas: [
      [0, '#eef7fd'],
      [5, '#a9d8f5'],
      [10, '#5aa6dc'],
      [15, '#1f5fa6'],
      [20, '#e8bf5a'],
      [30, '#8a600a'],
    ],
  },
  temp: {
    unidad: '°C',
    paradas: [
      [-5, '#0b2f5c'],
      [3, '#1f5fa6'],
      [9, '#a9d8f5'],
      [14, '#eef4fa'],
      [19, '#e8bf5a'],
      [25, '#8a600a'],
    ],
  },
  altura: {
    unidad: 'm',
    paradas: [
      [2000, '#eef4fa'],
      [3000, '#a9d8f5'],
      [4000, '#5aa6dc'],
      [5000, '#1f3f66'],
      [5800, '#0b1622'],
    ],
  },
}

export const kmh = (u: number, v: number) => (Math.hypot(u, v) / 10) * 3.6
export const haciaDe = (u: number, v: number) => (Math.atan2(u, v) * 180) / Math.PI // 0 = norte, horario

/** Valor de la variable en la celda i (fila 0 = sur) a la hora k. */
export function valor(g: Grilla, k: number, variable: Variable, i: number): number {
  const h = g.horas[k]
  if (variable === 'altura') return g.dem[i] ?? 0
  if (!h) return 0
  if (variable === 'viento') return kmh(h.u[i] ?? 0, h.v[i] ?? 0)
  if (variable === 'temp') return (h.T[i] ?? 0) / 10
  return Number(h.clase[i] ?? 0)
}

const hex = (h: string) => [1, 3, 5].map((p) => Number.parseInt(h.slice(p, p + 2), 16))
/** Color de un valor en la escala, interpolado entre paradas: «rgb(r g b)». */
export function colorDe(variable: Exclude<Variable, 'clase'>, v: number): string {
  const p = ESCALAS[variable].paradas
  const i = p.findIndex(([x]) => x >= v)
  if (i <= 0) return `rgb(${hex((p[i === 0 ? 0 : p.length - 1] as Parada)[1]).join(' ')})`
  const [x0, c0] = p[i - 1] as Parada
  const [x1, c1] = p[i] as Parada
  const t = (v - x0) / (x1 - x0)
  const a = hex(c0),
    b = hex(c1)
  return `rgb(${a.map((x, k) => Math.round(x + ((b[k] ?? x) - x) * t)).join(' ')})`
}

/** Pasos del barrido de temperatura y altura: un brillo recorre la escala de lo bajo a lo alto en `BARRIDO_S`. */
export const NIVELES = 12
export const BARRIDO_S = 6
/** En qué paso del barrido cae un valor (0 = el más bajo de la escala). */
export function nivel(variable: Exclude<Variable, 'clase'>, v: number): number {
  const p = ESCALAS[variable].paradas
  const lo = (p[0] as Parada)[0],
    hi = (p.at(-1) as Parada)[0]
  return Math.min(NIVELES - 1, Math.max(0, Math.floor(((v - lo) / (hi - lo)) * NIVELES)))
}

/**
 * Borde de las celdas de un paso (curva de nivel), en coordenadas de la grilla con el norte arriba: celda (i, j) va de
 * x = j a j + 1 e y = filas − 1 − i a filas − i. Cada tramo es [x0, y0, x1, y1].
 */
export function curva(g: Grilla, k: number, variable: 'temp' | 'altura', n: number): number[][] {
  const en = (i: number, j: number) =>
    i >= 0 &&
    i < g.filas &&
    j >= 0 &&
    j < g.columnas &&
    nivel(variable, valor(g, k, variable, i * g.columnas + j)) === n
  const t: number[][] = []
  for (let i = 0; i < g.filas; i++)
    for (let j = 0; j < g.columnas; j++) {
      if (!en(i, j)) continue
      const y = g.filas - 1 - i
      if (!en(i + 1, j)) t.push([j, y, j + 1, y])
      if (!en(i - 1, j)) t.push([j, y + 1, j + 1, y + 1])
      if (!en(i, j - 1)) t.push([j, y, j, y + 1])
      if (!en(i, j + 1)) t.push([j + 1, y, j + 1, y + 1])
    }
  return t
}

/**
 * Pinta la variable en un lienzo con el norte arriba. Con `centros`, el borde del lienzo cae en el centro de las
 * celdas de la orilla (así es el relieve 3D, que pone un vértice por centro); sin él, en el borde de la grilla.
 * Con viento, además, flechas hacia donde va cada 2 celdas.
 */
export function pintarVariable(
  c: CanvasRenderingContext2D,
  g: Grilla,
  k: number,
  variable: Variable,
  {
    centros = false,
    alfa = 0.75,
    tinta = '#0b1622',
    clases = [],
    clase,
    flechas = true,
    celdas = true,
    fase,
    brillo,
  }: {
    brillo?: number // paso del barrido: solo pinta, en blanco, las celdas de ese paso (temperatura y altura)
    celdas?: boolean // false: solo las flechas, encima de algo ya pintado
    centros?: boolean
    alfa?: number
    tinta?: string
    clases?: (string | CanvasPattern)[]
    clase?: string
    flechas?: boolean
    fase?: number // 0–1: con valor, cada flecha es un trazo que avanza (animación); sin él, flecha quieta
  } = {},
) {
  const W = c.canvas.width,
    H = c.canvas.height
  const n = centros ? g.columnas - 1 : g.columnas,
    m = centros ? g.filas - 1 : g.filas
  const cw = W / n,
    ch = H / m
  const x = (j: number) => (centros ? (j - 0.5) * cw : j * cw)
  const y = (i: number) => (centros ? (g.filas - 1 - i - 0.5) * ch : (g.filas - 1 - i) * ch)
  c.save()
  c.globalAlpha = alfa
  for (let i = 0; i < (celdas ? g.filas : 0); i++)
    for (let j = 0; j < g.columnas; j++) {
      const idx = i * g.columnas + j
      if (brillo !== undefined && (variable === 'clase' || nivel(variable, valor(g, k, variable, idx)) !== brillo))
        continue
      if (brillo !== undefined) c.globalAlpha = 0.3
      c.fillStyle =
        brillo !== undefined
          ? '#ffffff'
          : variable === 'clase'
            ? (clases[Number((clase ?? g.horas[k]?.clase ?? '')[idx] ?? 0)] ?? 'transparent')
            : colorDe(variable, valor(g, k, variable, idx))
      // bordes en píxeles enteros y sin solaparse: con transparencia, un solape deja rayas de cuadrícula
      const x0 = Math.round(x(j)),
        y0 = Math.round(y(i))
      c.fillRect(x0, y0, Math.round(x(j) + cw) - x0, Math.round(y(i) + ch) - y0)
    }
  if (brillo !== undefined && (variable === 'temp' || variable === 'altura')) {
    // la curva de nivel del paso: trazo oscuro ancho y blanco fino encima, se lee sobre cualquier color
    const tramos = curva(g, k, variable, brillo)
    const px = (gx: number) => (centros ? (gx - 0.5) * cw : gx * cw),
      py = (gy: number) => (centros ? (gy - 0.5) * ch : gy * ch)
    c.globalAlpha = 1
    c.lineCap = 'round'
    for (const [ancho, color] of [
      [Math.max(3, cw * 0.22), 'rgb(11 22 34 / 0.7)'],
      [Math.max(1.5, cw * 0.1), '#ffffff'],
    ] as const) {
      c.lineWidth = ancho
      c.strokeStyle = color
      c.beginPath()
      for (const [x0, y0, x1, y1] of tramos) {
        c.moveTo(px(x0 as number), py(y0 as number))
        c.lineTo(px(x1 as number), py(y1 as number))
      }
      c.stroke()
    }
  }
  const h = g.horas[k]
  if (variable === 'viento' && h && flechas) {
    c.globalAlpha = 0.9
    c.strokeStyle = tinta
    c.lineWidth = Math.max(1.2, cw * 0.09)
    c.lineCap = 'round'
    for (let i = 1; i < g.filas; i += 2)
      for (let j = 1; j < g.columnas; j += 2) {
        const idx = i * g.columnas + j
        const u = h.u[idx] ?? 0,
          v = h.v[idx] ?? 0
        const vel = kmh(u, v)
        if (vel < 1) continue
        const largo = Math.min(1.8, 0.5 + vel / 15) * cw
        const ang = ((haciaDe(u, v) - 90) * Math.PI) / 180
        const cx = x(j) + cw / 2,
          cy = y(i) + ch / 2
        const dx = (Math.cos(ang) * largo) / 2,
          dy = (Math.sin(ang) * largo) / 2
        if (fase !== undefined) {
          // trazo tenue de toda la celda y un tramo brillante que corre hacia donde sopla
          c.globalAlpha = 0.25
          c.beginPath()
          c.moveTo(cx - dx, cy - dy)
          c.lineTo(cx + dx, cy + dy)
          c.stroke()
          const t0 = Math.max(0, Math.min(1, fase - 0.35)),
            t1 = Math.min(1, fase)
          if (t1 > t0) {
            const ancho = c.lineWidth
            for (const [color, w, al] of [
              ['rgb(11 22 34)', ancho * 2.6, 0.5],
              [tinta, ancho * 1.6, 1],
            ] as const) {
              c.strokeStyle = color
              c.lineWidth = w
              c.globalAlpha = al
              c.beginPath()
              c.moveTo(cx - dx + 2 * dx * t0, cy - dy + 2 * dy * t0)
              c.lineTo(cx - dx + 2 * dx * t1, cy - dy + 2 * dy * t1)
              c.stroke()
            }
            c.strokeStyle = tinta
            c.lineWidth = ancho
          }
          continue
        }
        c.beginPath()
        c.moveTo(cx - dx, cy - dy)
        c.lineTo(cx + dx, cy + dy)
        // punta
        const p = cw * 0.28
        c.moveTo(cx + dx, cy + dy)
        c.lineTo(cx + dx - p * Math.cos(ang - 0.5), cy + dy - p * Math.sin(ang - 0.5))
        c.moveTo(cx + dx, cy + dy)
        c.lineTo(cx + dx - p * Math.cos(ang + 0.5), cy + dy - p * Math.sin(ang + 0.5))
        c.stroke()
      }
  }
  c.restore()
}

/**
 * El viento en movimiento como SVG (viewBox de columnas×filas, norte arriba): un trazo por cada 2 celdas por el que
 * corre un tramo claro hacia donde sopla, más rápido cuanto más viento. Sirve encima del mapa de 3 km y del mapa real.
 */
export function flujoSvg(g: Grilla, k: number): string {
  const h = g.horas[k]
  if (!h) return ''
  const partes: string[] = []
  for (let i = 1; i < g.filas; i += 2)
    for (let j = 1; j < g.columnas; j += 2) {
      const idx = i * g.columnas + j
      const u = h.u[idx] ?? 0,
        v = h.v[idx] ?? 0
      const vel = kmh(u, v)
      if (vel < 1) continue
      const largo = Math.min(1.8, 0.5 + vel / 15)
      const ang = ((haciaDe(u, v) - 90) * Math.PI) / 180
      const cx = j + 0.5,
        cy = g.filas - 1 - i + 0.5
      const dx = (Math.cos(ang) * largo) / 2,
        dy = (Math.sin(ang) * largo) / 2
      const d = `M${(cx - dx).toFixed(2)} ${(cy - dy).toFixed(2)}L${(cx + dx).toFixed(2)} ${(cy + dy).toFixed(2)}`
      const dur = Math.max(0.5, 3 - vel / 8).toFixed(2)
      const t = `animation-duration:${dur}s;animation-delay:-${((i * 7 + j * 3) % 10) / 10}s`
      partes.push(
        `<path d="${d}" class="flujo-base"/>${['flujo-halo', 'flujo-tramo'].map((c) => `<path d="${d}" pathLength="1" class="${c}" style="${t}"/>`).join('')}`,
      )
    }
  return partes.join('')
}

/**
 * Barrido de temperatura o altura como SVG (mismo viewBox que `flujoSvg`): un trazado por paso de la escala, y cada
 * uno se ilumina a su turno, de lo frío a lo cálido o del valle a la cumbre.
 */
export function barridoSvg(g: Grilla, k: number, variable: 'temp' | 'altura'): string {
  const paso = BARRIDO_S / NIVELES
  const partes: string[] = []
  for (let n = 0; n < NIVELES; n++) {
    const t = curva(g, k, variable, n)
    if (!t.length) continue
    const d = t.map(([x0, y0, x1, y1]) => `M${x0} ${y0}L${x1} ${y1}`).join('')
    partes.push(
      `<g style="animation-delay:${(n * paso).toFixed(2)}s"><path d="${d}" class="curva-fondo"/><path d="${d}" class="curva"/></g>`,
    )
  }
  return partes.join('')
}
