"""¿Qué miembros entran con el jurado de varias semanas? Para cada variante: pesos de los otros exámenes -> examen k
(como la v17 en el test), en los 4 exámenes. Diferencia contra la v22. Uso: python bt_miembros.py extra1 [extra2 ...]
SOLO_JUNTAS=1: solo la mezcla con todos los extras juntos (sin medirlos de a uno).
POOL="1 2 3 4 5 6": exámenes de donde aprende el jurado (se califica siempre en 1-4).
REGIMEN=n: un juego de pesos por tipo de día (n cuantiles del viento medio diario del GFS).
HORAS="0;3,6;9,12;15,18;21": horas que comparten pesos (por defecto cada hora 3-horaria sola).
ZONAS=n: un juego de pesos por franja de altura (n cuantiles del DEM) en vez de uno para todo el mapa.
MAS="a_s0 b_s0": miembros que se suman a la referencia (la v25 = v22 + sus 5 súper redes).
CALIF="1 2 3 4 5": exámenes que se califican (por omisión 1-4).
Un extra con "-" delante se QUITA de la mezcla: `MAS=... python bt_miembros.py nueva_s0 -super_bs16_s0` imprime
la nueva sumada, la quitada sola y el reemplazo (las dos juntas)."""
import os, sys, numpy as np
from scipy.optimize import nnls
from bt_eval import EX, EX_TODOS, V22 as V16, miembro, p14, score, d, t, h, climatology

EXTRAS = sys.argv[1:]
V16 = V16 + os.environ.get('MAS', '').split()
CALIF = [int(x) for x in os.environ.get('CALIF', ' '.join(map(str, EX))).split()]
con = lambda var: [n for n in V16 if '-' + n not in var] + [x for x in var if x[0] != '-']   # referencia +/- extras
assert all(x[1:] in V16 for x in EXTRAS if x[0] == '-'), 'solo se puede quitar un miembro de la referencia'
POOL = [int(x) for x in os.environ.get('POOL', '1 2 3 4').split()]
NZ = int(os.environ.get('ZONAS', 1))
NG = int(os.environ.get('REGIMEN', 1))
HG = [[int(x) for x in g.split(',')] for g in os.environ.get('HORAS', '0;3;6;9;12;15;18;21').split(';')]
Z = np.digitize(d['dem'], np.quantile(d['dem'], np.linspace(0, 1, NZ + 1)[1:-1]))   # franja de altura de cada píxel
dall = np.array([x[:8] for x in t]); sp = np.hypot(d['Xtr'][..., 2], d['Xtr'][..., 3]).mean((1, 2))
VD = {x: sp[dall == x].mean() for x in set(dall)}   # viento medio del GFS en cada día
C, E = {}, {}
for k, (vs, ve, te) in EX_TODOS.items():
    if k not in CALIF and k not in POOL: continue
    D = f'out_bt/{k}'; g = '_g' + te[4:8]
    ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    dia = np.array([x[:8] for x in t[ev]])
    C[k] = {n: miembro(D, n, g, ev, cl, asd) for n in V16 + [x for x in EXTRAS if x[0] != '-']}
    E[k] = dict(Y=d['Ytr'][ev].astype(np.float32), hv=h[ev], cl=cl[h[ev]], bl=np.isin(dia, sorted(set(dia))[:7]),
                vd=np.array([VD[x] for x in dia]))


qs = np.quantile(np.concatenate([E[j]['vd'] for j in POOL]), np.linspace(0, 1, NG + 1)[1:-1])
G = {j: np.digitize(E[j]['vd'], qs) for j in E}   # tipo de día de cada fila
PS = {}   # última mezcla de cada examen (para desglosar por variable)


def loeo(mem):
    out = []
    for k in CALIF:
        e = E[k]; P = np.zeros_like(e['Y']); M = len(mem)
        for v in range(4):
            for hg in HG:
              for gr in range(NG):
                for z in range(NZ):
                    zm = Z == z; S = lambda j: np.isin(E[j]['hv'], hg) & (G[j] == gr)
                    A = np.concatenate([np.stack([C[j][n][..., v][S(j)][:, zm].reshape(-1) for n in mem], 1) for j in POOL if j != k])
                    y = np.concatenate([E[j]['Y'][..., v][S(j)][:, zm].reshape(-1) for j in POOL if j != k])
                    w, _ = nnls(A.astype(np.float64), y.astype(np.float64))
                    w = 0.7 * (w / w.sum() if w.sum() > 0 else np.ones(M) / M) + 0.3 / M
                    s = S(k); P[s, ..., v] += np.tensordot(w, np.stack([C[k][n][..., v][s] for n in mem]), 1) * zm
        PS[k] = p14(P, e['cl'], e['hv'], e['bl'])
        out.append(score(p14(P, e['cl'], e['hv'], e['bl']), e['Y']))
    return np.array(out)


ref = loeo(V16); print(f"{f'v22 (jurado {"".join(map(str, POOL))}, {NZ} zona/s, {NG} tipo/s de día, {len(HG)} grupos de horas)':34s}" + ' '.join(f'{x:.4f}' for x in ref) + f'  prom {ref.mean():.4f}')
for var in ([] if os.environ.get("SOLO_JUNTAS") else [[x] for x in EXTRAS]) + ([EXTRAS] if len(EXTRAS) > 1 else []):
    r = loeo(con(var)) - ref
    print(f"{'+ ' + ' + '.join(var):34s}" + ' '.join(f'{x:+.4f}' for x in r) + f'  prom {r.mean():+.4f}  gana {(r > 0).sum()}/{len(r)}')
