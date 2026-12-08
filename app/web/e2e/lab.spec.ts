import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { AHORA } from './apoyo'

// Laboratorio visual (10_stack/09 §4). Las capturas (@visual) solo se generan y comparan en el contenedor oficial
// de Playwright (pnpm visual / pnpm visual:base): dependen de las fuentes y del rasterizado del sistema.
const ESTADOS = [
  'veredicto-normal',
  'veredicto-otro-dia',
  'veredicto-todo-rojo',
  'veredicto-mas-largo',
  'aviso-fresco',
  'aviso-viejo',
  'aviso-muy-viejo',
  'aviso-fuera-rango',
  'cinta-normal',
  'cinta-calma',
  'cinta-viento-variable',
  'cinta-todo-rojo',
  'dias',
  'acciones',
  'ciencia-con-validacion',
  'ciencia-sin-validacion',
  'ayer-sello',
  'ayer-hecho',
  'ayer-sin-metar',
  'tablero',
  'mapa-con-gfs',
  'mapa-sin-gfs',
  'mapa-cargando',
  'mapa-sin-senal',
] as const

const VERCEL = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'))
const CSP = VERCEL.headers[0].headers.find((h: { key: string }) => h.key === 'Content-Security-Policy').value as string

async function abrirLab(page: Page) {
  await page.clock.setFixedTime(AHORA)
  await page.goto('/lab.html')
  // listo: los dos mapas con datos dibujados y la comparación de estaciones cargada
  await expect(page.locator('canvas[aria-label^="Mapa de 3 km"]')).toHaveCount(2)
  await expect(page.locator('[data-estado="ciencia-con-validacion"]')).toContainText('estaciones reales')
}

test('el laboratorio carga sin errores, con todos sus estados y sin fallas WCAG 2.2 AA', async ({ page }) => {
  const errores: string[] = []
  page.on('console', (m) => {
    if (m.type() === 'error') errores.push(m.text())
  })
  page.on('pageerror', (e) => errores.push(e.message))
  // la CSP real de vercel.json: los datos fijos no pueden salir de data: ni blob:
  await page.route('**/lab.html', async (r) => {
    const res = await r.fetch()
    return r.fulfill({ response: res, headers: { ...res.headers(), 'content-security-policy': CSP } })
  })
  await abrirLab(page)
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex')
  for (const e of ESTADOS) await expect(page.locator(`[data-estado="${e}"]`)).toHaveCount(1)
  await expect(page.locator('[data-estado]')).toHaveCount(ESTADOS.length)
  await expect(page.locator('[data-estado="mapa-sin-senal"]')).toContainText('No se pudo cargar el mapa')
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  expect(errores).toEqual([])
})

for (const ancho of [390, 1440] as const)
  for (const esquema of ['light', 'dark'] as const)
    test(`capturas del laboratorio a ${ancho} px (${esquema}) @visual`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 900 })
      // movimiento reducido: el viento del mapa queda en flechas quietas en vez de partículas al azar
      await page.emulateMedia({ colorScheme: esquema, reducedMotion: 'reduce' })
      await abrirLab(page)
      for (const e of ESTADOS)
        await expect.soft(page.locator(`[data-estado="${e}"]`)).toHaveScreenshot(`${e}-${ancho}-${esquema}.png`, {
          animations: 'disabled',
          caret: 'hide',
          maxDiffPixelRatio: 0.01,
        })
    })
