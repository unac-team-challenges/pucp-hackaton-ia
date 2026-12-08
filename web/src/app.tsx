import { signal } from '@preact/signals'
import { useEffect } from 'preact/hooks'
import { Acciones } from './componentes/Acciones'
import { Ciencia } from './componentes/Ciencia'
import { Cinta } from './componentes/Cinta'
import { Dias } from './componentes/Dias'
import { abrirGuia, Guia } from './componentes/Guia'
import { Previa } from './componentes/Previa'
import { Tablero } from './componentes/Tablero'
import { BotonTema } from './componentes/Tema'
import { Veredicto } from './componentes/Veredicto'
import { cargar, diaDe, estado, horaLima, type Pronostico, proximaCorrida } from './lib/contrato'

// Estado global mínimo (04_stack: solo pueblo y día; sin router). El pueblo viaja en ?pueblo=carhuaz para compartir.
export const pronostico = signal<Pronostico | null>(null)
export const error = signal<string | null>(null)
export const pueblo = signal('huaraz')
export const fecha = signal('') // '' = hoy (o el siguiente publicado)
export const verMapa = signal(false) // grilla.json pesa ~800 KB comprimido: solo si lo piden
// El código del mapa tampoco viaja en la portada: se baja al pedirlo (presupuesto de 30 KB, 10_stack/04 §4).
const MapaDiferido = signal<typeof import('./componentes/Mapa').Mapa | null>(null)
const sinMapa = signal(false) // el código del mapa no se pudo bajar (sin señal y nunca abierto antes)
function abrirMapa() {
  verMapa.value = true
  sinMapa.value = false
  import('./componentes/Mapa').then(
    (m) => (MapaDiferido.value = m.Mapa),
    () => {
      verMapa.value = false
      sinMapa.value = true
    },
  )
}

/** Cambio de día o de pueblo con un fundido corto (View Transitions); sin soporte o con movimiento reducido, directo. */
function conTransicion(cambio: () => void) {
  if (!('startViewTransition' in document) || matchMedia('(prefers-reduced-motion: reduce)').matches) return cambio()
  document.startViewTransition(async () => {
    cambio()
    await new Promise((r) => setTimeout(r)) // Preact pinta el cambio de la señal en la siguiente vuelta
  })
}
const elegirFecha = (f: string) => conTransicion(() => (fecha.value = f))

function elegirPueblo(id: string) {
  conTransicion(() => {
    pueblo.value = id
    fecha.value = ''
  })
  const u = new URL(location.href)
  u.searchParams.set('pueblo', id)
  history.replaceState(null, '', u)
}

const PIE = [
  [
    '/como-funciona.html',
    'Cómo funciona',
    'En 5 pasos: del pronóstico global de 27 km a tu celda de 3 km, y cómo se comparó con 5 estaciones.',
  ],
  [
    '/terminos.html',
    'Términos de uso',
    'Para qué sirve y para qué no: es experimental y no reemplaza los avisos del SENAMHI.',
  ],
  [
    '/estado.html',
    'Estado del sistema',
    'Última corrida, horas que salen de lo que el modelo conoce y las huellas SHA-256 de los pesos.',
  ],
] as const

