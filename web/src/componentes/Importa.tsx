import { CASOS } from '../lib/fuentes'
import { Cita } from './Cita'

/** Lo que ya pasó o ya se midió en los Andes: por qué fumigar a la hora correcta vale la pena. */
export function Importa() {
  return (
    <section aria-labelledby="t-importa" class="revelar">
      <h2 id="t-importa" class="text-2xl font-bold tracking-tight">
        Por qué importa la hora
      </h2>
      <p class="mt-1 max-w-[60ch] text-tinta-2">
        Fumigar con mal tiempo es plata perdida y un riesgo para la familia y los vecinos. Esto es lo que ya se midió en
        el Perú y en estudios de campo.
      </p>
      <ul class="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {CASOS.map((c) => (
          <li key={c.fuente} class="levanta rounded-2xl border border-surco bg-suelo p-5">
            <p class="text-3xl font-bold tracking-tight text-fumiga">{c.cifra}</p>
            <p class="mt-1">
              {c.texto}
              <Cita id={c.fuente} />
            </p>
          </li>
        ))}
      </ul>
    </section>
  )
}
