import { cuentaAtras } from '../lib/cielo'
import type { Dia, Pueblo } from '../lib/contrato'
import { miles } from '../lib/grafico'
import { otroDia } from '../lib/recomendar'
import { fechaCorta } from '../lib/texto'

/** 10 marcas, n llenas (10_stack/05 §2.5): la confianza se ve sin leer porcentajes. */
function Marcas({ n, quien, clase }: { n: number; quien: string; clase: string }) {
  return (
    <div role="img" aria-label={`${quien}: ${n} de cada 10 horas`} class="flex items-center gap-3">
      <span aria-hidden="true" class="flex gap-1">
        {Array.from({ length: 10 }, (_, i) => (
          <span key={i} class={`h-6 w-3 rounded-[3px] ${i < n ? clase : 'border-2 border-surco'}`} />
        ))}
      </span>
      <span aria-hidden="true" class="text-tinta-2">
        <b class="text-2xl text-tinta">{n}</b> de 10 · {quien}
      </span>
    </div>
  )
}

/** La respuesta, sobre el cielo: la frase grande, cuánto falta, el motivo y el salto a otro día. */
export function Veredicto({
  dia,
  pueblo,
  elegir,
  hoy = '',
  ahora,
}: {
  dia: Dia
  pueblo: Pueblo
  elegir: (fecha: string) => void
  hoy?: string
  ahora?: Date
}) {
  const si = dia.ventana !== null
  const otro = otroDia(pueblo.dias, dia.fecha, hoy)
  const cuenta = ahora ? cuentaAtras(ahora, dia) : null
  // ya pasó la de hoy: la pregunta pasa a ser «¿y cuándo?»
  const prox = cuenta?.estado === 'paso' ? pueblo.dias.find((d) => d.fecha > dia.fecha && d.ventana) : undefined
  return (
    <section class="vt-veredicto entrar sombra-texto">
      <p class="text-white/90">
        {pueblo.nombre} · celda de 3 km a {miles(pueblo.alt_pixel)} m
      </p>
      <p
        aria-live="polite"
        class="mt-1 text-[clamp(2.4rem,7.5vw,4.6rem)] leading-[0.92] font-bold tracking-[-0.025em] text-balance"
      >
        {si ? `✔ Fumiga ${dia.texto}` : '✕ Hoy no hay hora buena'}
      </p>
      {cuenta && (
        <p
          class={`mt-4 inline-flex min-h-11 items-center gap-2 rounded-full px-4 font-bold text-[#13202c] [text-shadow:none] ${
            cuenta.estado === 'paso' ? 'bg-white/80' : 'bg-[#ffd166]'
          }`}
        >
          <span
            aria-hidden="true"
            class={`size-2.5 rounded-full ${cuenta.estado === 'ahora' ? 'animate-pulse bg-[#13202c]' : 'bg-[#13202c]/50'}`}
          />
          {cuenta.texto}
        </p>
      )}
      {dia.motivo && (
        <p class="mt-3 max-w-[34ch] text-lg text-white/95">
          {si ? 'Después: ' : 'Motivo: '}
          {dia.motivo}.
        </p>
      )}
      {prox && (
        <button
          type="button"
          class="boton mt-4 flex min-h-11 items-center gap-2 rounded-full bg-[#ffd166] px-5 text-left font-bold text-[#13202c] [text-shadow:none]"
          onClick={() => elegir(prox.fecha)}
        >
          Próxima: {fechaCorta(prox.fecha)}, fumiga {prox.texto}
          <span aria-hidden="true">›</span>
        </button>
      )}
      {!prox && otro && otro.motivo !== 'ninguno' && (
        <button
          type="button"
          class="boton mt-4 min-h-11 rounded-full border-2 border-white/70 bg-white/10 px-5 text-left font-bold text-white backdrop-blur-sm hover:bg-white/20"
          onClick={() => elegir(otro.fecha)}
        >
          {otro.motivo === 'no_hoy' ? 'El ' : 'Más tiempo el '}
          {fechaCorta(otro.fecha)}
          {otro.motivo === 'no_hoy' ? ' sí: fumiga ' : ': '}
          {otro.texto}
        </button>
      )}
      {otro?.motivo === 'ninguno' && <p class="mt-3">En los días publicados no hay hora buena.</p>}
    </section>
  )
}

/** Cuánto confiar: en la prueba de junio, de cada 10 horas, cuántas acertó cada pronóstico en este pueblo. */
export function Confianza({ pueblo }: { pueblo: Pueblo }) {
  const c = pueblo.confianza
  if (!c || typeof c.acierto_modelo !== 'number') return null
  return (
    <section
      data-guia="confianza"
      aria-labelledby="t-confianza"
      class="revelar grid grid-cols-1 gap-3 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] lg:items-center lg:gap-10"
    >
      <div>
        <h2 id="t-confianza" class="titulo-seccion">
          ¿Cuánto confiar?
        </h2>
        <p class="mt-1 text-tinta-2">En la prueba de junio, de cada 10 horas, acertaron aquí:</p>
      </div>
      <div class="grid gap-2">
        <Marcas n={Math.round(c.acierto_modelo * 10)} quien="nuestro modelo" clase="bg-fumiga" />
        {typeof c.acierto_gfs === 'number' && (
          <Marcas n={Math.round(c.acierto_gfs * 10)} quien="pronóstico global" clase="bg-global" />
        )}
      </div>
    </section>
  )
}
