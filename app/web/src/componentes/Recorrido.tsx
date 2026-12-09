import { signal } from '@preact/signals'
import { useEffect, useRef, useState } from 'preact/hooks'
import { guardar, leerGuardado } from '../lib/guardado'
import { abrirAncestros } from './Capas'

/**
 * Tres cosas bastan para leer la página: la respuesta, la cinta con el viento y cuánto confiar. Lo demás se descubre
 * donde está (el asistente y el manual responden el resto), no en una gira de 15 paradas.
 */
const PASOS = [
  [
    'respuesta',
    'La respuesta de hoy',
    'Arriba está la hora para fumigar. El sol recorre el arco: tramo azul, fumiga; dorado, con cuidado; oscuro rayado, no. Toca el arco para ver cada hora.',
  ],
  [
    'cinta',
    'Hora por hora, y el viento',
    'Cada casilla es una hora: ✔ fumiga, ! con cuidado, ✕ no. Las flechas de abajo muestran hacia dónde lleva el viento lo que aplicas: cuida casas, agua y otras chacras.',
  ],
  [
    'confianza',
    'Cuánto confiar',
    'Es experimental: de cada 10 horas de la prueba, cuántas acertamos y cuántas el pronóstico global. Mira también el cielo. ¿Dudas? Toca «Pregúntale».',
  ],
] as const

export const recorridoAbierto = signal(false) // nunca se abre solo: la primera visita solo recibe una invitación
export const invitar = signal(!leerGuardado('guia-vista'))
let origen: Element | null = null

export function abrirRecorrido() {
  origen = document.activeElement
  recorridoAbierto.value = true
}

const objetivo = (id: string) => document.querySelector(`[data-guia="${id}"]`)
const reducido = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const EN = 'top 350ms, left 350ms, width 350ms, height 350ms'

export function Recorrido() {
  if (recorridoAbierto.value) return <Paseo />
  return invitar.value ? <Invitacion /> : null
}

/** Primera visita: una franja que se puede ignorar, no un diálogo que tapa la respuesta. */
function Invitacion() {
  const ahoraNo = () => {
    guardar('guia-vista', '1')
    invitar.value = false
  }
  return (
    <aside
      aria-label="Guía para la primera visita"
      class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-surco bg-suelo/80 px-4 py-2 backdrop-blur-sm"
    >
      <p class="min-w-[min(100%,16rem)] flex-1">
        <b>¿Primera vez?</b> Aprende a leer la respuesta en 3 pasos, en menos de un minuto.
      </p>
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="boton min-h-11 rounded-full bg-tinta px-5 font-bold text-suelo"
          onClick={abrirRecorrido}
        >
          Ver los 3 pasos
        </button>
        <button type="button" class="boton min-h-11 rounded-full px-3 underline" onClick={ahoraNo}>
          Ahora no
        </button>
      </div>
    </aside>
  )
}

