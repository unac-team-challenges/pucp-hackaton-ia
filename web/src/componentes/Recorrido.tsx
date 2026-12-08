import { signal } from '@preact/signals'
import { useEffect, useRef, useState } from 'preact/hooks'
import { guardar, leerGuardado } from '../lib/guardado'

const PASOS = [
  ['pueblo', 'Tu pueblo y tu día', 'Elige tu pueblo y el día. El pronóstico es para tu zona, en cuadros de 3 km.'],
  [
    'respuesta',
    'La respuesta',
    'Aquí está la hora para fumigar. El sol avanza por el arco: tramo azul, fumiga; dorado, con cuidado; oscuro rayado, no. Toca el arco para ver cada hora.',
  ],
  [
    'consejos',
    'Lo que te recomendamos',
    'Consejos que salen del pronóstico de los 3 días, cada uno con su porqué. Los números [1] llevan a la fuente.',
  ],
  [
    'cinta',
    'Hora por hora',
    'Azul: fumiga. Dorado: con cuidado. Oscuro rayado: no fumigues. La fila gris es el pronóstico global, para comparar.',
  ],
  [
    'viento',
    'Hacia dónde va',
    'Las flechas muestran hacia dónde lleva el viento lo que aplicas. Cuida casas, agua y otras chacras en esa dirección.',
  ],
  [
    'confianza',
    'Cuánto confiar',
    'De cada 10 horas de la prueba, cuántas acertamos y cuántas el pronóstico global. Es experimental: mira también el cielo.',
  ],
  [
    'acciones',
    'Compártelo',
    'Mándalo por WhatsApp, imprime el afiche con QR, cópialo para la radio o ponlo en tu calendario.',
  ],
  [
    'tendencia',
    'Los 3 días de un vistazo',
    'ΔT y viento hora por hora. Cuando las dos líneas pasan por la franja, es buena hora. Toca una hora para elegirla.',
  ],
  ['mapa', 'El mapa', 'Mira toda la región en 3 km, en relieve 3D o sobre el mapa real.'],
  [
    'comparar',
    'Compara los pueblos',
    'Para técnicos y agencias: filtra por día, ordena, copia la tabla, bájala en CSV o saca el informe en PDF.',
  ],
  [
    'comparativa',
    'Lo que dicen las fuentes',
    'Nuestra regla junto a las guías de la FAO, el SENASA y otras, y lo que se ganó decidiendo con datos.',
  ],
  [
    'preguntas',
    'Preguntas frecuentes',
    '¿Y si llueve? ¿Cuánto acierta? ¿Me dice si viene la rancha? Las respuestas, aquí.',
  ],
  ['conecta', 'Conéctalo', 'Los avisos del SENAMHI y del SENASA que completan la decisión, y los datos abiertos.'],
  ['fuentes', 'Fuentes', 'Guías, estudios y noticias que respaldan lo que dice la página.'],
  [
    'asistente',
    'Pregúntale',
    'Escribe con tus palabras: «¿y mañana?», «¿por qué no a las 3?». Responde con estos mismos datos.',
  ],
] as const

export const recorridoAbierto = signal(!leerGuardado('guia-vista'))
let origen: Element | null = null

export function abrirRecorrido() {
  origen = document.activeElement
  recorridoAbierto.value = true
}

const objetivo = (id: string) => document.querySelector(`[data-guia="${id}"]`)
const reducido = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const EN = 'top 350ms, left 350ms, width 350ms, height 350ms'

export function Recorrido() {
  return recorridoAbierto.value ? <Paseo /> : null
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
    const medir = () => setR(el.getBoundingClientRect())
    el.scrollIntoView({ block: 'center', behavior: reducido() ? 'auto' : 'smooth' })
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
