import { consejos } from '../lib/consejos'
import type { Dia } from '../lib/contrato'
import { FUENTES } from '../lib/fuentes'
import { Cita } from './Cita'

// «Conocer más»: casos y estudios donde pasó lo mismo, para que el consejo no sea solo nuestra palabra
const CASOS: Record<string, string[]> = {
  'hoy-no': ['nepena', 'unasam', 'minsa'],
  mejor: ['senasa', 'grdc'],
  temprano: ['grdc', 'cip-dss'],
  calma: ['ndsu', 'wageningen'],
  global: ['mateo', 'cip-percepciones'],
}

const ICONO = { bien: '✔', ojo: '!', dato: 'i' } as const
// Un dibujo por consejo para entenderlo de un vistazo (64×64, trazo del color del texto, acentos en los tokens).
const DIBUJO: Record<string, preact.JSX.Element> = {
  // otro día: el calendario de hoy tachado y una flecha al siguiente
  'hoy-no': (
    <>
      <rect x="6" y="14" width="30" height="30" rx="5" class="stroke-current" />
      <path d="M6 23h30M14 10v8M28 10v8" class="stroke-current" />
      <path d="m14 29 14 10M28 29 14 39" class="stroke-no-tx" />
      <path d="M40 34h16m-5-5 5 5-5 5" class="stroke-fumiga" />
      <rect x="44" y="44" width="14" height="12" rx="3" class="fill-fumiga/25 stroke-fumiga" />
    </>
  ),
  // el mejor momento: el sol alto sobre la cordillera
  mejor: (
    <>
      <circle cx="40" cy="18" r="7" class="fill-cuidado/70 stroke-cuidado" />
      <path d="M40 5v3M40 28v3M27 18h3M50 18h3M31 9l2 2M47 25l2 2M31 27l2-2M47 11l2-2" class="stroke-cuidado" />
      <path d="M4 54 20 30l8 11 7-8 14 21Z" class="fill-fumiga/20 stroke-current" />
      <path d="m17 34 3-4 3 4" class="stroke-current" />
    </>
  ),
  // empezar temprano: sol saliendo y el viento que sube después
  temprano: (
    <>
      <path d="M6 44h52" class="stroke-current" />
      <path d="M20 44a12 12 0 0 1 24 0" class="fill-cuidado/40 stroke-cuidado" />
      <path d="M32 22v6M18 30l4 4M46 30l-4 4" class="stroke-cuidado" />
      <path d="M10 52h18a3 3 0 1 0-3-3M34 56h20a3 3 0 1 0-3-3" class="stroke-no-tx" />
    </>
  ),
  // calma: la nube de producto que se queda flotando sobre la chacra
  calma: (
    <>
      <path d="M8 50h48" class="stroke-current" />
      <path d="M14 50v-6M22 50v-8M30 50v-5M38 50v-7M46 50v-6" class="stroke-fumiga" />
      <ellipse cx="32" cy="26" rx="18" ry="7" class="fill-hielo/25 stroke-hielo" stroke-dasharray="3 3" />
      <path d="M10 14h12M42 12h12M26 8h12" class="stroke-current opacity-50" />
    </>
  ),
  // global frente a modelo: un cuadro grande y borroso frente a la cuadrícula fina de 3 km
  global: (
    <>
      <rect x="4" y="12" width="24" height="24" rx="3" class="fill-global/40 stroke-global" />
      <path d="M34 24h4" class="stroke-current" />
      <rect x="42" y="12" width="18" height="18" rx="2" class="stroke-fumiga" />
      <path d="M48 12v18M54 12v18M42 18h18M42 24h18" class="stroke-fumiga" />
      <rect x="48" y="18" width="6" height="6" class="fill-fumiga" />
      <text x="16" y="50" text-anchor="middle" class="fill-current text-[9px] font-bold">
        27 km
      </text>
      <text x="51" y="44" text-anchor="middle" class="fill-current text-[9px] font-bold">
        3 km
      </text>
    </>
  ),
}
const COLOR = { bien: 'bg-fumiga', ojo: 'bg-cuidado', dato: 'bg-hielo' } as const

/** Lo que conviene hacer con el pronóstico de los 3 días, cada consejo con su porqué. */
export function Consejos({ dias, fecha, hoy }: { dias: Dia[]; fecha: string; hoy: string }) {
  const c = consejos(dias, fecha, hoy)
  if (!c.length) return null
  return (
    <section aria-labelledby="t-consejos" data-guia="consejos" class="revelar">
      <h2 id="t-consejos" class="text-xl font-bold">
        Lo que te recomendamos
      </h2>
      <ul class="mt-3 grid items-start gap-2 md:grid-cols-2 xl:grid-cols-3">
        {c.map((x) => (
          <li key={x.id} class="flex items-start gap-3 levanta rounded-2xl border border-surco bg-suelo p-3">
            <span aria-hidden="true" class="relative shrink-0 rounded-xl bg-suelo-2 p-1.5">
              <svg
                aria-hidden="true"
                viewBox="0 0 64 64"
                class="size-14"
                fill="none"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                {DIBUJO[x.id] ?? DIBUJO.mejor}
              </svg>
              <span
                class={`absolute -right-1.5 -bottom-1.5 grid size-6 place-items-center rounded-full border-2 border-suelo text-xs font-bold text-suelo ${COLOR[x.tono]}`}
              >
                {ICONO[x.tono]}
              </span>
            </span>
            <div class="min-w-0">
              <p>
                {x.texto}
                <Cita id={x.fuente} />
              </p>
              <details class="conocer mt-2">
                <summary class="inline-flex min-h-9 cursor-pointer list-none items-center gap-1 rounded-full border border-surco px-3 text-sm font-bold">
                  Conocer más <span aria-hidden="true">→</span>
                </summary>
                <ul class="mt-3 space-y-3">
                  {[...new Set([x.fuente, ...(CASOS[x.id] ?? [])])]
                    .map((id) => FUENTES.find((f) => f.id === id))
                    .filter((f) => f !== undefined)
                    .map((f) => (
                      <li key={f.id} class="border-l-[3px] border-hielo pl-3 text-sm">
                        <p class="text-xs text-tinta-2">
                          <b class="text-tinta">{f.quien}</b> ({f.tipo.charAt(0).toLowerCase() + f.tipo.slice(1)})
                        </p>
                        <p class="mt-0.5">{f.dice}</p>
                        <a
                          class="mt-1 inline-flex min-h-9 items-center gap-1 font-bold underline"
                          href={f.url}
                          target="_blank"
                          rel="noopener"
                        >
                          Leer «{f.titulo}»<span aria-hidden="true"> ↗</span>
                          <span class="sr-only"> (se abre en otra pestaña)</span>
                        </a>
                      </li>
                    ))}
                </ul>
              </details>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
