"""C5 (investigacion/30 §10): variantes de eof (ext_f_eof.py, hiperparámetros fijos) en F2 + P14 [0.9, 1.15], con hueco.
Para cada variante: sola (sin / con), como miembro 13 de R12 y en lugar de eof.
Uso: python ext/ext_f_eofmide.py ext_eof_l24 ext_eof_k160 ext_eof_r1   (núcleo 15, 1 hilo)"""
import sys
from fus import Banco, R12, f2, mide

B = Banco(); s0, c0 = mide(B, f2(B)); print(f'R12 F2 + P14: sin {s0:.4f} con {c0:.4f}')
for n in sys.argv[1:]:
    b = Banco([n]); print(f'{n}: sola sin {b.score(b.V[0]):.4f} con {b.score(b.G[0]):.4f}  (eof: 0.4342 / 0.3984)')
    for nom, lista in ((f'R12 + {n}', R12 + [n]), (f'R12 con {n} en lugar de eof', [n if m == 'eof' else m for m in R12])):
        B = Banco(lista); s, c = mide(B, f2(B))
        print(f'  {nom:40s} sin {s:.4f} ({s - s0:+.4f})  con {c:.4f} ({c - c0:+.4f})', flush=True)
