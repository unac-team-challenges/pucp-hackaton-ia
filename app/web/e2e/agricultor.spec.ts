import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { abrir, masFormas } from './apoyo'

const ANCHOS = [320, 390, 768, 1440] as const

for (const ancho of ANCHOS) {
  test(`se lee en ${ancho} px sin scroll horizontal`, async ({ page }) => {
    await page.setViewportSize({ width: ancho, height: 900 })
    await abrir(page)
    await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await page.screenshot({ path: `e2e/capturas/agricultor_${ancho}.png`, fullPage: true })
  })
}

for (const esquema of ['light', 'dark'] as const) {
  test(`sin fallas de accesibilidad WCAG AA (${esquema})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: esquema })
    const axe = () => new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    await abrir(page, 'normal', '/?pueblo=carhuaz', false) // primera visita: la invitación
    await expect(page.getByText('¿Primera vez?').first()).toBeVisible()
    expect((await axe()).violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
    await page.getByRole('button', { name: 'Ver los 3 pasos' }).click() // y con la guía abierta
    await expect(page.getByRole('dialog')).toBeVisible()
    expect((await axe()).violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
    await page.screenshot({ path: `e2e/capturas/guia_${esquema}.png` })
  })

  test(`con los grupos de «Para saber más» cerrados, como llega la primera visita (${esquema})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: esquema })
    await abrir(page, 'normal', '/?pueblo=carhuaz', true, false)
    await expect(page.locator('details.grupo[open]')).toHaveCount(0)
    const v = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
    expect(v.violations.map((x) => `${x.id}: ${x.nodes.length}`)).toEqual([])
  })
}

test('estados: sin ventana, muy viejo y caído', async ({ page }) => {
  await abrir(page, 'sin_ventana')
  await expect(page.getByText('✕ Hoy no hay hora buena')).toBeVisible()
  await abrir(page, 'muy_viejo')
  await expect(page.getByRole('alert')).toContainText('no lo uses')
  await expect(page.getByRole('list', { name: 'Nuestro pronóstico' })).toHaveCount(0) // sin cinta: no hay veredicto viejo
  await abrir(page, 'caido')
  await expect(page.getByRole('alert')).toContainText('503')
})

test('con teclado: cambiar de pueblo y de día, y el enlace se puede compartir', async ({ page }) => {
  await abrir(page)
  await page.getByRole('combobox', { name: 'Pueblo' }).focus()
  await page.keyboard.press('ArrowDown') // Carhuaz → Yungay
  await expect(page).toHaveURL(/pueblo=yungay/)
  const manana = page.locator('fieldset').getByRole('button', { name: /miércoles 9/i })
  await manana.focus()
  await page.keyboard.press('Enter')
  await expect(manana).toHaveAttribute('aria-pressed', 'true')
})

test('la cinta se oye hora por hora', async ({ page }) => {
  await abrir(page)
  const horas = page.getByRole('list', { name: 'Nuestro pronóstico' }).getByRole('listitem')
  await expect(horas).toHaveCount(12)
  await expect(horas.first()).toHaveAttribute('aria-label', /^6 de la mañana: /)
})

test.describe('con service worker', () => {
  test.use({ serviceWorkers: 'allow' })
  test('sin señal: la página y el último pronóstico siguen ahí', async ({ page, context }) => {
    await abrir(page)
    await page.evaluate(() => navigator.serviceWorker.ready)
    await page.reload() // ahora el service worker controla la página y guarda el pronóstico
    await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
    await context.setOffline(true)
    await page.reload()
    await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
  })
  test('sin señal: el afiche de otro pueblo (con ?pueblo=) abre el afiche, no la portada', async ({
    page,
    context,
  }) => {
    await abrir(page)
    await page.evaluate(() => navigator.serviceWorker.ready)
    await page.reload()
    await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
    await context.setOffline(true)
    await page.goto('/afiche.html?pueblo=yungay')
    await expect(page.getByRole('heading', { name: '¿A qué hora fumigar en Yungay?' })).toBeVisible()
    await expect(page.locator('main svg')).toBeVisible() // el QR viene de un import() perezoso
  })
  test('al instalar se guardan también las fuentes y los trozos perezosos (antes de que la página los pida)', async ({
    page,
  }) => {
    await abrir(page)
    // la primera carga no pasa por el service worker: lo guardado hasta aquí es solo lo del install
    const urls = await page.evaluate(async () => {
      await navigator.serviceWorker.ready
      const c = await caches.open((await caches.keys())[0] as string)
      return (await c.keys()).map((r) => new URL(r.url).pathname)
    })
    expect(urls.filter((u) => u.endsWith('.woff2'))).toHaveLength(2)
    expect(urls.some((u) => /^\/assets\/dist-[\w-]+\.js$/.test(u))).toBe(true) // uqr, pedido con import() desde qr-*.js
    // el relieve 3D (three) y el mapa real (Leaflet) pesan ~190 KB comprimidos: solo se bajan si alguien los abre
    expect(urls.filter((u) => /\/(Relieve3D|MapaReal)-/.test(u))).toEqual([])
  })
})

