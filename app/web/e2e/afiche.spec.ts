import { createRequire } from 'node:module'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { abrir, masFormas } from './apoyo'

const jsQR = createRequire(import.meta.url).resolve('jsqr/dist/jsQR.js')

/** Rasteriza el SVG del QR en un canvas y lo lee con jsQR (Apache-2.0), como lo haría la cámara. */
async function leerQr(page: Page, selector: string) {
  await page.addScriptTag({ path: jsQR })
  return page.evaluate(async (sel) => {
    const svg = document.querySelector(sel) as SVGSVGElement
    const img = new Image()
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(svg))}`
    await img.decode()
    const c = document.createElement('canvas')
    c.width = c.height = 400
    const x = c.getContext('2d') as CanvasRenderingContext2D
    x.drawImage(img, 0, 0, 400, 400)
    const d = x.getImageData(0, 0, 400, 400)
    const leer = (
      window as unknown as { jsQR: (a: Uint8ClampedArray, w: number, h: number) => { data: string } | null }
    ).jsQR
    return leer(d.data, 400, 400)?.data ?? null
  }, selector)
}

test('código QR del pueblo: se abre, se lee como la URL del pueblo y se cierra con Esc', async ({ page }) => {
  await abrir(page)
  await masFormas(page)
  await page.getByRole('button', { name: 'Código QR' }).click()
  const dlg = page.getByRole('dialog', { name: /Carhuaz: escanéalo/ })
  await expect(dlg).toBeVisible()
  expect(await leerQr(page, 'dialog svg')).toBe(`${new URL(page.url()).origin}/?pueblo=carhuaz`)
  await page.keyboard.press('Escape')
  await expect(dlg).toBeHidden()
})

test('afiche A4: 3 días, QR legible, accesible y listo para imprimir', async ({ page }) => {
  await abrir(page)
  await masFormas(page)
  await page.getByRole('link', { name: 'Afiche para imprimir' }).click()
  await expect(page.getByRole('heading', { name: '¿A qué hora fumigar en Carhuaz?' })).toBeVisible()
  await expect(page.getByRole('list', { name: /^Hora por hora/ })).toHaveCount(3)
  await expect(page.locator('main svg')).toBeVisible()
  // el QR no cambia: lo que se actualiza es el pronóstico al que lleva
  await expect(
    page.getByText('Escanéalo para ver la hora de hoy: el pronóstico se renueva 4 veces al día'),
  ).toBeVisible()
  expect(await leerQr(page, 'main svg')).toBe(`${new URL(page.url()).origin}/?pueblo=carhuaz`)
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  await page.emulateMedia({ media: 'print' })
  await expect(page.getByRole('button', { name: 'Imprimir' })).toBeHidden()
  await page.screenshot({ path: 'e2e/capturas/afiche_pantalla.png', fullPage: true })
  await page.pdf({ path: 'e2e/capturas/afiche.pdf', format: 'A4', printBackground: true })
})

test('afiche de un pueblo que no existe: lo dice', async ({ page }) => {
  await abrir(page, 'normal', '/afiche.html?pueblo=nada')
  await expect(page.getByRole('alert')).toHaveText('Ese pueblo no está en el pronóstico.')
})

test('sin señal el botón del QR avisa en vez de no hacer nada; el afiche no anuncia un QR vacío', async ({ page }) => {
  await abrir(page)
  await page.context().route('**/assets/dist-*.js', (r) => r.abort('internetdisconnected'))
  await masFormas(page)
  await page.getByRole('button', { name: 'Código QR' }).click()
  await expect(page.getByText('Sin señal: no se pudo hacer el código QR.')).toBeVisible()
  await page.goto('/afiche.html?pueblo=carhuaz')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByRole('img', { name: /Código QR/ })).toHaveCount(0)
})
