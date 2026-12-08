import { useState } from 'preact/hooks'
import type { Dia, Pueblo } from '../lib/contrato'
import { instalacion, leer, voz } from '../lib/dispositivo'
import { bajar, ics, textoCorto, textoRadio } from '../lib/exportar'

const BOTON = 'min-h-12 rounded-md border border-surco px-3 text-sm'

/** Compartir, copiar, texto para radio y calendario (11_funcionalidades/14 §2, panel Veredicto). */
export function Acciones({ pueblo, dia, ahora = new Date() }: { pueblo: Pueblo; dia: Dia; ahora?: Date }) {
  const [aviso, setAviso] = useState('')
  const enlace = () => `${location.origin}/?pueblo=${pueblo.id}`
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
        await navigator.share({ title: '¿A qué hora fumigo hoy?', text: texto, url: enlace() })
      } catch {
        // la persona cerró el menú: no es un error
      }
    } else await copiar(`${texto} ${enlace()}`, 'Mensaje')
  }
  const evento = ics(pueblo, dia, ahora)
  return (
    <div class="mt-3">
      <div class="flex flex-wrap gap-2">
        {voz.value && (
          <button type="button" class={BOTON} onClick={() => leer(textoRadio(pueblo, dia))}>
            Leer en voz alta
          </button>
        )}
        <button type="button" class={BOTON} onClick={compartir}>
          Compartir
        </button>
        <button type="button" class={BOTON} onClick={() => copiar(textoRadio(pueblo, dia), 'Texto para radio')}>
          Texto para radio
        </button>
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
  )
}
