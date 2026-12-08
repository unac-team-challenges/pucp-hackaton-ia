import type { ComponentChildren } from 'preact'

type Enlace = { nombre: string; que: string; href: string; tipo: string }
const OFICIAL: Enlace[] = [
  {
    nombre: 'Riesgo agroclimático',
    que: 'Boletines del SENAMHI sobre plagas y enfermedades de los cultivos, como la rancha.',
    href: 'https://www.senamhi.gob.pe/?p=riesgo-agro',
    tipo: 'SENAMHI',
  },
  {
    nombre: 'Estaciones de Áncash',
    que: 'Lo que miden hoy las estaciones meteorológicas de la región.',
    href: 'https://www.senamhi.gob.pe/servicios/main.php?dp=ancash&p=estaciones',
    tipo: 'SENAMHI',
  },
]
const DATOS: Enlace[] = [
  {
    nombre: 'API pública',
    que: 'El mismo pronóstico en JSON, con su descripción OpenAPI, para otros sistemas y aplicaciones.',
    href: '/api/v1/openapi.json',
    tipo: 'JSON',
  },
  {
    nombre: 'Pronóstico completo',
    que: 'Los 10 pueblos, 3 días y 12 horas con ΔT, viento, temperatura y humedad.',
    href: '/api/v1/pronostico.json',
    tipo: 'JSON',
  },
  {
    nombre: 'Para asistentes de IA',
    que: 'Resumen en texto de qué hace la página y de dónde sale cada dato.',
    href: '/llms.txt',
    tipo: 'TXT',
  },
]

function Tarjeta({ e }: { e: Enlace }) {
  const fuera = e.href.startsWith('http')
  return (
    <li>
      <a
        href={e.href}
        target={fuera ? '_blank' : undefined}
        rel={fuera ? 'noopener' : undefined}
        class="group flex h-full flex-col gap-1 rounded-2xl border border-surco bg-suelo p-4 transition-colors hover:border-hielo"
      >
        <span class="text-xs font-bold text-hielo">{e.tipo}</span>
        <span class="font-bold group-hover:underline">
          {e.nombre}
          {fuera && <span aria-hidden="true"> ↗</span>}
        </span>
        <span class="text-sm text-tinta-2">{e.que}</span>
      </a>
    </li>
  )
}

const Grupo = ({ titulo, children }: { titulo: string; children: ComponentChildren }) => (
  <div>
    <h3 class="font-bold">{titulo}</h3>
    <ul class="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{children}</ul>
  </div>
)

/** Lo que completa la decisión (avisos oficiales) y cómo llevar los datos a otros sistemas. */
export function Conecta() {
  return (
    <section aria-labelledby="t-conecta" class="revelar grid gap-6">
      <div>
        <h2 id="t-conecta" class="text-2xl font-bold tracking-tight">
          Conéctalo
        </h2>
        <p class="mt-1 max-w-[60ch] text-tinta-2">
          Esta página dice a qué hora el aire y el viento ayudan. La lluvia y las plagas las avisa el SENAMHI: míralos
          juntos. Y si trabajas en una agencia o una app, los datos son abiertos.
        </p>
      </div>
      <Grupo titulo="Avisos oficiales para completar la decisión">
        {OFICIAL.map((e) => (
          <Tarjeta key={e.href} e={e} />
        ))}
      </Grupo>
      <Grupo titulo="Datos abiertos">
        {DATOS.map((e) => (
          <Tarjeta key={e.href} e={e} />
        ))}
      </Grupo>
    </section>
  )
}
