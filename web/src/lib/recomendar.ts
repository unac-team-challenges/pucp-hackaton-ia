import type { Dia } from './contrato'

const horas = (x: Dia) => (x.ventana ? x.ventana[1] - x.ventana[0] : 0)
const ESPERAR_H = 2 // esperar un día solo vale si la ventana crece al menos 2 h (11_func/05 §1)

/** «Hoy no, el jueves sí» o «el jueves hay más tiempo»: otro día publicado (desde hoy) con mejor ventana; null si no cambia nada. */
export function otroDia(dias: Dia[], actual: string, desde = '') {
  const hoy = dias.find((x) => x.fecha === actual)
  if (!hoy) return null
  const mejor = dias
    .filter((x) => x.fecha !== actual && x.fecha >= desde) // un pronóstico viejo aún trae ayer: nunca proponer el pasado
    .reduce<Dia | null>((m, x) => (horas(x) > (m ? horas(m) : 0) ? x : m), null)
  if (!hoy.ventana)
    return mejor
      ? { fecha: mejor.fecha, texto: mejor.texto, motivo: 'no_hoy' as const }
      : { fecha: '', texto: '', motivo: 'ninguno' as const }
  if (mejor && horas(mejor) - horas(hoy) >= ESPERAR_H)
    return { fecha: mejor.fecha, texto: mejor.texto, motivo: 'mas_largo' as const }
  return null
}
