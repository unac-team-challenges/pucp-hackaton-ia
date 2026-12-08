import { signal } from '@preact/signals'
import { useEffect, useState } from 'preact/hooks'
import { Acciones } from './componentes/Acciones'
import { Asistente } from './componentes/Asistente'
import { Avisos } from './componentes/Avisos'
import { SelloAyer } from './componentes/Ayer'
import { Cielo } from './componentes/Cielo'
import { Ciencia } from './componentes/Ciencia'
import { Cinta, DetalleHora } from './componentes/Cinta'
import { Comparar } from './componentes/Comparar'
import { Comparativa } from './componentes/Comparativa'
import { Conecta } from './componentes/Conecta'
import { Consejos } from './componentes/Consejos'
import { Dias } from './componentes/Dias'
import { Fuentes } from './componentes/Fuentes'
import { Importa } from './componentes/Importa'
import { Preguntas } from './componentes/Preguntas'
import { Previa } from './componentes/Previa'
import { abrirRecorrido, Recorrido } from './componentes/Recorrido'
import { BotonTema } from './componentes/Tema'
import { Tendencia } from './componentes/Tendencia'
import { Confianza, Veredicto } from './componentes/Veredicto'
import { cargarAyer } from './lib/ayer'
import { cargar, type Dia, diaDe, estado, horaLima, type Pronostico, proximaCorrida } from './lib/contrato'

// Estado global mínimo (04_stack: solo pueblo y día; sin router). El pueblo viaja en ?pueblo=carhuaz para compartir.
export const pronostico = signal<Pronostico | null>(null)
export const error = signal<string | null>(null)
export const pueblo = signal('huaraz')
export const fecha = signal('') // '' = hoy (o el siguiente publicado)
export const horaSel = signal<number | null>(null) // hora elegida en el arco o en la cinta; null = la de por defecto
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
const elegirFecha = (f: string) =>
  conTransicion(() => {
    fecha.value = f
    horaSel.value = null
  })

/** Hora que se muestra al abrir: la de ahora si el día es hoy y es de día; si no, el inicio de la ventana; si no, 6. */
function horaInicial(dia: Dia, ahora: Date) {
  const l = horaLima(ahora)
  if (dia.fecha === l.fecha && l.h >= 6 && l.h <= 17) return l.h
  return dia.ventana?.[0] ?? 6
}

