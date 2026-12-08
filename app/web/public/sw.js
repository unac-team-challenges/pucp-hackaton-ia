// Sin señal en la chacra: la página se guarda al instalar; el pronóstico va primero a la red y, si no hay, al último guardado.
// shortcut: un solo caché que no poda assets viejos; subir la versión si crece demasiado (cada build cambia los hashes).
const CACHE = 'fumigo-v6'
// Nombres de /assets/ que cita un texto: /assets/x.css en el HTML, url(/assets/x.woff2) en el CSS, import(`./x.js`) en el JS.
// Sin el relieve 3D (three) ni el mapa real (Leaflet): ~190 KB comprimidos que se bajan solo si alguien los abre.
const PESADOS = /^\/assets\/(Relieve3D|MapaReal)-/
const citados = (t) =>
  (t.match(/(?:\/assets\/|\.\/)[\w.-]+\.(?:js|css|woff2)/g) || [])
    .map((x) => `/assets/${x.split('/').pop()}`)
    .filter((u) => !PESADOS.test(u))
self.addEventListener('install', (e) => {
  const paginas = ['/', '/manual.html', '/como-funciona.html', '/terminos.html', '/estado.html', '/afiche.html']
  e.waitUntil(
    caches.open(CACHE).then(async (c) => {
      await c.addAll([...paginas, '/manual.pdf', '/manifest.webmanifest', '/icono.svg?v=2'])
      // Lo que enlaza cada página y, a su vez, sus CSS y JS (fuentes, trozos de import()): sin esto, una página no
      // visitada abre en blanco sin señal. allSettled: un recurso que falle no deja al service worker sin instalar.
      const leer = (u) => c.match(u).then((r) => (r ? r.text() : ''))
      const vistos = new Set()
      let nuevos = (await Promise.all(paginas.map(leer))).flatMap(citados)
      while (nuevos.length) {
        nuevos = [...new Set(nuevos)].filter((u) => !vistos.has(u))
        for (const u of nuevos) vistos.add(u)
        await Promise.allSettled(nuevos.map((u) => c.add(u)))
        nuevos = (await Promise.all(nuevos.filter((u) => !u.endsWith('.woff2')).map(leer))).flatMap(citados)
      }
    }),
  )
  self.skipWaiting()
})
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))))
  self.clients.claim()
})
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url)
  if (e.request.method !== 'GET' || u.origin !== location.origin) return
  const guardar = (r) => {
    if (r.ok) {
      const copia = r.clone()
      caches.open(CACHE).then((c) => c.put(e.request, copia))
    }
    return r
  }
  if (u.pathname.startsWith('/api/') || e.request.mode === 'navigate') {
    // ignoreSearch solo al navegar: /afiche.html?pueblo=yungay usa el afiche guardado (el pueblo sale de la URL)
    const guardado = () =>
      caches.match(e.request, { ignoreSearch: e.request.mode === 'navigate' }).then((r) => r || caches.match('/'))
    // un 5xx también usa lo guardado: mejor el último pronóstico que «no disponible»
    e.respondWith(fetch(e.request).then((r) => (r.status >= 500 ? guardado().then((g) => g || r) : guardar(r))).catch(guardado))
  } else {
    // ignoreVary: los módulos piden con Origin y el servidor responde Vary: Origin; lo guardado al instalar no lo lleva
    e.respondWith(caches.match(e.request, { ignoreVary: true }).then((r) => r || fetch(e.request).then(guardar)))
  }
})
