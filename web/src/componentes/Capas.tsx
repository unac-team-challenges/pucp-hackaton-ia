import { useEffect, useRef, useState } from 'preact/hooks'

/** Secciones del índice de arriba: el id es el del título de cada sección. */
export const SECCIONES = [
  ['t-hoy', 'Hoy'],
  ['t-consejos', 'Consejos'],
  ['t-chacra', 'Tu chacra'],
  ['t-cinta', 'Hora por hora'],
  ['t-tendencia', '3 días'],
  ['t-zona', 'Mapa'],
  ['t-comparar', 'Pueblos'],
  ['t-ciencia', 'Cómo lo sabemos'],
  ['t-comparativa', 'Fuentes lado a lado'],
  ['t-preguntas', 'Preguntas'],
  ['t-conecta', 'Conéctalo'],
  ['t-fuentes', 'Fuentes'],
] as const

// rachas cortas: [alto en %, largo en px, segundos en cruzar, desfase]; cada una entra y sale fuera de la pantalla,
// así el bucle no se nota
const RACHAS = [
  [8, 60, 2.6, 0.4],
  [17, 90, 3.1, 1.9],
  [26, 50, 2.4, 1.1],
  [34, 80, 2.9, 2.5],
  [43, 40, 2.2, 0.7],
  [51, 70, 3.4, 1.6],
  [60, 55, 2.7, 2.2],
  [68, 85, 3.2, 0.2],
  [77, 45, 2.5, 1.4],
  [86, 65, 3, 2.8],
] as const

/** Lleva a una sección (lo usan el índice y el asistente). */
export function irA(id: string) {
  const el = document.getElementById(id)
  if (!el) return
  const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches
  el.scrollIntoView({ behavior: quieto ? 'auto' : 'smooth', block: 'start' })
  history.replaceState(null, '', `${location.search}#${id}`)
}

/** Índice horizontal que se queda arriba al bajar y marca la sección que estás leyendo. */
export function Indice() {
  const [activa, setActiva] = useState<string>('t-hoy')
  const barra = useRef<HTMLUListElement>(null)
  useEffect(() => {
    if (!('IntersectionObserver' in window)) return // navegador viejo: el índice funciona, sin marcar
    const vistos = new Map<string, boolean>()
    const io = new IntersectionObserver(
      (es) => {
        for (const e of es) vistos.set(bloques.get(e.target) ?? '', e.isIntersecting)
        const primera = SECCIONES.find(([id]) => vistos.get(id))
        if (primera) setActiva(primera[0])
      },
      { rootMargin: '-25% 0px -60% 0px' },
    )
    // se observa el bloque entero de cada sección (el título solo es una línea y se escapa de la franja)
    const bloques = new Map<Element, string>()
    for (const [id] of SECCIONES) {
      const t = document.getElementById(id)
      const el = t?.closest('.capa') ?? t
      if (el) {
        bloques.set(el, id)
        io.observe(el)
      }
    }
    return () => io.disconnect()
  }, [])
  // la pastilla activa se ve siempre, también en el teléfono, sin mover la página
  useEffect(() => {
    const ul = barra.current
    const li = ul?.querySelector<HTMLElement>('[aria-current]')
    if (ul?.scrollTo && li)
      ul.scrollTo({ left: li.offsetLeft - ul.clientWidth / 2 + li.clientWidth / 2, behavior: 'smooth' })
  }, [activa])
  return (
    <nav
      aria-label="Secciones de la página"
      data-guia="indice"
      class="indice sticky top-2 z-30 mb-4 rounded-full border border-surco p-1.5 print:hidden"
    >
      <ul ref={barra} class="sin-barra flex gap-1.5 overflow-x-auto">
        {SECCIONES.map(([id, nombre]) => (
          <li key={id} class="shrink-0" aria-current={activa === id ? 'location' : undefined}>
            <a
              href={`#${id}`}
              onClick={(e) => {
                e.preventDefault()
                irA(id)
              }}
              class="boton block rounded-full border border-surco bg-suelo/80 px-3 py-1.5 text-sm font-bold whitespace-nowrap in-aria-[current]:border-tinta in-aria-[current]:bg-tinta in-aria-[current]:text-suelo"
            >
              {nombre}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}

/**
 * El fondo de toda la página: el cielo de la hora elegida, el sol en su sitio y la cordillera, que sube despacio al
 * bajar (cada sierra a su ritmo). El contenido va encima, en capas con su propio fondo.
 */
export function Fondo({ hora, x }: { hora: number; x?: { v: number; dT: number; RH: number } }) {
  // el clima de la hora elegida mueve el fondo: rachas con viento fuerte, nubes que pasan a su ritmo, neblina con
  // aire húmedo o calma, y reverbero con aire seco. Solo decoración: lo que vale es lo que dicen los textos.
  const clima = !x
    ? ''
    : [
        x.v > 15 ? 'clima-rachas' : '',
        x.v < 3 ? 'clima-calma' : '',
        x.dT < 2 || x.RH >= 85 ? 'clima-neblina' : '',
        x.dT > 8 ? 'clima-seco' : '',
      ].join(' ')
  const vel = x ? Math.max(18, 140 - x.v * 5) : 90 // segundos que tarda una nube en cruzar
  const sx = ((hora + 0.5 - 6) / 12) * 100
  const y = 70 - Math.sin(((hora + 0.5 - 6) / 12) * Math.PI) * 55
  return (
    <div
      aria-hidden="true"
      class={`fondo fixed inset-0 -z-10 overflow-hidden print:hidden ${clima}`}
      style={{ '--vel': `${vel}s` }}
    >
      <div class="fondo-cielo absolute inset-0" />
      <div class="fondo-nubes absolute inset-x-0 top-[8%] h-[40%]">
        <span style={{ top: '10%', animationDelay: '-10s' }} />
        <span style={{ top: '45%', animationDelay: `-${vel / 2}s`, scale: '1.4' }} />
        <span style={{ top: '70%', animationDelay: `-${vel / 1.3}s`, scale: '0.8' }} />
      </div>
      <div class="fondo-rachas absolute inset-0">
        {RACHAS.map(([top, ancho, dur, retraso]) => (
          <span
            key={`${top}-${retraso}`}
            style={{
              top: `${top}%`,
              width: `${ancho}px`,
              animationDuration: `${dur}s`,
              animationDelay: `-${retraso}s`,
            }}
          />
        ))}
      </div>
      <div class="fondo-neblina absolute inset-x-0 bottom-0 h-[55%]" />
      <div class="fondo-sol absolute size-40 rounded-full" style={{ left: `calc(${sx}% - 5rem)`, top: `${y}%` }} />
      <svg
        aria-hidden="true"
        class="fondo-monte lejos absolute inset-x-0 bottom-0 h-[42vh] w-full"
        viewBox="0 0 1440 400"
        preserveAspectRatio="none"
      >
        <path d="M0 260 160 180 300 230 470 120 560 160 700 70 820 150 960 110 1100 190 1250 130 1440 210V400H0Z" />
        <path class="nieve" d="M700 70 660 110 690 102 720 118 745 100ZM470 120 445 140 470 136 492 146Z" />
      </svg>
      <svg
        aria-hidden="true"
        class="fondo-monte cerca absolute inset-x-0 bottom-0 h-[30vh] w-full"
        viewBox="0 0 1440 300"
        preserveAspectRatio="none"
      >
        <path d="M0 200 140 150 260 190 420 110 560 180 720 130 880 200 1040 140 1200 190 1320 150 1440 180V300H0Z" />
      </svg>
    </div>
  )
}