function elegirPueblo(id: string) {
  conTransicion(() => {
    pueblo.value = id
    fecha.value = ''
    horaSel.value = null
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

const TONO = ['var(--fumiga)', 'var(--cuidado)', 'var(--no)'] as const

export function App({ ahora: fija }: { ahora?: Date }) {
  // la cuenta atrás y la raya de «ahora» avanzan solas, sin esperar a que se toque algo
  const [reloj, tic] = useState(() => new Date())
  useEffect(() => {
    if (fija) return
    const id = setInterval(() => tic(new Date()), 60_000)
    return () => clearInterval(id)
  }, [fija])
  const ahora = fija ?? reloj
  // el informe en PDF lleva abiertas las tablas y las preguntas
  useEffect(() => {
    const cerradas: HTMLDetailsElement[] = []
    const abrir = () => {
      for (const d of document.querySelectorAll('details:not([open])')) {
        ;(d as HTMLDetailsElement).open = true
        cerradas.push(d as HTMLDetailsElement)
      }
    }
    const cerrar = () => {
      for (const d of cerradas.splice(0)) d.open = false
    }
    addEventListener('beforeprint', abrir)
    addEventListener('afterprint', cerrar)
    return () => {
      removeEventListener('beforeprint', abrir)
      removeEventListener('afterprint', cerrar)
    }
  }, [])
  useEffect(() => {
    const id = new URLSearchParams(location.search).get('pueblo')
    if (id) pueblo.value = id
    cargarAyer() // aparte: si no está (404) o no hubo METAR, el sello no se muestra
    cargar()
      .then((p) => {
        // ?pueblo= desconocido: se ignora para que la URL no diga un pueblo y la página muestre otro
        if (!Object.values(p.pueblos).some((x) => x.id === pueblo.value)) pueblo.value = 'huaraz'
        pronostico.value = p
      })
      .catch((e: Error) => {
        error.value = e.message
      })
      .finally(() => {
        document.documentElement.dataset.listo = '' // se va la pantalla de carga, pase lo que pase
      })
  }, [])

  const p = pronostico.value
  const pueblos = p ? Object.values(p.pueblos) : []
  const pb = pueblos.find((x) => x.id === pueblo.value) ?? pueblos[0]
  const hoy = pb ? diaDe(pb, ahora) : null
  const dia = pb?.dias.find((d) => d.fecha === fecha.value) ?? hoy
  const hora = dia ? (horaSel.value ?? horaInicial(dia, ahora)) : 6
  const hx = dia?.horas.find((x) => x.h === hora)
  // el fondo de la página toma el color de la hora elegida
  useEffect(() => {
    document.documentElement.style.setProperty('--tono', hx ? TONO[hx.c] : 'var(--hielo)')
  }, [hx?.c])

  if (error.value)
    return (
      <main class="p-4">
        <p role="alert">{error.value}</p>
      </main>
    )
  if (!p)
    return (
      <main class="p-4" aria-busy="true">
        <span class="sr-only">Cargando el pronóstico…</span>
      </main>
    )

  const e = estado(p, ahora)
  const l = horaLima(ahora)
  const ahoraH = dia && dia.fecha === l.fecha ? l.h + ahora.getUTCMinutes() / 60 : null
  const vivo = e.frescura !== 'muy_viejo' && dia
  return (
    <main class="mx-auto max-w-6xl px-4 pb-16">
      <header class="flex items-center justify-between gap-3 py-4">
        <h1 class="flex items-center gap-3 text-xl font-bold tracking-tight sm:text-2xl">
          <img src="/icono.svg" alt="" width="44" height="44" class="size-11 drop-shadow-md" />
          ¿A qué hora fumigo hoy?
        </h1>
        <nav aria-label="Ayuda" class="flex items-center gap-2">
          <button
            type="button"
            class="boton min-h-12 rounded-full border border-surco bg-suelo px-4 font-bold"
            onClick={abrirRecorrido}
          >
            <span class="hidden sm:inline">Guía rápida</span>
            <span class="sm:hidden" aria-hidden="true">
              ?
            </span>
            <span class="sr-only sm:hidden">Guía rápida</span>
          </button>
          <a
            href="/manual.html"
            class="boton hidden min-h-12 rounded-full border border-surco bg-suelo px-4 leading-[3rem] sm:inline-block"
          >
            Manual
          </a>
          <BotonTema />
        </nav>
      </header>
      <Recorrido />
      {pb && <Asistente ctx={{ p, pueblo: pb.id, fecha: dia?.fecha ?? '', hoy: l.fecha }} />}
      <div data-guia="pueblo" class="mb-4 flex flex-wrap items-center gap-3">
        <label class="flex min-w-[min(100%,18rem)] flex-1 items-center gap-3 font-bold sm:flex-none">
          Pueblo
          <select
            aria-label="Pueblo"
            class="min-h-12 flex-1 rounded-full border border-surco bg-suelo px-4 font-bold"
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
        {pb && pb.dias.length > 0 && (
          <div class="min-w-[min(100%,22rem)] flex-1">
            <Dias dias={pb.dias} elegido={dia?.fecha ?? ''} elegir={elegirFecha} />
          </div>
        )}
      </div>
      {dia && pb ? (
        <Cielo dia={dia} hora={hora} elegir={(h) => (horaSel.value = h)} ahora={ahoraH}>
          <Avisos e={e}>
            <Veredicto dia={dia} pueblo={pb} hoy={l.fecha} elegir={elegirFecha} ahora={ahora} />
          </Avisos>
        </Cielo>
      ) : (
        <p class="mt-4 text-xl">Todavía no hay pronóstico para este pueblo.</p>
      )}
      {vivo && hx && (
        <div class="relative z-10 -mt-6 mx-1 rounded-3xl border border-surco bg-suelo/95 p-5 shadow-[0_18px_40px_-24px_rgb(0_0_0/0.5)] backdrop-blur sm:mx-6">
          <DetalleHora x={hx} />
        </div>
      )}
      {vivo && pb && (
        <div class="mt-12">
          <Consejos dias={pb.dias} fecha={dia.fecha} hoy={l.fecha} />
        </div>
      )}
      {vivo && pb && (
        <div class="mt-12 grid gap-12 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-16">
          <div class="revelar">
            <Cinta dia={dia} hora={hora} elegir={(h) => (horaSel.value = h)} />
          </div>
          <div class="grid content-start gap-10">
            <div>
              <Confianza pueblo={pb} />
              <SelloAyer />
            </div>
            <Acciones pueblo={pb} dia={dia} ahora={ahora} />
          </div>
        </div>
      )}
      {vivo && pb && (
        <div class="mt-16">
          <Tendencia
            dias={pb.dias}
            fecha={dia.fecha}
            hora={hora}
            elegir={(f, h) => {
              if (f === dia.fecha) {
                horaSel.value = h
                return
              }
              conTransicion(() => {
                fecha.value = f
                horaSel.value = h
              })
            }}
          />
        </div>
      )}
      {vivo && pb && (
        <section
          data-guia="mapa"
          aria-labelledby="t-zona"
          class="revelar mt-16 rounded-[2rem] border border-surco bg-suelo-2 p-5 sm:p-8"
        >
          <h2 id="t-zona" class="text-2xl font-bold tracking-tight">
            Tu zona en el mapa
          </h2>
          <p class="mt-1 max-w-[60ch] text-tinta-2">
            Dónde se puede fumigar en toda la región, hora por hora, en cuadros de 3 km. También en relieve 3D y sobre
            el mapa real.
          </p>
          {verMapa.value ? (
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
                class="boton mt-5 min-h-14 rounded-full bg-tinta px-7 text-lg font-bold text-suelo"
                onClick={abrirMapa}
              >
                Ver el mapa y el viento
              </button>
              <p role="status" class="mt-1 text-sm text-tinta-2">
                {sinMapa.value && 'Sin señal: no se pudo abrir el mapa. Prueba otra vez.'}
              </p>
            </>
          )}
        </section>
      )}
      <div data-guia="comparar" class="mt-16">
        <Comparar p={p} fecha={dia?.fecha ?? ''} elegir={elegirPueblo} />
      </div>
      <div class="mt-16">
        <Ciencia p={p} />
      </div>
      <div data-guia="importa" class="mt-16">
        <Importa />
      </div>
      <div data-guia="comparativa" class="mt-16">
        <Comparativa p={p} />
      </div>
      <div data-guia="preguntas" class="mt-16">
        <Preguntas p={p} />
      </div>
      <div data-guia="conecta" class="mt-16">
        <Conecta />
      </div>
      <div data-guia="fuentes" class="mt-16">
        <Fuentes />
      </div>
      <footer class="revelar mt-16 border-t border-surco pt-4 text-sm text-tinta-2">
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
