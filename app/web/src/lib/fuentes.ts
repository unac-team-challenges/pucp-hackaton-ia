// Fuentes que respaldan lo que dice la página. Cada recomendación cita una por su id; se listan al final.
// Solo entran fuentes abiertas y leídas por el equipo (investigacion/rubrica y la revisión del 8-dic-2026).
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
    id: 'bom',
    tipo: 'Guía oficial',
    titulo: 'Delta T',
    quien: 'Bureau of Meteorology, Australia',
    anio: 'consultado en 2026',
    url: 'https://www.bom.gov.au/lam/deltat.shtml',
    dice: 'Al aplicar plaguicidas, ΔT debería estar idealmente entre 2 y 8, y no pasar de 10: indica cuánto dura la gota antes de evaporarse.',
  },
  {
    id: 'grdc',
    tipo: 'Ficha técnica',
    titulo: 'Practical tips for spraying',
    quien: 'GRDC (Grains Research and Development Corporation), Australia',
    anio: '2025',
    url: 'https://grdc.com.au/__data/assets/pdf_file/0025/618811/practical-tips-for-spraying-grdc-20250131.pdf',
    dice: 'Pulverizar con ΔT entre 2 y 8, con precaución por debajo de 2 o por encima de 10; por encima de 12, no aplicar. De día, viento constante sobre 4–5 km/h y siempre por debajo de 15–20 km/h; de noche, con aire estable, sale mucho más producto fuera del campo.',
  },
  {
    id: 'fao',
    tipo: 'Guía internacional',
    titulo: 'Guidelines on Good Practice for Ground Application of Pesticides',
    quien: 'FAO, Roma',
    anio: '2001',
    url: 'https://www.fao.org/3/y2767e/y2767e.pdf',
    dice: 'Con calma o aire ligero (menos de 3 km/h): no pulverizar. De 3 a 7 km/h, condiciones ideales; de 10 a 15, moderadas. Para la mayoría de productos, una lluvia 2 horas después de aplicar no obliga a repetir.',
  },
  {
    id: 'senasa',
    tipo: 'Guía oficial del Perú',
    titulo: 'Guía para la implementación de Buenas Prácticas Agrícolas para el cultivo de papa',
    quien: 'SENASA, Perú',
    anio: '2020',
    url: 'https://senasa.gob.pe/senasa/descargasarchivos/2020/07/Guia-BPA-PAPA.pdf',
    dice: 'Evitar aplicar con viento mayor a 15 km/h, aplicar en horas frescas y repetir la aplicación si llueve antes de 12 horas.',
  },
  {
    id: 'ndsu',
    tipo: 'Ficha de extensión',
    titulo: 'Understanding Air Temperature Inversions Relating to Pesticide Drift (AE1876)',
    quien: 'J. Nowatzki, NDSU Extension, EE. UU.',
    anio: '2022',
    url: 'https://www.ndsu.edu/agriculture/extension/publications/understanding-air-temperature-inversions-relating-pesticide-drift',
    dice: 'Las inversiones son estables con vientos de menos de 5 mph (unos 8 km/h) y empiezan al atardecer: las gotas finas caen apenas unos centímetros por segundo y pueden recorrer cientos de metros.',
  },
  {
    id: 'cip-percepciones',
    tipo: 'Artículo científico',
    titulo:
      'Farmer Perceptions Related to Potato Production and Late Blight Management in Two Communities in the Peruvian Andes',
    quien:
      'Pérez, Forbes, Arias, Pradel, Kawarazuka y Andrade-Piedra (CIP), Frontiers in Sustainable Food Systems 6:873490',
    anio: '2022',
    url: 'https://frontiersin.org/articles/10.3389/fsufs.2022.873490/full',
    dice: 'En Pasco y Junín casi todos los productores señalan la rancha como su principal problema; fumigan cerca de una vez por semana, muchos entre 11 y 20 veces por campaña.',
  },
  {
    id: 'cip-dss',
    tipo: 'Informe de investigación',
    titulo: 'Decision support system for controlling Late Blight: field trials in the Peruvian highlands',
    quien: 'Centro Internacional de la Papa (CIP)',
    anio: '2023',
    url: 'https://cgspace.cgiar.org/server/api/core/bitstreams/a3c8eb89-a5cd-48a1-8624-c8f9e994cab6/content',
    dice: 'Decidir cuándo fumigar con un sistema de apoyo controló la rancha igual que fumigar cada semana, con 4 a 7 aplicaciones en vez de 9.',
  },
  {
    id: 'unasam',
    tipo: 'Artículo científico',
    titulo: 'Consecuencias del uso excesivo de pesticidas en el cultivo de maíz en el Callejón de Huaylas',
    quien: 'Salvador-Méndez, Reyes Huamán, Borja Villanueva y Vilca-Mallqui (UNASAM), Aporte Santiaguino 18(2)',
    anio: '2025',
    url: 'https://revistas.unasam.edu.pe/index.php/Aporte_Santiaguino/es/article/download/1327/1449/7939',
    dice: 'En Carhuaz, el 77,8 % de 63 agricultores aplica cada ocho días sin protección (15 a 18 aplicaciones por campaña) y reportan intoxicaciones de personas y animales.',
  },
  {
    id: 'wageningen',
    tipo: 'Informe de investigación',
    titulo: 'Spray Drift from Knapsack Sprayers (Note 658)',
    quien: 'Franke, Kempenaar, Holterman y van de Zande, Plant Research International, Wageningen',
    anio: '2010',
    url: 'https://edepot.wur.nl/135329',
    dice: 'Con la mochila, el equipo del pequeño productor, pasar de 3 a 5 m/s de viento puede duplicar la deriva; la calma total tampoco es ideal.',
  },
  {
    id: 'tofoli',
    tipo: 'Artículo científico',
    titulo: 'Effect of simulated rain on the efficiency of fungicides in potato late blight and early blight control',
    quien: 'Töfoli, Domingues, Tavares de Melo y Ferrari, Semina: Ciências Agrárias 35(6)',
    anio: '2014',
    url: 'https://www.redalyc.org/pdf/4457/445744145010.pdf',
    dice: 'Una lluvia poco después de fumigar la papa le quita eficacia al fungicida, sobre todo a los de contacto; cuanto más tiempo seca antes de la lluvia, mejor controla la rancha.',
  },
  {
    id: 'nepena',
    tipo: 'Noticia',
    titulo: 'Crop-spraying plane sickens 92 children in northern Peru',
    quien: 'Peru Reports',
    anio: '2016',
    url: 'https://perureports.com/?p=3994',
    dice: 'En Nepeña (Santa, Áncash) una avioneta fumigó un cañaveral junto a un colegio en horario de clases: 92 alumnos y 3 docentes afectados.',
  },
  {
    id: 'minsa',
    tipo: 'Vigilancia oficial',
    titulo: 'Vigilancia epidemiológica del riesgo de exposición e intoxicación por plaguicidas, Perú, SE 39-2026',
    quien: 'CDC-MINSA, Perú',
    anio: '2026',
    url: 'https://www.dge.gob.pe/portal/docs/vigilancia/sala/2026/SE39/plaguicidas.pdf',
    dice: '1 515 casos de intoxicación aguda por plaguicidas notificados en el Perú en 2026 hasta la semana 39, con más proporción en personas que trabajan en el campo.',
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
    dice: 'Fórmula de la temperatura de bulbo húmedo con la que calculamos ΔT a partir de la temperatura y la humedad.',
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
]
export const numero = (id: string) => FUENTES.findIndex((f) => f.id === id) + 1

