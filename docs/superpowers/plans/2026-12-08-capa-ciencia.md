# Capa «Cómo lo sabemos» y mapa a detalle — plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (ejecución nativa, pedida por el usuario).

**Goal:** que el jurado vea, bajo la vista del agricultor, de dónde nace el modelo y qué cambia frente al GFS, con un mapa legible.

**Architecture:** el motor suma `clase_gfs` a `grilla.json` (opcional en v1). La web agrega funciones puras en
`src/lib/mapa.ts` (relieve, diferencia, celda bajo el puntero, cono), reescribe `Mapa.tsx` sobre ellas y suma
`Ciencia.tsx` (franja con 3 hechos y el paper).

**Tech Stack:** Python 3 + numpy (motor), Preact 11 + signals, Canvas 2D, Tailwind 4.3.5, Vitest 5, Playwright 1.65 + axe.

**Spec:** `docs/superpowers/specs/2026-12-08-capa-ciencia-design.md`

## Global Constraints

- Contrato v1 compatible hacia atrás: `clase_gfs` opcional, patrón `^[012]{2450}$`.
- Paper: Carhuancho, Villanueva, Yarlequé y Príncipe (2025), *AI in Geosciences* 6, 100143, `https://doi.org/10.1016/j.aiig.2025.100143`.
- Frases prohibidas: «validado con estaciones», «más preciso que SENAMHI», «alerta oficial», «predecimos lluvia». Usar «comparado con 5 estaciones».
- WCAG 2.2 AA (axe sin violaciones), 320 px sin scroll horizontal, `prefers-reduced-motion`, claro y oscuro.
- `grilla.json` solo se baja al pedir el mapa; la portada no suma JS de mapa.
- Cono de deriva rotulado «dirección del viento (orientativo)», nunca «zona afectada».

## Review Focus

1. `grilla.json` viejo sin `clase_gfs` → el conmutador del GFS no aparece y el mapa del modelo funciona igual (T3, prueba con la grilla sin el campo).
2. Viento en calma (< 3 km/h) en el pueblo → no se dibuja cono; el texto dice «casi sin viento» (T2 `cono` → null; T3).
3. Celdas en el borde o puntero fuera del canvas → la lectura no muestra datos de otra celda (T2 `celdaEn` → null fuera).
4. Cambio de tema con el mapa abierto → relieve y clases se redibujan con los colores del tema nuevo (T3 E2E oscuro + axe).
5. `validacion.json` caído → la franja muestra los otros 2 hechos y el paper, sin romper la página (T4).

---

### Task 1: Motor publica `clase_gfs`

**Files:** Modify `producto_mvp/app/api.py` (`grilla`, `exportar`), `app/reglas.py` (`precalcular` pasa `G`),
`contrato/pronostico.schema.json` (`$defs` de la hora de la grilla), `contrato/generar_ejemplos.py`; test `tests/test_api.py`.
Copiar el esquema y `ejemplos/grilla_normal.json` regenerados a `producto_web/contrato/`.

**Interfaces:** Produces: `grilla(Y, t, st, Xgfs=None, G=None)`; cada hora con `clase_gfs: str` si `G` viene.

- [ ] Test `test_grilla_clase_gfs`: con `G` la hora trae `clase_gfs` de 2 450 dígitos 0–2 e igual a `reglas.clase(G[n], dem)`; sin `G` el campo no está; ambos validan contra el esquema.
- [ ] Correr: falla por el campo ausente. Implementar. Correr `make test`: verde. Regenerar ejemplos. Commit en `producto/motor-api`.

### Task 2: Funciones puras del mapa

**Files:** Create `web/src/lib/mapa.ts`, `web/src/lib/mapa.test.ts`.

**Interfaces:** Produces:
- `sombreado(dem: number[], filas: number, columnas: number): Float32Array` — 0 (sombra) a 1 (luz), luz del noroeste (azimut 315°, altura 45°), fila 0 = sur.
- `cambio(a: string, b: string): number` — fracción de celdas con clase distinta.
- `celdaEn(x: number, y: number, ancho: number, alto: number, filas: number, columnas: number): number | null` — índice fila·columnas+col (fila 0 abajo); null fuera.
- `cono(grados: number, kmh: number): { largo: number; apertura: number } | null` — null si kmh < 3; largo ∝ kmh con tope; apertura 30°.

- [ ] Tests: plano → sombreado constante; ladera que mira al NO más clara que la que mira al SE; `cambio('012','010') ≈ 1/3`; `celdaEn` esquina inferior izquierda → 0, fuera → null; `cono(90, 2)` → null, `cono(90, 30).largo` ≤ tope.
- [ ] Rojo → implementar → verde → commit.

### Task 3: Mapa a detalle

**Files:** Modify `web/src/componentes/Mapa.tsx`, `web/src/lib/viento.ts` (tipo `Grilla` con `clase_gfs?: string`), `web/e2e/mapa.spec.ts`.

**Interfaces:** Consumes T2. `Mapa({ pueblo, pueblos, fecha, elegir })`: `pueblos: Pueblo[]`, `elegir(id: string)`.

- [ ] Panel grande: relieve (grises de `--surco`/`--tinta-2`) + clases con alfa + trama en rojo + 10 pueblos con nombre; el elegido con anillo; clic en un pueblo → `elegir`.
- [ ] Conmutador «Nuestro modelo (3 km) | Pronóstico global (27 km)» (radios nativos) solo si hay `clase_gfs`; línea «a esta hora, el modelo cambia la clase en X % de la región».
- [ ] Cono desde el pueblo a la hora del deslizador; lectura de la celda bajo el puntero o el pueblo elegido (cota, clase, T, viento) en un `aria-live`.
- [ ] Partículas 27 vs 3 km debajo, más grandes; pausa y movimiento reducido como hoy.
- [ ] E2E: conmutador cambia el `aria-label` del mapa; sin `clase_gfs` no hay conmutador; clic en Yungay cambia el pueblo; axe claro/oscuro; 320 px; captura. Commit.

### Task 4: Franja «Cómo lo sabemos»

**Files:** Create `web/src/componentes/Ciencia.tsx`; modify `web/src/app.tsx`, `web/como-funciona.html` (cita y botón del paper); E2E en `web/e2e/como.spec.ts`.

- [ ] 3 hechos con cifra y enlace (estaciones → `/como-funciona.html`, pueblo → texto, huella corta de `mezcla_v10a.npz` → `/estado.html`) y botón «Leer el paper» con la cita.
- [ ] E2E: el enlace del paper apunta al DOI; con `validacion.json` 503 quedan 2 hechos y el paper; axe. Commit.

### Task 5: Verificación de cierre

- [ ] `pnpm lint && pnpm test && pnpm e2e && pnpm integracion`; Lighthouse ≥ 95 en las 4 categorías; Podman `make web-contenedor`.
- [ ] Revisión independiente de la rama (agente revisor); aplicar hallazgos con su prueba; push; actualizar PR #13 y TABLERO.
