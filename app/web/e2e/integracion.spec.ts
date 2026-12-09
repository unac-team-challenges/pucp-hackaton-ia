import { existsSync, readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

// INTEGRACION=1: la web contra la salida REAL del motor (public/api/v1 copiada de app/salidas/api/v1), sin mocks.
const API = new URL('../public/api/v1/', import.meta.url)
test.skip(
  !process.env.INTEGRACION || !existsSync(new URL('pronostico.json', API)),
  'solo con INTEGRACION=1 y public/api/v1',
)

test('los 10 pueblos, el mapa y la comparación con la salida real del motor', async ({ page }) => {
  const p = JSON.parse(readFileSync(new URL('pronostico.json', API), 'utf8'))
  const k: string = p.descargado_utc
  await page.clock.setFixedTime(
    new Date(Date.UTC(+k.slice(0, 4), +k.slice(4, 6) - 1, +k.slice(6, 8), +k.slice(8, 10) + 2)),
  )
  await page.addInitScript(() => localStorage.setItem('guia-vista', '1'))
  await page.goto('/')
  const ids = Object.values(p.pueblos).map((x) => (x as { id: string }).id)
  expect(ids).toHaveLength(10)
  for (const id of ids) {
    await page.getByRole('combobox', { name: 'Pueblo' }).selectOption(id)
    await expect(page.getByText(/^(✔ Fumiga de \d+:00 a \d+:00|✕ Hoy no hay hora buena)$/)).toBeVisible()
    await expect(page.getByRole('list', { name: 'Nuestro pronóstico' }).getByRole('listitem')).toHaveCount(12)
  }
  await page.getByText('Tu zona y los 10 pueblos', { exact: true }).click() // «Para saber más» viene plegado
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /Mapa de 3 km/ })).toBeVisible({ timeout: 15_000 })
  await page.goto('/como-funciona.html')
  await expect(page.locator('.p-modelo')).toHaveCount(5)
})
