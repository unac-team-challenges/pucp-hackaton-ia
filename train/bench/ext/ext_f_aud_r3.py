# Auditoría R3: Δ de reemplazar el compuesto por CADA semilla (no solo s0), y bootstrap de Spearman de R5.
import re, numpy as np
from scipy.stats import spearmanr
from fus import Banco, R12, cv_mancomunado
def mide(lista):
    B = Banco(lista); P = B.tres(); C = cv_mancomunado(B)
    return {'sin': B.score(P['sin']), 'con': B.score(P['con']), 'man': B.score(C['con'])}
r = mide(R12); print('R12', {k: round(v, 4) for k, v in r.items()})
for comp, alts in (('starter_ens3', ['starter_s0:starter_g0601', 'starter_s1:starter_s1_g0601', 'starter_s2:starter_s2_g0601']),
                   ('st_full_e2', ['st_full_s0:st_full_g0601', 'st_full_s1:st_full_s1_g0601'])):
    for a in alts:
        s = mide([m for m in R12 if m != comp] + [a])
        print(f'{comp} -> {a:32s}', '  '.join(f'{k} {s[k]-r[k]:+.4f}' for k in s), flush=True)
# R5: bootstrap de redes para Spearman
t = open('ext_f_selector.out').read()
rows = re.findall(r'^(\S+)\s+sola ([0-9.]+)\s+corr_res ([0-9.]+)\s+Δmezcla ([-+0-9.]+)', t, re.M)
s, c, d = (np.array([float(x[i]) for x in rows]) for i in (1, 2, 3))
z = lambda x: (x - x.mean()) / x.std(); rng = np.random.default_rng(0); out = []
for _ in range(2000):
    i = rng.integers(0, len(s), len(s))
    out.append((spearmanr(s[i], d[i])[0], spearmanr(z(s[i]) - z(c[i]), d[i])[0]))
o = np.array(out); print('n', len(s), 'rho sola IC90', np.nanquantile(o[:, 0], [.05, .95]).round(2),
      'rho z-z IC90', np.nanquantile(o[:, 1], [.05, .95]).round(2), 'P(zz>sola)', (o[:, 1] > o[:, 0]).mean().round(2))
# sin res_full_s0 (el atípico)
k = np.array([x[0] != 'res_full_s0' for x in rows])
print('sin res_full: rho sola', round(spearmanr(s[k], d[k])[0], 3), 'rho z-z', round(spearmanr(z(s[k]) - z(c[k]), d[k])[0], 3))
