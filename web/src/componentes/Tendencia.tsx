import { useState } from 'preact/hooks'
import type { Dia, Hora } from '../lib/contrato'
import { etiquetaHora, fechaCorta, SIGNIFICADO, SIMBOLO } from '../lib/texto'

const G = 30 // separación entre días (la noche no se pronostica)
const ANCHO_DIA = (1000 - 2 * G) / 3
const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const coma = (x: number) => String(x).replace('.', ',')

type Punto = { dia: Dia; x: Hora; i: number; d: number }
const posX = (d: number, i: number) => d * (ANCHO_DIA + G) + ((i + 0.5) * ANCHO_DIA) / 12

function Panel({
  titulo,
  unidad,
  puntos,
  valor,
  zona,
  tope,
  sel,
  guia,
}: {
  titulo: string
  unidad: string
  puntos: Punto[]
  valor: (x: Hora) => number
  zona: [number, number]
  tope: number
  sel: Punto | undefined
  guia: Punto | undefined
}) {
  const y = (v: number) => 100 - (Math.min(v, tope) / tope) * 100
  const tramos = [0, 1, 2].map((d) =>
    puntos
      .filter((p) => p.d === d)
      .map((p, k) => `${k ? 'L' : 'M'}${posX(p.d, p.i).toFixed(1)} ${y(valor(p.x)).toFixed(1)}`)
      .join(''),
  )
  const marca = (p: Punto | undefined, clase: string) =>
    p && (
      <span
        aria-hidden="true"
        class={`absolute -translate-x-1/2 -translate-y-1/2 rounded-full ${clase}`}
        style={{ left: `${posX(p.d, p.i) / 10}%`, top: `${y(valor(p.x))}%` }}
      />
    )
  return (
    <div>
      <p class="flex items-baseline justify-between gap-2 text-sm">
        <span class="font-bold">{titulo}</span>
        <span class="text-tinta-2">
          zona buena: {zona[0]}–{zona[1]} {unidad}
        </span>
      </p>
      <div class="relative mt-1 h-28 sm:h-32">
        <svg
          aria-hidden="true"
          viewBox="0 0 1000 100"
          preserveAspectRatio="none"
          class="absolute inset-0 size-full overflow-visible"
        >
          {[0, 1, 2].map((d) => (
            <g key={d}>
              <rect x={d * (ANCHO_DIA + G)} y="0" width={ANCHO_DIA} height="100" class="fill-suelo-2" rx="0" />
              <rect
                x={d * (ANCHO_DIA + G)}
                y={y(zona[1])}
                width={ANCHO_DIA}
                height={y(zona[0]) - y(zona[1])}
                class="fill-fumiga"
                fill-opacity="0.16"
              />
              <path
                d={tramos[d]}
                fill="none"
                class="stroke-tinta"
                stroke-width="2"
                vector-effect="non-scaling-stroke"
              />
            </g>
          ))}
          {guia && (
            <line
              x1={posX(guia.d, guia.i)}
              x2={posX(guia.d, guia.i)}
              y1="0"
              y2="100"
              class="stroke-tinta-2"
              stroke-width="1"
              stroke-dasharray="3 3"
              vector-effect="non-scaling-stroke"
            />
          )}
        </svg>
        <span
          class="pointer-events-none absolute left-1 text-xs text-tinta-2"
          style={{ top: `calc(${y(zona[1])}% - 0.5rem)` }}
        >
          {zona[1]}
        </span>
        <span
          class="pointer-events-none absolute left-1 text-xs text-tinta-2"
          style={{ top: `calc(${y(zona[0])}% - 0.5rem)` }}
        >
          {zona[0]}
        </span>
        {marca(guia, 'size-2.5 bg-tinta-2')}
        {marca(sel, 'size-4 border-2 border-suelo bg-tinta shadow')}
      </div>
    </div>
  )
}

/**
 * Los 3 días de un vistazo: ΔT y viento hora por hora con la zona buena sombreada (dos paneles, cada uno con su
 * escala). Pasar el ratón muestra los valores; tocar elige ese día y esa hora en toda la página.
 */
