// Sin señal en la chacra: la página se guarda al instalar; el pronóstico va primero a la red y, si no hay, al último guardado.
const CACHE = 'fumigo-v1'
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(['/', '/manifest.webmanifest', '/icono.svg'])))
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
    e.respondWith(fetch(e.request).then(guardar).catch(() => caches.match(e.request).then((r) => r || caches.match('/'))))
  } else {
    e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request).then(guardar)))
  }
})