export function App({ ahora = new Date() }: { ahora?: Date }) {
  useEffect(() => {
    const id = new URLSearchParams(location.search).get('pueblo')
    if (id) pueblo.value = id
    cargar().then(
      (p) => {
        // ?pueblo= desconocido: se ignora para que la URL no diga un pueblo y la página muestre otro
        if (!Object.values(p.pueblos).some((x) => x.id === pueblo.value)) pueblo.value = 'huaraz'
        pronostico.value = p
      },
      (e: Error) => {
        error.value = e.message
      },
    )
  }, [])

  const p = pronostico.value
  if (error.value)
    return (
      <main class="p-4">
        <p role="alert">{error.value}</p>
      </main>
    )
  if (!p)
    return (
      <main class="p-4" aria-busy="true">
        Cargando el pronóstico…
      </main>
    )

  const pueblos = Object.values(p.pueblos)
  const pb = pueblos.find((x) => x.id === pueblo.value) ?? pueblos[0]
  const e = estado(p, ahora)
  const hoy = pb ? diaDe(pb, ahora) : null
  const dia = pb?.dias.find((d) => d.fecha === fecha.value) ?? hoy
  return (
    <main class="mx-auto max-w-5xl p-4">
      <header class="flex flex-wrap items-center justify-between gap-2">
        <h1 class="flex items-center gap-2 text-lg font-bold sm:text-xl">
          <img src="/icono.svg" alt="" width="32" height="32" class="h-8 w-8" />
          ¿A qué hora fumigo hoy?
        </h1>
        <div class="flex flex-wrap gap-1.5 sm:gap-2">
          <button
            type="button"
            class="boton min-h-12 rounded-md border border-surco px-2 text-sm sm:px-3"
            onClick={abrirGuia}
          >
            ¿Cómo se lee?
          </button>
          <a
            href="/manual.html"
            class="boton min-h-12 rounded-md border border-surco px-2 text-sm leading-[3rem] sm:px-3"
          >
            Manual
          </a>
          <BotonTema />
        </div>
      </header>
      <Guia />
      <div class="lg:grid lg:grid-cols-2 lg:gap-8">
        <div>
          <label class="mt-4 flex items-center gap-2">
            Pueblo
            <select
              class="min-h-12 flex-1 rounded-md border border-surco bg-suelo px-2"
              value={pb?.id}
              onChange={(ev) => elegirPueblo((ev.target as HTMLSelectElement).value)}
            >
              {pueblos.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.nombre}
                </option>
              ))}
            </select>
          </label>
          {pb && pb.dias.length > 0 && <Dias dias={pb.dias} elegido={dia?.fecha ?? ''} elegir={elegirFecha} />}
          {e.frescura === 'muy_viejo' ? (
            <p class="mt-4 text-xl font-bold text-no" role="alert">
              El pronóstico tiene {e.horas} h: no lo uses para decidir hoy.
            </p>
          ) : dia && pb ? (
            <Veredicto dia={dia} pueblo={pb} hoy={horaLima(ahora).fecha} elegir={elegirFecha} />
          ) : (
            <p class="mt-4 text-xl">Todavía no hay pronóstico para este pueblo.</p>
          )}
          {e.frescura === 'viejo' && <p class="mt-2 text-cuidado">Ojo: este pronóstico es de hace {e.horas} h.</p>}
          {e.fueraRango && (
            <p class="mt-2 text-cuidado">Hoy el clima sale de lo que el modelo conoce: tómalo con más cuidado.</p>
          )}
        </div>
        {e.frescura !== 'muy_viejo' && dia && (
          <div>
            <Cinta dia={dia} />
            {pb &&
              (verMapa.value ? (
                MapaDiferido.value ? (
                  <MapaDiferido.value pueblo={pb} pueblos={pueblos} fecha={dia.fecha} elegir={elegirPueblo} />
                ) : (
                  <p class="mt-4" aria-busy="true">
                    Cargando el mapa…
                  </p>
                )
              ) : (
                <>
                  <button
                    type="button"
                    class="boton mt-4 min-h-12 rounded-md border border-surco px-3"
                    onClick={abrirMapa}
                  >
                    Ver el mapa y el viento
                  </button>
                  <p role="status" class="mt-1 text-sm text-tinta-2">
                    {sinMapa.value && 'Sin señal: no se pudo abrir el mapa. Prueba otra vez.'}
                  </p>
                </>
              ))}
          </div>
        )}
      </div>
      {e.frescura !== 'muy_viejo' && dia && pb && <Acciones pueblo={pb} dia={dia} ahora={ahora} />}
      <Ciencia p={p} />
      <Tablero p={p} />
      <footer class="revelar mt-10 border-t border-surco pt-3 text-sm text-tinta-2">
        <p>
          Actualizado hace {e.horas} h. El siguiente llega hacia las {proximaCorrida(ahora)}:00.
        </p>
        <p>{p.atribucion}</p>
        <p class="mt-2">
          {PIE.map(([href, nombre, resumen], i) => (
            <span key={href}>
              {i > 0 && ' · '}
              <Previa
                id={`previa-${i}`}
                lado={i === 0 ? 'inicio' : i === PIE.length - 1 ? 'fin' : 'centro'}
                tarjeta={resumen}
              >
                <a class="underline" href={href} aria-describedby={`previa-${i}`}>
                  {nombre}
                </a>
              </Previa>
            </span>
          ))}
        </p>
      </footer>
    </main>
  )
}
