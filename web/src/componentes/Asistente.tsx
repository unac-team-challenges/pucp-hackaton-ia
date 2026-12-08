import { signal } from '@preact/signals'
import { useEffect, useRef, useState } from 'preact/hooks'
import { type Contexto, type Respuesta, responder, SUGERENCIAS } from '../lib/asistente'
import { Cita } from './Cita'

type Turno = { quien: 'yo' | 'app'; r: Respuesta }
export const asistenteAbierto = signal(false)
const cerrar = () => {
  asistenteAbierto.value = false
  // el panel se desmonta con el foco dentro: vuelve al botón que lo abrió
  requestAnimationFrame(() => document.querySelector<HTMLElement>('[data-guia="asistente"]')?.focus())
}

/**
 * Asistente de preguntas cerradas: reconoce la pregunta por palabras clave y responde con el pronóstico cargado.
 * No usa IA generativa ni manda nada fuera del teléfono.
 */
export function Asistente({ ctx }: { ctx: Contexto }) {
  const [turnos, setTurnos] = useState<Turno[]>([])
  const [texto, setTexto] = useState('')
  const lista = useRef<HTMLOListElement>(null)
  const campo = useRef<HTMLInputElement>(null)
  const abierto = asistenteAbierto.value
  const preguntar = (q: string) => {
    if (!q.trim()) return
    setTurnos((t) => [...t, { quien: 'yo', r: { texto: q } }, { quien: 'app', r: responder(q, ctx) }])
    setTexto('')
  }
  useEffect(() => {
    lista.current?.lastElementChild?.scrollIntoView({ block: 'nearest' })
  }, [turnos.length])
  useEffect(() => {
    if (abierto) campo.current?.focus()
  }, [abierto])
  return (
    <div class="fixed right-3 bottom-3 z-30 flex flex-col items-end gap-2 print:hidden sm:right-5 sm:bottom-5">
      {abierto && (
        <section
          aria-labelledby="t-asistente"
          class="flex max-h-[min(34rem,calc(100dvh-6rem))] w-[min(24rem,calc(100vw-1.5rem))] flex-col overflow-hidden rounded-3xl border border-surco bg-suelo shadow-2xl"
          onKeyDown={(e) => {
            if (e.key === 'Escape') cerrar()
          }}
        >
          <header class="flex items-start justify-between gap-2 bg-fumiga px-4 py-3 text-suelo">
            <div>
              <h2 id="t-asistente" class="font-bold">
                Pregúntale al pronóstico
              </h2>
              <p class="text-xs opacity-90">
                Respuestas armadas con los datos de esta página. Nada sale de tu teléfono.
              </p>
            </div>
            <button
              type="button"
              class="grid size-10 shrink-0 place-items-center rounded-full text-xl hover:bg-white/15"
              aria-label="Cerrar el asistente"
              onClick={cerrar}
            >
              ×
            </button>
          </header>
          <ol ref={lista} aria-live="polite" class="grid flex-1 content-start gap-2 overflow-y-auto p-3">
            {turnos.length === 0 && (
              <li class="rounded-2xl bg-suelo-2 p-3 text-sm">
                Hola. Pregunta por la hora buena de hoy, de mañana o de otro pueblo, o por qué una hora no conviene.
              </li>
            )}
            {turnos.map((t, i) => (
              <li
                key={`${i}-${t.quien}`}
                class={`max-w-[85%] rounded-2xl p-3 text-sm ${t.quien === 'yo' ? 'justify-self-end bg-tinta text-suelo' : 'bg-suelo-2'}`}
              >
                <span class="sr-only">{t.quien === 'yo' ? 'Tú: ' : 'Respuesta: '}</span>
                {t.r.texto}
                <Cita id={t.r.fuente} />
                {t.r.sugerir && (
                  <span class="mt-2 flex flex-wrap gap-1">
                    {t.r.sugerir.map((s) => (
                      <button
                        type="button"
                        key={s}
                        class="min-h-9 rounded-full border border-surco bg-suelo px-3 text-xs font-bold"
                        onClick={() => preguntar(s)}
                      >
                        {s}
                      </button>
                    ))}
                  </span>
                )}
              </li>
            ))}
          </ol>
          <div class="flex gap-1.5 overflow-x-auto px-3 pb-2">
            {SUGERENCIAS.map((s) => (
              <button
                type="button"
                key={s}
                class="min-h-9 shrink-0 rounded-full border border-surco bg-suelo-2 px-3 text-xs font-bold"
                onClick={() => preguntar(s)}
              >
                {s}
              </button>
            ))}
          </div>
          <form
            class="flex gap-2 border-t border-surco p-3"
            onSubmit={(e) => {
              e.preventDefault()
              preguntar(texto)
            }}
          >
            <label class="sr-only" for="pregunta">
              Tu pregunta
            </label>
            <input
              id="pregunta"
              ref={campo}
              value={texto}
              onInput={(e) => setTexto((e.target as HTMLInputElement).value)}
              placeholder="Escribe tu pregunta…"
              autocomplete="off"
              class="min-h-12 min-w-0 flex-1 rounded-full border border-surco bg-suelo px-4"
            />
            <button type="submit" class="min-h-12 rounded-full bg-fumiga px-4 font-bold text-suelo">
              Preguntar
            </button>
          </form>
        </section>
      )}
      <button
        type="button"
        data-guia="asistente"
        aria-expanded={abierto}
        class="boton flex min-h-14 items-center gap-2 rounded-full bg-tinta px-5 font-bold text-suelo shadow-xl"
        onClick={() => (asistenteAbierto.value = !abierto)}
      >
        <span aria-hidden="true" class="text-lg">
          {abierto ? '×' : '?'}
        </span>
        {abierto ? 'Cerrar' : 'Pregúntale'}
      </button>
    </div>
  )
}
