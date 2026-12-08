import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { abrir } from './apoyo'

const GRILLA = readFileSync(new URL('../../contrato/ejemplos/grilla_normal.json', import.meta.url), 'utf8')

for (const movimiento of ['no-preference', 'reduce'] as const) {
  test(`mapa y viento bajo demanda (${movimiento})`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: movimiento })
    await page.setViewportSize({ width: 390, height: 1400 })
    let pedido = false
    await abrir(page) // abrir() limpia las rutas: la de la grilla va después
    await page.context().route('**/api/v1/grilla.json', (r) => {
      pedido = true
      return r.fulfill({ contentType: 'application/json', body: GRILLA })
    })
    expect(pedido).toBe(false) // no se baja si nadie lo pide
    await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
    const mapa = page.getByRole('img', { name: /Mapa de 3 km: en Carhuaz a las 10 de la mañana/ })
    await expect(mapa).toBeVisible()
    await page.getByLabel('Hora del mapa').fill('15')
    await expect(page.getByRole('img', { name: /a las 3 de la tarde, no fumigues/ })).toBeVisible()
    // los tres lienzos tienen dibujo (no están en blanco)
    const pintados = await page.locator('canvas').evaluateAll((cs) =>
      cs.map((c) => {
        const d = (c as HTMLCanvasElement).getContext('2d')?.getImageData(0, 0, 175, 350).data ?? []
        return new Set(Array.from(d).filter((_, i) => i % 4 === 0)).size > 3
      }),
    )
    expect(pintados).toEqual([true, true, true])
    const r = await new AxeBuilder({ page }).include('#t-mapa').withTags(['wcag2a', 'wcag2aa']).analyze()
    expect(r.violations).toEqual([])
    if (movimiento === 'no-preference') {
      const pausar = page.getByRole('button', { name: 'Pausar el viento' })
      await pausar.click()
      await expect(page.getByRole('button', { name: 'Mover el viento' })).toHaveAttribute('aria-pressed', 'true')
      await page.getByRole('button', { name: 'Mover el viento' }).click()
    }
    await page.waitForTimeout(1500) // deja correr las partículas para la captura
    await page.locator('section[aria-labelledby="t-mapa"]').screenshot({ path: `e2e/capturas/mapa_${movimiento}.png` })
  })
}
