import { FUENTES } from '../lib/fuentes'

/** Las fuentes de todo lo que afirma la página, numeradas como las citas [n]. */
export function Fuentes() {
  return (
    <section aria-labelledby="t-fuentes" class="revelar">
      <h2 id="t-fuentes" class="text-2xl font-bold tracking-tight">
        Fuentes
      </h2>
      <p class="mt-1 max-w-[60ch] text-tinta-2">
        Lo que dice esta página se apoya en estas guías, boletines y estudios. Los números entre corchetes del texto
        llevan aquí.
      </p>
      <ol class="mt-4 grid gap-3 md:grid-cols-2">
        {FUENTES.map((f, i) => (
          <li
            key={f.id}
            id={`fuente-${f.id}`}
            class="flex scroll-mt-24 gap-3 levanta rounded-2xl border border-surco bg-suelo p-4 target:border-hielo target:ring-2 target:ring-hielo"
          >
            <span aria-hidden="true" class="grid size-8 shrink-0 place-items-center rounded-full bg-suelo-2 font-bold">
              {i + 1}
            </span>
            <div class="min-w-0">
              <p class="text-xs font-bold text-hielo">
                {f.tipo} · {f.anio}
              </p>
              <a class="font-bold break-words underline" href={f.url} rel="noopener" target="_blank">
                {f.titulo}
              </a>
              <p class="text-sm text-tinta-2">{f.quien}</p>
              <p class="mt-1 text-sm">{f.dice}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
