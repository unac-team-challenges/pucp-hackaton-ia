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
  const panel = useRef<HTMLDivElement>(null)
  // una acción hecha cierra el panel: así el aviso («copiado») queda a la vista en la fila
  const y = (f: () => unknown) => () => {
    panel.current?.hidePopover?.()
    return f()
  }
  return (
    <section
      id="t-acciones"
      data-guia="acciones"
      aria-label="Compartir esta respuesta"
      class="revelar mt-6 flex flex-wrap items-center gap-2"
    >
      <button
        type="button"
        class="boton min-h-11 rounded-full border border-fumiga bg-fumiga px-5 font-bold text-suelo"
        onClick={compartir}
      >
        Compartir
      </button>
      <button type="button" class={BOTON} popovertarget="mas-formas">
        Más formas
      </button>
      <div
        ref={panel}
        id="mas-formas"
        popover="auto"
        class="m-auto w-[min(22rem,calc(100vw-2rem))] rounded-3xl border border-surco bg-suelo p-4 text-tinta shadow-2xl backdrop:bg-black/40"
      >
        <p class="font-bold">Más formas de compartir</p>
        <p class="mt-1 text-sm text-tinta-2">Para la radio, la agencia o quien no tiene el teléfono a mano.</p>
        <div class="mt-3 grid grid-cols-1 gap-2">
          {voz.value && (
            <button type="button" class={BOTON} onClick={y(() => leer(textoRadio(pueblo, dia)))}>
              Leer en voz alta
            </button>
          )}
          <button type="button" class={BOTON} onClick={y(() => copiar(textoRadio(pueblo, dia), 'Texto para radio'))}>
            Texto para radio
          </button>
          <button type="button" class={BOTON} onClick={y(verQr)}>
            Código QR
          </button>
          <a class={`${BOTON} grid place-items-center`} href={`/afiche.html?pueblo=${encodeURIComponent(pueblo.id)}`}>
            Afiche para imprimir
          </a>
          {evento && (
            <button
              type="button"
              class={BOTON}
              onClick={y(() => bajar(`fumigar-${pueblo.id}-${dia.fecha}.ics`, evento, 'text/calendar'))}
            >
              Agregar al calendario
            </button>
          )}
          {instalacion.value && (
            <button
              type="button"
              class={BOTON}
              onClick={y(async () => {
                await instalacion.value?.prompt()
                instalacion.value = null // el evento sirve una sola vez
              })}
            >
              Instalar en el teléfono
            </button>
          )}
        </div>
      </div>
      <p role="status" class={aviso ? 'basis-full text-sm text-tinta-2' : 'sr-only'}>
        {aviso}
      </p>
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
