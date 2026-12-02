"""Diagnóstico (investigacion/33): ¿cuánto aportan las redes a v10 A, en local? Mezclas F2 + P14 de subconjuntos."""
from fus import Banco, f2, p14, A8
from ext_bosque import V10A
EST = ['analog', 'eof', 'mos_h_t60', 'ext_linc_gf3', 'ext_eof_ncl10']
RED = [m for m in V10A if m not in EST]
if __name__ == "__main__":
  for nom, l in (('v10 A', V10A), ('solo estadísticos', EST), ('solo redes', RED)):
    B = Banco(l); F = f2(B)
    s = B.score(p14(B, F['sin'], B.clim[B.hv], A8)); c = B.score(p14(B, F['con'], B.clim_g[B.hv], A8))
    print(f'{nom:18s} sin {s:.4f}  con {c:.4f}  miembros {l}', flush=True)
