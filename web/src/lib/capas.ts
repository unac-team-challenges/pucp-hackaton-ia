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
  }: { centros?: boolean; alfa?: number; tinta?: string; clases?: (string | CanvasPattern)[]; clase?: string } = {},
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
  for (let i = 0; i < g.filas; i++)
    for (let j = 0; j < g.columnas; j++) {
      const idx = i * g.columnas + j
      c.fillStyle =
        variable === 'clase'
          ? (clases[Number((clase ?? g.horas[k]?.clase ?? '')[idx] ?? 0)] ?? 'transparent')
          : colorDe(variable, valor(g, k, variable, idx))
      // bordes en píxeles enteros y sin solaparse: con transparencia, un solape deja rayas de cuadrícula
      const x0 = Math.round(x(j)),
        y0 = Math.round(y(i))
      c.fillRect(x0, y0, Math.round(x(j) + cw) - x0, Math.round(y(i) + ch) - y0)
    }
  const h = g.horas[k]
  if (variable === 'viento' && h) {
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
