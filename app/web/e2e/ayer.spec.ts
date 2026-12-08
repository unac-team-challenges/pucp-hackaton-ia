import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { abrir } from './apoyo'

const EJ = (n: string) => readFileSync(new URL(`../../contrato/ejemplos/${n}`, import.meta.url), 'utf8')

async function conAyer(page: Page, cuerpo: string | null, ruta = '/?pueblo=carhuaz') {
  await abrir(page, 'normal', ruta) // abrir() limpia las rutas: la de ayer va después
  await page
    .context()
    .route('**/api/v1/ayer.json', (r) =>
      cuerpo === null
        ? r.fulfill({ status: 404, body: '' })
        : r.fulfill({ contentType: 'application/json', body: cuerpo }),
    )
  await page.reload()
  if (ruta.startsWith('/?')) await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
}

test('sello «ayer» bajo la respuesta y el hecho vivo en «Cómo lo sabemos»', async ({ page }) => {
  await conAyer(page, EJ('ayer_normal.json'))
  const sello = page.getByRole('link', {
    name: /^Ayer en el aeropuerto de Anta: acertó 11 de 11 horas \(el global, 4\)$/,
  })
  await expect(sello).toBeVisible()
  await expect(sello).toHaveAccessibleDescription(/Clase exacta: modelo 8, global 4 de 11/)
  await sello.click()
  await expect(page).toHaveURL(/#ayer$/)
  const hecho = page.locator('#ayer')
  await expect(hecho).toBeInViewport()
  await expect(hecho).toContainText('11 de 11')
  await expect(hecho).toContainText('Con la clase exacta (fumiga, con cuidado o no): 8 y 4')
  await expect(hecho).toContainText('no el pronóstico publicado el día anterior')
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
})

for (const [caso, cuerpo] of [
  ['sin ayer.json (404, antes de la primera corrida)', null],
  ['sin METAR ayer (n = 0)', EJ('ayer_sin_metar.json')],
  ['con otra forma', '{"hola":1}'],
] as const)
  test(`${caso}: ni sello ni hecho, el resto intacto`, async ({ page }) => {
    const errores: string[] = []
    page.on('pageerror', (e) => errores.push(e.message))
    await conAyer(page, cuerpo)
    await expect(page.getByRole('link', { name: /^Ayer en el aeropuerto/ })).toHaveCount(0)
    await expect(page.locator('#ayer')).toHaveCount(0)
    await expect(page.getByRole('link', { name: /Leer el paper/ })).toBeVisible()
    expect(errores).toEqual([])
  })

test('/estado: tabla hora por hora de ayer contra la estación', async ({ page }) => {
  await conAyer(page, EJ('ayer_normal.json'), '/estado.html')
  const s = page.getByRole('region', { name: 'Ayer contra una estación real' })
  await expect(s.getByRole('row')).toHaveCount(13)
  await expect(s.getByRole('row', { name: /^17:00 sin METAR/ })).toBeVisible()
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
})
