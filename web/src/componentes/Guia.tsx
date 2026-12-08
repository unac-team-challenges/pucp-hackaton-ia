import { signal } from '@preact/signals'
import { guardar, leerGuardado } from '../lib/guardado'

const PASOS = [
  ['Elige tu pueblo', 'Arriba eliges el pueblo y el día. El pronóstico es para la zona del pueblo (celda de 3 km).'],
  [
    'Lee la cinta',
    '✔ verde: fumiga. ! ámbar: con cuidado. ✕ rojo: no fumigues; el producto se pierde con el viento o el aire seco.',
  ],
  [
    'Cuánto confiar',
    'Las 10 marcas: en la prueba, de cada 10 horas, cuántas acertó nuestro modelo y cuántas el pronóstico global. Es experimental: mira también el cielo.',
  ],
] as const

const CLAVE = 'guia-vista'
export const guiaAbierta = signal(!leerGuardado(CLAVE))
const paso = signal(0)

export function abrirGuia() {
  paso.value = 0
  guiaAbierta.value = true
}

export function Guia() {
  if (!guiaAbierta.value) return null
  const [titulo, texto] = PASOS[paso.value] ?? PASOS[0]
  const ultimo = paso.value === PASOS.length - 1
  const cerrar = () => {
    guardar(CLAVE, '1')
    guiaAbierta.value = false
  }
  return (
    <div role="dialog" aria-labelledby="t-guia" class="mt-4 rounded-lg border-2 border-hielo p-4">
      <p class="text-sm text-tinta-2">
        Paso {paso.value + 1} de {PASOS.length}
      </p>
      <h2 id="t-guia" class="text-lg font-bold">
        {titulo}
      </h2>
      <p class="mt-1">{texto}</p>
      <div class="mt-3 flex gap-2">
        <button
          type="button"
          class="min-h-12 rounded-md bg-tinta px-4 text-suelo"
          onClick={() => (ultimo ? cerrar() : paso.value++)}
        >
          {ultimo ? 'Entendido' : 'Siguiente'}
        </button>
        {!ultimo && (
          <button type="button" class="min-h-12 px-3 underline" onClick={cerrar}>
            Saltar
          </button>
        )}
      </div>
    </div>
  )
}
