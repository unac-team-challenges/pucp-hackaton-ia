import { useEffect, useState } from 'preact/hooks'
import type { Pronostico } from '../lib/contrato'
import { pct, type Validacion } from '../lib/grafico'

export const PAPER = {
  cita: 'Carhuancho, Villanueva, Yarlequé y Príncipe (2025). Generating high-resolution climate data in the Andes using artificial intelligence: A lightweight alternative to the WRF model. AI in Geosciences, 6, 100143.',
  url: 'https://doi.org/10.1016/j.aiig.2025.100143',
}

const num = (x: number) => x.toFixed(4).replace('.', ',').replace('-', '−')

/** Capa del jurado bajo la vista del agricultor (enfoque A): 3 hechos con su cifra y su fuente, y el paper de origen. */
export function Ciencia({ p, url = '/api/v1/validacion.json' }: { p: Pronostico; url?: string }) {
  const [v, setV] = useState<Validacion | null>(null)
  useEffect(() => {
    fetch(url)
      .then((r) => (r.ok ? r.json() : null))
      // sin la comparación (caída o con otra forma) quedan los otros hechos: no rompe la página
      .then(
        (x) => setV(typeof x?.total?.acierto_modelo === 'number' ? (x as Validacion) : null),
        () => setV(null),
      )
  }, [url])
  const m = p.modelo as { producto_con_hueco?: { score: number }; gfs_crudo_score?: number }
  const mezcla = p.huellas.find((h) => h.includes('mezcla'))?.split(/\s+/)[0]
  return (
    <section aria-labelledby="t-ciencia" class="mt-12 border-t-2 border-tinta pt-4">
      <h2 id="t-ciencia" class="text-xl font-bold">
        Cómo lo sabemos
      </h2>
      <p class="mt-1 max-w-prose text-tinta-2">
        Detrás de la frase hay un modelo de inteligencia artificial que afina el pronóstico global de 27 km a 3 km. Esto
        es lo que se puede comprobar.
      </p>
      <ul class="mt-4 grid gap-6 sm:grid-cols-3">
        {v && (
          <li class="border-l-2 border-fumiga pl-3">
            <p class="text-3xl font-bold">{pct(v.total.acierto_modelo)}</p>
            <p class="mt-1">
              de las horas acertadas al compararlo con {v.estaciones.length} estaciones reales (julio 2024 a marzo
              2025). El pronóstico global: {pct(v.total.acierto_gfs)}.
            </p>
            <a class="mt-1 inline-block min-h-6 underline" href="/como-funciona.html">
              Ver estación por estación
            </a>
          </li>
        )}
        {m.producto_con_hueco && (
          <li class="border-l-2 border-hielo pl-3">
            <p class="text-3xl font-bold">{num(m.producto_con_hueco.score)}</p>
            <p class="mt-1">
              score de la competencia en validación, con los mismos pesos del envío a Kaggle, ajustados sobre esa misma
              validación: la cifra es algo optimista (el pronóstico global sin ajustar:{' '}
              {typeof m.gfs_crudo_score === 'number' ? num(m.gfs_crudo_score) : '—'}).
            </p>
            <a class="mt-1 inline-block min-h-6 underline" href="/estado.html">
              Ver las huellas de los pesos{mezcla ? ` (${mezcla.slice(0, 8)}…)` : ''}
            </a>
          </li>
        )}
        <li class="border-l-2 border-tinta-2 pl-3">
          <p class="text-3xl font-bold">PUCP, 2025</p>
          <p class="mt-1">
            Nace del paper que mostró que una red ligera puede imitar al modelo físico WRF en los Andes. En el
            lanzamiento del reto, su autor dijo que faltaba darle un uso real: esta página es ese uso.
          </p>
          <a
            class="mt-2 inline-flex min-h-12 items-center rounded-md border border-tinta px-3 font-bold"
            href={PAPER.url}
            target="_blank"
            rel="noopener"
          >
            Leer el paper<span class="sr-only"> (se abre en otra pestaña)</span>
          </a>
          <p class="mt-2 text-sm text-tinta-2">{PAPER.cita}</p>
        </li>
      </ul>
    </section>
  )
}
