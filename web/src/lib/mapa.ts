// Funciones puras del mapa de 3 km (grilla 70×35, fila 0 = sur). Sin DOM: se prueban en Vitest.

const PASO_M = 3000 // lado de la celda del modelo
const SOL = { az: (315 * Math.PI) / 180, alt: (45 * Math.PI) / 180 } // luz del noroeste, convención cartográfica

/**
 * Relieve sombreado del DEM: 0 = sombra, 1 = luz plena (terreno plano ≈ 0,71). Diferencias centradas; en el borde, la
 * celda vecina que exista. `exagera` = exageración vertical: con celdas de 3 km el relieve sale plano sin ella (p10–p90
 * 0,63–0,78 en la grilla real; con 3, 0,46–0,87).
 */
export function sombreado(dem: number[], filas: number, columnas: number, exagera = 3) {
  const z = (i: number, j: number) =>
    dem[Math.min(filas - 1, Math.max(0, i)) * columnas + Math.min(columnas - 1, Math.max(0, j))] as number
  const sx = Math.sin(SOL.az) * Math.cos(SOL.alt),
    sy = Math.cos(SOL.az) * Math.cos(SOL.alt),
    sz = Math.sin(SOL.alt)
  const s = new Float32Array(filas * columnas)
  for (let i = 0; i < filas; i++)
    for (let j = 0; j < columnas; j++) {
      const dx = (exagera * (z(i, j + 1) - z(i, j - 1))) / (2 * PASO_M) // hacia el este
      const dy = (exagera * (z(i + 1, j) - z(i - 1, j))) / (2 * PASO_M) // hacia el norte (fila 0 = sur)
      const n = Math.hypot(dx, dy, 1)
      s[i * columnas + j] = Math.max(0, (-dx * sx - dy * sy + sz) / n)
    }
  return s
}

/** Fracción de celdas cuya clase difiere entre dos cadenas de clases («012…»). */
export function cambio(a: string, b: string) {
  const n = Math.min(a.length, b.length)
  if (!n) return 0
  let d = 0
  for (let k = 0; k < n; k++) if (a[k] !== b[k]) d++
  return d / n
}

/** Índice de la celda bajo (x, y) en un lienzo de ancho×alto; null fuera. La fila 0 se dibuja abajo. */
export function celdaEn(x: number, y: number, ancho: number, alto: number, filas: number, columnas: number) {
  if (x < 0 || y < 0 || x >= ancho || y >= alto) return null
  const j = Math.floor((x / ancho) * columnas)
  const i = filas - 1 - Math.floor((y / alto) * filas)
  return i * columnas + j
}

const QUIETO_KMH = 3
const TOPE_KMH = 25
/**
 * Cono de deriva orientativo: `d` es de dónde viene el viento (contrato), el cono apunta al lado opuesto.
 * largo ∈ (0, 1] relativo al radio máximo que elija el dibujo; null en calma (no hay dirección útil).
 */
export function cono(d: number, kmh: number) {
  if (kmh < QUIETO_KMH) return null
  return { hacia: (d + 180) % 360, largo: Math.min(kmh, TOPE_KMH) / TOPE_KMH, apertura: 30 }
}
