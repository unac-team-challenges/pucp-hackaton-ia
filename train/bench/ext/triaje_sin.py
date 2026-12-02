"""Triaje rápido solo 'sin hueco' (sin _g0601): pesos NNLS ajustados solo en V, + P14, contra v10 A. Uso: python triaje_sin.py miembro..."""
import sys
from fus import Banco, p14, A8
from ext_bosque import V10A
B0 = Banco(V10A); P0 = p14(B0, B0.cv(B0.V, B0.V), B0.clim[B0.hv], A8); s0 = B0.score(P0)
print(f'v10 A (pesos solo V): sin {s0:.4f}')
for arg in sys.argv[1:]:
    B = Banco(V10A + [f'{x}:{x}' for x in arg.split()]); P = p14(B, B.cv(B.V, B.V), B.clim[B.hv], A8)
    print(f'+ {arg:40s} sin {B.score(P) - s0:+.4f} {B0.boot(P, P0, 300)}', flush=True)
