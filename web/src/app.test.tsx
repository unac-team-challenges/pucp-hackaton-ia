import { cleanup, fireEvent, render, screen } from '@testing-library/preact'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import muyViejo from '../../contrato/ejemplos/pronostico_muy_viejo.json'
import normal from '../../contrato/ejemplos/pronostico_normal.json'
import sinVentana from '../../contrato/ejemplos/pronostico_sin_ventana.json'
import { App, error, pronostico } from './app'

const AHORA = new Date('2026-12-08T15:00:00Z')
const con = (doc: unknown) =>
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(doc))),
  )

describe('App', () => {
  afterEach(cleanup)
  beforeEach(() => {
    pronostico.value = null
    error.value = null
  })
  it('muestra la ventana de hoy', async () => {
    con(normal)
    render(<App ahora={AHORA} />)
    expect(await screen.findByText(/✔ Fumiga de \d+:00 a \d+:00/)).toBeTruthy()
    for (const n of ['Nuestro pronóstico', /Pronóstico global/, /Viento/])
      expect(screen.getByRole('list', { name: n })).toBeTruthy()
  })
  it('sin reloj fijo, la cuenta atrás avanza sola cada minuto', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'Date'] })
    vi.setSystemTime(new Date('2026-12-08T10:00:00Z')) // 5:00 en Lima; Huaraz fumiga de 6 a 8
    con(normal)
    render(<App />)
    expect(await screen.findByText('Empieza en 1 h')).toBeTruthy()
    vi.advanceTimersByTime(60_000)
    expect(await screen.findByText('Empieza en 59 min')).toBeTruthy()
    vi.useRealTimers()
  })
  it('al cambiar de día se conserva la hora elegida', async () => {
    localStorage.setItem('guia-vista', '1') // sin la guía de la primera visita encima
    Element.prototype.scrollIntoView ??= () => {}
    con(normal)
    render(<App ahora={AHORA} />)
    fireEvent.click(await screen.findByRole('button', { name: /^3 de la tarde: .*Ver el detalle/ }))
    const dias = screen.getByRole('group', { name: 'Día' })
    const otro = [...dias.querySelectorAll('button')].find((b) => b.getAttribute('aria-pressed') === 'false')
    if (!otro) throw new Error('no hay otro día')
    fireEvent.click(otro)
    await new Promise((r) => setTimeout(r, 0))
    expect(screen.getByRole('button', { name: /^3 de la tarde: .*Ver el detalle/, pressed: true })).toBeTruthy()
  })
  it('sin ventana', async () => {
    con(sinVentana)
    render(<App ahora={AHORA} />)
    expect(await screen.findByText('✕ Hoy no hay hora buena')).toBeTruthy()
  })
  it('muy viejo: no da veredicto', async () => {
    con(muyViejo)
    render(<App ahora={AHORA} />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/no lo uses/)
  })
  it('error de red visible', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('', { status: 503 })),
    )
    render(<App ahora={AHORA} />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/503/)
  })
  it('respuesta que no es JSON: mensaje entendible', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('<!doctype html>')),
    )
    render(<App ahora={AHORA} />)
    expect((await screen.findByRole('alert')).textContent).toMatch(/dañado/)
  })
})
