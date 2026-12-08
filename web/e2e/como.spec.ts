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

test('estado del sistema: corrida, huellas y procedencia; accesible y sin scroll en 320 px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await abrirInicio(page)
  await page.getByRole('link', { name: 'Estado del sistema' }).click()
  await expect(page.getByRole('heading', { name: 'Estado del sistema' })).toBeVisible()
  await expect(page.getByText('✔ Al día: el pronóstico tiene 2 h.')).toBeVisible()
  await expect(page.locator('.huellas li')).toHaveCount(10)
  await expect(page.getByText('mezcla_v10a.npz')).toBeVisible()
  await expect(page.getByRole('row', { name: /Temperatura/ })).toContainText('15,8 %')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  await page.screenshot({ path: 'e2e/capturas/estado_320.png', fullPage: true })
})

test('«Cómo lo sabemos»: 3 hechos con su fuente y el paper con su DOI', async ({ page }) => {
  await abrirInicio(page) // abrir() limpia las rutas: la de validacion va después
  await page
    .context()
    .route('**/api/v1/validacion.json', (r) => r.fulfill({ contentType: 'application/json', body: VAL }))
  await page.reload()
  const s = page.getByRole('region', { name: 'Cómo lo sabemos' })
  await expect(s.getByRole('listitem')).toHaveCount(3)
  await expect(s.getByText(/estaciones reales/)).toBeVisible()
  const paper = s.getByRole('link', { name: /Leer el paper/ })
  await expect(paper).toHaveAttribute('href', 'https://doi.org/10.1016/j.aiig.2025.100143')
  await expect(paper).toHaveAttribute('target', '_blank')
  await expect(s.getByRole('link', { name: /Ver las huellas de los pesos \(16ec975b…\)/ })).toHaveAttribute(
    'href',
    '/estado.html',
  )
  const r = await new AxeBuilder({ page })
    .include('#t-ciencia')
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  await s.screenshot({ path: 'e2e/capturas/ciencia.png' })
})

test('«Cómo lo sabemos» sin la comparación de estaciones: quedan el modelo y el paper', async ({ page }) => {
  await abrirInicio(page)
  await page.context().route('**/api/v1/validacion.json', (r) => r.fulfill({ status: 503, body: '' }))
  await page.reload()
  const s = page.getByRole('region', { name: 'Cómo lo sabemos' })
  await expect(s.getByRole('link', { name: /Leer el paper/ })).toBeVisible()
  await expect(s.getByRole('listitem')).toHaveCount(2)
})

test('«Cómo lo sabemos» con un validacion.json de otra forma: la página no se cae', async ({ page }) => {
  const errores: string[] = []
  page.on('pageerror', (e) => errores.push(e.message))
  await abrirInicio(page)
  await page
    .context()
    .route('**/api/v1/validacion.json', (r) => r.fulfill({ contentType: 'application/json', body: '{}' }))
  await page.reload()
  await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
  const s = page.getByRole('region', { name: 'Cómo lo sabemos' })
  await expect(s.getByRole('link', { name: /Leer el paper/ })).toBeVisible()
  await expect(s.getByRole('listitem').first()).toBeVisible()
  expect(errores).toEqual([])
  await expect(s).toContainText('ajustados sobre esa misma validación')
})
