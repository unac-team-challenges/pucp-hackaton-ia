/** Íconos de las variables, del mismo trazo que el texto: acompañan la palabra, nunca la reemplazan. */
const TRAZOS = {
  pueblo: 'M3 21h18M5 21V10l7-5 7 5v11M10 21v-6h4v6',
  montana: 'M2 20 9 7l4 7 3-4 6 10Z M8 9.5l1-2.5 1.5 2.5',
  reloj: 'M12 7v5l3 2M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z',
  cuenta: 'M4 6h16M4 12h16M4 18h10',
  cinta: 'M3 9h3v6H3zM8 9h3v6H8zM13 9h3v6h-3zM18 9h3v6h-3z',
  viento: 'M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h7',
  diana: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM12 12h.01',
  gota: 'M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z',
  termo: 'M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0Z',
  humedad: 'M7 4s4 4.3 4 7.3a4 4 0 0 1-8 0C3 8.3 7 4 7 4ZM17 10s4 4.3 4 7.3a4 4 0 0 1-8 0c0-3 4-7.3 4-7.3Z',
  pregunta:
    'M21 12a8 8 0 0 1-11.6 7.1L4 20l1.1-4.6A8 8 0 1 1 21 12ZM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .8-1 1.7M12 16.5h.01',
  capas: 'M12 3 2 8l10 5 10-5-10-5ZM2 13l10 5 10-5M2 17.5l10 5 10-5',
} as const
export type NombreIcono = keyof typeof TRAZOS

export function Icono({ n, class: c = 'size-4' }: { n: NombreIcono; class?: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      class={`inline-block shrink-0 ${c}`}
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path d={TRAZOS[n]} />
    </svg>
  )
}
