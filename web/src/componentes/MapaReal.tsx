// Mapa real (satélite o topográfico) con los cuadros de 3 km encima. Trozo aparte: Leaflet solo se baja al abrirlo.
import 'leaflet/dist/leaflet.css'
import * as L from 'leaflet/dist/leaflet-src.esm.js'
import { useEffect, useRef, useState } from 'preact/hooks'
import { barridoSvg, flujoSvg, pintarVariable, type Variable } from '../lib/capas'
import type { Pueblo } from '../lib/contrato'
import type { Grilla } from '../lib/viento'
import { sistemaOscuro, tema } from './Tema'

const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
const OTM = 'https://{s}.tile.opentopomap.org/{z}/{y}/{x}.png'
const DE_ESRI = 'Imágenes © Esri, Maxar, Earthstar Geographics'
const DE_OTM = '© OpenStreetMap, SRTM · estilo © OpenTopoMap (CC-BY-SA)'

/** La variable de la hora en una imagen (norte arriba), 28 px por celda para que las flechas del viento se lean. */
function imagenVariable(g: Grilla, k: number, variable: Variable, clase: string) {
  const cv = document.createElement('canvas')
  cv.width = g.columnas * 28
  cv.height = g.filas * 28
  const c = cv.getContext('2d')
  if (!c) return cv.toDataURL()
  const css = getComputedStyle(document.documentElement)
  pintarVariable(c, g, k, variable, {
    alfa: 1,
    flechas: false,
    clases: ['--fumiga', '--cuidado', '--no'].map((v) => css.getPropertyValue(v).trim()),
    clase,
  })
  return cv.toDataURL()
}

/** Punto con el nombre; los colores salen de los tokens, así siguen al tema sin redibujar. */
function icono(p: Pueblo, elegido: boolean) {
  const el = document.createElement('span')
  el.style.cssText =
    'display:inline-flex;align-items:center;gap:6px;min-height:28px;padding:2px 8px 2px 4px;white-space:nowrap;' +
    'border-radius:14px;background:color-mix(in srgb,var(--suelo) 88%,transparent);' +
    `color:var(--tinta);font:700 14px "Atkinson Hyperlegible Next",system-ui,sans-serif;cursor:pointer`
  const punto = document.createElement('span')
  punto.style.cssText = `flex:none;width:14px;height:14px;border-radius:50%;background:var(--tinta);border:2px solid var(--suelo);${elegido ? 'box-shadow:0 0 0 3px var(--tinta)' : ''}`
  el.append(punto, p.nombre)
  // sin tamaño fijo: la caja toma el del nombre; el ancla deja el centro del punto sobre el pueblo
  return L.divIcon({ html: el, className: '', iconSize: undefined, iconAnchor: [11, 14] })
}

export function MapaReal({
  g,
  clase,
  pueblo,
  pueblos,
  elegir,
  variable,
  k,
}: {
  variable: Variable
  k: number
  g: Grilla
  clase: string
  pueblo: Pueblo
  pueblos: Pueblo[]
  elegir: (id: string) => void
}) {
  const caja = useRef<HTMLDivElement>(null),
    mapa = useRef<L.Map | null>(null),
    cuadros = useRef<L.ImageOverlay | null>(null),
    flujo = useRef<L.SVGOverlay | null>(null)
  const [verCuadros, setVerCuadros] = useState(true)

  useEffect(() => {
    const el = caja.current
    if (!el) return
    const m = L.map(el, { zoomControl: false }).setView([pueblo.lat, pueblo.lon], 11)
    L.control.zoom({ zoomInTitle: 'Acercar', zoomOutTitle: 'Alejar' }).addTo(m)
    const satelite = L.tileLayer(ESRI, { attribution: DE_ESRI, maxZoom: 18 }).addTo(m)
    const topo = L.tileLayer(OTM, { attribution: DE_OTM, maxZoom: 17 })
    L.control.layers({ Satélite: satelite, Topográfico: topo }, undefined, { collapsed: false }).addTo(m)
    mapa.current = m
    return () => {
      mapa.current = null
      cuadros.current = null
      flujo.current = null
      m.remove()
    }
  }, [g])

  // cuadros de 3 km de la hora: una sola imagen semitransparente sobre la caja de la grilla
  useEffect(() => {
    const m = mapa.current
    if (!m) return
    const { lat, lon, filas, columnas } = g
    const dLa = ((lat[1] as number) - (lat[0] as number)) / 2,
      dLo = ((lon[1] as number) - (lon[0] as number)) / 2
    const caja = L.latLngBounds(
      [(lat[0] as number) - dLa, (lon[0] as number) - dLo],
      [(lat[filas - 1] as number) + dLa, (lon[columnas - 1] as number) + dLo],
    )
    cuadros.current?.remove()
    cuadros.current = null
    flujo.current?.remove()
    flujo.current = null
    if (!verCuadros) return
    const capa = L.imageOverlay(imagenVariable(g, k, variable, clase), caja, { opacity: 0.55 }).addTo(m)
    cuadros.current = capa
    if (variable !== 'clase') {
      // encima, en SVG (nítido a cualquier acercamiento): el viento que corre o el barrido de temperatura y altura
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
      svg.setAttribute('viewBox', `0 0 ${columnas} ${filas}`)
      svg.setAttribute('preserveAspectRatio', 'none')
      svg.setAttribute('class', variable === 'viento' ? 'flujo' : 'barrido')
      svg.innerHTML = variable === 'viento' ? flujoSvg(g, k) : barridoSvg(g, k, variable)
      flujo.current = L.svgOverlay(svg, caja, { interactive: false }).addTo(m)
    }
  }, [g, clase, k, variable, verCuadros, tema.value, sistemaOscuro.value])

  // pueblos: tocar (o Enter) elige; el mapa se centra en el elegido. `pueblos` llega como arreglo nuevo en cada
  // render de la app: se rehace por los ids, no por la referencia (si no, el mapa volvería al pueblo a cada rato).
  const ids = pueblos.map((p) => p.id).join()
  useEffect(() => {
    const m = mapa.current
    if (!m) return
    const capa = L.layerGroup(
      pueblos.map((p) =>
        L.marker([p.lat, p.lon], { icon: icono(p, p.id === pueblo.id), title: p.nombre, keyboard: true }).on(
          'click',
          () => elegir(p.id),
        ),
      ),
    ).addTo(m)
    m.panTo([pueblo.lat, pueblo.lon])
    return () => {
      capa.remove()
    }
  }, [g, ids, pueblo.id])

  return (
    <figure class="mt-2">
      {/* estilos en línea: el trozo es perezoso y no engordan el CSS de la portada; isolate deja los paneles de
          Leaflet (z-index 400–1000) bajo la cabecera de la página */}
      <div
        ref={caja}
        class="w-full rounded-sm border border-surco"
        style={{ isolation: 'isolate', aspectRatio: '4 / 3' }}
      />
      <label class="mt-2 flex min-h-11 items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={verCuadros}
          onChange={(e) => setVerCuadros((e.target as HTMLInputElement).checked)}
          class="accent-hielo"
          style={{ width: '1.25rem', height: '1.25rem' }}
        />
        Ver cuadros de 3 km
      </label>
      <figcaption class="text-sm text-tinta-2">
        Cada cuadro de color mide 3 km por lado: es el dato de nuestro modelo a esa hora. Toca un pueblo para elegirlo.
        Fondo: {DE_ESRI} (satélite) o {DE_OTM} (topográfico).
      </figcaption>
    </figure>
  )
}
