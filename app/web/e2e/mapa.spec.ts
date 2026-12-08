import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { abrir } from './apoyo'

const GRILLA = readFileSync(new URL('../../contrato/ejemplos/grilla_normal.json', import.meta.url), 'utf8')
const PRONOSTICO = JSON.parse(
  readFileSync(new URL('../../contrato/ejemplos/pronostico_normal.json', import.meta.url), 'utf8'),
)

async function conMapa(page: Page, grilla = GRILLA) {
  await abrir(page) // abrir() limpia las rutas: la de la grilla va después
  await page
    .context()
    .route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: grilla }))
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
}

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
    await expect(page.getByRole('img', { name: /a las 3 de la tarde, no fumigues \(nuestro modelo\)/ })).toBeVisible()
    // los tres lienzos tienen dibujo (no están en blanco); las partículas solo corren a la vista
    await page.getByRole('img', { name: 'Viento de nuestro modelo (3 km)' }).scrollIntoViewIfNeeded()
    await page.waitForTimeout(400)
    const pintados = await page.locator('canvas').evaluateAll((cs) =>
      cs.map((c) => {
        const d = (c as HTMLCanvasElement).getContext('2d')?.getImageData(0, 0, 175, 350).data ?? []
        return new Set(Array.from(d).filter((_, i) => i % 4 === 0)).size > 3
      }),
    )
    expect(pintados).toEqual([true, true, true])
    const r = await new AxeBuilder({ page })
      .include('#t-mapa')
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze()
    expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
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

test('conmutador modelo / pronóstico global sobre la misma grilla, con la cifra de cambio', async ({ page }) => {
  await conMapa(page)
  await expect(page.getByText(/el modelo cambia la clase en el \d+\s% de las celdas/)).toBeVisible()
  await page.getByText('Pronóstico global (27 km)', { exact: true }).first().click()
  await expect(page.getByRole('img', { name: /\(pronóstico global\)\.$/ })).toBeVisible()
  await expect(page.getByText(/según pronóstico global/)).toBeVisible()
  // con el teclado: flechas sobre los radios
  await page.getByRole('radio', { name: 'Pronóstico global (27 km)' }).focus()
  await page.keyboard.press('ArrowLeft')
  await expect(page.getByRole('img', { name: /\(nuestro modelo\)\.$/ })).toBeVisible()
})

test('tocar un pueblo en el mapa lo elige; tocar una zona muestra su dato', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 1600 })
  await conMapa(page)
  const cv = page.getByRole('img', { name: /^Mapa de 3 km/ })
  const caja = await cv.boundingBox()
  if (!caja) throw new Error('sin mapa')
  const [i, j] = PRONOSTICO.pueblos.Yungay.pixel as [number, number]
  await cv.click({ position: { x: ((j + 0.5) / 35) * caja.width, y: caja.height - ((i + 0.5) / 70) * caja.height } })
  await expect(page.getByRole('combobox', { name: 'Pueblo' })).toHaveValue('yungay')
  await expect(page).toHaveURL(/pueblo=yungay/)
  await cv.click({ position: { x: 5, y: 5 } })
  await expect(page.getByText(/^Celda tocada: a [\d.,\s]+ m, /)).toBeVisible()
})

test('grilla vieja sin clase_gfs: no hay conmutador y el mapa del modelo funciona', async ({ page }) => {
  const g = JSON.parse(GRILLA)
  for (const h of g.horas) delete h.clase_gfs
  await conMapa(page, JSON.stringify(g))
  await expect(page.getByRole('radio', { name: /Pronóstico global/ })).toHaveCount(0)
  await expect(page.getByText(/Se puede fumigar en el \d+\s% de la región según nuestro modelo\./)).toBeVisible()
})

