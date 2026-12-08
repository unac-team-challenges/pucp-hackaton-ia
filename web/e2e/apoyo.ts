import { readFileSync } from 'node:fs'
import type { Page } from '@playwright/test'

export const AHORA = new Date('2026-12-08T15:00:00Z') // contrato/LEEME.md
const ejemplo = (n: string) => readFileSync(new URL(`../../contrato/ejemplos/${n}.json`, import.meta.url), 'utf8')

/** Sirve un estado del contrato como /api/v1/pronostico.json y fija el reloj. */
export async function abrir(page: Page, estado = 'normal', ruta = '/?pueblo=carhuaz', guiaVista = true) {
  await page.clock.setFixedTime(AHORA)
  if (guiaVista) await page.addInitScript(() => localStorage.setItem('guia-vista', '1'))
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
