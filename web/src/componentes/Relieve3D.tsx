// Relieve 3D de la grilla de 3 km (trozo aparte: three solo se baja si alguien abre esta vista).
import { useEffect, useRef, useState } from 'preact/hooks'
import {
  BufferAttribute,
  Color,
  CylinderGeometry,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  Vector3,
  WebGLRenderer,
} from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import type { Pueblo } from '../lib/contrato'
import { sombreado } from '../lib/mapa'
import type { Grilla } from '../lib/viento'
import { sistemaOscuro, tema } from './Tema'

const EXAGERA = 2.5 // exageración vertical: con 3 km por celda los Andes se ven planos sin ella
const KM_LAT = 110.57
const ALTO_PIN = 8 // km de escena

/** Color de un token CSS (hex, rgb, oklch…) en sRGB 0–1: el lienzo 2D entiende la misma sintaxis que el CSS. */
function rgb(variable: string): [number, number, number] {
  const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  if (!c) return [0.5, 0.5, 0.5]
  c.fillStyle = getComputedStyle(document.documentElement).getPropertyValue(variable).trim() || 'gray'
  c.fillRect(0, 0, 1, 1)
  const [r = 0, g = 0, b = 0] = c.getImageData(0, 0, 1, 1).data
  return [r / 255, g / 255, b / 255]
}

interface Escena {
  geo: PlaneGeometry
  pin: Mesh<CylinderGeometry, MeshBasicMaterial>
  bola: Mesh<SphereGeometry, MeshBasicMaterial>
  controles: OrbitControls
  camara: PerspectiveCamera
  celda: Uint32Array // vértice → índice de celda de la grilla (fila 0 = sur)
  luz: Float32Array // sombreado por celda
  sitio: (fila: number, col: number) => Vector3
  pintar: () => void
}

