import '../styles/index.css'
import { type ComponentChildren, render } from 'preact'
import ayerNormalJson from '../../../contrato/ejemplos/ayer_normal.json'
import ayerSinMetarJson from '../../../contrato/ejemplos/ayer_sin_metar.json'
import grillaJson from '../../../contrato/ejemplos/grilla_normal.json'
import fueraRangoJson from '../../../contrato/ejemplos/pronostico_fuera_rango.json'
import muyViejoJson from '../../../contrato/ejemplos/pronostico_muy_viejo.json'
import normalJson from '../../../contrato/ejemplos/pronostico_normal.json'
import sinVentanaJson from '../../../contrato/ejemplos/pronostico_sin_ventana.json'
import todoRojoJson from '../../../contrato/ejemplos/pronostico_todo_rojo.json'
import viejoJson from '../../../contrato/ejemplos/pronostico_viejo.json'
import validacion from '../../../contrato/ejemplos/validacion_estaciones.json'
import { Acciones } from '../componentes/Acciones'
import { Avisos } from '../componentes/Avisos'
import { HechoAyer, SelloAyer } from '../componentes/Ayer'
import { Cielo } from '../componentes/Cielo'
import { Ciencia } from '../componentes/Ciencia'
import { Cinta } from '../componentes/Cinta'
import { Dias } from '../componentes/Dias'
import { Mapa } from '../componentes/Mapa'
import { Tablero } from '../componentes/Tablero'
import { Veredicto } from '../componentes/Veredicto'
import { leerAyer } from '../lib/ayer'
import { type Dia, estado, horaLima, type Pronostico, type Pueblo } from '../lib/contrato'

// Laboratorio visual (10_stack/09 §4): cada componente en sus estados, con los ejemplos del contrato y reloj fijo.
const AHORA = new Date('2026-12-08T15:00:00Z') // el mismo AHORA de e2e/apoyo.ts
const HOY = horaLima(AHORA).fecha
const nada = () => {}

const P = (x: unknown) => x as Pronostico // el JSON importado no conserva las tuplas ni el literal '1'
const normal = P(normalJson)
const pueblo = (p: Pronostico, id: string) => Object.values(p.pueblos).find((x) => x.id === id) as Pueblo
const dia = (pb: Pueblo, i = 0) => pb.dias[i] as Dia
const carhuaz = pueblo(normal, 'carhuaz')
const huaraz = pueblo(normal, 'huaraz')
// «Hoy no, otro día sí»: ningún ejemplo lo trae entero; hoy sale de sin_ventana y los otros días de normal.
const hoyNoOtroSi: Pueblo = { ...carhuaz, dias: [dia(pueblo(P(sinVentanaJson), 'carhuaz')), ...carhuaz.dias.slice(1)] }
const todoRojo = P(todoRojoJson)
const ayerNormal = leerAyer(ayerNormalJson)
const calma: Dia = { ...dia(carhuaz), horas: dia(carhuaz).horas.map((x) => ({ ...x, v: 1 })) } // ningún ejemplo trae calma

// Datos fijos en memoria para los componentes que hacen fetch: data: y blob: chocarían con connect-src 'self' de la CSP.
const sinGfs = { ...grillaJson, horas: grillaJson.horas.map(({ clase_gfs: _, ...h }) => h) }
const FIJOS: Record<string, unknown> = {
  '/lab/validacion.json': validacion,
  '/lab/sin-validacion.json': null, // null = 503, como si no estuviera publicada
  '/lab/grilla.json': grillaJson,
  '/lab/grilla-sin-gfs.json': sinGfs,
  '/lab/grilla-caida.json': null,
}
const fetchReal = window.fetch.bind(window)
window.fetch = (u, init) => {
  if (u === '/lab/grilla-cargando.json') return new Promise(nada) // nunca llega
  const d = typeof u === 'string' ? FIJOS[u] : undefined
  if (d === undefined) return fetchReal(u, init)
  return Promise.resolve(d === null ? new Response('', { status: 503 }) : Response.json(d))
}

function Estado({ nombre, titulo, children }: { nombre: string; titulo: string; children: ComponentChildren }) {
  return (
    <section data-estado={nombre} class="mt-6 border-t border-dashed border-surco pt-3">
      <h2 class="font-mono text-sm text-tinta-2">{titulo}</h2>
      {children}
    </section>
  )
}

// el veredicto va en blanco sobre el cielo: en el laboratorio también, si no, no se lee
const veredicto = (pb: Pueblo) => (
  <Cielo dia={dia(pb)} hora={dia(pb).ventana?.[0] ?? 9} elegir={nada} ahora={null}>
    <Veredicto dia={dia(pb)} pueblo={pb} hoy={HOY} elegir={nada} />
  </Cielo>
)
const conAvisos = (json: unknown) => {
  const p = P(json)
  return <Avisos e={estado(p, AHORA)}>{veredicto(pueblo(p, 'carhuaz'))}</Avisos>
}
const mapa = (url: string) => (
  <Mapa pueblo={carhuaz} pueblos={Object.values(normal.pueblos)} fecha={HOY} elegir={nada} url={url} />
)

