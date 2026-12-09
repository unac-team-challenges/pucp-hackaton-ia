import { signal } from '@preact/signals'
import { useEffect, useState } from 'preact/hooks'
import { celdaCercana, diaDeCelda, masCercano } from '../lib/chacra'
import type { Pueblo } from '../lib/contrato'
import { miles } from '../lib/grafico'
import { guardar, leerGuardado } from '../lib/guardado'
import { fechaCorta, rumbo, SIMBOLO } from '../lib/texto'
import type { Grilla } from '../lib/viento'
import { irA } from './Capas'

/** Cuadro de la grilla elegido como «mi chacra» (se guarda solo en este teléfono). El mapa también lo puede fijar. */
export const chacra = signal<number | null>(((v) => (v ? Number(v) : null))(leerGuardado('chacra')))
export function fijarChacra(idx: number | null) {
  chacra.value = idx
  guardar('chacra', idx === null ? null : String(idx))
}

let grillaCache: Promise<Grilla> | null = null
const cargarGrilla = () => {
  grillaCache ??= fetch('/api/v1/grilla.json').then((r) =>
    r.ok ? (r.json() as Promise<Grilla>) : Promise.reject(new Error(String(r.status))),
  )
  grillaCache.catch(() => {
    grillaCache = null // sin señal: se puede volver a intentar
  })
  return grillaCache
}

const COLOR = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const rango = (v: [number, number] | null) => (v ? `${v[0]}:00 a ${v[1]}:00` : null)

/** Cómo cambia la hora de la chacra frente a la del pueblo, en palabras. */
export function diferencia(yo: [number, number] | null, pb: [number, number] | null, pueblo: string) {
  if (!yo && !pb) return `en ${pueblo} tampoco`
  if (!yo) return `en ${pueblo} sí hay (${rango(pb)})`
  if (!pb) return `en ${pueblo} no hay hora buena`
  if (yo[0] === pb[0] && yo[1] === pb[1]) return `igual que en ${pueblo}`
  const ini = yo[0] - pb[0],
    dur = yo[1] - yo[0] - (pb[1] - pb[0])
  const h = (n: number) => `${Math.abs(n)} h`
  return [
    ini && `empieza ${h(ini)} ${ini > 0 ? 'más tarde' : 'antes'}`,
    dur && `dura ${h(dur)} ${dur > 0 ? 'más' : 'menos'}`,
  ]
    .filter(Boolean)
    .join(' y ')
    .concat(` que en ${pueblo}`)
}

/** 12 horas en una franja de colores (sin texto: el detalle va en el aria-label). */
function Franja({ c, alto, nombre }: { c: number[]; alto: string; nombre: string }) {
  const dicho = c.map((x, k) => `${k + 6}: ${['sí', 'con cuidado', 'no'][x] ?? 'sin dato'}`).join(', ')
  return (
    <div
      role="img"
      aria-label={`${nombre}: ${dicho}`}
      class={`grid grid-cols-12 gap-px overflow-hidden rounded ${alto}`}
    >
      {c.map((x, k) => (
        <span key={k} class={x >= 0 ? COLOR[x as 0 | 1 | 2] : 'bg-surco'} />
      ))}
    </div>
  )
}

/**
 * Corte del terreno entre el pueblo y la chacra, con la altura real de la grilla (40 puntos sobre la recta).
 * Así se ve por qué la hora cambia: la chacra está en otra parte de la ladera.
 */