function Paseo() {
  const pasos = PASOS.filter(([id]) => objetivo(id)) // los que no están en pantalla se saltan
  const [i, setI] = useState(0)
  // el primer render ocurre antes de que la página pinte los objetivos: se vuelve a mirar ya montado
  const [, montado] = useState(false)
  useEffect(() => montado(true), [])
  const [r, setR] = useState<DOMRect | null>(null)
  const tarjeta = useRef<HTMLDivElement>(null)
  const siguiente = useRef<HTMLButtonElement>(null)
  const paso = pasos[Math.min(i, pasos.length - 1)]
  const ultimo = i >= pasos.length - 1
  const movil = innerWidth < 640

  const cerrar = () => {
    guardar('guia-vista', '1')
    invitar.value = false
    recorridoAbierto.value = false
    if (origen instanceof HTMLElement) origen.focus()
  }
  const ir = (d: number) => setI((n) => Math.max(0, Math.min(pasos.length - 1, n + d)))

  // pasos y cerrar cambian en cada render: el manejador lee siempre la última versión
  const alTeclado = useRef((_: KeyboardEvent) => {})
  alTeclado.current = (e) => {
    if (e.key === 'Escape') cerrar()
    else if (e.key === 'ArrowRight') ir(1)
    else if (e.key === 'ArrowLeft') ir(-1)
    else if (e.key === 'Tab' && tarjeta.current) {
      const f = [...tarjeta.current.querySelectorAll<HTMLElement>('button')]
      const primero = f[0]
      const fin = f[f.length - 1]
      if (e.shiftKey && document.activeElement === primero) fin?.focus()
      else if (!e.shiftKey && document.activeElement === fin) primero?.focus()
      else if (!tarjeta.current.contains(document.activeElement)) primero?.focus()
      else return
      e.preventDefault()
    }
  }
  useEffect(() => {
    const f = (e: KeyboardEvent) => alTeclado.current(e)
    document.addEventListener('keydown', f)
    return () => document.removeEventListener('keydown', f)
  }, [])

  // el resto de la página queda inerte mientras dura el recorrido: el lector de pantalla no se escapa del diálogo
  const hay = Boolean(paso)
  useEffect(() => {
    const yo = tarjeta.current
    if (!yo?.parentElement) return
    const resto = [...yo.parentElement.children].filter(
      (x): x is HTMLElement => x !== yo && x instanceof HTMLElement && !x.hasAttribute('aria-hidden'),
    )
    for (const x of resto) x.setAttribute('inert', '')
    return () => {
      for (const x of resto) x.removeAttribute('inert')
    }
  }, [hay])

  const id = paso?.[0]
  useEffect(() => {
    const el = id ? objetivo(id) : null
    if (!el) return
    abrirAncestros(el) // un paso dentro de «Para saber más» abre su grupo
    const medir = () => setR(el.getBoundingClientRect())
    // en el teléfono la tarjeta ocupa la parte de abajo: el objetivo sube al borde de arriba para quedar entero a la vista
    if (innerWidth < 640 && el.getBoundingClientRect().height < innerHeight * 0.6)
      scrollTo({ top: scrollY + el.getBoundingClientRect().top - 24, behavior: reducido() ? 'auto' : 'smooth' })
    else el.scrollIntoView({ block: 'center', behavior: reducido() ? 'auto' : 'smooth' })
    medir()
    let cuadro = 0
    const pedir = () => {
      cancelAnimationFrame(cuadro)
      cuadro = requestAnimationFrame(medir)
    }
    addEventListener('scroll', pedir, true)
    addEventListener('resize', pedir)
    siguiente.current?.focus()
    return () => {
      cancelAnimationFrame(cuadro)
      removeEventListener('scroll', pedir, true)
      removeEventListener('resize', pedir)
    }
  }, [id])

  if (!paso) return null
  const trans = reducido() ? 'none' : EN
  const h = tarjeta.current?.offsetHeight ?? 0
  const w = Math.min(352, innerWidth - 24)
  let estilo: Record<string, string> = {}
  if (r && !movil) {
    const abajo = r.bottom + 16
    const top = abajo + h + 12 <= innerHeight ? abajo : r.top - 16 - h
    estilo = {
      top: `${Math.max(12, Math.min(top, innerHeight - h - 12))}px`,
      left: `${Math.max(12, Math.min(r.left, innerWidth - w - 12))}px`,
      transition: reducido() ? 'none' : 'top 350ms, left 350ms',
    }
  }
  const btn = 'min-h-11 rounded-full px-5 outline-hielo focus-visible:outline-2 focus-visible:outline-offset-2'
  return (
    <>
      {/* aria-hidden: solo decora; el fondo absorbe los toques para no cerrar ni tocar la página por error */}
      <div aria-hidden="true" class="fixed inset-0 z-40" />
      {r && (
        <div
          aria-hidden="true"
          class="pointer-events-none fixed z-40 rounded-xl"
          style={{
            top: `${r.top - 8}px`,
            left: `${r.left - 8}px`,
            width: `${r.width + 16}px`,
            height: `${r.height + 16}px`,
            boxShadow: '0 0 0 200vmax rgb(10 15 25 / 0.62)',
            transition: trans,
          }}
        />
      )}
      <div
        ref={tarjeta}
        role="dialog"
        aria-modal="true"
        aria-labelledby="t-recorrido"
        class={`fixed z-50 rounded-xl border border-surco bg-suelo p-4 text-tinta shadow-2xl ${movil ? 'inset-x-3 bottom-3' : ''}`}
        style={{ ...estilo, maxWidth: '22rem', width: movil ? undefined : `${w}px` }}
      >
        <p class="text-sm text-tinta-2" aria-live="polite">
          Paso {i + 1} de {pasos.length}
        </p>
        <h2 id="t-recorrido" class="text-lg font-bold">
          {paso[1]}
        </h2>
        <p class="mt-1">{paso[2]}</p>
        <div aria-hidden="true" class="mt-3 flex gap-1.5">
          {pasos.map(([k], n) => (
            <span key={k} class={`size-2 rounded-full ${n === i ? 'bg-tinta' : 'bg-surco'}`} />
          ))}
        </div>
        <div class="mt-3 flex flex-wrap items-center gap-2">
          {i > 0 && (
            <button type="button" class={`${btn} border border-surco`} onClick={() => ir(-1)}>
              Anterior
            </button>
          )}
          <button
            type="button"
            ref={siguiente}
            class={`${btn} bg-tinta text-suelo`}
            onClick={() => (ultimo ? cerrar() : ir(1))}
          >
            {ultimo ? 'Listo, a fumigar' : 'Siguiente'}
          </button>
          {!ultimo && (
            <button type="button" class={`${btn} underline`} onClick={cerrar}>
              Saltar
            </button>
          )}
        </div>
      </div>
    </>
  )
}
