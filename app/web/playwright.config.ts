import { defineConfig, devices } from '@playwright/test'

const PORT = process.env.PORT ?? '4173' // otro puerto para correr en paralelo con otra copia del repo

// E2E sobre el build de producción (vite preview) con el contrato v1 servido desde contrato/ejemplos y el reloj fijo.
export default defineConfig({
  testDir: 'e2e',
  outputDir: 'e2e/.resultados',
  fullyParallel: true,
  workers: 2,
  // Las capturas @visual dependen de las fuentes del sistema: solo corren en el contenedor (pnpm visual, e2e/visual.sh).
  grepInvert: process.env.VISUAL ? undefined : /@visual/,
  reporter: [['list'], ['html', { outputFolder: 'e2e/.informe', open: 'never' }]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    locale: 'es-PE',
    timezoneId: 'America/Lima',
    trace: 'retain-on-failure',
    serviceWorkers: 'block',
  },
  webServer: {
    command: `pnpm build && pnpm preview --port ${PORT} --strictPort`,
    url: `http://127.0.0.1:${PORT}`,
    reuseExistingServer: false,
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})