test('con «global» elegido, una hora sin clase_gfs vuelve a nuestro modelo (no rotula al global lo que es del modelo)', async ({
  page,
}) => {
  const g = JSON.parse(GRILLA)
  for (const h of g.horas) if (h.t === '2026120813') delete h.clase_gfs // 8 de la mañana en Lima
  await conMapa(page, JSON.stringify(g))
  await page.getByText('Pronóstico global (27 km)', { exact: true }).first().click()
  await expect(page.getByRole('img', { name: /\(pronóstico global\)\.$/ })).toBeVisible()
  await page.getByLabel('Hora del mapa').fill('8')
  await expect(page.getByRole('img', { name: /a las 8 de la mañana.*\(nuestro modelo\)\.$/ })).toBeVisible()
  await expect(page.getByText(/según nuestro modelo\./)).toBeVisible()
  await expect(page.getByText(/según el pronóstico global/)).toHaveCount(0)
})

test('tema «del teléfono»: si el teléfono pasa a oscuro, el mapa se vuelve a pintar', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'light' })
  await conMapa(page)
  const lienzo = page.getByRole('img', { name: /^Mapa de 3 km/ })
  const antes = await lienzo.evaluate((c) => (c as HTMLCanvasElement).toDataURL())
  await page.emulateMedia({ colorScheme: 'dark' })
  await expect.poll(() => lienzo.evaluate((c) => (c as HTMLCanvasElement).toDataURL())).not.toBe(antes)
})

test('mapa en oscuro: accesible', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await conMapa(page)
  const r = await new AxeBuilder({ page })
    .include('#t-mapa')
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  await page.locator('section[aria-labelledby="t-mapa"]').screenshot({ path: 'e2e/capturas/mapa_oscuro.png' })
})

test('sin señal al abrir el mapa: avisa y deja reintentar', async ({ page }) => {
  await abrir(page)
  await page.context().route('**/assets/Mapa-*.js', (r) => r.abort('internetdisconnected'))
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByText('Sin señal: no se pudo abrir el mapa. Prueba otra vez.')).toBeVisible()
  await page.context().unroute('**/assets/Mapa-*.js')
  await page
    .context()
    .route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: GRILLA }))
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
})

test('el viento del pueblo en el mapa es el mismo de la cinta (Carhuaz 8:00, 3 km/h)', async ({ page }) => {
  await conMapa(page)
  await page.getByLabel('Hora del mapa').fill('8')
  await expect(page.getByText(/^Dónde se puede fumigar a las 8 de la mañana/)).toBeVisible()
  await expect(page.getByText(/casi no hay viento/)).toHaveCount(0)
  await expect(page.locator('p[aria-live]').filter({ hasText: /^Carhuaz:/ })).toContainText('viento 3 km/h hacia el')
})

// Teselas de satélite y topográfico: nunca a la red en las pruebas, un PNG de 1×1.
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
  'base64',
)
const TESELAS = /arcgisonline\.com|opentopomap\.org/

