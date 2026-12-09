import { useEffect, useRef } from 'preact/hooks'
import { movioDeVerdad } from '../lib/cielo'
import { porQue } from '../lib/consejos'
import type { Dia } from '../lib/contrato'
import { deriva, etiquetaHora, horaCorta, rumbo, SIGNIFICADO, SIMBOLO } from '../lib/texto'
import { Cita } from './Cita'
import { Icono } from './Icono'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const PALABRA = ['Fumiga', 'Con cuidado', 'No fumigues'] as const
const viento = (v: number, d: number) => (v < 3 ? 'casi sin viento' : `${v} km/h hacia el ${rumbo(d + 180)}`)
const coma = (x: number) => String(x).replace('.', ',')
// en el teléfono la cinta no cabe a 44 px por hora: se desliza de lado, y los textos de leyenda se quedan a la vista
const FIJA = '@max-lg:sticky @max-lg:left-0 @max-lg:w-[calc(100cqw-0.5rem)]'

/** El detalle de la hora elegida (la regla aplicada a esa hora): se ve siempre, también en el teléfono. */
export function DetalleHora({ x }: { x: Dia['horas'][number] }) {
  return (
    <div
      aria-live="polite"
      class="flex min-h-[6.5rem] flex-wrap content-start items-baseline gap-x-6 gap-y-1 sm:min-h-[4rem]"
    >
      <p class="text-xl font-bold">
        A las {etiquetaHora(x.h)}:{' '}
        <span class={['text-fumiga', 'text-cuidado', 'text-no-tx'][x.c]}>
          {SIMBOLO[x.c]} {SIGNIFICADO[x.c]}
        </span>
      </p>
      <ul class="flex flex-wrap gap-x-5 gap-y-1 text-tinta-2">
        <li class="flex items-center gap-1.5">
          <Icono n="gota" class="size-4 text-fumiga" />
          ΔT {coma(x.dT)} °C <span class="text-sm">(bueno entre 2 y 8)</span>
        </li>
        <li class="flex items-center gap-1.5">
          <Icono n="viento" class="size-4 text-fumiga" />
          Viento: {viento(x.v, x.d)}
        </li>
        <li class="flex items-center gap-1.5">
          <Icono n="termo" class="size-4 text-fumiga" />
          {coma(x.T)} °C
        </li>
        <li class="flex items-center gap-1.5">
          <Icono n="humedad" class="size-4 text-fumiga" />
          Humedad {x.RH} %
        </li>
        <li class="flex items-center gap-1.5">
          <Icono n="capas" class="size-4 text-global" />
          El global decía: {SIMBOLO[x.cg]} {SIGNIFICADO[x.cg]}
        </li>
      </ul>
      <ul class="basis-full text-tinta">
        {porQue(x).map((r) => (
          <li key={r.texto}>
            <b>Por qué:</b> {r.texto}
            <Cita id={r.fuente} />
          </li>
        ))}
      </ul>
    </div>
  )
}

