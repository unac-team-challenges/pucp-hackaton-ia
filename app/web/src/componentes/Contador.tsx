import { useEffect, useRef, useState } from 'preact/hooks'

/**
 * Cifra que sube de 0 a su valor cuando entra en pantalla (una sola vez). El lector de pantalla oye solo el valor final;
 * sin IntersectionObserver, con «reducir movimiento» o si ya está a la vista al cargar, se muestra quieta.
 */
export function Contador({ valor, formato, ms = 900 }: { valor: number; formato: (x: number) => string; ms?: number }) {
  const ref = useRef<HTMLSpanElement>(null)
  const [t, setT] = useState(1) // progreso 0..1 (1 = valor final)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    if (matchMedia('(prefers-reduced-motion: reduce)').matches || el.getBoundingClientRect().top < innerHeight) return
    setT(0)
    let raf = 0
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e?.isIntersecting) return
        io.disconnect()
        const t0 = performance.now()
        const paso = (ahora: number) => {
          const k = Math.min(1, (ahora - t0) / ms)
          setT(1 - (1 - k) ** 3)
          if (k < 1) raf = requestAnimationFrame(paso)
        }
        raf = requestAnimationFrame(paso)
      },
      { threshold: 0.6 },
    )
    io.observe(el)
    return () => {
      io.disconnect()
      cancelAnimationFrame(raf)
    }
  }, [valor, ms])
  return (
    <>
      <span class="sr-only">{formato(valor)}</span>
      <span aria-hidden="true" ref={ref}>
        {formato(valor * t)}
      </span>
    </>
  )
}
