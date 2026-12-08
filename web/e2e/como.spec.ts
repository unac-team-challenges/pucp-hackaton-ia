import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { abrir as abrirInicio } from './apoyo'

const VAL = readFileSync(new URL('../../contrato/ejemplos/validacion_estaciones.json', import.meta.url), 'utf8')
async function abrir(page: Page) {
  await page
    .context()
    .route('**/api/v1/validacion.json', (r) => r.fulfill({ contentType: 'application/json', body: VAL }))
  await page.goto('/como-funciona.html')
}

for (const esquema of ['light', 'dark'] as const) {
  test(`gráfico, tabla y accesibilidad (${esquema})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: esquema, reducedMotion: 'reduce' })
    await page.setViewportSize({ width: 390, height: 900 })
    await abrir(page)
    await expect(page.locator('#total')).toContainText('13\u202f216')
    await expect(page.locator('.p-modelo')).toHaveCount(5)
    await page.getByText('Ver la tabla').click()
    await expect(page.locator('#tabla tbody tr')).toHaveCount(5)
    const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.locator('#grafico').screenshot({ path: `e2e/capturas/grafico_${esquema}.png` })
  })
}

test('con movimiento reducido todo se ve sin hacer scroll', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await abrir(page)
  const opacidad = await page
    .locator('.al-scroll')
    .last()
    .evaluate((e) => getComputedStyle(e).opacity)
  expect(opacidad).toBe('1')
})

test('desde la página principal se llega a «Cómo funciona»', async ({ page }) => {
  await abrirInicio(page)
  await expect(page.getByRole('link', { name: 'Cómo funciona' })).toHaveAttribute('href', '/como-funciona.html')
})

test('términos de uso: accesibles y enlazados desde la página', async ({ page }) => {
  await abrirInicio(page)
  await page.getByRole('link', { name: 'Términos de uso' }).click()
  await expect(page.getByRole('heading', { name: 'Términos de uso' })).toBeVisible()
  await expect(page.getByText('No es un aviso oficial')).toBeVisible()
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
})
