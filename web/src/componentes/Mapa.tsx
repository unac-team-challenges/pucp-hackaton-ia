import { signal } from '@preact/signals'
import { useEffect, useRef, useState } from 'preact/hooks'
import type { Pueblo } from '../lib/contrato'
import { etiquetaHora, SIGNIFICADO } from '../lib/texto'
import { type Grilla, horaDe, type Muestra, muestreadores } from '../lib/viento'
import { tema } from './Tema'

// WCAG 2.2.2: la animación se puede pausar.
const pausa = signal(false)

const color = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim()
const utcDe = (fecha: string, h: number) => {
  const d = new Date(`${fecha}T00:00:00Z`)
  d.setUTCHours(h + 5) // Lima = UTC-5
  return d.toISOString().slice(0, 13).replace(/[-T]/g, '')
}
const reducido = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** Mapa de clases 70×35 (fila 0 = sur, se dibuja de abajo hacia arriba) con el pueblo marcado. */
function dibujarClases(cv: HTMLCanvasElement, g: Grilla, k: number, p: Pueblo) {
  const c = cv.getContext('2d'),
    h = g.horas[k]
  if (!c || !h) return
  // El rojo lleva trama diagonal, como en la cinta: no depende solo del color (rojo y ámbar se parecen en el mapa).
  const rayas = document.createElement('canvas')
  rayas.width = rayas.height = 6
  const r = rayas.getContext('2d')
  if (r) {
    r.fillStyle = color('--no')
    r.fillRect(0, 0, 6, 6)
    r.strokeStyle = 'rgb(0 0 0 / 0.35)'
    r.beginPath()
    r.moveTo(0, 6)
    r.lineTo(6, 0)
    r.stroke()
  }
  const tinta = [color('--fumiga'), color('--cuidado'), c.createPattern(rayas, 'repeat') ?? color('--no')]
  const w = cv.width / g.columnas,
    a = cv.height / g.filas
  for (let i = 0; i < g.filas; i++)
    for (let j = 0; j < g.columnas; j++) {
      c.fillStyle = tinta[Number(h.clase[i * g.columnas + j])] ?? '#888'
      c.fillRect(j * w, cv.height - (i + 1) * a, w + 0.5, a + 0.5)
    }
  const [pi, pj] = p.pixel
  c.strokeStyle = color('--tinta')
  c.lineWidth = 3
  c.beginPath()
  c.arc((pj + 0.5) * w, cv.height - (pi + 0.5) * a, 7, 0, 2 * Math.PI)
  c.stroke()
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

export function Mapa({ pueblo, fecha, url = '/api/v1/grilla.json' }: { pueblo: Pueblo; fecha: string; url?: string }) {
  const [g, setG] = useState<Grilla | null>(null)
  const [fallo, setFallo] = useState(false)
  const [h, setH] = useState(10)
  const clases = useRef<HTMLCanvasElement>(null),
    vm = useRef<HTMLCanvasElement>(null),
    vg = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setG, () => setFallo(true))
  }, [url])
  const k = g ? horaDe(g, utcDe(fecha, h)) : -1
  useEffect(() => {
    if (!g || k < 0) return
    if (clases.current) dibujarClases(clases.current, g, k, pueblo)
    const m = muestreadores(g, k)
    const fin = [vm.current && animarViento(vm.current, g, m.modelo), vg.current && animarViento(vg.current, g, m.gfs)]
    return () => {
      for (const f of fin) if (f) f()
    }
    // tema: los colores del lienzo se leen de los tokens, hay que redibujar al cambiarlo
  }, [g, k, pueblo, tema.value])

  if (fallo) return <p class="mt-4">No se pudo cargar el mapa ahora.</p>
  if (!g)
    return (
      <p class="mt-4" aria-busy="true">
        Cargando el mapa…
      </p>
    )
  const [pi, pj] = pueblo.pixel
  const aqui = k >= 0 ? (Number(g.horas[k]?.clase[pi * g.columnas + pj]) as 0 | 1 | 2) : null
  return (
    <section aria-labelledby="t-mapa" class="mt-6">
      <h2 id="t-mapa" class="text-base font-bold">
        Mapa y viento
      </h2>
      <label class="mt-2 flex items-center gap-3">
        <span class="w-36">{etiquetaHora(h)}</span>
        <input
          type="range"
          min={6}
          max={17}
          value={h}
          class="flex-1 accent-hielo"
          onInput={(e) => setH(Number((e.target as HTMLInputElement).value))}
          aria-label="Hora del mapa"
        />
      </label>
      <button
        type="button"
        class="mt-2 min-h-12 rounded-md border border-surco px-3 text-sm"
        aria-pressed={pausa.value}
        onClick={() => (pausa.value = !pausa.value)}
      >
        {pausa.value ? 'Mover el viento' : 'Pausar el viento'}
      </button>
      {k < 0 ? (
        <p class="mt-2">No hay datos del mapa para esa hora.</p>
      ) : (
        <div class="mt-3 grid grid-cols-3 gap-2">
          <figure>
            <canvas
              ref={clases}
              width={175}
              height={350}
              class="h-auto w-full rounded-sm"
              role="img"
              aria-label={`Mapa de 3 km: en ${pueblo.nombre} a las ${etiquetaHora(h)}, ${aqui === null ? 'sin dato' : SIGNIFICADO[aqui]}.`}
            />
            <figcaption class="mt-1 text-center text-xs text-tinta-2">Dónde fumigar (3 km)</figcaption>
          </figure>
          <figure>
            <canvas
              ref={vg}
              width={175}
              height={350}
              class="h-auto w-full rounded-sm border border-surco"
              role="img"
              aria-label="Viento del pronóstico global (27 km)"
            />
            <figcaption class="mt-1 text-center text-xs text-tinta-2">Viento global (27 km)</figcaption>
          </figure>
          <figure>
            <canvas
              ref={vm}
              width={175}
              height={350}
              class="h-auto w-full rounded-sm border border-surco"
              role="img"
              aria-label="Viento de nuestro modelo (3 km)"
            />
            <figcaption class="mt-1 text-center text-xs text-tinta-2">Viento del modelo (3 km)</figcaption>
          </figure>
        </div>
      )}
    </section>
  )
}
