# app/web/: la página de Alli («¿A qué hora fumigo hoy?»)

Vite 8.4.1 + Preact 11 + @preact/signals + TypeScript 7 estricto + Tailwind 4.3.5 (tokens propios) + Biome + Vitest.
Lee solo `/api/v1/*.json` (contrato v1 en `../contrato/`).

```bash
pnpm install
pnpm api:local      # copia ../salidas/api/v1 (app/salidas) a public/api/v1 (antes: make demo en la raíz)
pnpm dev            # http://127.0.0.1:5173
pnpm test           # Vitest con los ejemplos del contrato, reloj fijo 2026-12-08T15:00:00Z
pnpm lint && pnpm build
pnpm e2e           # Playwright + axe (build + preview en 4173; capturas en e2e/capturas)
pnpm preview & pnpm lighthouse   # 8-dic: rendimiento 100, accesibilidad 100, buenas prácticas 100, SEO 100
```

- `src/lib/contrato.ts`: tipos del contrato y reglas de lectura (frescura: ≤ 8 h fresco, ≤ 24 h viejo, más = sin veredicto).
- `src/styles/tokens.css`: paleta de `10_stack_y_despliegue/05` en OKLCH con `light-dark()`; `index.css` la expone a Tailwind.
