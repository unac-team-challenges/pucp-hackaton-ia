import { signal } from '@preact/signals'
import { guardar, leerGuardado } from '../lib/guardado'

export type Tema = 'sistema' | 'claro' | 'oscuro'
const ORDEN: Tema[] = ['sistema', 'claro', 'oscuro']
const NOMBRE: Record<Tema, string> = { sistema: 'Tema: del teléfono', claro: 'Tema: claro', oscuro: 'Tema: oscuro' }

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

export function BotonTema() {
  const siguiente = ORDEN[(ORDEN.indexOf(tema.value) + 1) % ORDEN.length] as Tema
  return (
    <button
      type="button"
      onClick={() => aplicarTema(siguiente)}
      class="boton min-h-12 rounded-md border border-surco px-2 text-sm sm:px-3"
      aria-label={`${NOMBRE[tema.value]}. Cambiar a ${NOMBRE[siguiente].replace('Tema: ', '')}`}
    >
      <svg aria-hidden="true" viewBox="0 0 24 24" class="size-6">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2" />
        {tema.value !== 'claro' && (
          <path
            d={tema.value === 'oscuro' ? 'M12 3a9 9 0 0 1 0 18a9 9 0 0 1 0-18z' : 'M12 3a9 9 0 0 1 0 18z'}
            fill="currentColor"
          />
        )}
      </svg>
    </button>
  )
}
