// Fuentes que respaldan lo que dice la página. Cada recomendación cita una por su id; se listan al final.
// Solo entran fuentes leídas por el equipo (investigacion/rubrica/01_valor/02 y 09/03).
export type Fuente = {
  id: string
  titulo: string
  quien: string
  anio: string
  url: string
  dice: string
  tipo: string
}

export const FUENTES: Fuente[] = [
  {
    id: 'grdc',
    tipo: 'Guía técnica',
    titulo: 'Practical tips for spraying',
    quien: 'GRDC (Grains Research and Development Corporation), Australia',
    anio: '2025',
    url: 'https://grdc.com.au/__data/assets/pdf_file/0025/618811/practical-tips-for-spraying-grdc-20250131.pdf',
    dice: 'ΔT entre 2 y 8 °C es apto para pulverizar; por encima de 10 °C, con precaución.',
  },
  {
    id: 'queensland',
    tipo: 'Guía oficial',
    titulo: 'Minimising the impacts of spray drift',
    quien: 'Gobierno de Queensland, Australia',
    anio: 'consultado en 2026',
    url: 'https://www.business.qld.gov.au/industries/farms-fishing-forestry/agriculture/sustainable/chemical/spray-drift/minimise',
    dice: 'El viento ideal para pulverizar está entre 3 y 15 km/h, y no se debe aplicar con inversión térmica.',
  },
  {
    id: 'senamhi-rancha',
    tipo: 'Boletín oficial',
    titulo: 'Boletín de riesgo agroclimático: papa en Áncash',
    quien: 'SENAMHI, Perú',
    anio: '2026',
    url: 'https://www.senamhi.gob.pe/load/file/03811SENA-57.pdf',
    dice: 'Las condiciones húmedas y los días cálidos mantienen la incidencia de rancha y alternaria en la papa.',
  },
  {
    id: 'stull',
    tipo: 'Artículo científico',
    titulo: 'Wet-bulb temperature from relative humidity and air temperature',
    quien: 'R. Stull, Journal of Applied Meteorology and Climatology 50:2267',
    anio: '2011',
    url: 'https://doi.org/10.1175/JAMC-D-11-0143.1',
    dice: 'Fórmula para la temperatura de bulbo húmedo con la que calculamos ΔT a partir de la temperatura y la humedad.',
  },
  {
    id: 'mateo',
    tipo: 'Datos abiertos',
    titulo: 'Hydrometeorological data of the Cordillera Blanca, 2004–2020',
    quien: 'Mateo et al., Earth System Science Data 14:2865',
    anio: '2022',
    url: 'https://essd.copernicus.org/articles/14/2865/2022/',
    dice: 'Estaciones reales de la Cordillera Blanca: muestran cuánto cambia el clima de un valle a otro.',
  },
  {
    id: 'unalm',
    tipo: 'Tesis',
    titulo: 'Estudio sobre el control de la rancha en papa (repositorio institucional)',
    quien: 'Universidad Nacional Agraria La Molina',
    anio: 'consultado en 2026',
    url: 'https://repositorio.lamolina.edu.pe/items/5012aeda-7223-400f-88c6-6bdb48b4f671',
    dice: 'La rancha (Phytophthora infestans) es la enfermedad que más fumigaciones obliga en la papa peruana.',
  },
]
export const numero = (id: string) => FUENTES.findIndex((f) => f.id === id) + 1
