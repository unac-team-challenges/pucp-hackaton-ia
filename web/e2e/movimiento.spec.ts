import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { abrir } from './apoyo'

const GRILLA = readFileSync(new URL('../../contrato/ejemplos/grilla_normal.json', import.meta.url), 'utf8')
const tarjeta = (p: Page, id: string) => p.locator(`#${id}`)

test('vista previa de un día al pasar el ratón y al llegar con Tab; nada ensancha la página', async ({ page: p }) => {
  await p.setViewportSize({ width: 1280, height: 900 })
  await abrir(p)
  const t = tarjeta(p, 'previa-dia-2026-12-10')
  await expect(t).toBeHidden()
  await p.getByRole('button', { name: /^jueves 10$/i }).hover()
  await expect(t).toBeVisible()
  await expect(t).toContainText(/Hora buena: de \d+:00 a \d+:00|Sin hora buena/)
  await expect(t.locator('span.grid > span')).toHaveCount(12)
  await p.mouse.move(5, 5)
  await expect(t).toBeHidden()
  // teclado: la misma información como descripción del botón
  await p.getByRole('button', { name: /^miércoles 9$/i }).focus()
  await p.keyboard.press('Tab')
  await expect(tarjeta(p, 'previa-dia-2026-12-10')).toBeVisible()
  await expect(p.getByRole('button', { name: /^jueves 10$/i })).toHaveAccessibleDescription(/Hora buena|Sin hora buena/)
  expect(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

test('la hora elegida (ratón sobre la cinta, toque o arco) muestra su detalle y mueve el sol', async ({ page: p }) => {
  await p.setViewportSize({ width: 1280, height: 900 })
  await abrir(p)
  const nueve = p.getByRole('button', { name: /^9 de la mañana: .*Ver el detalle$/ })
  await nueve.hover()
  await expect(nueve).toHaveAttribute('aria-pressed', 'true')
  await expect(p.getByText(/^A las 9 de la mañana:/)).toBeVisible()
  await expect(p.getByText(/Aire: ΔT [\d,]+ °C .*Viento: .*humedad \d+ %/)).toBeVisible()
  // con el teclado también: Tab hasta otra hora y Enter
  await p.getByRole('button', { name: /^3 de la tarde: .*Ver el detalle$/ }).focus()
  await p.keyboard.press('Enter')
  await expect(p.getByText(/^A las 3 de la tarde:/)).toBeVisible()
})

test('«Leer el paper» adelanta título, revista y qué propone', async ({ page: p }) => {
  await p.setViewportSize({ width: 1280, height: 900 })
  await abrir(p)
  const enlace = p.getByRole('link', { name: /Leer el paper/ })
  await enlace.scrollIntoViewIfNeeded()
  await enlace.hover()
  await expect(p.locator('#previa-paper')).toBeVisible()
  await expect(enlace).toHaveAccessibleDescription(/lightweight alternative to the WRF model.*AI in Geosciences/s)
})

test('en el mapa, el ratón adelanta el dato de la celda o la respuesta del pueblo', async ({ page: p }) => {
  await p.setViewportSize({ width: 1280, height: 1400 })
  await abrir(p)
  await p.context().route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: GRILLA }))
  await p.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  const mapa = p.getByRole('img', { name: /^Mapa de 3 km/ })
  await expect(mapa).toBeVisible()
  await mapa.scrollIntoViewIfNeeded()
  const caja = await mapa.boundingBox()
  if (!caja) throw new Error('sin mapa')
  await p.mouse.move(caja.x + 30, caja.y + 60)
  await expect(p.locator('figure .previa-tarjeta')).toContainText(/Cuadro de 3 km a \d[\d\s]* m[✔!✕] .*°C.*Viento/)
  await p.mouse.move(caja.x - 20, caja.y)
  await expect(p.locator('figure .previa-tarjeta')).toHaveCount(0)
})

test('con «reducir movimiento»: sin animaciones ni transiciones de vista, y todo sigue accesible', async ({
  page: p,
}) => {
  await p.emulateMedia({ reducedMotion: 'reduce' })
  await abrir(p)
  const dur = await p
    .locator('[data-celda]')
    .first()
    .evaluate((e) => getComputedStyle(e).animationDuration)
  expect(dur).toBe('0s')
  await expect(p.locator('fieldset button').first()).toBeVisible()
  const usadas = await p.evaluate(() => {
    let n = 0
    const original = document.startViewTransition.bind(document)
    document.startViewTransition = ((...a: Parameters<typeof original>) => {
      n++
      return original(...a)
    }) as typeof original
    return new Promise<number>((r) => {
      ;(document.querySelector('fieldset button:not([aria-pressed="true"])') as HTMLButtonElement).click()
      setTimeout(() => r(n), 300)
    })
  })
  expect(usadas).toBe(0)
  const r = await new AxeBuilder({ page: p }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
})

test('al cambiar de día se usa una transición de vista (si el navegador la tiene)', async ({ page: p }) => {
  await abrir(p)
  await expect(p.locator('fieldset button').first()).toBeVisible()
  const usadas = await p.evaluate(() => {
    let n = 0
    const original = document.startViewTransition.bind(document)
    document.startViewTransition = ((...a: Parameters<typeof original>) => {
      n++
      return original(...a)
    }) as typeof original
    ;(document.querySelector('fieldset button:not([aria-pressed="true"])') as HTMLButtonElement).click()
    return n
  })
  expect(usadas).toBe(1)
  await expect(p.locator('fieldset button[aria-pressed="true"]')).not.toHaveText(/martes 8/i)
})