function Ladera({ g, desde, hasta, km }: { g: Grilla; desde: Pueblo; hasta: number; km: number }) {
  const [fi, co] = desde.pixel
  const ti = Math.floor(hasta / g.columnas),
    tj = hasta % g.columnas
  const N = 40
  // altura con interpolación bilineal entre los 4 cuadros vecinos: un corte suave, sin escalones de 3 km
  const z = (i: number, j: number) => g.dem[Math.min(g.filas - 1, i) * g.columnas + Math.min(g.columnas - 1, j)] ?? 0
  const alt = Array.from({ length: N + 1 }, (_, n) => {
    const fi_ = fi + ((ti - fi) * n) / N,
      fj = co + ((tj - co) * n) / N
    const i = Math.floor(fi_),
      j = Math.floor(fj),
      a = fi_ - i,
      b = fj - j
    return (z(i, j) * (1 - b) + z(i, j + 1) * b) * (1 - a) + (z(i + 1, j) * (1 - b) + z(i + 1, j + 1) * b) * a
  })
  const lo = Math.min(...alt) - 250,
    hi = Math.max(...alt) + 450
  const W = 400,
    H = 205,
    base = 168
  const x = (n: number) => 16 + (n / N) * (W - 32)
  const y = (a: number) => base - ((a - lo) / (hi - lo)) * (base - 12)
  const linea = alt.map((a, n) => `${x(n).toFixed(1)},${y(a).toFixed(1)}`).join(' ')
  const yo = alt[N] ?? 0,
    pb = alt[0] ?? 0
  return (
    <figure class="m-0">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        class="h-auto w-full"
        role="img"
        aria-label={`Corte del terreno: ${desde.nombre} a ${miles(Math.round(pb))} m y tu chacra a ${miles(Math.round(yo))} m, a ${km.toFixed(1).replace('.', ',')} km.`}
      >
        <defs>
          <linearGradient id="ladera-roca" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--tinta-2)" stop-opacity="0.55" />
            <stop offset="1" stop-color="var(--tinta-2)" stop-opacity="0.08" />
          </linearGradient>
        </defs>
        {[0.25, 0.5, 0.75].map((f) => (
          <line
            key={f}
            x1="16"
            x2={W - 16}
            y1={12 + f * (base - 12)}
            y2={12 + f * (base - 12)}
            class="stroke-surco"
            stroke-dasharray="2 4"
          />
        ))}
        <polygon points={`${x(0)},${base} ${linea} ${x(N)},${base}`} fill="url(#ladera-roca)" />
        <polyline points={linea} fill="none" class="stroke-tinta" stroke-width="2" stroke-linejoin="round" />
        <line
          x1={x(0)}
          x2={x(N)}
          y1={y(pb)}
          y2={y(yo)}
          class="stroke-fumiga"
          stroke-width="1.5"
          stroke-dasharray="4 4"
        />
        <circle cx={x(0)} cy={y(pb)} r="5" class="fill-suelo stroke-tinta" stroke-width="2" />
        <text x={x(0) + 8} y={y(pb) + 21} class="fill-tinta text-[14px] font-bold">
          {desde.nombre}
        </text>
        <text x={x(0) + 8} y={y(pb) + 37} class="fill-tinta-2 text-[13px]">
          {miles(Math.round(pb))} m
        </text>
        <path d={`M${x(N)} ${y(yo) - 2}l-7 -14a8 8 0 1 1 14 0z`} class="fill-fumiga stroke-suelo" stroke-width="1.5" />
        <text x={x(N) - 10} y={y(yo) - 34} text-anchor="end" class="fill-tinta text-[14px] font-bold">
          Tu chacra
        </text>
        <text x={x(N) - 10} y={y(yo) - 18} text-anchor="end" class="fill-tinta-2 text-[13px]">
          {miles(Math.round(yo))} m
        </text>
        <text x={W / 2} y={H - 4} text-anchor="middle" class="fill-tinta-2 text-[12px]">
          A {km.toFixed(1).replace('.', ',')} km del pueblo y {miles(Math.abs(Math.round(yo - pb)))} m más{' '}
          {yo >= pb ? 'arriba' : 'abajo'}
        </text>
      </svg>
    </figure>
  )
}

type Estado = '' | 'buscando' | 'fuera' | 'negado' | 'sin-red'

