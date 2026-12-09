import { act, cleanup, fireEvent, render, screen } from '@testing-library/preact'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { abrirRecorrido, Recorrido, recorridoAbierto } from './Recorrido'

const IDS = ['pueblo', 'respuesta', 'consejos', 'cinta', 'viento', 'acciones', 'asistente']
const poner = (ids: string[]) => {
  for (const id of ids) {
    const el = document.createElement('div')
    el.dataset.guia = id
    document.body.append(el)
  }
}
const paso = () => screen.getByText(/^Paso \d+ de \d+$/).textContent
const btn = (n: string) => screen.getByRole('button', { name: n })

beforeEach(() => {
  Element.prototype.scrollIntoView = () => {}
  localStorage.clear()
  poner(IDS)
  act(() => abrirRecorrido())
})
afterEach(() => {
  cleanup()
  document.body.replaceChildren()
})

describe('Recorrido', () => {
  it('se abre en el primer paso con foco en la tarjeta', () => {
    render(<Recorrido />)
    expect(screen.getByRole('dialog', { name: 'Tu pueblo y tu día' })).toBeTruthy()
    expect(paso()).toBe('Paso 1 de 7')
    expect(screen.getByRole('dialog').contains(document.activeElement)).toBe(true)
  })

  it('mientras está abierto, el resto de la página queda inerte; al cerrar vuelve', () => {
    const pagina = document.createElement('main')
    const resto = document.createElement('section')
    pagina.append(resto)
    document.body.append(pagina)
    render(<Recorrido />, { container: pagina })
    expect(resto.hasAttribute('inert')).toBe(true)
    expect(screen.getByRole('dialog').hasAttribute('inert')).toBe(false)
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(resto.hasAttribute('inert')).toBe(false)
  })

  it('no pinta nada si está cerrado', () => {
    recorridoAbierto.value = false
    const { container } = render(<Recorrido />)
    expect(container.innerHTML).toBe('')
  })

  it('salta los pasos cuyo objetivo no existe', () => {
    document.querySelector('[data-guia="consejos"]')?.remove()
    document.querySelector('[data-guia="viento"]')?.remove()
    render(<Recorrido />)
    expect(paso()).toBe('Paso 1 de 5')
    for (let i = 0; i < 3; i++) fireEvent.click(btn('Siguiente'))
    expect(screen.getByRole('dialog', { name: 'Compártelo' })).toBeTruthy()
  })

  it('las secciones para técnicos no alargan el recorrido del agricultor', () => {
    poner(['confianza', 'tendencia', 'mapa', 'comparar', 'comparativa', 'preguntas', 'conecta', 'fuentes'])
    render(<Recorrido />)
    expect(paso()).toBe('Paso 1 de 7')
  })

  it('Siguiente y Anterior mueven el paso; las flechas también', () => {
    render(<Recorrido />)
    expect(screen.queryByRole('button', { name: 'Anterior' })).toBeNull()
    fireEvent.click(btn('Siguiente'))
    expect(paso()).toBe('Paso 2 de 7')
    fireEvent.keyDown(document, { key: 'ArrowRight' })
    expect(paso()).toBe('Paso 3 de 7')
    fireEvent.keyDown(document, { key: 'ArrowLeft' })
    fireEvent.click(btn('Anterior'))
    expect(paso()).toBe('Paso 1 de 7')
  })

  it('el último paso dice «Listo, a fumigar» y guarda al cerrar', () => {
    render(<Recorrido />)
    for (let i = 0; i < 6; i++) fireEvent.click(btn('Siguiente'))
    expect(screen.queryByRole('button', { name: 'Siguiente' })).toBeNull()
    fireEvent.click(btn('Listo, a fumigar'))
    expect(localStorage.getItem('guia-vista')).toBe('1')
    expect(recorridoAbierto.value).toBe(false)
  })

  it('Saltar y Esc cierran y guardan', () => {
    const { unmount } = render(<Recorrido />)
    fireEvent.click(btn('Saltar'))
    expect(localStorage.getItem('guia-vista')).toBe('1')
    expect(recorridoAbierto.value).toBe(false)
    unmount()
    localStorage.clear()
    act(() => abrirRecorrido())
    render(<Recorrido />)
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(localStorage.getItem('guia-vista')).toBe('1')
    expect(recorridoAbierto.value).toBe(false)
  })

  it('devuelve el foco a quien lo abrió', () => {
    const origen = document.createElement('button')
    document.body.append(origen)
    origen.focus()
    act(() => abrirRecorrido())
    render(<Recorrido />)
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(document.activeElement).toBe(origen)
  })

  it('en la primera visita se abre solo; con «guia-vista» no', async () => {
    vi.resetModules()
    expect((await import('./Recorrido')).recorridoAbierto.value).toBe(true)
    localStorage.setItem('guia-vista', '1')
    vi.resetModules()
    expect((await import('./Recorrido')).recorridoAbierto.value).toBe(false)
  })
})
