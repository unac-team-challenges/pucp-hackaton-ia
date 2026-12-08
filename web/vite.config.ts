import preact from '@preact/preset-vite'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vitest/config'

// Dominio para URLs absolutas (og:image): en Vercel viene solo; en local queda vacío y la URL, relativa.
process.env.VITE_SITIO ??= process.env.VERCEL_PROJECT_PRODUCTION_URL
  ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
  : ''

export default defineConfig({
  plugins: [preact(), tailwindcss()],
  // En local, la API se sirve desde la salida del motor; en Vercel la copia el workflow a public/api/v1.
  server: { host: '127.0.0.1', port: 5173 },
  build: {
    target: 'es2022',
    sourcemap: true,
    rollupOptions: {
      input: {
        inicio: 'index.html',
        manual: 'manual.html',
        como: 'como-funciona.html',
        terminos: 'terminos.html',
        estado: 'estado.html',
        afiche: 'afiche.html',
        lab: 'lab.html', // laboratorio visual: noindex, sin enlace ni precache
      },
    },
  },
  test: { environment: 'jsdom', include: ['src/**/*.test.{ts,tsx}'] },
})
