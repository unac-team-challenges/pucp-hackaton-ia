import { signal } from '@preact/signals'
import { useEffect, useState } from 'preact/hooks'
import { Acciones } from './componentes/Acciones'
import { Asistente } from './componentes/Asistente'
import { Avisos } from './componentes/Avisos'
import { SelloAyer } from './componentes/Ayer'
import { Fondo, Indice } from './componentes/Capas'
import { Chacra } from './componentes/Chacra'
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
import { Grupo, Mas } from './componentes/Mas'
import { Preguntas } from './componentes/Preguntas'
import { Previa } from './componentes/Previa'
import { abrirRecorrido, Recorrido } from './componentes/Recorrido'
import { BotonTema } from './componentes/Tema'
import { Tendencia } from './componentes/Tendencia'
import { Confianza, Veredicto } from './componentes/Veredicto'
import { cargarAyer } from './lib/ayer'
import { cielo } from './lib/cielo'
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
  sessionStorage.setItem('mapa', '1')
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
// la hora elegida se conserva al cambiar de día o de pueblo: comparar las 10 de hoy con las 10 de mañana
const elegirFecha = (f: string) =>
  conTransicion(() => {
    fecha.value = f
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
  })
  const u = new URL(location.href)
  u.searchParams.set('pueblo', id)
  history.replaceState(null, '', u)
}

/**
 * Vuelve a la altura guardada. La página crece mientras llegan el mapa y las tablas: se reaplica cada vez que cambia
 * de alto, durante 4 s o hasta que la persona mueva la página por su cuenta.
 */
function volverA(y: number) {
  if (!y) return
  const fin = Date.now() + 4000
  const ir = () => scrollTo(0, y)
  const ro = new ResizeObserver(() => (Date.now() < fin ? ir() : ro.disconnect()))
  const soltar = () => ro.disconnect()
  for (const ev of ['wheel', 'touchstart', 'keydown', 'pointerdown'])
    addEventListener(ev, soltar, { once: true, passive: true })
  ro.observe(document.body)
  requestAnimationFrame(ir)
}

