import type { Dia, Pueblo } from '../lib/contrato'
import { miles } from '../lib/grafico'
import { otroDia } from '../lib/recomendar'
import { fechaCorta } from '../lib/texto'

/** 10 marcas, n llenas (10_stack/05 §2.5): la confianza se ve sin leer porcentajes. */
function Marcas({ n, quien, clase }: { n: number; quien: string; clase: string }) {
  return (
    <div role="img" aria-label={`${quien}: ${n} de cada 10 horas`} class="flex items-center gap-2">
      <span aria-hidden="true" class="flex gap-0.5">
        {Array.from({ length: 10 }, (_, i) => (
          <span key={i} class={`h-3.5 w-2.5 rounded-[2px] ${i < n ? clase : 'border border-surco'}`} />
        ))}
      </span>
      <span aria-hidden="true" class="text-sm text-tinta-2">
        {n} de 10 · {quien}
      </span>
    </div>
  )
}

export function Veredicto({
  dia,
  pueblo,
  elegir,
  hoy = '',
}: {
  dia: Dia
  pueblo: Pueblo
  elegir: (fecha: string) => void
  hoy?: string
}) {
  const si = dia.ventana !== null
  const c = pueblo.confianza
  const otro = otroDia(pueblo.dias, dia.fecha, hoy)
  return (
    <section aria-live="polite" class="vt-veredicto entrar mt-4">
      <p class="text-sm text-tinta-2">
        {pueblo.nombre} · celda de 3 km a {miles(pueblo.alt_pixel)} m
      </p>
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
      {otro && otro.motivo !== 'ninguno' && (
        <button
          type="button"
          class="mt-2 min-h-12 rounded-md border border-surco px-3 text-left"
          onClick={() => elegir(otro.fecha)}
        >
          {otro.motivo === 'no_hoy' ? 'El ' : 'Más tiempo el '}
          {fechaCorta(otro.fecha)}
          {otro.motivo === 'no_hoy' ? ' sí: fumiga ' : ': '}
          {otro.texto}
        </button>
      )}
      {otro?.motivo === 'ninguno' && <p class="mt-2">En los días publicados no hay hora buena.</p>}
      {c && typeof c.acierto_modelo === 'number' && (
        <div class="mt-3">
          <p class="text-sm text-tinta-2">Así acertó aquí en la prueba de junio:</p>
          <div class="mt-1 grid gap-1">
            <Marcas n={Math.round(c.acierto_modelo * 10)} quien="nuestro modelo" clase="bg-fumiga" />
            <Marcas n={Math.round((c.acierto_gfs ?? 0) * 10)} quien="pronóstico global" clase="bg-global" />
          </div>
        </div>
      )}
    </section>
  )
}
