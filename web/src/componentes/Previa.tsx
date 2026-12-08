import type { ComponentChildren } from 'preact'

/**
 * Vista previa al pasar el ratón o al llegar con el teclado (solo CSS: `.previa` en index.css).
 * Si la tarjeta añade información, el que llama pone `aria-describedby={id}` en su botón o enlace;
 * si repite lo que ya dice la etiqueta accesible, va con `oculta` y el lector de pantalla no la lee dos veces.
 */
export function Previa({
  id,
  tarjeta,
  children,
  lado = 'centro',
  oculta = false,
  class: clase = '',
}: {
  id?: string
  tarjeta: ComponentChildren
  children: ComponentChildren
  lado?: 'inicio' | 'centro' | 'fin'
  oculta?: boolean
  class?: string
}) {
  return (
    <span class={`previa inline-block ${clase}`} data-lado={lado} onPointerEnter={voltear} onFocusIn={voltear}>
      {children}
      <span id={id} role={oculta ? undefined : 'tooltip'} aria-hidden={oculta || undefined} class="previa-tarjeta">
        {tarjeta}
      </span>
    </span>
  )
}

/** Cerca del borde de arriba no cabe encima: se abre hacia abajo (si no, la ventana la corta). */
function voltear(e: Event) {
  const el = e.currentTarget as HTMLElement
  if (el.getBoundingClientRect().top < 200) el.dataset.abajo = ''
  else delete el.dataset.abajo
}

/** Lado de la tarjeta según la posición en una fila (no se sale de la pantalla en los extremos). */
export const ladoEn = (i: number, n: number) => (i < n / 4 ? 'inicio' : i >= n - n / 4 ? 'fin' : 'centro')
