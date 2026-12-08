// Relieve 3D de la grilla de 3 km (trozo aparte: three solo se baja si alguien abre esta vista).
import { useEffect, useRef, useState } from 'preact/hooks'
import {
  CanvasTexture,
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
import { BARRIDO_S, NIVELES, pintarVariable, type Variable } from '../lib/capas'
import type { Pueblo } from '../lib/contrato'
import { sombreado } from '../lib/mapa'
import type { Grilla } from '../lib/viento'
import { sistemaOscuro, tema } from './Tema'

const EXAGERA = 2.5 // exageración vertical: con 3 km por celda los Andes se ven planos sin ella
const KM_LAT = 110.57
const ALTO_PIN = 8 // km de escena
const TEX = 24 // píxeles de textura por celda: el satélite se ve con detalle al acercar
/** Imagen de satélite de Esri recortada justo a la caja de la grilla (centros de las celdas de la orilla). */
const satelite = (g: Grilla) =>
  `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=${g.lon[0]},${g.lat[0]},${g.lon[g.columnas - 1]},${g.lat[g.filas - 1]}&bboxSR=4326&imageSR=4326&size=1024,2048&format=jpg&f=image`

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
  tex: CanvasTexture
  pin: Mesh<CylinderGeometry, MeshBasicMaterial>
  bola: Mesh<SphereGeometry, MeshBasicMaterial>
  controles: OrbitControls
  camara: PerspectiveCamera
  luz: Float32Array // sombreado por celda
  sitio: (fila: number, col: number) => Vector3
  pintar: () => void
}

