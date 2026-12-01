"""Curva: score del promedio de k semillas (media sobre todas las combinaciones). Uso: python curva_semillas.py starter_s0 starter_s1 ..."""
import sys, itertools
import numpy as np
from common import load, Scorer, OUT
d = load(); sc = Scorer(d); V = np.stack([np.load(f'{OUT}/{n}.npz')['val'] for n in sys.argv[1:]])
for k in range(1, len(V) + 1):
    s = [sc(V[list(c)].mean(0))['score'] for c in itertools.combinations(range(len(V)), k)]
    print(f'k={k}: {np.mean(s):.4f} (min {np.min(s):.4f}, max {np.max(s):.4f}, n={len(s)})')