/** El pronóstico del cuadro de 3 km de tu chacra, para los 3 días, comparado con el pueblo más cercano. */
export function Chacra({ pueblos, abrirMapa }: { pueblos: Pueblo[]; abrirMapa: () => void }) {
  const [g, setG] = useState<Grilla | null>(null)
  const [estado, setEstado] = useState<Estado>('')
  const idx = chacra.value

  useEffect(() => {
    if (idx === null || g) return
    cargarGrilla().then(setG, () => setEstado('sin-red'))
  }, [idx, g])

  const ubicar = () => {
    if (!('geolocation' in navigator)) return setEstado('negado')
    setEstado('buscando')
    const grilla = cargarGrilla()
    navigator.geolocation.getCurrentPosition(
      (pos) =>
        grilla.then(
          (gr) => {
            setG(gr)
            const i = celdaCercana(gr, pos.coords.latitude, pos.coords.longitude)
            if (i === null) return setEstado('fuera')
            setEstado('')
            fijarChacra(i)
          },
          () => setEstado('sin-red'),
        ),
      () => setEstado('negado'),
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 600000 },
    )
  }
  // ejemplo para quien no está en Áncash: la chacra más alta (hasta 3 800 m) a unos 10 km de Carhuaz
  const ejemplo = () =>
    cargarGrilla().then(
      (gr) => {
        setG(gr)
        const c = pueblos.find((p) => p.id === 'carhuaz') ?? pueblos[0]
        if (!c) return
        const [fi, co] = c.pixel
        let mejor = fi * gr.columnas + co
        for (let i = fi - 3; i <= fi + 3; i++)
          for (let j = co - 3; j <= co + 3; j++) {
            const k = i * gr.columnas + j
            const alto = gr.dem[k] ?? 0
            // la papa llega hasta unos 4 000 m: más arriba son nevados, no chacras
            if (i >= 0 && i < gr.filas && j >= 0 && j < gr.columnas && alto <= 3800 && alto > (gr.dem[mejor] ?? 0))
              mejor = k
          }
        setEstado('')
        fijarChacra(mejor)
      },
      () => setEstado('sin-red'),
    )
  const elegirEnMapa = () => {
    abrirMapa()
    irA('t-zona')
  }

  const lugar =
    idx !== null && g ? { lat: g.lat[Math.floor(idx / g.columnas)] ?? 0, lon: g.lon[idx % g.columnas] ?? 0 } : null
  const cerca = lugar && pueblos.length ? masCercano(pueblos, lugar.lat, lugar.lon) : null
  const dias =
    idx !== null && g && cerca ? cerca.pueblo.dias.map((d) => ({ pb: d, yo: diaDeCelda(g, idx, d.fecha) })) : []
  const distintasGlobal = dias.reduce(
    (n, { yo }) =>
      n + yo.c.filter((c, k) => c >= 0 && yo.cg[k] !== undefined && yo.cg[k] >= 0 && yo.cg[k] !== c).length,
    0,
  )
  const conGlobal = dias.reduce((n, { yo }) => n + yo.cg.filter((c) => c >= 0).length, 0)
  const boton = 'boton min-h-11 rounded-full border border-surco bg-suelo px-4 font-bold'

  return (
    <section aria-labelledby="t-chacra" data-guia="chacra">
      {/* sin chacra elegida, la sección enseña de qué se trata: una ladera con sus surcos, el sol y el viento */}
      <div
        class={
          idx === null ? 'grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)] lg:items-center' : ''
        }
      >
        <div>
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="max-w-[60ch]">
              <h2 id="t-chacra" class="titulo-decision">
                Tu chacra exacta
              </h2>
              <p class="mt-1 text-tinta-2">
                Los 10 pueblos son una referencia. Tu chacra puede estar más arriba o en otra quebrada, y ahí la hora
                cambia: el modelo calcula cada cuadro de 3 km de los dos callejones.
              </p>
            </div>
            {idx !== null && (
              <div class="flex flex-wrap gap-2">
                <button type="button" class={boton} onClick={elegirEnMapa}>
                  Cambiar en el mapa
                </button>
                <button type="button" class={boton} onClick={() => fijarChacra(null)}>
                  Olvidar
                </button>
              </div>
            )}
          </div>

          {idx === null && (
            <div class="mt-4 flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="boton inline-flex min-h-11 items-center gap-2 rounded-full bg-tinta px-5 font-bold text-suelo"
                onClick={ubicar}
              >
                <svg
                  aria-hidden="true"
                  viewBox="0 0 24 24"
                  class="size-5"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21Z" />
                  <circle cx="12" cy="9.5" r="2.5" />
                </svg>
                Usar mi ubicación
              </button>
              <button type="button" class={boton} onClick={elegirEnMapa}>
                Elegir en el mapa
              </button>
              <button type="button" class={boton} onClick={ejemplo}>
                Ver un ejemplo
              </button>
            </div>
          )}
          <p aria-live="polite" class="mt-2 text-sm text-tinta-2">
            {estado === 'buscando' && 'Buscando dónde estás…'}
            {estado === 'fuera' &&
              'Estás fuera de la zona del pronóstico (Callejón de Huaylas y Conchucos). Elige tu chacra en el mapa o mira el ejemplo.'}
            {estado === 'negado' && 'Sin permiso para ver tu ubicación: elige tu chacra en el mapa.'}
            {estado === 'sin-red' && 'No se pudo bajar el mapa del pronóstico. Prueba cuando tengas señal.'}
            {idx === null && !estado && 'Tu ubicación se usa solo en este teléfono: no se envía a ningún lado.'}
          </p>
        </div>
        {idx === null && <Escena />}
      </div>

      {idx !== null && !g && estado !== 'sin-red' && <p class="mt-3">Cargando el pronóstico de tu cuadro…</p>}
      {g && cerca && idx !== null && (
        <div class="mt-5 grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-center">
          <Ladera g={g} desde={cerca.pueblo} hasta={idx} km={cerca.km} />
          <div>
            <div aria-hidden="true" class="mb-1 grid gap-x-3 text-xs text-tinta-2 sm:grid-cols-[5.5rem_1fr]">
              <span class="max-sm:hidden" />
              <span class="flex justify-between">
                <span>6 a. m.</span>
                <span>12</span>
                <span>5 p. m.</span>
              </span>
            </div>
            <ul class="divide-y divide-surco">
              {dias.map(({ pb, yo }) => (
                <li key={yo.fecha} class="grid items-center gap-x-3 gap-y-1 py-3 sm:grid-cols-[5.5rem_1fr]">
                  <p class="text-sm leading-tight font-bold first-letter:uppercase">{fechaCorta(yo.fecha)}</p>
                  <div class="min-w-0">
                    <Franja c={yo.c} alto="h-5" nombre={`Tu chacra, ${fechaCorta(yo.fecha)}`} />
                    <Franja
                      c={pb.horas.map((x) => x.c)}
                      alto="mt-1 h-2 opacity-60"
                      nombre={`${cerca.pueblo.nombre}, ${fechaCorta(yo.fecha)}`}
                    />
                    <p class="mt-1.5 text-sm">
                      <b>{yo.ventana ? `${SIMBOLO[0]} de ${rango(yo.ventana)}` : `${SIMBOLO[2]} sin hora buena`}</b>
                      <span class="text-tinta-2"> · {diferencia(yo.ventana, pb.ventana, cerca.pueblo.nombre)}</span>
                    </p>
                    {yo.viento && yo.viento.kmh >= 3 && (
                      <p class="text-sm text-tinta-2">
                        {yo.ventana ? 'Al empezar, el' : 'A las 6, el'} viento lleva el producto hacia el{' '}
                        {rumbo(yo.viento.hacia)} ({yo.viento.kmh} km/h).
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
            <p class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-tinta-2">
              <span>Franja gruesa, tu chacra; fina, {cerca.pueblo.nombre}.</span>
              {conGlobal > 0 && (
                <span>
                  El pronóstico global de 27 km diría otra cosa en {distintasGlobal} de {conGlobal} horas de tu cuadro.
                </span>
              )}
            </p>
          </div>
        </div>
      )}
    </section>
  )
}

/**
 * La chacra, dibujada con lo que ya tiene la portada: la cordillera nevada, el sol y los colores del valle. Un lote en
 * la ladera con sus surcos, el viento que lo cruza y el punto de «tu chacra». Solo decora: el texto dice lo mismo.
 */
function Escena() {
  const surcos = Array.from({ length: 10 }, (_, k) => k)
  return (
    <svg aria-hidden="true" viewBox="0 0 400 210" class="h-auto w-full rounded-2xl">
      <title>Una chacra en la ladera, con el sol y el viento</title>
      <circle cx="322" cy="46" r="38" fill="var(--sol)" fill-opacity="0.12" />
      <circle cx="322" cy="46" r="26" fill="var(--sol)" fill-opacity="0.25" />
      <circle cx="322" cy="46" r="15" fill="var(--sol)" />
      <path d="M0 132 62 84l34 22 54-66 40 50 46-30 54 50 52-30 58 38v94H0Z" fill="var(--monte-lejos)" />
      <path d="M150 40 131 64l14-4 12 10 12-14Zm85 20-13 16 11-3 11 8Z" fill="var(--nieve)" />
      <path d="M0 150 90 126l108 16 104-20 98 20v68H0Z" fill="var(--monte-cerca)" />
      <path d="M62 204 128 152h206l56 52Z" fill="color-mix(in oklab, var(--cuidado) 34%, var(--monte-cerca))" />
      {surcos.map((k) => (
        <line
          key={k}
          x1={78 + k * 33}
          y1="204"
          x2={138 + k * 20}
          y2="152"
          stroke="var(--cuidado)"
          stroke-opacity="0.55"
          stroke-width="2"
          stroke-linecap="round"
        />
      ))}
      <g fill="none" stroke="var(--hielo)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
        <path d="M18 112c18-10 36 10 54 0s30-6 44 0M108 106l9 6-10 6" />
        <path d="M44 138c16-8 30 8 46 0s24-5 36 0M118 133l8 5-9 5" opacity="0.7" />
      </g>
      <g transform="translate(226 176)">
        <path
          d="M0 0s-13-11-13-21a13 13 0 0 1 26 0C13-11 0 0 0 0Z"
          fill="var(--fumiga-cielo)"
          stroke="var(--no-cielo)"
          stroke-width="3"
        />
        <circle cy="-21" r="5" fill="var(--no-cielo)" />
      </g>
    </svg>
  )
}
