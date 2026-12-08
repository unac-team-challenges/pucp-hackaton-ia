import '../styles/index.css'
import { render } from 'preact'
import { useEffect, useState } from 'preact/hooks'
import { ayer, cargarAyer, exactas } from '../lib/ayer'
import { cargar, estado, type Pronostico, proximaCorrida } from '../lib/contrato'
import { montarPagina } from '../lib/paginas'
import { fechaCorta, SIGNIFICADO, SIMBOLO } from '../lib/texto'

const LIMA = new Intl.DateTimeFormat('es-PE', {
  weekday: 'long',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  timeZone: 'America/Lima',
})
const deClave = (k: string) => new Date(Date.UTC(+k.slice(0, 4), +k.slice(4, 6) - 1, +k.slice(6, 8), +k.slice(8, 10)))
const num = (x: number, d = 4) => x.toFixed(d).replace('.', ',').replace('-', '−')
const UMBRAL = 0.25 // el mismo de contrato.ts: desde ahí la página avisa
const NOMBRE = { RH: 'Humedad', T: 'Temperatura', U: 'Viento este-oeste', V: 'Viento norte-sur' } as const

type Score = { score: number }
const score = (m: Record<string, unknown>, k: string) => (m[k] as Score | undefined)?.score

export function Estado({ ahora = new Date() }: { ahora?: Date }) {
  const [p, setP] = useState<Pronostico | null>(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    cargar().then(setP, (e: Error) => setErr(e.message))
    cargarAyer()
  }, [])
  const cab = (
    <nav class="flex gap-2">
      <a class="min-h-12 rounded-md border border-surco px-3 leading-[3rem]" href="/">
        Volver a la página
      </a>
    </nav>
  )
  if (err)
    return (
      <main class="mx-auto max-w-3xl p-4">
        {cab}
        <p role="alert" class="mt-6">
          {err}
        </p>
      </main>
    )
  if (!p)
    return (
      <main class="mx-auto max-w-3xl p-4" aria-busy="true">
        Cargando…
      </main>
    )
  const e = estado(p, ahora)
  const m = p.modelo
  const miembros = (m.miembros as string[] | undefined) ?? []
  const filas: [string, number | undefined, number | undefined][] = [
    [
      `Producto (${miembros.length} miembros que viajan)`,
      score(m, 'producto_sin_hueco'),
      score(m, 'producto_con_hueco'),
    ],
    [
      'Envío completo a Kaggle (v10a, 11 miembros)',
      score(m, 'v10a_completa_11_sin_hueco'),
      score(m, 'v10a_completa_11_con_hueco'),
    ],
  ]
  return (
    <main class="estado mx-auto max-w-3xl p-4">
      {cab}
      <h1 class="mt-6 text-[clamp(1.8rem,6vw,2.6rem)] font-bold leading-tight">Estado del sistema</h1>
      <p
        class={`mt-2 text-lg font-bold ${e.frescura === 'fresco' ? 'text-fumiga' : e.frescura === 'viejo' ? 'text-cuidado' : 'text-no-tx'}`}
      >
        {e.frescura === 'fresco' ? '✔ Al día' : e.frescura === 'viejo' ? '! Atrasado' : '✕ Sin actualizar'}: el
        pronóstico tiene {e.horas} h.
      </p>

      <section aria-labelledby="e1">
        <h2 id="e1">Última corrida</h2>
        <ul>
          <li>Generado el {LIMA.format(new Date(p.generado_utc))} (hora de Lima).</li>
          <li>Con el pronóstico global descargado el {LIMA.format(deClave(p.descargado_utc))} (hora de Lima).</li>
          <li>El modelo tardó {Math.round(p.segundos)} s en calcular toda la región.</li>
          <li>El siguiente llega hacia las {proximaCorrida(ahora)}:00.</li>
        </ul>
      </section>

      <section aria-labelledby="e2">
        <h2 id="e2">¿El clima de hoy se parece al del entrenamiento?</h2>
        <p>
          Parte de la entrada que cae fuera de lo que el modelo vio al entrenar (percentiles 1–99). Desde el{' '}
          {UMBRAL * 100}&nbsp;% la página avisa que se tome con más cuidado.
        </p>
        <table class="mt-2">
          <caption class="sr-only">Entrada fuera de rango por variable</caption>
          <thead>
            <tr>
              <th scope="col">Variable</th>
              <th scope="col">Fuera de rango</th>
            </tr>
          </thead>
          <tbody>
            {(Object.keys(NOMBRE) as (keyof typeof NOMBRE)[]).map((k) => (
              <tr key={k}>
                <th scope="row">{NOMBRE[k]}</th>
                <td class={p.fuera_rango[k] > UMBRAL ? 'font-bold text-cuidado' : ''}>
                  {num(p.fuera_rango[k] * 100, 1)}&nbsp;%{p.fuera_rango[k] > UMBRAL ? ' (aviso)' : ''}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="e3">
        <h2 id="e3">El modelo</h2>
        <p>
          Los mismos pesos del envío a Kaggle. Viajan {miembros.length} de sus 11 miembros: los otros dos necesitan
          datos que no existen en tiempo real. Score de la competencia en la validación de junio (más alto es mejor);
          «con hueco» simula los días entre el entrenamiento y el pronóstico.
        </p>
        <table class="mt-2">
          <caption class="sr-only">Score de validación</caption>
          <thead>
            <tr>
              <th scope="col">Conjunto</th>
              <th scope="col">Sin hueco</th>
              <th scope="col">Con hueco</th>
            </tr>
          </thead>
          <tbody>
            {filas.map(([n, a, b]) => (
              <tr key={n}>
                <th scope="row">{n}</th>
                <td>{a === undefined ? '—' : num(a)}</td>
                <td>{b === undefined ? '—' : num(b)}</td>
              </tr>
            ))}
            {typeof m.gfs_crudo_score === 'number' && (
              <tr>
                <th scope="row">Pronóstico global sin ajustar</th>
                <td colSpan={2}>{num(m.gfs_crudo_score)}</td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="e4">
        <h2 id="e4">Huellas de los pesos (SHA-256)</h2>
        <p>
          Si un solo número de los pesos cambia, la huella cambia. Compáralas con <code>models/SHA256SUMS</code> del
          repositorio.
        </p>
        <ul class="huellas">
          {p.huellas.map((h) => {
            const [hash = '', archivo = ''] = h.split(/\s+/)
            return (
              <li key={h}>
                <span class="font-bold">{archivo}</span>
                <code>{hash}</code>
              </li>
            )
          })}
        </ul>
      </section>

      {ayer.value && (
        <section aria-labelledby="e7">
          <h2 id="e7">Ayer contra una estación real</h2>
          <p>
            {fechaCorta(ayer.value.fecha)}, {ayer.value.estacion.nombre} ({ayer.value.estacion.id},{' '}
            {ayer.value.estacion.alt} m). Misma decisión (fumigar o no): modelo {ayer.value.resumen.acierto_modelo},
            global {ayer.value.resumen.acierto_gfs} de {ayer.value.resumen.n} horas con METAR. Clase exacta: modelo{' '}
            {exactas(ayer.value, 'modelo')}, global {exactas(ayer.value, 'gfs')}.
          </p>
          <table class="mt-2">
            <thead>
              <tr>
                <th scope="col">Hora</th>
                <th scope="col">Medido</th>
                <th scope="col">Modelo</th>
                <th scope="col">Global</th>
              </tr>
            </thead>
            <tbody>
              {ayer.value.horas.map((x) => (
                <tr key={x.h}>
                  <th scope="row">{x.h}:00</th>
                  <td>
                    {x.obs
                      ? `${SIMBOLO[x.obs.clase]} ${SIGNIFICADO[x.obs.clase]} (${String(x.obs.T).replace('.', ',')} °C, ${x.obs.HR} %, ${x.obs.v} km/h)`
                      : 'sin METAR'}
                  </td>
                  <td>
                    {SIMBOLO[x.modelo]} {SIGNIFICADO[x.modelo]}
                  </td>
                  <td>
                    {SIMBOLO[x.gfs]} {SIGNIFICADO[x.gfs]}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p class="mt-2 text-sm text-tinta-2">
            {ayer.value.nota} Fuente: {ayer.value.fuente}
          </p>
        </section>
      )}

      <section aria-labelledby="e5">
        <h2 id="e5">Procedencia</h2>
        <p>
          Cada pronóstico que publica el workflow lleva una atestación firmada de GitHub: prueba que salió de este
          repositorio y de esa corrida, sin cambios a mano. Para comprobarlo:
        </p>
        <pre>
          <code>gh attestation verify pronostico.json -R unac-team-challenges/pucp-hackaton-ia</code>
        </pre>
      </section>

      <section aria-labelledby="e6">
        <h2 id="e6">La regla</h2>
        <p>
          Verde: ΔT entre {p.regla.verde.dT_min} y {p.regla.verde.dT_max} °C y viento entre {p.regla.verde.v_min} y{' '}
          {p.regla.verde.v_max} km/h. Ámbar: cerca del límite (ΔT hasta {p.regla.ambar.dT_max} °C o viento hasta{' '}
          {p.regla.ambar.v_max} km/h). Rojo: lo demás.
        </p>
      </section>
      <p class="mt-10 border-t border-surco pt-3 text-sm text-tinta-2">{p.atribucion}</p>
    </main>
  )
}

const raiz = document.getElementById('app')
if (raiz) render(<Estado />, raiz)
montarPagina()
