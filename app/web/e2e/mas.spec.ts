import { expect, test } from '@playwright/test'
import { abrir } from './apoyo'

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
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  const caja = await page.getByRole('img', { name: /^Mapa de 3 km/ }).boundingBox()
  expect((caja?.x ?? 0) + (caja?.width ?? 999)).toBeLessThanOrEqual(390)
})

test('imprimir abre los tres grupos', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
  await page.emulateMedia({ media: 'print' })
  await page.evaluate(() => dispatchEvent(new Event('beforeprint')))
  await expect(page.locator('details.grupo[open]')).toHaveCount(3)
})