/** La firma visual: 12 horas, símbolo + color + trama; una lista que el lector de pantalla recorre hora por hora. */
export function Cinta({ dia, hora, elegir }: { dia: Dia; hora?: number; elegir?: (h: number) => void }) {
  const dv = deriva(dia)
  const v = dia.ventana
  const tira = useRef<HTMLDivElement>(null)
  // la hora elegida siempre queda a la vista, sin mover la página
  useEffect(() => {
    const t = tira.current
    const b = t?.querySelector<HTMLElement>('button[aria-pressed="true"]')
    if (!t || !b || t.scrollWidth <= t.clientWidth) return
    const r = b.getBoundingClientRect(),
      c = t.getBoundingClientRect()
    if (r.left < c.left + 8 || r.right > c.right - 8) {
      const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches
      t.scrollTo({
        left: t.scrollLeft + r.left + r.width / 2 - (c.left + c.width / 2),
        behavior: quieto ? 'auto' : 'smooth',
      })
    }
  }, [hora])
  return (
    <section aria-labelledby="t-cinta" class="vt-cinta @container">
      <div class="flex flex-wrap items-end justify-between gap-2">
        <h2 id="t-cinta" class="titulo-decision">
          Hora por hora
        </h2>
        <ul aria-label="Qué significa cada color" class="flex flex-wrap gap-1.5 text-sm">
          {PALABRA.map((p, c) => (
            <li key={p} class="flex items-center gap-1.5 rounded-full border border-surco bg-suelo px-2.5 py-1">
              <span
                aria-hidden="true"
                class={`grid size-5 place-items-center rounded-full text-xs font-bold text-suelo ${FONDO[c]}`}
              >
                {SIMBOLO[c]}
              </span>
              {p}
            </li>
          ))}
        </ul>
      </div>
      <div ref={tira} data-guia="cinta" class="sin-barra overflow-x-auto pt-4 @lg:overflow-visible">
        <div class="@max-lg:min-w-[40rem]">
          <div>
            {/* la ventana, marcada sobre las casillas: se ve de un vistazo dónde empieza y dónde acaba */}
            <div aria-hidden="true" class="grid h-7 grid-cols-12 gap-1">
              {v && (
                <span
                  // en las orillas, la etiqueta se pega al lado de adentro para no salirse de la tarjeta
                  class={`flex items-start rounded-t-lg border-2 border-b-0 border-fumiga text-sm font-bold text-fumiga ${v[0] <= 7 ? 'justify-start' : v[1] >= 17 ? 'justify-end' : 'justify-center'}`}
                  style={{ gridColumn: `${v[0] - 5} / ${v[1] - 5}` }}
                >
                  <span class="-mt-3 bg-suelo px-1.5 whitespace-nowrap">tu ventana</span>
                </span>
              )}
            </div>
            <ol class="encender grid grid-cols-12 gap-1" aria-label="Nuestro pronóstico">
              {dia.horas.map((x, i) => (
                <li
                  key={x.h}
                  aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.c]}`}
                  class="flex flex-col items-center"
                >
                  <button
                    type="button"
                    aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.c]}. Ver el detalle`}
                    aria-pressed={hora === x.h}
                    onClick={() => elegir?.(x.h)}
                    onPointerMove={(e) => movioDeVerdad(e) && elegir?.(x.h)}
                    class="group flex w-full flex-col items-center gap-1 rounded-lg pb-1 outline-offset-1 aria-pressed:bg-suelo-2"
                  >
                    {/* la hora elegida lleva el sol de la portada: el mismo dorado, el mismo gesto */}
                    <span
                      aria-hidden="true"
                      class="rounded-full px-2 py-0.5 text-sm text-tinta-2 transition-colors group-aria-pressed:bg-(--sol) group-aria-pressed:font-bold group-aria-pressed:text-(--no-cielo) sm:text-base"
                    >
                      {horaCorta(x.h)}
                    </span>
                    <span
                      aria-hidden="true"
                      data-celda
                      style={{ '--i': i }}
                      class={`flex h-12 w-full items-center justify-center rounded-md text-lg font-bold text-suelo transition-transform group-hover:-translate-y-0.5 group-aria-pressed:ring-3 group-aria-pressed:ring-tinta sm:h-16 sm:text-2xl ${FONDO[x.c]}`}
                    >
                      {SIMBOLO[x.c]}
                    </span>
                  </button>
                </li>
              ))}
            </ol>
            <ol class="mt-1 grid grid-cols-12 gap-1" aria-label="Pronóstico global sin ajustar (GFS, 27 km)">
              {dia.horas.map((x) => (
                <li key={x.h} aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.cg]}`} class="flex justify-center">
                  <span
                    aria-hidden="true"
                    class="h-5 w-full rounded-sm bg-global text-center text-xs leading-5 text-suelo"
                  >
                    {SIMBOLO[x.cg]}
                  </span>
                </li>
              ))}
            </ol>
            <p class={`mt-1 text-sm text-tinta-2 ${FIJA}`}>
              Fila gris: el pronóstico global sin ajustar (
              {dia.ventana_gfs ? `fumiga ${dia.texto_gfs}` : 'sin hora buena'}
              ).
            </p>
          </div>
          <div data-guia="viento" class="mt-5">
            <p aria-hidden="true" class={`text-sm font-bold ${FIJA}`}>
              Viento: hacia dónde va y cuántos km/h
            </p>
            <ol class="encender mt-1 grid grid-cols-12 gap-1" aria-label="Viento: hacia dónde va y cuántos km/h">
              {dia.horas.map((x, i) => (
                <li
                  key={x.h}
                  aria-label={`${etiquetaHora(x.h)}: ${viento(x.v, x.d)}`}
                  class="flex flex-col items-center text-tinta-2"
                >
                  {x.v < 3 ? (
                    <span aria-hidden="true" class="flex h-6 items-center text-xs">
                      ●
                    </span>
                  ) : (
                    <svg
                      aria-hidden="true"
                      viewBox="0 0 12 12"
                      class={`size-6 ${x.v > 15 ? 'text-no-tx' : ''}`}
                      data-flecha
                      style={{ rotate: `${x.d + 180}deg`, '--r': `${x.d + 180}deg`, '--i': i }}
                    >
                      <path
                        d="M6 11V2M2.5 5.5 6 2l3.5 3.5"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.6"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                      />
                    </svg>
                  )}
                  <span aria-hidden="true" class={`text-sm leading-4 ${x.v > 15 ? 'font-bold text-no-tx' : ''}`}>
                    {x.v}
                  </span>
                </li>
              ))}
            </ol>
            {dv && (
              <p class={`mt-2 text-tinta-2 ${FIJA}`}>
                {dv.hacia
                  ? `${dia.ventana ? 'En tu ventana, el' : 'Hoy el'} viento lleva el producto hacia el ${dv.hacia} (~${dv.kmh} km/h): cuida lo que haya en esa dirección (casas, agua, otras chacras).`
                  : dv.calma
                    ? 'Casi sin viento: el producto puede quedarse flotando en el aire.'
                    : 'El viento cambia de rumbo: mira hacia dónde se mueven las hojas antes de empezar.'}
              </p>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
