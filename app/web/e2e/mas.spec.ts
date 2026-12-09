import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { abrir } from './apoyo'

const GRILLA = readFileSync(new URL('../../contrato/ejemplos/grilla_normal.json', import.meta.url), 'utf8')

// «Para saber más»: lo que respalda la respuesta va plegado en tres grupos; la decisión de hoy queda arriba.
const GRUPOS = ['Tu zona y los 10 pueblos', 'Por qué confiar', 'Dudas y datos abiertos']

test('«Para saber más» llega plegado y el índice tiene 5 destinos', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await expect(page.getByRole('heading', { name: 'Para saber más' })).toBeVisible()
  for (const g of GRUPOS) await expect(page.getByText(g, { exact: true })).toBeVisible()
  await expect(page.locator('details.grupo[open]')).toHaveCount(0)
  await expect(page.getByRole('region', { name: 'Cómo lo sabemos' })).toBeHidden()
  const indice = page.getByRole('navigation', { name: 'Secciones de la página' }).getByRole('link')
  await expect(indice).toHaveText(['Hoy', 'Hora por hora', '3 días', 'Tu chacra', 'Más'])
})

test('un grupo se abre con su resumen y se cierra con el mismo', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await page.getByText('Por qué confiar', { exact: true }).click()
  await expect(page.getByRole('region', { name: 'Cómo lo sabemos' })).toBeVisible()
  await page.getByText('Por qué confiar', { exact: true }).click()
  await expect(page.getByRole('region', { name: 'Cómo lo sabemos' })).toBeHidden()
})

test('el asistente abre el grupo de lo que pides y te deja en ello', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await page.getByRole('button', { name: /Pregúntale/ }).click()
  await page.getByPlaceholder('Escribe tu pregunta…').fill('fuentes')
  await page.getByRole('button', { name: 'Preguntar' }).click()
  await expect(page.locator('details.grupo[open]')).toHaveCount(1)
  await expect(page.locator('#t-fuentes')).toBeInViewport()
})

test('en el teléfono, con los grupos y el mapa abiertos, nada se sale de la pantalla', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 })
  await abrir(page) // grupos abiertos
  // sin grilla (CI no la publica) no hay mapa: se sirve la de ejemplo, como hace mapa.spec.ts
  await page
    .context()
    .route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: GRILLA }))
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  const caja = await page.getByRole('img', { name: /^Mapa de 3 km/ }).boundingBox()
  expect((caja?.x ?? 0) + (caja?.width ?? 999)).toBeLessThanOrEqual(390)
})

test('cada grupo muestra su ▸: dice que se puede abrir', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  const marcas = await page
    .locator('details.grupo > summary')
    .evaluateAll((ss) => ss.map((s) => getComputedStyle(s, '::before').content))
  expect(marcas).toEqual(['"▸"', '"▸"', '"▸"'])
})

test('el informe en PDF de los 10 pueblos imprime la tabla, aunque viva dentro de un grupo', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await page.emulateMedia({ media: 'print' })
  await page.evaluate(() => {
    document.documentElement.dataset.imprimir = 'comparar'
    dispatchEvent(new Event('beforeprint'))
  })
  await expect(page.locator('#t-comparar')).toBeVisible()
  await expect(page.locator('[data-guia="comparar"] table')).toBeVisible()
  // y nada más: ni la respuesta de hoy ni los otros grupos
  await expect(page.locator('#t-hoy')).toBeHidden()
  await expect(page.locator('#t-fuentes')).toBeHidden()
})

test('«Para saber más» tiene jerarquía: h2, cada grupo un h3 y sus secciones h4', async ({ page }) => {
  await abrir(page) // grupos abiertos
  await expect(page.getByRole('heading', { level: 2, name: 'Para saber más' })).toBeVisible()
  for (const g of GRUPOS) await expect(page.getByRole('heading', { level: 3, name: g })).toBeVisible()
  for (const t of ['Compara los 10 pueblos', 'Cómo lo sabemos', 'Fuentes', 'Preguntas frecuentes'])
    await expect(page.getByRole('heading', { level: 4, name: t, exact: true })).toBeVisible()
  // el grupo se abre con su título, que es el h3 dentro del resumen
  await expect(page.locator('details.grupo > summary > span > h3')).toHaveCount(3)
})

test('compartir va pegado a la respuesta, sin tarjeta; las otras formas, en «Más formas»', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  const fila = page.getByRole('region', { name: 'Compartir esta respuesta' })
  await expect(fila.getByRole('button', { name: 'Compartir' })).toBeVisible()
  await expect(fila.locator('xpath=ancestor::*[contains(concat(" ", @class, " "), " capa ")]')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Texto para radio' })).toBeHidden()
  await fila.getByRole('button', { name: 'Más formas' }).click()
  for (const n of ['Texto para radio', 'Código QR', 'Agregar al calendario'])
    await expect(page.getByRole('button', { name: n })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Afiche para imprimir' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', { name: 'Texto para radio' })).toBeHidden()
})

test('«Lo que te recomendamos» sigue a la respuesta y «Hoy» queda marcado mientras lo lees', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await expect(page.locator('#t-hoy #t-consejos')).toHaveCount(1)
  await page.locator('#t-consejos').evaluate((e) => e.scrollIntoView({ block: 'center' }))
  const indice = page.getByRole('navigation', { name: 'Secciones de la página' })
  await expect(indice.getByRole('link', { name: 'Hoy' })).toHaveAttribute('aria-current', 'location')
})

test('imprimir abre los tres grupos', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await page.emulateMedia({ media: 'print' })
  await page.evaluate(() => dispatchEvent(new Event('beforeprint')))
  await expect(page.locator('details.grupo[open]')).toHaveCount(3)
})
