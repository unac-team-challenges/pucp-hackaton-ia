import type { ComponentChildren } from 'preact'

/**
 * «Para saber más»: todo lo que respalda la respuesta (mapa, tabla de pueblos, fuentes, preguntas, datos abiertos)
 * en tres grupos plegados. La decisión de hoy vive arriba; esto se abre solo si hace falta. Al imprimir se abre todo.
 */
export function Mas({ children }: { children: ComponentChildren }) {
  return (
    <section aria-labelledby="t-mas" class="capa mt-12">
      <h2 id="t-mas" class="titulo-seccion">
        Para saber más
      </h2>
      <p class="mt-1 max-w-[60ch] text-tinta-2">Lo que respalda la respuesta de arriba. Ábrelo solo si lo necesitas.</p>
      <div class="mt-4 border-surco border-y">{children}</div>
    </section>
  )
}

export function Grupo({ titulo, resumen, children }: { titulo: string; resumen: string; children: ComponentChildren }) {
  return (
    <details class="grupo border-surco border-b last:border-b-0">
      <summary class="flex min-h-16 cursor-pointer items-start py-3 before:mt-2 before:content-['▸']">
        <span>
          <span class="block text-lg font-bold">{titulo}</span>
          <span class="block text-sm text-tinta-2">{resumen}</span>
        </span>
      </summary>
      <div class="grid grid-cols-1 gap-12 pt-2 pb-8">{children}</div>
    </details>
  )
}
