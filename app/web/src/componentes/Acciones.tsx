import { useRef, useState } from 'preact/hooks'
import type { Dia, Pueblo } from '../lib/contrato'
import { instalacion, leer, voz } from '../lib/dispositivo'
import { bajar, ics, textoCorto, textoRadio } from '../lib/exportar'
import { enlacePueblo, qrSvg } from '../lib/qr'

const BOTON = 'boton min-h-11 rounded-full border border-surco bg-suelo px-4 font-bold'

/** Compartir, copiar, texto para radio y calendario (11_funcionalidades/14 §2, panel Veredicto). */
export function Acciones({ pueblo, dia, ahora = new Date() }: { pueblo: Pueblo; dia: Dia; ahora?: Date }) {
  const [aviso, setAviso] = useState('')
  const [qr, setQr] = useState('')
  const dialogo = useRef<HTMLDialogElement>(null)
  const enlace = () => enlacePueblo(location.origin, pueblo.id)
  const verQr = async () => {
    try {
      setQr(await qrSvg(enlace()))
    } catch {
      return setAviso('Sin señal: no se pudo hacer el código QR.')
    }
    dialogo.current?.showModal()
  }
  const copiar = async (t: string, que: string) => {
    try {
      await navigator.clipboard.writeText(t)
      setAviso(`${que} copiado.`)
    } catch {
      setAviso('No se pudo copiar: mantén presionado el texto para copiarlo.')
    }
  }
  const compartir = async () => {
    const texto = textoCorto(pueblo, dia)
    if (navigator.share) {
      try {
        await navigator.share({ title: 'Alli · ¿A qué hora fumigo hoy?', text: texto, url: enlace() })
      } catch {
        // la persona cerró el menú: no es un error
      }
    } else await copiar(`${texto} ${enlace()}`, 'Mensaje')
  }
  const evento = ics(pueblo, dia, ahora)
  return (
    <section
      data-guia="acciones"
      aria-labelledby="t-acciones"
      class="revelar grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,20rem)_minmax(0,1fr)] lg:gap-10"
    >
      <div>
        <h2 id="t-acciones" class="titulo-seccion">
          Compártelo
        </h2>
        <p class="mt-1 text-tinta-2">Mándalo por WhatsApp, imprímelo para la agencia o léelo en la radio.</p>
      </div>
      <div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="boton min-h-11 rounded-full border border-fumiga bg-fumiga px-4 font-bold text-suelo"
            onClick={compartir}
          >
            Compartir
          </button>
          {voz.value && (
            <button type="button" class={BOTON} onClick={() => leer(textoRadio(pueblo, dia))}>
              Leer en voz alta
            </button>
          )}
          <button type="button" class={BOTON} onClick={() => copiar(textoRadio(pueblo, dia), 'Texto para radio')}>
            Texto para radio
          </button>
          <button type="button" class={BOTON} onClick={verQr}>
            Código QR
          </button>
          <a class={`${BOTON} leading-[3rem]`} href={`/afiche.html?pueblo=${encodeURIComponent(pueblo.id)}`}>
            Afiche para imprimir
          </a>
          {evento && (
            <button
              type="button"
              class={BOTON}
              onClick={() => bajar(`fumigar-${pueblo.id}-${dia.fecha}.ics`, evento, 'text/calendar')}
            >
              Agregar al calendario
            </button>
          )}
          {instalacion.value && (
            <button
              type="button"
              class={BOTON}
              onClick={async () => {
                await instalacion.value?.prompt()
                instalacion.value = null // el evento sirve una sola vez
              }}
            >
              Instalar en el teléfono
            </button>
          )}
        </div>
        <p role="status" class="mt-1 min-h-6 text-sm text-tinta-2">
          {aviso}
        </p>
      </div>
      <dialog
        ref={dialogo}
        aria-labelledby="t-qr"
        class="m-auto max-w-[min(22rem,92vw)] rounded-2xl border border-surco bg-suelo p-4 text-tinta backdrop:bg-black/50"
      >
        <h2 id="t-qr" class="font-bold">
          {pueblo.nombre}: escanéalo con otro teléfono
        </h2>
        {/* SVG de uqr con nuestra propia URL: no lleva texto de terceros */}
        <div class="mt-3 bg-white p-2" role="img" aria-label={`Código QR que abre ${enlace()}`}>
          <div aria-hidden="true" class="[&>svg]:h-auto [&>svg]:w-full" dangerouslySetInnerHTML={{ __html: qr }} />
        </div>
        <p class="mt-2 text-sm break-all text-tinta-2">{enlace()}</p>
        <form method="dialog" class="mt-3">
          <button type="submit" class="min-h-11 w-full rounded-full border border-surco px-3">
            Cerrar
          </button>
        </form>
      </dialog>
    </section>
  )
}
