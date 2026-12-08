import { useState } from 'preact/hooks'
import type { Pronostico } from '../lib/contrato'
import { bajar, csv, tsv } from '../lib/exportar'
import { fechaCorta } from '../lib/texto'

/** Los 10 pueblos y sus días en una tabla, para técnicos y agencias agrarias. */
export function Tablero({ p }: { p: Pronostico }) {
  const [aviso, setAviso] = useState('')
  const pueblos = Object.values(p.pueblos)
  const fechas = [...new Set(pueblos.flatMap((x) => x.dias.map((d) => d.fecha)))].sort()
  return (
    <details class="revelar mt-10">
      <summary class="min-h-12 cursor-pointer py-3 font-bold">Todos los pueblos (para técnicos)</summary>
      <div class="overflow-x-auto">
        <table class="mt-2 w-full text-left text-sm">
          <caption class="sr-only">Hora buena para fumigar por pueblo y día, según nuestro modelo</caption>
          <thead>
            <tr>
              <th scope="col" class="py-1 pr-2">
                Pueblo
              </th>
              {fechas.map((f) => (
                <th key={f} scope="col" class="py-1 pr-2 capitalize">
                  {fechaCorta(f)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pueblos.map((x) => (
              <tr key={x.id} class="border-t border-surco">
                <th scope="row" class="py-1 pr-2">
                  <a class="underline" href={`/?pueblo=${x.id}`}>
                    {x.nombre}
                  </a>
                </th>
                {fechas.map((f) => {
                  const d = x.dias.find((y) => y.fecha === f)
                  return (
                    <td key={f} class={`py-1 pr-2 ${d?.ventana ? 'text-fumiga' : 'text-tinta-2'}`}>
                      {d ? (d.ventana ? `✔ ${d.ventana[0]}–${d.ventana[1]} h` : '✕ no') : '—'}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div class="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          class="min-h-12 rounded-md border border-surco px-3 text-sm"
          onClick={() =>
            navigator.clipboard.writeText(tsv(p)).then(
              () => setAviso('Tabla copiada: pégala en Excel o Sheets.'),
              () => setAviso('No se pudo copiar.'),
            )
          }
        >
          Copiar tabla
        </button>
        <button
          type="button"
          class="min-h-12 rounded-md border border-surco px-3 text-sm"
          onClick={() => bajar('fumigo-pueblos.csv', csv(p), 'text/csv;charset=utf-8')}
        >
          Bajar CSV
        </button>
        <a class="min-h-12 rounded-md border border-surco px-3 text-sm leading-[3rem]" href="/api/v1/openapi.json">
          API pública
        </a>
      </div>
      <p role="status" class="mt-1 min-h-6 text-sm text-tinta-2">
        {aviso}
      </p>
    </details>
  )
}
