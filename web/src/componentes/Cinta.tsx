import type { Dia } from '../lib/contrato'
import { etiquetaHora, horaCorta, SIGNIFICADO, SIMBOLO } from '../lib/texto'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const

/** La firma visual: 12 horas, símbolo + color + trama; una lista que el lector de pantalla recorre hora por hora. */
export function Cinta({ dia }: { dia: Dia }) {
  return (
    <section aria-labelledby="t-cinta" class="@container mt-6">
      <h2 id="t-cinta" class="text-base font-bold">
        Hora por hora
      </h2>
      <ol class="mt-2 grid grid-cols-12 gap-0.5" aria-label="Nuestro pronóstico">
        {dia.horas.map((x) => (
          <li
            key={x.h}
            aria-label={`${etiquetaHora(x.h)}: ${SIGNIFICADO[x.c]}`}
            title={`${x.h}:00 · ΔT ${x.dT} °C · viento ${x.v} km/h · ${x.T} °C · humedad ${x.RH} %`}
            class="flex flex-col items-center"
          >
            <span aria-hidden="true" class="text-xs text-tinta-2">
              {horaCorta(x.h)}
            </span>
            <span
              aria-hidden="true"
              class={`flex h-10 w-full items-center justify-center rounded-sm font-bold text-suelo ${FONDO[x.c]}`}
            >
              {SIMBOLO[x.c]}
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
    </section>
  )
}