export function Tendencia({
  dias,
  fecha,
  hora,
  elegir,
}: {
  dias: Dia[]
  fecha: string
  hora: number
  elegir: (fecha: string, h: number) => void
}) {
  const [guiaK, setGuia] = useState<number | null>(null)
  const puntos: Punto[] = dias.slice(0, 3).flatMap((dia, d) => dia.horas.map((x, i) => ({ dia, x, i, d })))
  if (!puntos.length) return null
  const k = (p: Punto) => p.d * 12 + p.i
  const sel = puntos.find((p) => p.dia.fecha === fecha && p.x.h === hora)
  const guia = guiaK === null ? undefined : puntos.find((p) => k(p) === guiaK)
  const cerca = (e: PointerEvent | MouseEvent) => {
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect()
    const x = ((e.clientX - r.left) / r.width) * 1000
    let mejor = puntos[0] as Punto
    for (const p of puntos) if (Math.abs(posX(p.d, p.i) - x) < Math.abs(posX(mejor.d, mejor.i) - x)) mejor = p
    return mejor
  }
  const ver = guia ?? sel
  const topeT = Math.max(12, ...puntos.map((p) => Math.ceil(p.x.dT + 1)))
  const topeV = Math.max(25, ...puntos.map((p) => p.x.v + 3))
  return (
    <section aria-labelledby="t-tendencia" data-guia="tendencia" class="revelar">
      <h2 id="t-tendencia" class="text-xl font-bold">
        Los 3 días de un vistazo
      </h2>
      <p class="mt-1 max-w-[60ch] text-tinta-2">
        Las dos cosas que deciden si se puede fumigar, hora por hora. Cuando las dos líneas pasan por la franja azul, es
        buena hora. Toca una hora para elegirla en toda la página.
      </p>
      <div class="mt-4 grid grid-cols-3 gap-[3%] text-sm font-bold capitalize">
        {dias.slice(0, 3).map((d) => (
          <span key={d.fecha} class={d.fecha === fecha ? 'text-tinta' : 'text-tinta-2'}>
            {fechaCorta(d.fecha)}
            <span class={`block font-normal normal-case sm:ml-1 sm:inline ${d.ventana ? 'text-fumiga' : 'text-no-tx'}`}>
              {d.ventana ? `${d.ventana[0]}–${d.ventana[1]} h` : 'sin hora buena'}
            </span>
          </span>
        ))}
      </div>
      <div
        aria-hidden="true"
        class="relative mt-2 grid cursor-crosshair touch-pan-y gap-4"
        onPointerMove={(e) => e.pointerType === 'mouse' && setGuia(k(cerca(e)))}
        onPointerLeave={() => setGuia(null)}
        onClick={(e) => {
          const p = cerca(e)
          elegir(p.dia.fecha, p.x.h)
        }}
      >
        <Panel
          titulo="Aire: ΔT"
          unidad="°C"
          puntos={puntos}
          valor={(x) => x.dT}
          zona={[2, 8]}
          tope={topeT}
          sel={sel}
          guia={guia}
        />
        <Panel
          titulo="Viento"
          unidad="km/h"
          puntos={puntos}
          valor={(x) => x.v}
          zona={[3, 15]}
          tope={topeV}
          sel={sel}
          guia={guia}
        />
        <div class="relative h-3">
          {puntos.map((p) => (
            <span
              key={k(p)}
              class={`absolute top-0 h-3 rounded-[2px] ${FONDO[p.x.c]}`}
              style={{ left: `${(posX(p.d, p.i) - ANCHO_DIA / 24 + 1) / 10}%`, width: `${(ANCHO_DIA / 12 - 2) / 10}%` }}
            />
          ))}
        </div>
      </div>
      <p aria-live="polite" class="mt-2 min-h-12 text-sm">
        {ver && (
          <>
            <b class="capitalize">{fechaCorta(ver.dia.fecha)}</b>, {etiquetaHora(ver.x.h)}: ΔT {coma(ver.x.dT)} °C ·
            viento {ver.x.v} km/h · {coma(ver.x.T)} °C · humedad {ver.x.RH} % ·{' '}
            <b class={['text-fumiga', 'text-cuidado', 'text-no-tx'][ver.x.c]}>
              {SIMBOLO[ver.x.c]} {SIGNIFICADO[ver.x.c]}
            </b>
          </>
        )}
      </p>
      <details class="mt-2">
        <summary class="min-h-12 cursor-pointer py-3 font-bold">Ver los números en una tabla</summary>
        <div class="max-h-96 overflow-auto rounded-xl border border-surco">
          <table class="w-full text-left text-sm">
            <caption class="sr-only">ΔT, viento, temperatura y humedad por hora en los 3 días</caption>
            <thead class="sticky top-0 bg-suelo-2">
              <tr>
                {['Día', 'Hora', 'ΔT (°C)', 'Viento (km/h)', 'T (°C)', 'Humedad (%)', 'Nuestro modelo'].map((t) => (
                  <th key={t} scope="col" class="px-2 py-2">
                    {t}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {puntos.map((p) => (
                <tr key={k(p)} class={`border-t border-surco ${p === sel ? 'bg-suelo-2 font-bold' : ''}`}>
                  <td class="px-2 py-1 capitalize">{fechaCorta(p.dia.fecha)}</td>
                  <td class="px-2 py-1">
                    <button
                      type="button"
                      class="min-h-9 underline"
                      aria-label={`Elegir ${fechaCorta(p.dia.fecha)} a las ${p.x.h}:00`}
                      onClick={() => elegir(p.dia.fecha, p.x.h)}
                    >
                      {p.x.h}:00
                    </button>
                  </td>
                  <td class="px-2 py-1">{coma(p.x.dT)}</td>
                  <td class="px-2 py-1">{p.x.v}</td>
                  <td class="px-2 py-1">{coma(p.x.T)}</td>
                  <td class="px-2 py-1">{p.x.RH}</td>
                  <td class={`px-2 py-1 ${['text-fumiga', 'text-cuidado', 'text-no-tx'][p.x.c]}`}>
                    {SIMBOLO[p.x.c]} {SIGNIFICADO[p.x.c]}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  )
}
