import type { Dia } from '../lib/contrato'
import { deriva, etiquetaHora, horaCorta, rumbo, SIGNIFICADO, SIMBOLO } from '../lib/texto'
import { ladoEn } from './Previa'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const viento = (v: number, d: number) => (v < 3 ? 'casi sin viento' : `${v} km/h hacia el ${rumbo(d + 180)}`)

/** Lo que hay detrás de cada casilla: la regla aplicada a esa hora (para el técnico que pasa el ratón). */
function Detalle({ x }: { x: Dia['horas'][number] }) {
  return (
    <>
      <b class="block">
        {etiquetaHora(x.h)}: {SIMBOLO[x.c]} {SIGNIFICADO[x.c]}
      </b>
      <span class="mt-1 block text-tinta-2">
        ΔT {String(x.dT).replace('.', ',')} °C (bueno entre 2 y 8) · viento {viento(x.v, x.d)}
      </span>
      <span class="block text-tinta-2">
        {String(x.T).replace('.', ',')} °C · humedad {x.RH} % · global: {SIMBOLO[x.cg]} {SIGNIFICADO[x.cg]}
      </span>
    </>
  )
}

/** La firma visual: 12 horas, símbolo + color + trama; una lista que el lector de pantalla recorre hora por hora. */
export function Cinta({ dia }: { dia: Dia }) {
  const dv = deriva(dia)
  return (
    <section aria-labelledby="t-cinta" class="vt-cinta @container mt-6">
      <h2 id="t-cinta" class="text-base font-bold">
        Hora por hora
      </h2>
      <ol class="encender mt-2 grid grid-cols-12 gap-0.5" aria-label="Nuestro pronóstico">
        {dia.horas.map((x, i) => (
          <li
            key={x.h}
            aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.c]}`}
            class="previa flex flex-col items-center"
            data-lado={ladoEn(i, dia.horas.length)}
          >
            <span aria-hidden="true" class="text-xs text-tinta-2">
              {horaCorta(x.h)}
            </span>
            <span
              aria-hidden="true"
              data-celda
              style={{ '--i': i }}
              class={`flex h-10 w-full items-center justify-center rounded-sm font-bold text-suelo ${FONDO[x.c]}`}
            >
              {SIMBOLO[x.c]}
            </span>
            <span aria-hidden="true" class="previa-tarjeta">
              <Detalle x={x} />
            </span>
          </li>
        ))}
      </ol>
      <ol class="mt-1 grid grid-cols-12 gap-0.5" aria-label="Pronóstico global sin ajustar (GFS, 27 km)">
        {dia.horas.map((x) => (
          <li key={x.h} aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.cg]}`} class="flex justify-center">
            <span
              aria-hidden="true"
              class="h-4 w-full rounded-sm bg-global text-center text-[10px] leading-4 text-suelo"
            >
              {SIMBOLO[x.cg]}
            </span>
          </li>
        ))}
      </ol>
      <p class="mt-1 text-sm text-tinta-2">
        Fila gris: el pronóstico global sin ajustar ({dia.ventana_gfs ? `fumiga ${dia.texto_gfs}` : 'sin hora buena'}).
      </p>
      <p aria-hidden="true" class="mt-3 text-sm text-tinta-2">
        Viento: hacia dónde va y cuántos km/h
      </p>
      <ol class="encender mt-1 grid grid-cols-12 gap-0.5" aria-label="Viento: hacia dónde va y cuántos km/h">
        {dia.horas.map((x, i) => (
          <li
            key={x.h}
            aria-label={`${etiquetaHora(x.h)}: ${viento(x.v, x.d)}`}
            class="flex flex-col items-center text-tinta-2"
          >
            {x.v < 3 ? (
              <span aria-hidden="true" class="flex h-4 items-center text-[10px]">
                ●
              </span>
            ) : (
              <svg
                aria-hidden="true"
                viewBox="0 0 12 12"
                class="h-4 w-4"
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
            <span aria-hidden="true" class="text-xs leading-4">
              {x.v}
            </span>
          </li>
        ))}
      </ol>
      {dv && (
        <p class="mt-1 text-sm text-tinta-2">
          {dv.hacia
            ? `${dia.ventana ? 'En tu ventana, el' : 'Hoy el'} viento lleva el producto hacia el ${dv.hacia} (~${dv.kmh} km/h): cuida lo que haya en esa dirección (casas, agua, otras chacras).`
            : dv.kmh < 3
              ? 'Casi sin viento: el producto puede quedarse flotando en el aire.'
              : 'El viento cambia de rumbo: mira hacia dónde se mueven las hojas antes de empezar.'}
        </p>
      )}
    </section>
  )
}
