import { expect, test } from '@playwright/test'
import { abrir } from './apoyo'

// El teléfono es el uso real (campo, sol, una mano): barra de abajo, objetivos de 44 px y una cinta que se desliza.
test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })

test('el índice es la barra de abajo, con 4 destinos y «Pregúntale» de quinto, al alcance del pulgar', async ({
  page,
}) => {
  await abrir(page)
  const barra = page.getByRole('navigation', { name: 'Secciones de la página' })
  await expect(barra.getByRole('link')).toHaveText(['Hoy', 'Hora por hora', 'Tu chacra', 'Más'])
  const caja = await barra.boundingBox()
  expect((caja?.y ?? 0) + (caja?.height ?? 0)).toBeCloseTo(844, 0) // pegada al borde de abajo
  for (const l of await barra.getByRole('link').all())
    expect((await l.boundingBox())?.height).toBeGreaterThanOrEqual(44)
  // el asistente es el quinto destino de la barra: no hay botón flotante que tape la página
  const preguntale = barra.getByRole('button', { name: 'Pregúntale' })
  await expect(preguntale).toBeVisible()
  expect((await preguntale.boundingBox())?.height).toBeGreaterThanOrEqual(44)
  await expect(page.getByRole('button', { name: 'Pregúntale' })).toHaveCount(1)
  await preguntale.click()
  await expect(page.getByRole('heading', { name: 'Pregúntale al pronóstico' })).toBeVisible()
  await page.getByRole('button', { name: 'Cerrar el asistente' }).click()
  await expect(preguntale).toBeFocused() // el foco vuelve al botón que lo abrió
  // ir a «Hora por hora» deja ese destino marcado
  await barra.getByRole('link', { name: 'Hora por hora' }).click()
  await expect(
    barra.getByRole('listitem').filter({ has: page.getByRole('link', { name: 'Hora por hora' }) }),
  ).toHaveAttribute('aria-current', 'location')
})

test('los botones de la cinta miden 44 px, la página no se ensancha y la hora elegida queda a la vista', async ({
  page,
}) => {
  await abrir(page)
  const horas = page.getByRole('list', { name: 'Nuestro pronóstico' }).getByRole('button')
  await expect(horas).toHaveCount(12)
  for (const h of await horas.all()) expect((await h.boundingBox())?.width).toBeGreaterThanOrEqual(44)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  // una hora de la tarde, escondida a la derecha, se trae a la vista al elegirla desde otro lado (la tabla de 3 días)
  await page.locator('button[aria-label$="a las 15:00"]').first().dispatchEvent('click')
  const elegida = page.getByRole('button', { name: /^3 de la tarde: .*Ver el detalle/ })
  await expect(elegida).toHaveAttribute('aria-pressed', 'true')
  await page.locator('#t-cinta').evaluate((e) => e.scrollIntoView({ block: 'start' }))
  await expect(elegida).toBeInViewport({ ratio: 1 }) // el scroller lo trajo a la vista: ni cortado por la orilla
})

test('el arco deja pasar el scroll vertical del dedo y el texto de la página no baja de 12 px', async ({ page }) => {
  await abrir(page)
  expect(await page.locator('.arco').evaluate((e) => getComputedStyle(e).touchAction)).toBe('pan-y')
  const chico = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('body *')]
      .filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent?.trim()))
      .filter((e) => e.getBoundingClientRect().width > 0 && !e.closest('svg'))
      .filter((e) => Number.parseFloat(getComputedStyle(e).fontSize) < 12)
      .map((e) => `${e.tagName} ${e.textContent?.trim().slice(0, 20)}`),
  )
  expect(chico).toEqual([])
})
