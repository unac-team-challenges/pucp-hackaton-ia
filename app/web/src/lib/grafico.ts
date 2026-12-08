// Gráfico de pesas (dumbbell): por estación, acierto del pronóstico global (anillo gris) y del nuestro (punto azul).
// Colores validados con dataviz/validate_palette.js: azul #1F6FA8 / #56A6DE sobre el fondo; el gris es contexto a propósito
// (misma tinta que la fila GFS de la cinta) y lleva codificación secundaria: anillo hueco, etiqueta directa y tabla.
export interface Validacion {
  estaciones: { nombre: string; horas: number; acierto_modelo: number[]; acierto_gfs: number[] }[]
  total: { horas: number; acierto_modelo: number; acierto_gfs: number }
}
export interface Fila {
  nombre: string
  horas: number
  modelo: number
  gfs: number
}

export const filas = (v: Validacion): Fila[] =>
  v.estaciones
    .map((e) => ({ nombre: e.nombre, horas: e.horas, modelo: e.acierto_modelo[0] ?? 0, gfs: e.acierto_gfs[0] ?? 0 }))
    .sort((a, b) => b.modelo - a.modelo)

// es-PE agrupa con coma y usamos coma decimal: «13,216» se lee como decimal. Espacio fino (RAE): «13 216».
export const miles = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f')
export const pct = (x: number) => `${x.toFixed(1).replace('.', ',')}\u00a0%` // sin corte entre la cifra y el %
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)

/** `ancho` = ancho real del contenedor en px: el texto queda a su tamaño, sin escalar el SVG. */
// Nombre largo («SPHZ Anta (aeropuerto)») en dos líneas para que no se corte en 320 px.
function nombre(n: string, x: number, y: number) {
  const corte = n.length > 14 ? n.lastIndexOf(' (') : -1
  if (corte < 0) return `<text x="${x}" y="${y + 5}" class="nombre">${esc(n)}</text>`
  return `<text x="${x}" y="${y - 2}" class="nombre">${esc(n.slice(0, corte))}<tspan x="${x}" dy="14" class="sub">${esc(n.slice(corte + 1))}</tspan></text>`
}

export function svgPesas(f: Fila[], ancho = 560) {
  const izq = 110,
    der = 24,
    alto = 34,
    arriba = 28
  const min = 40,
    max = 80 // % en el eje: el cero no aporta y las diferencias son de 10–25 puntos
  const x = (p: number) => izq + ((Math.min(max, Math.max(min, p)) - min) / (max - min)) * (ancho - izq - der) // fuera del eje: al borde
  const h = arriba + f.length * alto + 8
  const marcas = [40, 50, 60, 70, 80]
    .map(
      (m) =>
        `<line x1="${x(m)}" x2="${x(m)}" y1="${arriba - 6}" y2="${h - 8}" class="rejilla"/><text x="${x(m)}" y="${arriba - 12}" class="eje">${m} %</text>`,
    )
    .join('')
  const filasSvg = f
    .map((r, i) => {
      const y = arriba + i * alto + alto / 2
      return `<g>
${nombre(r.nombre, izq - 10, y)}
<line x1="${x(r.gfs)}" x2="${x(r.modelo)}" y1="${y}" y2="${y}" class="union"/>
<circle cx="${x(r.gfs)}" cy="${y}" r="6" class="p-gfs"><title>${esc(r.nombre)}, pronóstico global: ${pct(r.gfs)} (${r.horas} h)</title></circle>
<circle cx="${x(r.modelo)}" cy="${y}" r="7" class="p-modelo"><title>${esc(r.nombre)}, nuestro modelo: ${pct(r.modelo)} (${r.horas} h)</title></circle>
<text x="${x(r.modelo) + 12}" y="${y + 5}" class="valor">${pct(r.modelo)}</text>
</g>`
    })
    .join('')
  return `<svg role="img" aria-labelledby="g-titulo" viewBox="0 0 ${ancho} ${h}" width="${ancho}" height="${h}" class="pesas"><title id="g-titulo">Acierto por estación: nuestro modelo frente al pronóstico global</title>${marcas}${filasSvg}</svg>`
}
