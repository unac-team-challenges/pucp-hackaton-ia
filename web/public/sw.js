// Sin señal en la chacra: la página se guarda al instalar; el pronóstico va primero a la red y, si no hay, al último guardado.
// shortcut: un solo caché que no poda assets viejos; subir la versión si crece demasiado (cada build cambia los hashes).
const CACHE = 'fumigo-v4'
self.addEventListener('install', (e) => {
  const paginas = ['/', '/manual.html', '/como-funciona.html', '/terminos.html', '/estado.html', '/afiche.html']
  e.waitUntil(
    caches.open(CACHE).then(async (c) => {
      await c.addAll([...paginas, '/manual.pdf', '/manifest.webmanifest', '/icono.svg'])
      // los JS y CSS que enlaza cada página: sin ellos, una página no visitada abre en blanco sin señal
      const html = await Promise.all(paginas.map((p) => c.match(p).then((r) => r.text())))
      await c.addAll([...new Set(html.flatMap((t) => t.match(/\/assets\/[\w.-]+\.(?:js|css)/g) || []))])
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
    // ignoreSearch: /afiche.html?pueblo=yungay usa el afiche guardado (el pueblo lo lee la página de la URL)
    const guardado = () => caches.match(e.request, { ignoreSearch: true }).then((r) => r || caches.match('/'))
    // un 5xx también usa lo guardado: mejor el último pronóstico que «no disponible»
    e.respondWith(fetch(e.request).then((r) => (r.status >= 500 ? guardado().then((g) => g || r) : guardar(r))).catch(guardado))
  } else {
    // ignoreVary: los módulos piden con Origin y el servidor responde Vary: Origin; lo guardado al instalar no lo lleva
    e.respondWith(caches.match(e.request, { ignoreVary: true }).then((r) => r || fetch(e.request).then(guardar)))
  }
})
