import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { abrir } from './apoyo'

const PUBLICO = new URL('../public/', import.meta.url)
const EJ = (n: string) => readFileSync(new URL(`../../contrato/ejemplos/${n}`, import.meta.url), 'utf8')

// GENERAR_MANUAL=1 pnpm manual: rehace las capturas de public/manual/ y public/manual.pdf desde la página real.
// En claro y en oscuro: el manual muestra las capturas del tema que tiene la persona.
for (const [esquema, dir] of [
  ['light', 'manual'],
  ['dark', 'manual/oscuro'],
] as const)
  test(`genera capturas del manual (${esquema})`, async ({ page }) => {
    test.skip(!process.env.GENERAR_MANUAL, 'solo con GENERAR_MANUAL=1')
    await page.setViewportSize({ width: 390, height: 900 })
    await page.emulateMedia({ colorScheme: esquema })
    await abrir(page)
    const foto = (nombre: string) => ({
      path: new URL(`${dir}/${nombre}.png`, PUBLICO).pathname,
      animations: 'disabled' as const,
    })
    await page.getByRole('button', { name: 'Pregúntale' }).click()
    await page.getByRole('button', { name: '¿Y mañana?' }).first().click()
    await page.locator('section[aria-labelledby="t-asistente"]').screenshot(foto('asistente'))
    await page.getByRole('button', { name: 'Cerrar el asistente' }).click()
    // el botón flotante y el índice fijo no tapan las capturas
    await page.addStyleTag({
      content: '[data-guia="asistente"]{display:none!important}.indice{position:static!important}',
    })
    await page.evaluate(() => scrollTo(0, 0))
    await page.waitForTimeout(800) // la página termina de aparecer
    const a = await page.locator('label', { hasText: 'Pueblo' }).first().boundingBox()
    const b = await page.getByRole('group', { name: 'Día' }).boundingBox()
    if (!a || !b) throw new Error('no se ven el pueblo o los días')
    await page.screenshot({ ...foto('pueblo'), clip: { x: a.x, y: a.y, width: a.width, height: b.y + b.height - a.y } })
    await page.locator('[data-guia="respuesta"]').screenshot(foto('veredicto'))
    await page.locator('section[aria-labelledby="t-consejos"]').screenshot(foto('consejos'))
    await page.locator('section[aria-labelledby="t-cinta"]').screenshot(foto('cinta'))
    await page.locator('section[aria-labelledby="t-tendencia"]').screenshot(foto('tendencia'))
    await page.locator('header').screenshot(foto('botones'))
    await page.locator('section[aria-labelledby="t-comparar"]').screenshot(foto('comparar'))
    await page.locator('section[aria-labelledby="t-comparativa"]').screenshot(foto('comparativa'))
    await page.getByRole('button', { name: 'Compartir' }).locator('xpath=..').screenshot(foto('acciones'))
    await page
      .context()
      .route('**/api/v1/validacion.json', (r) =>
        r.fulfill({ contentType: 'application/json', body: EJ('validacion_estaciones.json') }),
      )
    await page
      .context()
      .route('**/api/v1/grilla.json', (r) =>
        r.fulfill({ contentType: 'application/json', body: EJ('grilla_normal.json') }),
      )
    await page.reload()
    await page.locator('section[aria-labelledby="t-ciencia"]').screenshot(foto('ciencia'))
    await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
    await page.getByLabel('Hora del mapa').fill('10')
    await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
    // del título del mapa a la lectura de la celda, en coordenadas de la página (no de la ventana)
    const clip = await page.evaluate(() => {
      const sec = document.querySelector('section[aria-labelledby="t-mapa"]') as HTMLElement
      const a = (sec.querySelector('h2') as HTMLElement).getBoundingClientRect()
      const b = (sec.querySelector('p[aria-live]') as HTMLElement).getBoundingClientRect()
      return { x: a.x, y: a.y + scrollY, width: sec.getBoundingClientRect().width, height: b.bottom - a.top }
    })
    await page.screenshot({ ...foto('mapa'), fullPage: true, clip })

    if (esquema === 'dark') return
    // Las capturas recién hechas se sirven desde disco (el build en preview puede ser anterior).
    await page.route('**/manual/*.png', (r) =>
      r.fulfill({
        contentType: 'image/png',
        body: readFileSync(new URL(`manual/${new URL(r.request().url()).pathname.split('/').pop()}`, PUBLICO)),
      }),
    )
    await page.emulateMedia({ colorScheme: 'light', media: 'print' })
    await page.goto('/manual.html')
    await page.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth > 0))
    await page.pdf({ path: new URL('manual.pdf', PUBLICO).pathname, format: 'A4', printBackground: true })
  })

test('el manual carga sus capturas y es accesible', async ({ page }) => {
  await page.goto('/manual.html')
  await expect(page.getByRole('heading', { name: 'Manual de uso' })).toBeVisible()
  expect(await page.evaluate(() => [...document.images].every((i) => i.complete && i.naturalWidth > 0))).toBe(true)
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  expect((await page.request.get('/manual.pdf')).headers()['content-type']).toContain('pdf')
})

test('el manual se encuentra al pie y en el asistente', async ({ page }) => {
  await abrir(page)
  await page.getByRole('link', { name: 'Manual de uso' }).click()
  await expect(page).toHaveURL(/manual/)
  await page.goBack()
  await page.getByRole('button', { name: /Pregúntale/ }).click()
  await expect(page.getByRole('link', { name: 'Manual de uso' }).first()).toBeVisible()
})