function Lab() {
  return (
    <main class="mx-auto max-w-5xl p-4">
      <h1 class="text-lg font-bold">Laboratorio visual</h1>
      <p class="text-sm text-tinta-2">Cada componente en sus estados, con los ejemplos del contrato. Reloj: {HOY}.</p>
      <Estado nombre="veredicto-normal" titulo="Veredicto · ventana normal">
        {veredicto(huaraz)}
      </Estado>
      <Estado nombre="veredicto-otro-dia" titulo="Veredicto · sin ventana hoy, otro día sí">
        {veredicto(hoyNoOtroSi)}
      </Estado>
      <Estado nombre="veredicto-todo-rojo" titulo="Veredicto · todo rojo">
        {veredicto(pueblo(todoRojo, 'carhuaz'))}
      </Estado>
      <Estado nombre="veredicto-mas-largo" titulo="Veredicto · otro día más largo">
        {veredicto(carhuaz)}
      </Estado>
      <Estado nombre="aviso-fresco" titulo="Avisos · fresco (sin aviso)">
        {conAvisos(normalJson)}
      </Estado>
      <Estado nombre="aviso-viejo" titulo="Avisos · viejo">
        {conAvisos(viejoJson)}
      </Estado>
      <Estado nombre="aviso-muy-viejo" titulo="Avisos · muy viejo">
        {conAvisos(muyViejoJson)}
      </Estado>
      <Estado nombre="aviso-fuera-rango" titulo="Avisos · fuera de rango">
        {conAvisos(fueraRangoJson)}
      </Estado>
      <Estado nombre="cinta-normal" titulo="Cinta · normal">
        <Cinta dia={dia(carhuaz)} />
      </Estado>
      <Estado nombre="cinta-calma" titulo="Cinta · calma">
        <Cinta dia={calma} />
      </Estado>
      <Estado nombre="cinta-viento-variable" titulo="Cinta · viento que cambia de rumbo">
        <Cinta dia={dia(pueblo(normal, 'recuay'), 1)} />
      </Estado>
      <Estado nombre="cinta-todo-rojo" titulo="Cinta · todo rojo">
        <Cinta dia={dia(pueblo(todoRojo, 'carhuaz'))} />
      </Estado>
      <Estado nombre="dias" titulo="Días">
        <Dias dias={carhuaz.dias} elegido={HOY} elegir={nada} />
      </Estado>
      <Estado nombre="acciones" titulo="Acciones">
        <Acciones pueblo={carhuaz} dia={dia(carhuaz)} ahora={AHORA} />
      </Estado>
      <Estado nombre="ciencia-con-validacion" titulo="Ciencia · con validacion.json">
        <Ciencia p={normal} url="/lab/validacion.json" />
      </Estado>
      <Estado nombre="ciencia-sin-validacion" titulo="Ciencia · sin validacion.json">
        <Ciencia p={normal} url="/lab/sin-validacion.json" />
      </Estado>
      <Estado nombre="ayer-sello" titulo="Ayer · sello bajo la respuesta (ayer_normal)">
        <SelloAyer a={ayerNormal} />
      </Estado>
      <Estado nombre="ayer-hecho" titulo="Ayer · hecho en «Cómo lo sabemos» (ayer_normal)">
        <ul>
          <HechoAyer a={ayerNormal} />
        </ul>
      </Estado>
      <Estado nombre="ayer-sin-metar" titulo="Ayer · sin METAR (no se muestra nada)">
        <SelloAyer a={leerAyer(ayerSinMetarJson)} />
      </Estado>
      <Estado nombre="tablero" titulo="Tablero · abierto">
        {/* abierto para que la captura muestre la tabla */}
        <div ref={(el) => el?.querySelector('details')?.setAttribute('open', '')}>
          <Tablero p={normal} />
        </div>
      </Estado>
      <Estado nombre="mapa-con-gfs" titulo="Mapa · grilla_normal con clase_gfs">
        {mapa('/lab/grilla.json')}
      </Estado>
      <Estado nombre="mapa-sin-gfs" titulo="Mapa · grilla_normal sin clase_gfs">
        {mapa('/lab/grilla-sin-gfs.json')}
      </Estado>
      <Estado nombre="mapa-cargando" titulo="Mapa · cargando">
        {mapa('/lab/grilla-cargando.json')}
      </Estado>
      <Estado nombre="mapa-sin-senal" titulo="Mapa · sin señal">
        {mapa('/lab/grilla-caida.json')}
      </Estado>
    </main>
  )
}

// El mapa dibuja nombres en un lienzo: con la fuente aún sin bajar quedaría la de respaldo y la captura variaría.
const raiz = document.getElementById('app')
const fuente = (peso: number) => document.fonts.load(`${peso} 16px "Atkinson Hyperlegible Next"`)
if (raiz) Promise.all([fuente(400), fuente(700)]).finally(() => render(<Lab />, raiz))
