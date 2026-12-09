import { useEffect, useRef, useState } from 'preact/hooks'
import { type Contexto, GRUPOS, type Respuesta, responder } from '../lib/asistente'
import { asistenteAbierto, irA } from './Capas'
import { Cita } from './Cita'
import { abrirRecorrido } from './Recorrido'

type Turno = { quien: 'yo' | 'app'; r: Respuesta }
const cerrar = () => {
  asistenteAbierto.value = false
  // el panel se desmonta con el foco dentro: vuelve al botón que lo abrió
  requestAnimationFrame(() =>
    // el botón flotante (pantallas grandes) o el de la barra de abajo (teléfono): el que se ve
    [...document.querySelectorAll<HTMLElement>('[data-guia="asistente"]')].find((b) => b.offsetParent)?.focus(),
  )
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
  // En el celular, al bajar más de una pantalla el botón queda en «?» para no tapar el texto que se lee.
  const [compacto, setCompacto] = useState(false)
  useEffect(() => {
    const ver = () => setCompacto(scrollY > innerHeight)
    addEventListener('scroll', ver, { passive: true })
    return () => removeEventListener('scroll', ver)
  }, [])
  const preguntar = (q: string) => {
    if (!q.trim()) return
    const r = responder(q, ctx)
    setTurnos((t) => [...t, { quien: 'yo', r: { texto: q } }, { quien: 'app', r }])
    setTexto('')
    if (r.ir?.ya) irA(r.ir.id)
  }
  useEffect(() => {
    lista.current?.lastElementChild?.scrollIntoView({ block: 'nearest' })
  }, [turnos.length])
  useEffect(() => {
    if (abierto) campo.current?.focus()
  }, [abierto])
  return (
    <div class="fixed right-3 bottom-[calc(5rem+env(safe-area-inset-bottom))] z-30 flex flex-col items-end gap-2 print:hidden sm:right-5 sm:bottom-5">
      {abierto && (
        <section
          aria-labelledby="t-asistente"
          class="flex max-h-[min(38rem,calc(100dvh-6rem))] w-[min(26rem,calc(100vw-1.5rem))] flex-col overflow-hidden rounded-3xl border border-surco bg-suelo shadow-2xl"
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
                Hola. Pregunta por la hora buena de hoy, de mañana o de otro pueblo, por qué una hora no conviene, o
                pídeme que te lleve a una parte de la página.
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
                {t.r.ir && !t.r.ir.ya && (
                  <button
                    type="button"
                    class="boton mt-2 flex min-h-11 items-center gap-1 rounded-full border border-fumiga px-3 text-xs font-bold text-fumiga"
                    onClick={() => t.r.ir && irA(t.r.ir.id)}
                  >
                    Ver {t.r.ir.nombre} ↓
                  </button>
                )}
                {t.r.sugerir && (
                  <span class="mt-2 flex flex-wrap gap-1">
                    {t.r.sugerir.map((s) => (
                      <button
                        type="button"
                        key={s}
                        class="min-h-11 rounded-full border border-surco bg-suelo px-3 text-xs font-bold"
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
          {/* sugerencias agrupadas: se ven todas al empezar; después, plegadas para dejar sitio a la charla */}
          <details open={turnos.length === 0} class="border-t border-surco px-3 py-2">
            <summary class="cursor-pointer text-xs font-bold text-tinta-2">Preguntas sugeridas</summary>
            <div class="mt-2 grid gap-2">
              {GRUPOS.map(([titulo, qs]) => (
                <div key={titulo}>
                  <p class="text-xs text-tinta-2">{titulo}</p>
                  <div class="mt-1 flex flex-wrap gap-1.5">
                    {qs.map((q) => (
                      <button
                        type="button"
                        key={q}
                        class="boton min-h-11 rounded-full border border-surco bg-suelo-2 px-3 text-xs font-bold"
                        onClick={() => preguntar(q)}
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </details>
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
              maxLength={300}
              autocomplete="off"
              class="min-h-11 min-w-0 flex-1 rounded-full border border-surco bg-suelo px-4"
            />
            <button type="submit" class="min-h-11 rounded-full bg-fumiga px-4 font-bold text-suelo">
              Preguntar
            </button>
          </form>
          {/* las otras ayudas, a un toque de aquí: la guía corta y el manual completo */}
          <p class="flex flex-wrap items-center gap-x-1 border-t border-surco px-3 text-xs text-tinta-2">
            ¿Primera vez?
            <button
              type="button"
              class="min-h-11 px-1 font-bold underline"
              onClick={() => {
                cerrar()
                abrirRecorrido()
              }}
            >
              Guía de 3 pasos
            </button>
            ·
            <a class="inline-flex min-h-11 items-center px-1 font-bold underline" href="/manual.html">
              Manual de uso
            </a>
          </p>
        </section>
      )}
      <button
        type="button"
        data-guia="asistente"
        aria-expanded={abierto}
        class="boton flex min-h-11 items-center gap-2 rounded-full bg-tinta px-4 font-bold text-suelo shadow-xl max-sm:hidden"
        onClick={() => (asistenteAbierto.value = !abierto)}
      >
        <span aria-hidden="true" class="text-lg">
          {abierto ? '×' : '?'}
        </span>
        <span class={compacto && !abierto ? 'max-sm:sr-only' : ''}>{abierto ? 'Cerrar' : 'Pregúntale'}</span>
      </button>
    </div>
  )
}
