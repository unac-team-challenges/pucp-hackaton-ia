import type { ComponentChildren } from 'preact'
import { cielo, enArco, movioDeVerdad, tramo } from '../lib/cielo'
import type { Dia } from '../lib/contrato'
import { horaCorta, SIMBOLO } from '../lib/texto'

const TRAZO = ['var(--fumiga-cielo)', 'var(--cuidado-cielo)', 'var(--no-cielo)'] as const

/**
 * La portada: el cielo de la hora elegida sobre la Cordillera Blanca, con el arco del sol de 6:00 a 18:00 pintado según
 * la regla (azul fumiga, dorado con cuidado, granito rayado no). Tocar o pasar por un tramo elige esa hora. Es la misma
 * información que la cinta (que es la versión accesible): por eso el dibujo va con aria-hidden.
 */
export function Cielo({
  dia,
  hora,
  elegir,
  ahora,
  children,
}: {
  dia: Dia
  hora: number
  elegir: (h: number) => void
  ahora: number | null // hora decimal de Lima si el día es hoy
  children: ComponentChildren
}) {
  const [a, b] = cielo(hora + 0.5)
  const [sx, sy] = enArco(hora + 0.5)
  const v = dia.ventana
  return (
    <section
      data-guia="respuesta"
      class="cielo relative isolate -mx-4 overflow-hidden sm:mx-0 sm:rounded-[2rem]"
      style={{ '--cielo-a': a, '--cielo-b': b }}
    >
      <div aria-hidden="true" class="cielo-fondo absolute inset-0 -z-10" />
      <div class="relative grid gap-2 px-5 pt-6 pb-[clamp(4.5rem,11vw,8rem)] sm:px-8 sm:pt-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:items-start">
        <div class="relative z-10 text-white">{children}</div>
        <svg
          aria-hidden="true"
          viewBox="0 0 1000 420"
          class="arco relative z-[1] w-full touch-pan-y select-none lg:-mt-2"
        >
          <title>Arco del sol</title>
          {/* el camino completo, tenue, para que se lea como un arco aunque falten horas */}
          <path d={tramo(6, 18)} fill="none" stroke="rgb(255 255 255 / 0.22)" stroke-width="30" />
          {v && (
            <path
              d={tramo(v[0], v[1])}
              fill="none"
              stroke="var(--fumiga-cielo)"
              stroke-opacity="0.35"
              stroke-width="62"
              class="arco-ventana"
            />
          )}
          {dia.horas.map((x) => (
            <g key={x.h}>
              {/* borde oscuro bajo cada tramo: el color se distingue del cielo claro del mediodía (WCAG 1.4.11) */}
              <path
                d={tramo(x.h + 0.07, x.h + 0.93)}
                fill="none"
                stroke="rgb(19 32 44 / 0.7)"
                stroke-width="38"
                class="arco-tramo"
                style={{ '--i': x.h - 6 }}
              />
              <path
                d={tramo(x.h + 0.07, x.h + 0.93)}
                fill="none"
                stroke={TRAZO[x.c]}
                stroke-width="30"
                stroke-dasharray={x.c === 2 ? '9 7' : undefined}
                class="arco-tramo"
                style={{ '--i': x.h - 6 }}
              />
              <Marca h={x.h} c={x.c} elegida={x.h === hora} />
              {/* zona de toque generosa (también al pasar el ratón) */}
              {/* biome-ignore lint/a11y/noStaticElementInteractions: atajo para puntero; el teclado y los lectores usan los botones de hora de la tabla */}
              <path
                d={tramo(x.h, x.h + 1)}
                fill="none"
                stroke="transparent"
                stroke-width="110"
                class="cursor-pointer"
                onPointerMove={(e) => movioDeVerdad(e) && elegir(x.h)}
                onClick={() => elegir(x.h)}
              />
            </g>
          ))}
          {ahora !== null && ahora >= 6 && ahora <= 18 && <Ahora h={ahora} />}
          <g class="sol" style={{ transform: `translate(${sx}px, ${sy}px)` }}>
            <circle r="58" fill="#ffd166" fill-opacity="0.18" class="sol-halo" />
            <circle r="40" fill="#ffd166" fill-opacity="0.28" />
            <circle r="27" fill="#ffd166" />
          </g>
        </svg>
      </div>
      <Montes />
    </section>
  )
}

/** Hora y símbolo bajo cada tramo (dentro del arco). */
function Marca({ h, c, elegida }: { h: number; c: 0 | 1 | 2; elegida: boolean }) {
  const [x, y] = enArco(h + 0.5)
  const mx = 500 + (x - 500) * 0.78
  const my = 360 - (360 - y) * 0.78
  return (
    <g
      transform={`translate(${mx.toFixed(1)} ${my.toFixed(1)})`}
      class="text-white"
      stroke="rgb(19 32 44 / 0.45)"
      stroke-width="5"
      paint-order="stroke"
      stroke-linejoin="round"
    >
      {/* el dibujo se encoge con la pantalla: en el teléfono las marcas crecen para seguir leyéndose (≥ 12 px) */}
      <text
        text-anchor="middle"
        y="-4"
        font-size={elegida ? 38 : 28}
        font-weight="700"
        fill="currentColor"
        opacity={elegida ? 1 : 0.85}
        class={elegida ? 'arco-hora-elegida' : 'arco-hora'}
      >
        {horaCorta(h)}
      </text>
      <text text-anchor="middle" y="28" font-size="28" fill={TRAZO[c]} font-weight="700" class="arco-simbolo">
        {SIMBOLO[c]}
      </text>
    </g>
  )
}

/** La raya de «ahora» sobre el arco, si el día es hoy. */
function Ahora({ h }: { h: number }) {
  const [x, y] = enArco(h)
  const [ix, iy] = [500 + (x - 500) * 1.12, 360 - (360 - y) * 1.12]
  return (
    <g>
      <line x1={x} y1={y} x2={ix} y2={iy} stroke="white" stroke-width="4" stroke-linecap="round" />
      <text x={ix} y={iy - 10} text-anchor="middle" font-size="20" font-weight="700" fill="white">
        ahora
      </text>
    </g>
  )
}

/** Cordillera Blanca: cumbres gemelas nevadas atrás (como el Huascarán) y las laderas del valle adelante. */
const CORDILLERA =
  'M0 200V120l80-24 70 16 80-42 60 22 50-12 80 40 80-32 100-70 40 26 50-14 90 56 80-22 70 34 80-26 90 38 100-20v110z'
function Montes() {
  return (
    <div aria-hidden="true" class="pointer-events-none absolute inset-x-0 bottom-0 z-[2] h-[clamp(6rem,17vw,13rem)]">
      <svg viewBox="0 0 1200 200" preserveAspectRatio="none" class="monte-lejos absolute inset-0 size-full">
        <title>Cordillera</title>
        <defs>
          <clipPath id="linea-de-nieve">
            <path d="M0 0h1200v60l-200 6-140 6-100-14-60 8-50-12-50 10-40-8-140 14-120 4-70 6L0 70z" />
          </clipPath>
        </defs>
        <path d={CORDILLERA} fill="var(--monte-lejos)" />
        <path d={CORDILLERA} fill="var(--nieve)" clip-path="url(#linea-de-nieve)" />
      </svg>
      <svg viewBox="0 0 1200 200" preserveAspectRatio="none" class="monte-cerca absolute inset-0 size-full">
        <title>Valle</title>
        <path d="M0 200v-50l140-22 160 24 160-32 160 38 160-26 160 28 140-24 120 14v50z" fill="var(--monte-cerca)" />
      </svg>
    </div>
  )
}
