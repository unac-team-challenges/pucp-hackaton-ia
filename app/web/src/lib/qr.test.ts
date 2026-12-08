import { describe, expect, it } from 'vitest'
import { enlacePueblo, qrSvg } from './qr'

describe('qr', () => {
  it('SVG negro sobre blanco y distinto por pueblo', async () => {
    const a = await qrSvg(enlacePueblo('https://ejemplo.pe', 'carhuaz'))
    const b = await qrSvg(enlacePueblo('https://ejemplo.pe', 'yungay'))
    expect(a.startsWith('<svg')).toBe(true)
    expect(a).toContain('#000')
    expect(a).not.toBe(b)
  })
  it('el id va escapado en la URL', () => {
    expect(enlacePueblo('https://x.pe', 'san marcos')).toBe('https://x.pe/?pueblo=san%20marcos')
  })
})
