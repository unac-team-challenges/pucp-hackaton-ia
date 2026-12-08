import preact from '@preact/preset-vite'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vitest/config'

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
