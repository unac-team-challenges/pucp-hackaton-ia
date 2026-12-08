import { cleanup, fireEvent, render, screen } from '@testing-library/preact'
import { afterEach, describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import type { Dia, Pronostico, Pueblo } from '../lib/contrato'
import { Cinta } from './Cinta'
import { Guia, guiaAbierta } from './Guia'
import { aplicarTema, BotonTema } from './Tema'
import { Veredicto } from './Veredicto'

const dia = (normal as unknown as Pronostico).pueblos.Carhuaz?.dias[0] as Dia
afterEach(cleanup)

describe('Cinta', () => {
  it('una entrada por hora, leída en voz', () => {
    render(<Cinta dia={dia} />)
    const nuestras = screen.getByRole('list', { name: 'Nuestro pronóstico' }).querySelectorAll('li')
    expect(nuestras).toHaveLength(12)
    expect(nuestras[0]?.getAttribute('aria-label')).toMatch(/^6 de la mañana: (sí, fumiga|con cuidado|no fumigues)$/)
  })
})

describe('Tema', () => {
  it('rota sistema → claro → oscuro y lo guarda', () => {
    aplicarTema('sistema')
    render(<BotonTema />)
    fireEvent.click(screen.getByRole('button'))
    expect(document.documentElement.dataset.tema).toBe('claro')
    fireEvent.click(screen.getByRole('button'))
    expect(localStorage.getItem('tema')).toBe('oscuro')
    fireEvent.click(screen.getByRole('button'))
    expect(document.documentElement.dataset.tema).toBeUndefined()
  })
})

describe('Guía de primera vez', () => {
  it('3 pasos y no vuelve a salir', () => {
    localStorage.clear()
    guiaAbierta.value = true
    render(<Guia />)
    fireEvent.click(screen.getByText('Siguiente'))
    fireEvent.click(screen.getByText('Siguiente'))
    fireEvent.click(screen.getByText('Entendido'))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(localStorage.getItem('guia-vista')).toBe('1')
  })
})

describe('Cinta: viento', () => {
  it('una flecha por hora con rumbo hablado y la deriva de la ventana', () => {
    render(<Cinta dia={dia} />)
    const v = screen.getByRole('list', { name: /Viento/ }).querySelectorAll('li')
    expect(v).toHaveLength(12)
    expect(v[0]?.getAttribute('aria-label')).toMatch(/^6 de la mañana: (casi sin viento|\d+ km\/h hacia el \w+)$/)
    expect(screen.getByText(/(lleva el producto hacia el|Casi sin viento|cambia de rumbo)/)).toBeTruthy()
  })
})

describe('Veredicto', () => {
  const pb = (normal as unknown as Pronostico).pueblos.Carhuaz as Pueblo
  it('celda con su cota, confianza en 10 marcas y salto a otro día si hoy no hay hora', () => {
    const elegidas: string[] = []
    const hoy = { ...(pb.dias[0] as Dia), ventana: null }
    const conOtro = { ...pb, dias: [hoy, ...pb.dias.slice(1)] }
    render(<Veredicto dia={hoy} pueblo={conOtro} elegir={(f) => elegidas.push(f)} />)
    expect(screen.getByText(/celda de 3 km a \d/)).toBeTruthy()
    expect(screen.getByRole('img', { name: /^nuestro modelo: \d+ de cada 10 horas$/ })).toBeTruthy()
    // el ejemplo trae el jueves de 6 a 12: el botón lleva a ese día
    fireEvent.click(screen.getByRole('button', { name: /sí: fumiga de 6:00 a 12:00/ }))
    expect(elegidas).toEqual(['2026-12-10'])
  })
})
