// Leaflet 1.9 publica su build ESM sin declarar "module": importarlo directo evita el runtime de interop CJS en la portada.
declare module 'leaflet/dist/leaflet-src.esm.js' {
  export * from 'leaflet'
}
