import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { abrir, masFormas } from './apoyo'

// Las cabeceras de vercel.json no existen en `vite preview`: aquí se aplican a cada documento para probar la CSP real.
const VERCEL = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'))
const CSP = VERCEL.headers[0].headers.find((h: { key: string }) => h.key === 'Content-Security-Policy').value as string
const GRILLA = readFileSync(new URL('../../contrato/ejemplos/grilla_normal.json', import.meta.url), 'utf8')
const PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=' // 1×1

test('con la CSP de vercel.json nada se bloquea: portada, mapa, QR y las 5 páginas', async ({ page }) => {
  const violaciones: string[] = []
  page.on('console', (m) => {
    if (/Content.Security.Policy|Refused to/i.test(m.text())) violaciones.push(m.text())
  })
  page.on('pageerror', (e) => violaciones.push(e.message))
  await abrir(page)
  await page.context().route('**/*', async (r) => {
    if (r.request().resourceType() !== 'document') return r.fallback()
    const res = await r.fetch()
    return r.fulfill({ response: res, headers: { ...res.headers(), 'content-security-policy': CSP } })
  })
  await page
    .context()
    .route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: GRILLA }))
  await page.reload()
  await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.dataset.tema ?? 'sistema')).toBe('sistema')
  expect(await page.evaluate(() => document.fonts.check('16px "Atkinson Hyperlegible Next"'))).toBe(true)
  await page.getByRole('button', { name: 'Ver el mapa y el viento' }).click()
  await expect(page.getByRole('img', { name: /^Mapa de 3 km/ })).toBeVisible()
  // relieve 3D (WebGL) y mapa real: las teselas pasan por la CSP del navegador y luego se sirven sin red
  await page.getByRole('tab', { name: 'Relieve 3D' }).click()
  await expect(
    page.getByRole('img', { name: /^Relieve 3D/ }).or(page.getByText(/no puede mostrar el relieve/)),
  ).toBeVisible()
  let teselas = 0
  await page.context().route(/arcgisonline\.com|opentopomap\.org/, (r) => {
    teselas++
    return r.fulfill({ contentType: 'image/png', body: Buffer.from(PNG, 'base64') })
  })
  await page.getByRole('tab', { name: 'Mapa real' }).click()
  await expect(page.locator('.leaflet-image-layer')).toHaveCount(1)
  await page.getByLabel('Topográfico').check()
  await expect.poll(() => teselas).toBeGreaterThan(0)
  await masFormas(page)
  await page.getByRole('button', { name: 'Código QR' }).click()
  await expect(page.locator('dialog svg')).toBeVisible()
  await page.keyboard.press('Escape')
  for (const ruta of [
    '/manual.html',
    '/como-funciona.html',
    '/terminos.html',
    '/estado.html',
    '/afiche.html?pueblo=carhuaz',
  ])
    await page.goto(ruta)
  expect(violaciones).toEqual([])
})

test('el tema elegido a mano se respeta también en las otras páginas', async ({ page }) => {
  await abrir(page)
  await page.evaluate(() => localStorage.setItem('tema', 'oscuro'))
  for (const ruta of ['/manual.html', '/como-funciona.html', '/terminos.html', '/estado.html']) {
    await page.goto(ruta)
    expect(await page.evaluate(() => document.documentElement.dataset.tema)).toBe('oscuro')
  }
})

test('security.txt publicado', async ({ request }) => {
  const r = await request.get('/.well-known/security.txt')
  expect(r.ok()).toBe(true)
  expect(await r.text()).toMatch(/^Contact: https:\/\/github\.com\/.+\/security\/advisories\/new$/m)
})

test('al compartir el enlace (WhatsApp, Facebook): tarjeta con título, descripción e imagen 1200×630', async ({
  page,
  request,
}) => {
  await abrir(page)
  const meta = (p: string) => page.locator(`meta[property="${p}"], meta[name="${p}"]`).getAttribute('content')
  expect(await meta('og:title')).toBe('Alli · ¿A qué hora fumigo hoy?')
  expect(await meta('og:description')).toMatch(/3 km/)
  expect(await meta('og:locale')).toBe('es_PE')
  expect(await meta('twitter:card')).toBe('summary_large_image')
  const img = (await meta('og:image')) ?? ''
  expect(img).toMatch(/\/og\.png$/)
  expect(await meta('og:image:alt')).toBeTruthy()
  const r = await request.get(new URL(img, page.url()).pathname)
  expect(r.headers()['content-type']).toBe('image/png')
  const b = await r.body()
  expect([b.readUInt32BE(16), b.readUInt32BE(20)]).toEqual([1200, 630]) // ancho y alto del IHDR
})

test('con la Permissions-Policy de vercel.json, «Usar mi ubicación» de Tu chacra funciona', async ({ page }) => {
  const PP = VERCEL.headers[0].headers.find((h: { key: string }) => h.key === 'Permissions-Policy').value as string
  await page.context().grantPermissions(['geolocation'])
  await page.context().setGeolocation({ latitude: -9.29, longitude: -77.62 }) // cerca de Carhuaz
  await abrir(page)
  await page.context().route('**/*', async (r) => {
    if (r.request().resourceType() !== 'document') return r.fallback()
    const res = await r.fetch()
    return r.fulfill({ response: res, headers: { ...res.headers(), 'permissions-policy': PP } })
  })
  await page
    .context()
    .route('**/api/v1/grilla.json', (r) => r.fulfill({ contentType: 'application/json', body: GRILLA }))
  await page.reload()
  const s = page.locator('section[aria-labelledby="t-chacra"]')
  await s.getByRole('button', { name: 'Usar mi ubicación' }).click()
  await expect(s.getByRole('img', { name: /^Tu chacra, / })).toHaveCount(3)
})
