/** QR en SVG con la URL real del sitio (el dominio aún no está decidido: por eso en el navegador y no en el build).
 *  uqr (MIT, 7,8 KB comprimido) se carga solo cuando alguien pide el QR. Siempre negro sobre blanco: los lectores
 *  de QR fallan con colores invertidos. */
export async function qrSvg(url: string) {
  const { renderSVG } = await import('uqr')
  return renderSVG(url, { ecc: 'M', border: 2, whiteColor: '#fff', blackColor: '#000' })
}

export const enlacePueblo = (origen: string, id: string) => `${origen}/?pueblo=${encodeURIComponent(id)}`
