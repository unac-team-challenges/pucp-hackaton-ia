import { signal } from '@preact/signals'
import { guardar, leerGuardado } from '../lib/guardado'

export type Tema = 'sistema' | 'claro' | 'oscuro'

const leer = (): Tema => {
  const t = leerGuardado('tema')
  return t === 'claro' || t === 'oscuro' ? t : 'sistema'
}
export const tema = signal<Tema>(leer())

/** Esquema del teléfono: con el tema «sistema», los lienzos se redibujan cuando cambia (por ejemplo, al anochecer). */
const oscuroMq = typeof matchMedia === 'undefined' ? null : matchMedia('(prefers-color-scheme: dark)')
export const sistemaOscuro = signal(!!oscuroMq?.matches)
oscuroMq?.addEventListener('change', (e) => {
  sistemaOscuro.value = e.matches
})

/** light-dark() sigue a color-scheme: basta con fijarlo en <html> (el script de index.html lo hace antes de pintar). */
export function aplicarTema(t: Tema) {
  tema.value = t
  if (t === 'sistema') {
    guardar('tema', null)
    delete document.documentElement.dataset.tema
  } else {
    guardar('tema', t)
    document.documentElement.dataset.tema = t
  }
}

/** Lo que se ve ahora: el elegido a mano o, si no hay, el del teléfono. */
export const oscuroAhora = () => (tema.value === 'sistema' ? sistemaOscuro.value : tema.value === 'oscuro')

/** Dos estados, claro y oscuro: el primer toque cambia al contrario de lo que se ve (con el tema del teléfono de base). */
export function BotonTema() {
  const oscuro = oscuroAhora()
  return (
    <button
      type="button"
      onClick={() => aplicarTema(oscuro ? 'claro' : 'oscuro')}
      class="boton grid size-12 place-items-center rounded-full border border-surco"
      aria-label={`Cambiar a tema ${oscuro ? 'claro' : 'oscuro'}`}
      title={`Cambiar a tema ${oscuro ? 'claro' : 'oscuro'}`}
    >
      <svg aria-hidden="true" viewBox="0 0 24 24" class="size-6" fill="none" stroke="currentColor" stroke-width="2">
        {oscuro ? (
          // sol: al tocar, vuelve el día
          <>
            <circle cx="12" cy="12" r="4.5" fill="currentColor" />
            <path
              stroke-linecap="round"
              d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"
            />
          </>
        ) : (
          // luna: al tocar, se hace de noche
          <path fill="currentColor" d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />
        )}
      </svg>
    </button>
  )
}
