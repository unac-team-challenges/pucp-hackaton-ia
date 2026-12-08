import type { Dia, Pueblo } from '../lib/contrato'

export function Veredicto({ dia, pueblo }: { dia: Dia; pueblo: Pueblo }) {
  const si = dia.ventana !== null
  const c = pueblo.confianza
  return (
    <section aria-live="polite" class="mt-4">
      <p
        class={`text-[clamp(1.6rem,6vw,2.4rem)] font-bold leading-tight text-balance ${si ? 'text-fumiga' : 'text-no'}`}
      >
        {si ? `✔ Fumiga ${dia.texto}` : '✕ Hoy no hay hora buena'}
      </p>
      {dia.motivo && (
        <p class="mt-1 text-tinta-2">
          {si ? 'Después: ' : 'Motivo: '}
          {dia.motivo}.
        </p>
      )}
      {c && typeof c.acierto_modelo === 'number' && (
        <p class="mt-2 text-sm text-tinta-2">
          En la prueba de junio acertó {Math.round(c.acierto_modelo * 10)} de cada 10 horas en {pueblo.nombre} (el
          pronóstico global, {Math.round((c.acierto_gfs ?? 0) * 10)}).
        </p>
      )}
    </section>
  )
}