export function Relieve3D({
  g,
  clase,
  pueblo,
  pueblos,
  etiqueta,
  variable,
  k,
}: {
  g: Grilla
  clase: string
  pueblo: Pueblo
  pueblos: Pueblo[]
  etiqueta: string
  variable: Variable
  k: number
}) {
  const lienzo = useRef<HTMLCanvasElement>(null),
    rotulos = useRef<HTMLDivElement>(null),
    escena = useRef<Escena | null>(null)
  const [sinWebgl, setSinWebgl] = useState(false)
  const [conSatelite, setConSatelite] = useState(true)
  const fondo = useRef<HTMLCanvasElement | null>(null),
    componer = useRef<((fase?: number) => void) | null>(null)
  const [foto, setFoto] = useState<HTMLImageElement | null>(null)
  // la foto de satélite se baja una vez por grilla; si no llega (sin señal), el relieve sigue con colores
  useEffect(() => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => setFoto(img)
    img.src = satelite(g)
    return () => {
      img.onload = null
    }
  }, [g])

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
    for (let v = 0; v < pos.count; v++) {
      const celda = (filas - 1 - Math.floor(v / columnas)) * columnas + (v % columnas)
      pos.setY(v, (((dem[celda] as number) - zMin) / 1000) * EXAGERA)
    }
    geo.computeBoundingSphere()
    // la superficie es una textura: satélite + variable de la hora + sombreado, en el mismo lienzo
    const tela = document.createElement('canvas')
    tela.width = (columnas - 1) * TEX
    tela.height = (filas - 1) * TEX
    const tex = new CanvasTexture(tela)
    tex.colorSpace = SRGBColorSpace
    tex.anisotropy = r.capabilities.getMaxAnisotropy()
    const terreno = new Mesh(geo, new MeshBasicMaterial({ map: tex }))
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

    // nombres de todos los pueblos, sobre el relieve, siguiendo la cámara
    const alto = (p: Pueblo) => sitio(p.pixel[0], p.pixel[1]).add(new Vector3(0, 1.2, 0))
    let sucio = true
    const pintar = () => {
      sucio = true
    }
    const cima = new Vector3()
    r.setAnimationLoop(() => {
      if (!controles.update() && !sucio) return
      sucio = false
      r.render(s3, camara)
      const caja = rotulos.current
      if (!caja) return
      for (const el of caja.children as HTMLCollectionOf<HTMLElement>) {
        const p = pueblos.find((x) => x.id === el.dataset.id)
        if (!p) continue
        if (p.id === el.dataset.elegido) cima.copy(bola.position)
        else cima.copy(alto(p))
        cima.project(camara)
        el.style.left = `${((cima.x + 1) / 2) * 100}%`
        el.style.top = `${((1 - cima.y) / 2) * 100}%`
        el.style.visibility = cima.z < 1 ? 'visible' : 'hidden'
      }
    })
    const ro = new ResizeObserver(() => {
      r.setSize(cv.clientWidth, cv.clientHeight, false)
      camara.aspect = cv.clientWidth / (cv.clientHeight || 1)
      camara.updateProjectionMatrix()
      pintar()
    })
    ro.observe(cv)
    const luz = sombreado(dem, filas, columnas)
    escena.current = { geo, tex, pin, bola, controles, camara, luz, sitio, pintar }
    return () => {
      escena.current = null
      ro.disconnect()
      r.setAnimationLoop(null)
      controles.dispose()
      tex.dispose()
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
    const tela = e.tex.image as HTMLCanvasElement
    // fondo fijo de la hora (satélite + colores + sombra) en un lienzo aparte; encima, cada cuadro, las flechas
    if (!fondo.current) fondo.current = document.createElement('canvas')
    const base = fondo.current
    base.width = tela.width
    base.height = tela.height
    const c = base.getContext('2d')
    if (!c) return
    const sat = conSatelite && foto
    const css = getComputedStyle(document.documentElement)
    if (sat) c.drawImage(foto, 0, 0, tela.width, tela.height)
    else {
      c.fillStyle = css.getPropertyValue('--suelo-2').trim()
      c.fillRect(0, 0, tela.width, tela.height)
    }
    // la variable encima: más transparente sobre el satélite para que se reconozcan ríos, nevados y pueblos
    pintarVariable(c, g, k, variable, {
      centros: true,
      alfa: sat ? 0.42 : 0.9,
      tinta: sat ? '#ffffff' : css.getPropertyValue('--tinta').trim(),
      clases: ['--fumiga', '--cuidado', '--no'].map((v) => css.getPropertyValue(v).trim()),
      clase,
      flechas: false,
    })
    // sombreado suave: las quebradas se leen también sin satélite
    const cw = tela.width / (g.columnas - 1),
      ch = tela.height / (g.filas - 1)
    for (let i = 0; i < g.filas; i++)
      for (let j = 0; j < g.columnas; j++) {
        const l = e.luz[i * g.columnas + j] as number
        c.fillStyle =
          l < 0.71
            ? `rgb(0 0 0 / ${((0.71 - l) * (sat ? 0.6 : 1.1)).toFixed(3)})`
            : `rgb(255 255 255 / ${((l - 0.71) * 0.6).toFixed(3)})`
        const x0 = Math.round((j - 0.5) * cw),
          y0 = Math.round((g.filas - 1 - i - 0.5) * ch)
        c.fillRect(x0, y0, Math.round((j + 0.5) * cw) - x0, Math.round((g.filas - i - 0.5) * ch) - y0)
      }
    const tinta = sat ? '#ffffff' : css.getPropertyValue('--tinta').trim()
    componer.current = (fase?: number) => {
      const t = tela.getContext('2d')
      if (!t) return
      t.drawImage(base, 0, 0)
      if (variable === 'viento') pintarVariable(t, g, k, 'viento', { centros: true, celdas: false, tinta, fase })
      else if (fase !== undefined && variable !== 'clase')
        pintarVariable(t, g, k, variable, {
          centros: true,
          alfa: 0.55,
          flechas: false,
          brillo: Math.floor(fase * NIVELES),
        })
      e.tex.needsUpdate = true
      e.pintar()
    }
    componer.current()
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
  }, [g, clase, k, variable, foto, conSatelite, pueblo.pixel[0], pueblo.pixel[1], tema.value, sistemaOscuro.value])

  // viento: las flechas corren sobre el relieve (unos 14 cuadros por segundo); con movimiento reducido, quietas
  useEffect(() => {
    if (variable === 'clase' || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let fase = 0
    const inicio = performance.now()
    const id = setInterval(() => {
      // viento: el trazo avanza; temperatura y altura: el barrido, al paso del marcador de la leyenda
      if (variable === 'viento') fase = (fase + 0.05) % 1.35
      else fase = ((performance.now() - inicio) / (BARRIDO_S * 1000)) % 1
      componer.current?.(fase)
    }, 70)
    return () => clearInterval(id)
  }, [variable, g, k, foto, conSatelite])

  if (sinWebgl)
    return (
      <p class="mt-2 rounded-md border border-surco p-3">
        Tu equipo no puede mostrar el relieve 3D. Usa el mapa de 3 km.
      </p>
    )
  return (
    <figure class="mx-auto mt-2" style={{ maxWidth: '52rem' }}>
      <div class="relative">
        <canvas
          ref={lienzo}
          class="w-full rounded-sm border border-surco"
          style={{ display: 'block', aspectRatio: '4 / 3', cursor: 'grab' }}
          role="img"
          aria-label={etiqueta}
        />
        <div ref={rotulos} aria-hidden="true" class="pointer-events-none absolute inset-0 overflow-hidden">
          {pueblos.map((p) => (
            <span
              key={p.id}
              data-id={p.id}
              data-elegido={pueblo.id}
              class={`absolute rounded-full px-2 py-0.5 text-xs font-bold whitespace-nowrap shadow ${p.id === pueblo.id ? 'bg-tinta text-suelo' : 'bg-suelo/85 text-tinta'}`}
              style={{ translate: '-50% calc(-100% - 0.35rem)' }}
            >
              {p.nombre}
            </span>
          ))}
        </div>
      </div>
      <figcaption class="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm text-tinta-2">
        <span>Arrastra para girar y pellizca para acercar. Las montañas se ven 2,5 veces más altas.</span>
        <label class="flex cursor-pointer items-center gap-2 font-bold text-tinta">
          <input
            type="checkbox"
            checked={conSatelite}
            onChange={() => setConSatelite(!conSatelite)}
            class="size-4 accent-hielo"
          />
          Foto de satélite
        </label>
      </figcaption>
      {conSatelite && foto && (
        <p class="mt-1 text-xs text-tinta-2">Imagen de satélite: Esri, Maxar, Earthstar Geographics.</p>
      )}
    </figure>
  )
}