const PIE = [
  ['/manual.html', 'Manual de uso', 'Paso a paso con capturas de pantalla, también en PDF para imprimir.'],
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
  // al volver de otra página (términos, API, manual…) la portada queda donde la dejaste, no arriba del todo
  useEffect(() => {
    history.scrollRestoration = 'manual'
    const guardar = () => sessionStorage.setItem('scroll', String(Math.round(scrollY)))
    addEventListener('pagehide', guardar)
    return () => removeEventListener('pagehide', guardar)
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
        if (sessionStorage.getItem('mapa')) abrirMapa()
        volverA(Number(sessionStorage.getItem('scroll')))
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
    const raiz = document.documentElement.style
    raiz.setProperty('--tono', hx ? TONO[hx.c] : 'var(--hielo)')
    const [a, b] = cielo(hora + 0.5)
    raiz.setProperty('--fondo-a', a)
    raiz.setProperty('--fondo-b', b)
  }, [hx?.c, hora])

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
    <main class="mx-auto max-w-6xl px-4 pb-[calc(9rem+env(safe-area-inset-bottom))] sm:pb-16">
      <Fondo hora={hora} x={hx} />
      <header class="flex items-center justify-between gap-3 py-3">
        <h1 class="flex items-center gap-3 text-xl font-bold tracking-tight sm:text-2xl">
          <img src="/icono.svg?v=2" alt="" width="40" height="40" class="size-10 drop-shadow-md" />
          ¿A qué hora fumigo hoy?
        </h1>
        <nav aria-label="Ayuda" class="flex items-center gap-2">
          <button
            type="button"
            class="boton min-h-11 min-w-11 rounded-full border border-surco bg-suelo px-3.5 text-sm font-bold"
            onClick={abrirRecorrido}
          >
            <span class="hidden sm:inline">Guía rápida</span>
            <span class="sm:hidden" aria-hidden="true">
              ?
            </span>
            <span class="sr-only sm:hidden">Guía rápida</span>
          </button>
          <BotonTema />
        </nav>
      </header>
      <Indice />
      <Recorrido />
      {pb && <Asistente ctx={{ p, pueblo: pb.id, fecha: dia?.fecha ?? '', hoy: l.fecha }} />}
      <div data-guia="pueblo" class="mb-4 flex flex-wrap items-center gap-3">
        <label class="flex min-w-[min(100%,18rem)] flex-1 items-center gap-3 font-bold sm:flex-none">
          Pueblo
          <select
            aria-label="Pueblo"
            class="min-h-11 flex-1 rounded-full border border-surco bg-suelo px-4 font-bold"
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
        <div id="t-hoy" class="ancla">
          <Cielo dia={dia} hora={hora} elegir={(h) => (horaSel.value = h)} ahora={ahoraH}>
            <Avisos e={e}>
              <Veredicto dia={dia} pueblo={pb} hoy={l.fecha} elegir={elegirFecha} ahora={ahora} />
            </Avisos>
          </Cielo>
        </div>
      ) : (
        <p class="mt-4 text-xl">Todavía no hay pronóstico para este pueblo.</p>
      )}
      {vivo && hx && (
        <div class="relative z-10 -mt-6 mx-1 rounded-3xl border border-surco bg-suelo/95 p-5 shadow-[0_18px_40px_-24px_rgb(0_0_0/0.5)] backdrop-blur sm:mx-6">
          <DetalleHora x={hx} />
        </div>
      )}
      {vivo && pb && (
        <div class="capa mt-10">
          <Consejos dias={pb.dias} fecha={dia.fecha} hoy={l.fecha} />
        </div>
      )}
      {vivo && pb && (
        // la segunda pieza de la decisión: las 12 horas a todo el ancho, con la confianza justo debajo, que habla de ellas
        <div class="capa mt-6 grid grid-cols-1 gap-8">
          <Cinta dia={dia} hora={hora} elegir={(h) => (horaSel.value = h)} />
          <div class="grid grid-cols-1 gap-3 border-surco border-t pt-6">
            <Confianza pueblo={pb} />
            <SelloAyer />
          </div>
        </div>
      )}
      {vivo && pb && (
        <div class="capa mt-6">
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
        <div class="capa mt-6">
          <Chacra pueblos={pueblos} abrirMapa={abrirMapa} />
        </div>
      )}
      {vivo && pb && (
        <div class="capa mt-6">
          <Acciones pueblo={pb} dia={dia} ahora={ahora} />
        </div>
      )}
      <Mas>
        <Grupo titulo="Tu zona y los 10 pueblos" resumen="El mapa de la región y la tabla para comparar pueblos.">
          {vivo && pb && (
            <section data-guia="mapa" aria-labelledby="t-zona">
              <h2 id="t-zona" class="titulo-seccion">
                Tu zona en el mapa
              </h2>
              <p class="mt-1 max-w-[60ch] text-tinta-2">
                Dónde se puede fumigar en toda la región, hora por hora, en cuadros de 3 km. También en relieve 3D y
                sobre el mapa real.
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
                    class="boton mt-5 min-h-12 rounded-full bg-tinta px-6 font-bold text-suelo"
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
          <div data-guia="comparar">
            <Comparar p={p} fecha={dia?.fecha ?? ''} elegir={elegirPueblo} />
          </div>
        </Grupo>
        <Grupo titulo="Por qué confiar" resumen="Cómo lo sabemos, lo que dicen las guías y las fuentes.">
          <Ciencia p={p} />
          <div data-guia="importa">
            <Importa />
          </div>
          <div data-guia="comparativa">
            <Comparativa p={p} />
          </div>
          <div data-guia="fuentes">
            <Fuentes />
          </div>
        </Grupo>
        <Grupo titulo="Dudas y datos abiertos" resumen="Preguntas frecuentes, avisos oficiales y datos para conectar.">
          <div data-guia="preguntas">
            <Preguntas p={p} />
          </div>
          <div data-guia="conecta">
            <Conecta />
          </div>
        </Grupo>
      </Mas>
      <footer class="capa mt-6 text-sm text-tinta-2">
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
                <a class="inline-flex min-h-11 items-center underline" href={href} aria-describedby={`previa-${i}`}>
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
