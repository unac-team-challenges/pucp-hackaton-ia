#!/bin/sh
# Capturas @visual de lab.html en el contenedor oficial de Playwright: mismas fuentes y rasterizado en cualquier equipo.
# Uso: pnpm visual (comparar) · pnpm visual:base (regenerar las bases). Podman sin root; `docker` también sirve.
# node_modules y la tienda de pnpm van en volúmenes con nombre: no tocan los del equipo ni crean .pnpm-store en el repo.
set -eu
cd "$(dirname "$0")/../.."
exec podman run --rm --init --cpuset-cpus=0-3 --memory=4g --label proyecto=thetigers \
  -v "$PWD":/repo:Z -v thetigers-visual-nm:/repo/web/node_modules -v thetigers-visual-cache:/cache \
  -w /repo/web -e PORT="${PORT:-4174}" -e VISUAL=1 -e CI=1 -e npm_config_cache=/cache/npm \
  mcr.microsoft.com/playwright:v1.65.2-noble bash -c '
    export PATH=/cache/pnpm-bin/bin:$PATH
    [ "$(pnpm -v 2>/dev/null)" = 12.23.0 ] || npm i -g --prefix /cache/pnpm-bin pnpm@12.23.0 >/dev/null
    pnpm install --frozen-lockfile --store-dir /cache/pnpm >/dev/null
    pnpm exec playwright test e2e/lab.spec.ts --grep @visual "$@"' visual "$@"
