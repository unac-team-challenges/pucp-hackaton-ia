import '../styles/index.css'
import './como.css'
import { montarPagina } from '../lib/paginas'

montarPagina()

import { filas, miles, pct, svgPesas, type Validacion } from '../lib/grafico'

const $ = (id: string) => document.getElementById(id)

fetch('/api/v1/validacion.json')
  .then((r) => (r.ok ? (r.json() as Promise<Validacion>) : Promise.reject(new Error(String(r.status)))))
  .then((v) => {
    const f = filas(v)
    const g = $('grafico'),
      t = $('tabla'),
      tot = $('total')
    if (g) g.innerHTML = svgPesas(f, Math.max(300, Math.min(640, g.clientWidth)))
    if (tot)
      tot.textContent = `En ${miles(v.total.horas)} horas acertó el ${pct(v.total.acierto_modelo)}; el pronóstico global, el ${pct(v.total.acierto_gfs)}.`
    if (t)
      t.innerHTML = `<caption class="sr-only">Acierto por estación</caption><thead><tr><th scope="col">Estación</th><th scope="col">Horas</th><th scope="col">Nuestro modelo</th><th scope="col">Pronóstico global</th></tr></thead><tbody>${f
        .map(
          (r) =>
            `<tr><th scope="row">${r.nombre.replace(/[&<>]/g, '')}</th><td>${r.horas}</td><td>${pct(r.modelo)}</td><td>${pct(r.gfs)}</td></tr>`,
        )
        .join('')}</tbody>`
  })
  .catch(() => {
    const g = $('grafico')
    if (g) g.textContent = 'No se pudo cargar la comparación ahora.'
  })
