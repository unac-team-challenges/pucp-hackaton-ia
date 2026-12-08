// Lo común de las páginas sueltas (manual, términos, cómo funciona, estado): el mismo fondo vivo que la portada,
// el botón de tema y un «Volver» que regresa a donde estabas, no al inicio.
import { aplicarTema, oscuroAhora } from '../componentes/Tema'

const MONTES = `<div class="fondo-cielo absolute inset-0"></div>
<svg aria-hidden="true" class="fondo-monte lejos absolute inset-x-0 bottom-0 h-[42vh] w-full" viewBox="0 0 1440 400" preserveAspectRatio="none"><path d="M0 260 160 180 300 230 470 120 560 160 700 70 820 150 960 110 1100 190 1250 130 1440 210V400H0Z"/><path class="nieve" d="M700 70 660 110 690 102 720 118 745 100ZM470 120 445 140 470 136 492 146Z"/></svg>
<svg aria-hidden="true" class="fondo-monte cerca absolute inset-x-0 bottom-0 h-[30vh] w-full" viewBox="0 0 1440 300" preserveAspectRatio="none"><path d="M0 200 140 150 260 190 420 110 560 180 720 130 880 200 1040 140 1200 190 1320 150 1440 180V300H0Z"/></svg>`

const SOL =
  '<circle cx="12" cy="12" r="4.5" fill="currentColor"/><path stroke-linecap="round" d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>'
const LUNA = '<path fill="currentColor" d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>'

export function montarPagina() {
  const fondo = document.createElement('div')
  fondo.className = 'fondo fixed inset-0 -z-10 overflow-hidden print:hidden'
  fondo.setAttribute('aria-hidden', 'true')
  fondo.innerHTML = MONTES
  document.body.prepend(fondo)

  // botón de tema junto a los enlaces de arriba
  const nav = document.querySelector('header nav')
  if (nav) {
    const b = document.createElement('button')
    b.type = 'button'
    b.className = 'boton grid size-10 place-items-center rounded-full border border-surco'
    const pintar = () => {
      const o = oscuroAhora()
      b.setAttribute('aria-label', `Cambiar a tema ${o ? 'claro' : 'oscuro'}`)
      b.title = b.getAttribute('aria-label') ?? ''
      b.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24" class="size-5" fill="none" stroke="currentColor" stroke-width="2">${o ? SOL : LUNA}</svg>`
    }
    b.addEventListener('click', () => {
      aplicarTema(oscuroAhora() ? 'claro' : 'oscuro')
      pintar()
      dispatchEvent(new Event('tema'))
    })
    pintar()
    nav.append(b)
  }

  volverSinPerder()
}

/** «Volver a la página»: si vienes de la portada, regresa a ella tal como la dejaste (pueblo, día y altura). */
export function volverSinPerder() {
  document.addEventListener('click', (e) => {
    const a = (e.target as Element | null)?.closest?.('a[href="/"], a[href^="/?"]')
    if (!a || !document.referrer.startsWith(location.origin) || history.length < 2) return
    e.preventDefault()
    history.back()
  })
}
