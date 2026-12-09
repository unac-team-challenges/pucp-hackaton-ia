import '../styles/index.css'
import './afiche.css'
import { render } from 'preact'
import { useEffect, useState } from 'preact/hooks'
import { cargar, horaLima, type Pronostico } from '../lib/contrato'
import { miles } from '../lib/grafico'
import { volverSinPerder } from '../lib/paginas'
import { enlacePueblo, qrSvg } from '../lib/qr'
import { fechaCorta, horaCorta, SIGNIFICADO, SIMBOLO } from '../lib/texto'

const FONDO = ['bg-fumiga', 'bg-cuidado', 'bg-no trama'] as const
const LIMA = new Intl.DateTimeFormat('es-PE', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  hour: 'numeric',
  minute: '2-digit',
  timeZone: 'America/Lima',
})

export function Afiche({ id, ahora = new Date() }: { id: string; ahora?: Date }) {
  const [p, setP] = useState<Pronostico | null>(null)
  const [qr, setQr] = useState('')
  const [err, setErr] = useState('')
  const url = enlacePueblo(location.origin, id)
  useEffect(() => {
    cargar().then(setP, (e: Error) => setErr(e.message))
    qrSvg(url).then(setQr, () => setQr('')) // sin señal: va la dirección escrita en vez del QR
  }, [url])
  if (err) return <p role="alert">{err}</p>
  if (!p) return <p aria-busy="true">Cargando…</p>
  const pb = Object.values(p.pueblos).find((x) => x.id === id)
  if (!pb)
    return (
      <main class="p-4">
        <p role="alert">Ese pueblo no está en el pronóstico.</p>
        <a class="underline" href="/">
          Volver a la página
        </a>
      </main>
    )
  const hoy = horaLima(ahora).fecha
  const dias = pb.dias.filter((d) => d.fecha >= hoy)
  return (
    <main class="afiche mx-auto p-4">
      <nav class="no-imprimir mb-6 flex flex-wrap gap-2">
        <a class="boton min-h-12 rounded-full border border-surco px-5 leading-[3rem]" href={`/?pueblo=${pb.id}`}>
          Volver a la página
        </a>
        <button type="button" class="boton min-h-12 rounded-full border border-surco px-5" onClick={() => print()}>
          Imprimir
        </button>
      </nav>
      <header class="flex items-start justify-between gap-4">
        <div>
          <p class="mb-2 flex items-center gap-2">
            <img src="/icono.svg?v=2" alt="" width="32" height="32" class="size-8" />
            <span class="marca text-2xl">Alli</span>
          </p>
          <h1 class="text-[clamp(1.8rem,5vw,2.6rem)] font-bold leading-tight text-balance">
            ¿A qué hora fumigar en {pb.nombre}?
          </h1>
          <p class="mt-1 text-tinta-2">
            Celda de 3 km a {miles(pb.alt_pixel)} m. Pronóstico del {LIMA.format(new Date(p.generado_utc))} (hora de
            Lima).
          </p>
        </div>
        {qr ? (
          <figure class="w-32 shrink-0 text-center">
            <div class="bg-white p-1 [&>svg]:h-auto [&>svg]:w-full" role="img" aria-label={`Código QR que abre ${url}`}>
              <div aria-hidden="true" dangerouslySetInnerHTML={{ __html: qr }} />
            </div>
            <figcaption class="mt-1 text-xs text-tinta-2">
              Escanéalo para ver la hora de hoy: el pronóstico se renueva 4 veces al día
            </figcaption>
          </figure>
        ) : (
          <p class="w-32 shrink-0 break-all text-xs text-tinta-2">{url}</p>
        )}
      </header>

      {dias.map((d) => (
        <section key={d.fecha} aria-labelledby={`d-${d.fecha}`} class="mt-6 border-t border-surco pt-3">
          <h2 id={`d-${d.fecha}`} class="flex flex-wrap items-baseline gap-x-3 text-xl font-bold">
            <span class="first-letter:uppercase">{fechaCorta(d.fecha)}</span>
            <span class={d.ventana ? 'text-fumiga' : 'text-no-tx'}>
              {d.ventana ? `✔ Fumiga ${d.texto}` : '✕ No hay hora buena'}
            </span>
          </h2>
          {d.motivo && <p class="text-tinta-2">{`${d.ventana ? 'Después' : 'Motivo'}: ${d.motivo}.`}</p>}
          <ol class="mt-2 grid grid-cols-12 gap-0.5" aria-label={`Hora por hora, ${fechaCorta(d.fecha)}`}>
            {d.horas.map((x) => (
              <li key={x.h} aria-label={`${x.h}:00: ${SIGNIFICADO[x.c]}`} class="text-center">
                <span aria-hidden="true" class="text-sm text-tinta-2">
                  {horaCorta(x.h)}
                </span>
                <span aria-hidden="true" class={`celda h-11 text-lg ${FONDO[x.c]}`}>
                  {SIMBOLO[x.c]}
                </span>
              </li>
            ))}
          </ol>
        </section>
      ))}

      <section aria-label="Cómo se lee" class="mt-6 border-t border-surco pt-3 text-sm">
        <p class="flex flex-wrap gap-x-4 gap-y-1">
          {([0, 1, 2] as const).map((c) => (
            <span key={c} class="inline-flex items-center gap-1.5">
              <span aria-hidden="true" class={`celda h-6 w-6 text-sm ${FONDO[c]}`}>
                {SIMBOLO[c]}
              </span>
              {SIGNIFICADO[c]}
            </span>
          ))}
        </p>
        <p class="mt-3 text-tinta-2">
          Horas de 6 de la mañana a 5 de la tarde. Pronóstico experimental hecho con inteligencia artificial: no es un
          aviso oficial (los avisos son del SENAMHI). Sigue siempre la etiqueta del producto. Mira el cielo y el viento
          antes de aplicar.
        </p>
        <p class="mt-1 text-tinta-2">{p.atribucion}</p>
      </section>
    </main>
  )
}

const raiz = document.getElementById('app')
volverSinPerder()
if (raiz) render(<Afiche id={new URLSearchParams(location.search).get('pueblo') ?? 'huaraz'} />, raiz)
