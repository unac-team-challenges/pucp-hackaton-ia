import type { Dia, Pronostico, Pueblo } from './contrato'
import { fechaCorta } from './texto'

const hora = (h: number) => `${h}:00`
const ventana = (d: Dia) => (d.ventana ? `de ${hora(d.ventana[0])} a ${hora(d.ventana[1])}` : 'sin hora buena')

export const textoCorto = (p: Pueblo, d: Dia) =>
  `${p.nombre}, ${fechaCorta(d.fecha)}: ${d.ventana ? `fumiga ${ventana(d)}` : 'hoy no hay hora buena para fumigar'}.`

export const textoRadio = (p: Pueblo, d: Dia) =>
  (d.ventana
    ? `Para ${p.nombre}, este ${fechaCorta(d.fecha)}, la mejor hora para fumigar es ${ventana(d)}.`
    : `Para ${p.nombre}, este ${fechaCorta(d.fecha)}, no hay una buena hora para fumigar.`) +
  (d.motivo ? ` ${d.ventana ? 'Después' : 'Motivo'}: ${d.motivo}.` : '') +
  ' Es un pronóstico experimental, no oficial; los avisos oficiales son del SENAMHI.'

const utc = (fecha: string, h: number) => {
  const t = new Date(`${fecha}T00:00:00Z`)
  t.setUTCHours(h + 5)
  return `${t.toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`
}

// RFC 5545 §3.3.11 (escapar \ ; , y saltos) y §3.1 (líneas de 75 octetos como máximo, continuación con espacio).
const texto = (s: string) => s.replace(/[\\;,]/g, (c) => `\\${c}`).replace(/\n/g, '\\n')
function plegar(linea: string) {
  const b = new TextEncoder().encode(linea)
  if (b.length <= 75) return linea
  const partes: string[] = []
  let actual = ''
  for (const ch of linea) {
    if (new TextEncoder().encode(actual + ch).length > (partes.length ? 74 : 75)) {
      partes.push(actual)
      actual = ''
    }
    actual += ch
  }
  return [...partes, actual].join('\r\n ')
}

/** Evento de calendario (RFC 5545) con la ventana y un aviso 30 min antes; null si no hay ventana. */
export function ics(p: Pueblo, d: Dia, ahora: Date): string | null {
  if (!d.ventana) return null
  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//fumigo//es-PE',
    'BEGIN:VEVENT',
    `UID:${p.id}-${d.fecha}@fumigo`,
    `DTSTAMP:${ahora.toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`,
    `DTSTART:${utc(d.fecha, d.ventana[0])}`,
    `DTEND:${utc(d.fecha, d.ventana[1])}`,
    `SUMMARY:Fumigar en ${texto(p.nombre)}`,
    `DESCRIPTION:${texto(d.motivo ? `Después: ${d.motivo}. Pronóstico experimental (no oficial).` : 'Pronóstico experimental (no oficial).')}`,
    'BEGIN:VALARM',
    'TRIGGER:-PT30M',
    'ACTION:DISPLAY',
    `DESCRIPTION:Fumigar en ${texto(p.nombre)}`,
    'END:VALARM',
    'END:VEVENT',
    'END:VCALENDAR',
    '',
  ]
    .map(plegar)
    .join('\r\n')
}

function filas(p: Pronostico) {
  return Object.values(p.pueblos).flatMap((x) =>
    x.dias.map((d) => [
      x.nombre,
      d.fecha,
      ventana(d),
      d.ventana_gfs ? `de ${hora(d.ventana_gfs[0])} a ${hora(d.ventana_gfs[1])}` : 'sin hora buena',
      d.motivo,
    ]),
  )
}
const CAB = ['pueblo', 'fecha', 'nuestro_modelo', 'global_gfs', 'motivo']
const celda = (s: string) => (/[";\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s)

/** CSV para Excel en español: BOM UTF-8 (tildes) y separador «;». */
export const csv = (p: Pronostico) => `﻿${[CAB, ...filas(p)].map((f) => f.map(celda).join(';')).join('\r\n')}\r\n`
/** TSV para pegar directo en una hoja de cálculo. */
export const tsv = (p: Pronostico) =>
  [CAB, ...filas(p)].map((f) => f.map((c) => c.replace(/[\t\r\n]+/g, ' ')).join('\t')).join('\n')

export function bajar(nombre: string, texto: string, tipo: string) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([texto], { type: tipo }))
  a.download = nombre
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
