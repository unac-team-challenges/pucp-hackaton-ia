// localStorage puede lanzar SecurityError (cookies bloqueadas, algunos webviews): nunca debe dejar la página en blanco.
export function leerGuardado(clave: string): string | null {
  try {
    return localStorage.getItem(clave)
  } catch {
    return null
  }
}
export function guardar(clave: string, valor: string | null) {
  try {
    if (valor === null) localStorage.removeItem(clave)
    else localStorage.setItem(clave, valor)
  } catch {
    // sin almacenamiento: la preferencia dura solo esta visita
  }
}
