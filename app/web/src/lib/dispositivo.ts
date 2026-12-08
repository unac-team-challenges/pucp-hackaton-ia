import { signal } from '@preact/signals'

/** Voz en castellano del sistema; null si no hay (el botón se oculta: sin voz es-* leería con acento inglés). */
export const voz = signal<SpeechSynthesisVoice | null>(null)

export function buscarVoz() {
  if (typeof speechSynthesis === 'undefined') return
  const elegir = () => {
    const vs = speechSynthesis.getVoices()
    voz.value = vs.find((v) => v.lang === 'es-PE') ?? vs.find((v) => v.lang.startsWith('es')) ?? null
  }
  elegir()
  speechSynthesis.addEventListener('voiceschanged', elegir)
}

export function leer(texto: string) {
  if (!voz.value) return
  speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(texto)
  u.voice = voz.value
  u.lang = voz.value.lang
  u.rate = 0.95
  speechSynthesis.speak(u)
}

/** Android: el navegador ofrece instalar la PWA; guardamos el evento para el botón «Instalar». */
interface Instalacion extends Event {
  prompt: () => Promise<void>
}
export const instalacion = signal<Instalacion | null>(null)
if (typeof window !== 'undefined')
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault()
    instalacion.value = e as Instalacion
  })