/** Lo que ya pasó o ya se midió: por qué importa fumigar a la hora correcta. */
export const CASOS: { cifra: string; texto: string; fuente: string }[] = [
  {
    cifra: '11 a 20',
    texto: 'fumigaciones por campaña contra la rancha hacen muchos productores de papa de la sierra central.',
    fuente: 'cip-percepciones',
  },
  {
    cifra: '4–7 en vez de 9',
    texto:
      'aplicaciones bastaron en ensayos del CIP cuando se eligió el momento con datos del clima, con el mismo control de la rancha.',
    fuente: 'cip-dss',
  },
  {
    cifra: '77,8 %',
    texto:
      'de los productores de maíz encuestados en Carhuaz aplica cada ocho días sin protección; reportan intoxicaciones de personas y animales.',
    fuente: 'unasam',
  },
  {
    cifra: '×2',
    texto: 'puede crecer la deriva de una mochila al pasar de 3 a 5 m/s de viento (de 11 a 18 km/h).',
    fuente: 'wageningen',
  },
  {
    cifra: '92 escolares',
    texto: 'afectados en Nepeña (Áncash) por una fumigación junto a su colegio en horario de clases.',
    fuente: 'nepena',
  },
  {
    cifra: '1 515',
    texto:
      'intoxicaciones agudas por plaguicidas notificadas en el Perú en 2026 hasta la semana 39, sobre todo entre quienes trabajan en el campo.',
    fuente: 'minsa',
  },
]