test('acciones: texto para radio al portapapeles, calendario y tabla de pueblos en CSV', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await abrir(page)
  await masFormas(page)
  await page.getByRole('button', { name: 'Texto para radio' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Texto para radio copiado.' })).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^Para Carhuaz, este martes 8/)
  await masFormas(page)
  const [ics] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Agregar al calendario' }).click(),
  ])
  expect(ics.suggestedFilename()).toBe('fumigar-carhuaz-2026-12-08.ics')
  await expect(page.getByRole('table', { name: /por pueblo/ }).getByRole('row')).toHaveCount(11)
  const [hoja] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Bajar CSV' }).click(),
  ])
  expect(hoja.suggestedFilename()).toBe('alli-pueblos.csv')
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze()
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
})

test('con el almacenamiento bloqueado la página igual funciona', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'localStorage', {
      get() {
        throw new DOMException('bloqueado', 'SecurityError')
      },
    })
  })
  await abrir(page, 'normal', '/?pueblo=carhuaz', false)
  await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
  await expect(page.getByText('¿Primera vez?').first()).toBeVisible() // sin almacenamiento no sabe que ya se vio: invita, no tapa
  await page.getByRole('button', { name: /^Cambiar a tema/ }).click() // no rompe aunque no pueda guardar
})

test('pueblo desconocido en el enlace: muestra Huaraz', async ({ page }) => {
  await abrir(page, 'normal', '/?pueblo=lima')
  await expect(page.getByRole('combobox', { name: 'Pueblo' })).toHaveValue('huaraz')
})

test('leer en voz alta (voz es-* del sistema) e instalar cuando el navegador lo ofrece', async ({ page }) => {
  await page.addInitScript(() => {
    const dichos: string[] = []
    ;(window as unknown as { dichos: string[] }).dichos = dichos
    const voz = { lang: 'es-US', name: 'falsa' }
    // el Utterance real exige una SpeechSynthesisVoice de verdad
    ;(window as unknown as { SpeechSynthesisUtterance: unknown }).SpeechSynthesisUtterance = class {
      constructor(public text: string) {}
    }
    Object.defineProperty(window, 'speechSynthesis', {
      value: {
        getVoices: () => [{ lang: 'en-US', name: 'en' }, voz],
        addEventListener: () => {},
        cancel: () => {},
        speak: (u: { text: string }) => dichos.push(u.text),
      },
    })
  })
  await abrir(page)
  await masFormas(page)
  await page.getByRole('button', { name: 'Leer en voz alta' }).click()
  const dichos = await page.evaluate(() => (window as unknown as { dichos: string[] }).dichos)
  expect(dichos[0]).toMatch(/^Para Carhuaz, este martes 8, la mejor hora para fumigar es/)

  await masFormas(page)
  await expect(page.getByRole('button', { name: 'Instalar en el teléfono' })).toHaveCount(0)
  await page.evaluate(() => {
    const e = new Event('beforeinstallprompt') as Event & { prompt: () => Promise<void> }
    e.prompt = async () => {
      document.body.dataset.instalado = '1'
    }
    window.dispatchEvent(e)
  })
  await page.getByRole('button', { name: 'Instalar en el teléfono' }).click()
  await expect(page.locator('body')).toHaveAttribute('data-instalado', '1')
  await masFormas(page)
  await expect(page.getByRole('button', { name: 'Instalar en el teléfono' })).toHaveCount(0)
})

test('sin voz en castellano no aparece el botón', async ({ page }) => {
  await page.addInitScript(() =>
    Object.defineProperty(window, 'speechSynthesis', {
      value: { getVoices: () => [{ lang: 'en-US' }], addEventListener: () => {}, cancel: () => {}, speak: () => {} },
    }),
  )
  await abrir(page)
  await expect(page.getByText(/✔ Fumiga de/)).toBeVisible()
  await masFormas(page)
  await expect(page.getByRole('button', { name: 'Texto para radio' })).toBeVisible() // el panel sí se abrió
  await expect(page.getByRole('button', { name: 'Leer en voz alta' })).toHaveCount(0)
  await expect(page.getByText('El siguiente llega hacia las 12:00.', { exact: false })).toBeVisible()
})

test('primera visita en el teléfono: una invitación, no un diálogo; la guía son 3 pasos y no mueve la página', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await abrir(page, 'normal', '/', false)
  await expect(page.getByRole('complementary', { name: 'Guía para la primera visita' })).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.getByRole('button', { name: 'Ver los 3 pasos' }).click()
  await expect(page.getByText('Paso 1 de 3')).toBeVisible()
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('ArrowRight')
  await expect(page.getByText('Paso 3 de 3')).toBeVisible()
  await page.getByRole('button', { name: 'Listo, a fumigar' }).click()
  await expect(page.getByRole('complementary', { name: 'Guía para la primera visita' })).toHaveCount(0)
})