export function Relieve3D({
  g,
  clase,
  pueblo,
  etiqueta,
}: {
  g: Grilla
  clase: string
  pueblo: Pueblo
  etiqueta: string
}) {
  const lienzo = useRef<HTMLCanvasElement>(null),
    rotulo = useRef<HTMLSpanElement>(null),
    escena = useRef<Escena | null>(null)
  const [sinWebgl, setSinWebgl] = useState(false)

  useEffect(() => {
    const cv = lienzo.current
    if (!cv) return
    let r: WebGLRenderer
    try {
      r = new WebGLRenderer({ canvas: cv, antialias: true, alpha: true })
    } catch {
      setSinWebgl(true)
      return
    }
    r.setPixelRatio(Math.min(devicePixelRatio, 2))
    const { filas, columnas, lat, lon, dem } = g
    const la0 = lat[0] as number,
      lo0 = lon[0] as number
    const kmLon = 111.32 * Math.cos((((la0 + (lat[filas - 1] as number)) / 2) * Math.PI) / 180)
    const ancho = ((lon[columnas - 1] as number) - lo0) * kmLon,
      largo = ((lat[filas - 1] as number) - la0) * KM_LAT
    const zMin = Math.min(...dem)
    const sitio = (fila: number, col: number) =>
      new Vector3(
        ((lon[col] as number) - lo0) * kmLon - ancho / 2,
        (((dem[fila * columnas + col] as number) - zMin) / 1000) * EXAGERA,
        largo / 2 - ((lat[fila] as number) - la0) * KM_LAT, // el norte queda al fondo (-z)
      )
    // Plano de columnas×filas vértices, uno por centro de celda; la primera fila de vértices es la del norte.
    const geo = new PlaneGeometry(ancho, largo, columnas - 1, filas - 1)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.getAttribute('position')
    const celda = new Uint32Array(pos.count)
    for (let v = 0; v < pos.count; v++) {
      celda[v] = (filas - 1 - Math.floor(v / columnas)) * columnas + (v % columnas)
      pos.setY(v, (((dem[celda[v] as number] as number) - zMin) / 1000) * EXAGERA)
    }
    geo.setAttribute('color', new BufferAttribute(new Float32Array(pos.count * 3), 3))
    geo.computeBoundingSphere()
    const terreno = new Mesh(geo, new MeshBasicMaterial({ vertexColors: true }))
    const pin = new Mesh(new CylinderGeometry(0.35, 0.35, ALTO_PIN, 8), new MeshBasicMaterial())
    const bola = new Mesh(new SphereGeometry(2, 20, 12), new MeshBasicMaterial())
    const s3 = new Scene()
    s3.add(terreno, pin, bola)

    const camara = new PerspectiveCamera(45, 1, 1, 2000)
    const controles = new OrbitControls(camara, cv)
    controles.enableDamping = true
    controles.enablePan = false // gira alrededor del pueblo: no se pierde el relieve
    controles.minPolarAngle = 0.15
    controles.maxPolarAngle = 1.25 // no baja del horizonte
    controles.minDistance = 15
    controles.maxDistance = 320
    controles.autoRotate = matchMedia('(prefers-reduced-motion: no-preference)').matches
    controles.autoRotateSpeed = 0.5
    controles.addEventListener('start', () => {
      controles.autoRotate = false // al primer toque se queda quieto
    })

    let sucio = true
    const pintar = () => {
      sucio = true
    }
    const cima = new Vector3()
    r.setAnimationLoop(() => {
      if (!controles.update() && !sucio) return
      sucio = false
      r.render(s3, camara)
      const el = rotulo.current
      if (!el) return
      cima.copy(bola.position).project(camara)
      el.style.left = `${((cima.x + 1) / 2) * 100}%`
      el.style.top = `${((1 - cima.y) / 2) * 100}%`
    })
    const ro = new ResizeObserver(() => {
      r.setSize(cv.clientWidth, cv.clientHeight, false)
      camara.aspect = cv.clientWidth / (cv.clientHeight || 1)
      camara.updateProjectionMatrix()
      pintar()
    })
    ro.observe(cv)
    const luz = sombreado(dem, filas, columnas)
    escena.current = { geo, pin, bola, controles, camara, celda, luz, sitio, pintar }
    return () => {
      escena.current = null
      ro.disconnect()
      r.setAnimationLoop(null)
      controles.dispose()
      for (const m of [terreno, pin, bola]) {
        m.geometry.dispose()
        m.material.dispose()
      }
      r.dispose()
      r.forceContextLoss() // el navegador limita los contextos WebGL: se libera al cambiar de vista
    }
  }, [g])

  // Colores de la hora y del tema, y el pueblo elegido: se cambian sobre la misma escena.
  useEffect(() => {
    const e = escena.current
    if (!e) return
    const tinta = ['--fumiga', '--cuidado', '--no'].map((v) => new Color().setRGB(...rgb(v), SRGBColorSpace))
    const col = e.geo.getAttribute('color')
    const c = new Color()
    for (let v = 0; v < col.count; v++) {
      const i = e.celda[v] as number
      // luz plana ≈ 0,71 → color tal cual; sombra más oscura, ladera al sol un poco más clara
      c.copy(tinta[Number(clase[i])] ?? tinta[0] ?? c).multiplyScalar(0.3 + (e.luz[i] as number) * 0.98)
      col.setXYZ(v, c.r, c.g, c.b)
    }
    col.needsUpdate = true
    const marca = new Color().setRGB(...rgb('--tinta'), SRGBColorSpace)
    e.pin.material.color.copy(marca)
    e.bola.material.color.copy(marca)
    const p = e.sitio(pueblo.pixel[0], pueblo.pixel[1])
    e.pin.position.set(p.x, p.y + ALTO_PIN / 2, p.z)
    e.bola.position.set(p.x, p.y + ALTO_PIN, p.z)
    const t = e.controles.target
    if (t.lengthSq() === 0) e.camara.position.set(p.x, p.y + 100, p.z + 125)
    else e.camara.position.add(p.clone().sub(t)) // otro pueblo: la cámara lo sigue sin girar
    t.copy(p)
    e.pintar()
  }, [g, clase, pueblo.pixel[0], pueblo.pixel[1], tema.value, sistemaOscuro.value])

  if (sinWebgl)
    return (
      <p class="mt-2 rounded-md border border-surco p-3">
        Tu equipo no puede mostrar el relieve 3D. Usa el mapa de 3 km.
      </p>
    )
  return (
    <figure class="mx-auto mt-2" style={{ maxWidth: '40rem' }}>
      <div class="relative">
        <canvas
          ref={lienzo}
          class="w-full rounded-sm border border-surco"
          style={{ display: 'block', aspectRatio: '4 / 3', cursor: 'grab' }}
          role="img"
          aria-label={etiqueta}
        />
        <span
          ref={rotulo}
          aria-hidden="true"
          class="pointer-events-none absolute rounded-sm bg-suelo px-1.5 text-sm font-bold text-tinta"
          style={{ translate: '-50% calc(-100% - 0.5rem)', whiteSpace: 'nowrap' }}
        >
          {pueblo.nombre}
        </span>
      </div>
      <figcaption class="mt-2 text-sm text-tinta-2">
        Arrastra para girar y pellizca para acercar. Las montañas se ven 2,5 veces más altas para que se noten.
      </figcaption>
    </figure>
  )
}