test('tres vistas del mapa: pestañas con teclado, relieve 3D y mapa real (cada una se baja al elegirla)', async ({
  page,
}) => {
  const trozos: string[] = []
  page.on('request', (r) => trozos.push(r.url()))
  await conMapa(page)
  let teselas = 0
  await page.context().route(TESELAS, (r) => {
    teselas++
    return r.fulfill({ contentType: 'image/png', body: PNG })
  })
  const tabs = page.getByRole('tablist', { name: 'Cómo ver el mapa' }).getByRole('tab')
  await expect(tabs).toHaveText(['Mapa 3 km', 'Relieve 3D', 'Mapa real'])
  await expect(tabs.first()).toHaveAttribute('aria-selected', 'true')
  expect(trozos.filter((u) => /Relieve3D|MapaReal/.test(u))).toEqual([]) // nada se baja si nadie lo pide

  await page.getByRole('tab', { name: 'Relieve 3D' }).click()
  await expect(page.getByRole('tab', { name: 'Relieve 3D' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toHaveCount(0)
  const relieve = page.getByRole('img', { name: /^Relieve 3D: Carhuaz a las 10 de la mañana/ })
  const aviso = page.getByText('Tu equipo no puede mostrar el relieve 3D. Usa el mapa de 3 km.')
  await expect(relieve.or(aviso)).toBeVisible()
  if (await relieve.isVisible()) {
    await page.getByLabel('Hora del mapa').fill('15')
    await expect(page.getByRole('img', { name: /^Relieve 3D: Carhuaz a las 3 de la tarde, no fumigues/ })).toBeVisible()
  }

  // flechas del teclado entre pestañas; al volver al mapa de 3 km, el lienzo se pinta otra vez
  await page.getByRole('tab', { name: 'Relieve 3D' }).press('ArrowLeft')
  await expect(page.getByRole('tab', { name: 'Mapa 3 km' })).toBeFocused()
  const plano = page.getByRole('img', { name: /^Mapa de 3 km/ })
  await expect
    .poll(() =>
      plano.evaluate((c) => {
        const d = (c as HTMLCanvasElement).getContext('2d')?.getImageData(0, 0, 175, 350).data ?? []
        return new Set(Array.from(d).filter((_, i) => i % 4 === 0)).size
      }),
    )
    .toBeGreaterThan(3)
  await page.getByRole('tab', { name: 'Mapa 3 km' }).press('End')
  await expect(page.getByRole('tab', { name: 'Mapa real' })).toBeFocused()
  await expect(page.getByRole('tab', { name: 'Mapa real' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.locator('.leaflet-container')).toBeVisible()
  await expect(page.locator('.leaflet-control-attribution')).toContainText(
    'Imágenes © Esri, Maxar, Earthstar Geographics',
  )
  await expect(page.getByText(/© OpenStreetMap/).first()).toBeVisible()
  await expect(page.locator('.leaflet-image-layer')).toHaveCount(1) // cuadros de 3 km de la hora
  await page.getByLabel('Ver cuadros de 3 km').uncheck()
  await expect(page.locator('.leaflet-image-layer')).toHaveCount(0)
  await page.getByLabel('Topográfico').check()
  await expect(page.locator('.leaflet-control-attribution')).toContainText('estilo © OpenTopoMap (CC-BY-SA)')
  await expect.poll(() => teselas).toBeGreaterThan(0)
  const r = await new AxeBuilder({ page })
    .include('#t-mapa')
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  // a zoom 12 solo se ve Carhuaz: se aleja y se toca otro pueblo
  await page.getByRole('button', { name: 'Alejar' }).click()
  await page.getByRole('button', { name: 'Yungay', exact: true }).click()
  await expect(page.getByRole('combobox', { name: 'Pueblo' })).toHaveValue('yungay')

  await page.getByRole('tab', { name: 'Mapa real' }).press('Home')
  await expect(page.getByRole('tab', { name: 'Mapa 3 km' })).toBeFocused()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km: en Yungay/ })).toBeVisible()
  await expect(page.locator('.leaflet-container')).toHaveCount(0)
})

test('«Ver el día»: la hora del mapa avanza sola hasta las 5 de la tarde y se puede pausar; temperatura con su barrido', async ({
  page,
}) => {
  await conMapa(page, GRILLA)
  const hora = page.getByLabel('Hora del mapa')
  await hora.fill('15')
  await page.getByRole('button', { name: 'Ver el día' }).click()
  await expect(hora).toHaveValue('17', { timeout: 4000 })
  await expect(page.getByRole('button', { name: 'Ver el día' })).toHaveAttribute('aria-pressed', 'false')
  await page.getByText('Temperatura', { exact: true }).first().click()
  await expect(page.locator('svg.barrido g').first()).toBeAttached()
})

test('tu chacra: tocar un cuadro del mapa da sus horas de los 3 días frente al pueblo, y se recuerda', async ({
  page,
}) => {
  await conMapa(page)
  const cv = page.getByRole('img', { name: /^Mapa de 3 km/ })
  const caja = await cv.boundingBox()
  if (!caja) throw new Error('sin mapa')
  // a media altura: arriba, el índice fijo puede tapar el borde del mapa
  await cv.click({ position: { x: caja.width * 0.15, y: caja.height * 0.5 } })
  await page.getByRole('button', { name: 'Ver las horas de esta chacra en los 3 días' }).click()
  const s = page.locator('section[aria-labelledby="t-chacra"]')
  await expect(s.getByRole('img', { name: /^Corte del terreno: .+ y tu chacra a/ })).toBeVisible()
  await expect(s.getByRole('img', { name: /^Tu chacra, / })).toHaveCount(3)
  await page.reload()
  await expect(s.getByRole('img', { name: /^Tu chacra, / })).toHaveCount(3)
})
