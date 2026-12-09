import { readFileSync } from 'node:fs'
import type { Page } from '@playwright/test'

export const AHORA = new Date('2026-12-08T15:00:00Z') // contrato/LEEME.md
const ejemplo = (n: string) => readFileSync(new URL(`../../contrato/ejemplos/${n}.json`, import.meta.url), 'utf8')

/** Abre «Más formas» (compartir, texto para radio, QR, afiche…): viven en un popover que se cierra al elegir una. */
export async function masFormas(page: Page) {
  await page.getByRole('button', { name: 'Más formas' }).click()
}

/** Sirve un estado del contrato como /api/v1/pronostico.json y fija el reloj. */
export async function abrir(
  page: Page,
  estado = 'normal',
  ruta = '/?pueblo=carhuaz',
  guiaVista = true,
  gruposAbiertos = true,
) {
  await page.clock.setFixedTime(AHORA)
  if (guiaVista) await page.addInitScript(() => localStorage.setItem('guia-vista', '1'))
  // «Para saber más» viene plegado; casi todos los specs miran lo que hay dentro (mapa, tabla, fuentes), así que sus
  // grupos se abren en cuanto aparecen, sin despliegue. mas.spec.ts pasa false para probar el comportamiento real.
  if (gruposAbiertos)
    await page.addInitScript(() => {
      const abrirTodos = () => {
        for (const d of document.querySelectorAll<HTMLDetailsElement>('details.grupo')) {
          d.dataset.ya = ''
          d.open = true
        }
      }
      new MutationObserver(abrirTodos).observe(document, { childList: true, subtree: true })
    })
  // context.route también ve lo que pide el service worker
  await page.context().unrouteAll()
  await page
    .context()
    .route('**/api/v1/pronostico.json', (r) =>
      estado === 'caido'
        ? r.fulfill({ status: 503, body: '' })
        : r.fulfill({ contentType: 'application/json', body: ejemplo(`pronostico_${estado}`) }),
    )
  await page.goto(ruta)
}
