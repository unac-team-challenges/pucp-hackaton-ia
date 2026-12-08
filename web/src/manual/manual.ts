import '../styles/index.css'
import './manual.css'
import { montarPagina } from '../lib/paginas'

montarPagina()

// Capturas del tema que se ve: en oscuro, las de public/manual/oscuro/ (al imprimir siempre en claro).
const tema = document.documentElement.dataset.tema
const oscuro = tema ? tema === 'oscuro' : matchMedia('(prefers-color-scheme: dark)').matches
if (oscuro && !matchMedia('print').matches)
  for (const img of document.querySelectorAll<HTMLImageElement>('figure img[src^="/manual/"]'))
    img.src = img.getAttribute('src')?.replace('/manual/', '/manual/oscuro/') ?? img.src

// Índice de arriba: una pastilla por parte del manual.
const nav = document.getElementById('indice-manual')
if (nav) {
  const ul = document.createElement('ul')
  ul.className = 'sin-barra flex gap-1.5 overflow-x-auto'
  for (const h of document.querySelectorAll<HTMLHeadingElement>('.manual-grid h2[id]')) {
    const li = document.createElement('li')
    li.className = 'shrink-0'
    const a = document.createElement('a')
    a.href = `#${h.id}`
    a.className =
      'boton block rounded-full border border-surco bg-suelo/80 px-3 py-1.5 text-sm font-bold whitespace-nowrap'
    a.textContent = (h.textContent ?? '').replace(/^[\d.b-d]+\s*/, '')
    li.append(a)
    ul.append(li)
  }
  nav.append(ul)
}
