import { cleanup, fireEvent, render, screen } from '@testing-library/preact'
import { afterEach, describe, expect, it } from 'vitest'
import normal from '../../../contrato/ejemplos/pronostico_normal.json'
import type { Dia, Pronostico } from '../lib/contrato'
import { Cinta } from './Cinta'
import { Guia, guiaAbierta } from './Guia'
import { aplicarTema, BotonTema } from './Tema'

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
