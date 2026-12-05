"""¿Cuánto del error de la v19 es "nivel" (un sesgo que dura días) y se puede corregir con el GFS del propio periodo?
Jurado de la v19 (pesos de los otros exámenes del pool 1-5) en cada examen, como en el test.
 (a) techo: puntaje si se quitara el sesgo real (por hora; por hora y píxel; por semana, hora y píxel).
 (b) corrección legal: error de nivel ≈ b1·(GFS del periodo − GFS del train) + b2·(nivel que ya predice el modelo),
     b ajustado en los otros exámenes (dejar uno fuera) por variable, aplicado al examen. Solo usa entradas del periodo.
Uso: python bt_nivel.py"""
import numpy as np
from scipy.optimize import nnls
from bt_eval import EX, EX_TODOS, V19, miembro, p14, d, t, h, climatology
from common import C_TEST, interp

MEM = V19; POOL = [1, 2, 3, 4, 5]; M = len(MEM); VN = ['RH', 'T', 'U', 'V']
C, E = {}, {}
for k in POOL:
    vs, ve, te = EX_TODOS[k]; g = '_g' + te[4:8]; ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    dia = np.array([x[:8] for x in t[ev]]); hv = h[ev]
    GT = np.stack([interp(d['Xtr'][trn & (h == hh)], d).mean(0) for hh in range(0, 24, 3)])   # GFS medio del train por hora
    C[k] = np.stack([miembro(f'out_bt/{k}', n, g, ev, cl, asd) for n in MEM])
    E[k] = dict(Y=d['Ytr'][ev].astype(np.float32), hv=hv, cl=cl[hv], bl=np.isin(dia, sorted(set(dia))[:7]),
                G=interp(d['Xtr'][ev], d), GT=GT[hv // 3])
for k in POOL:   # mezcla de la v19 en el examen k con pesos de los otros
    e = E[k]; P = np.zeros_like(e['Y'])
    for v in range(4):
        for hh in range(0, 24, 3):
            A = np.concatenate([C[j][..., v][:, E[j]['hv'] == hh].reshape(M, -1).T for j in POOL if j != k])
            y = np.concatenate([E[j]['Y'][..., v][E[j]['hv'] == hh].reshape(-1) for j in POOL if j != k])
            w, _ = nnls(A.astype(np.float64), y.astype(np.float64))
            s = e['hv'] == hh; P[s, ..., v] = np.tensordot(0.7 * w / w.sum() + 0.3 / M, C[k][..., v][:, s], 1)
    e['Q'] = p14(P, e['cl'], e['hv'], e['bl'])
rc = lambda X, Y: np.sqrt(((X.astype(np.float64) - Y) ** 2).mean((0, 1, 2))) / C_TEST
sc = lambda X, Y: 1 - rc(X, Y).mean()


def nivel(F, e, por_pixel, por_semana):   # media de F en cada grupo (hora [, semana]) [y píxel], repartida a cada fila
    out = np.zeros_like(F)
    for b in ((e['bl'], ~e['bl']) if por_semana else (np.ones(len(F), bool),)):
        for hh in range(0, 24, 3):
            s = b & (e['hv'] == hh); m = F[s].mean(0, keepdims=True)
            out[s] = m if por_pixel else m.mean((1, 2), keepdims=True)
    return out


print('(a) Techo: puntaje si se quitara el sesgo real (exámenes 1-4)')
base = np.array([sc(E[k]['Q'], E[k]['Y']) for k in EX]); print(f'  v19 tal cual{"":38s}{base.mean():.4f}')
for nm, pp, ps in (('sesgo medio del mapa por hora', 0, 0), ('sesgo por hora y píxel (todo el examen)', 1, 0),
                   ('sesgo por semana, hora y píxel', 1, 1)):
    r = np.array([sc(E[k]['Q'] + nivel(E[k]['Y'] - E[k]['Q'], E[k], pp, ps), E[k]['Y']) for k in EX])
    print(f'  quitando el {nm:40s}{r.mean():.4f}  (+{(r - base).mean():.4f})')

print('\n(b) Corrección con el GFS del periodo (b ajustado en los otros exámenes; cambio de puntaje en cada examen)')
for pp in (0, 1):
    for ps in (0, 1):
        for cols in (('gfs',), ('gfs', 'mod')):
            X = {k: dict(gfs=nivel(E[k]['G'] - E[k]['GT'], E[k], pp, ps), mod=nivel(E[k]['Q'] - E[k]['cl'], E[k], pp, ps),
                         r=nivel(E[k]['Y'] - E[k]['Q'], E[k], pp, ps)) for k in POOL}
            dl, bs = [], []
            for k in EX:
                Qn = E[k]['Q'].copy(); bk = []
                for v in range(4):
                    A = np.concatenate([np.stack([X[j][c][..., v].ravel() for c in cols], 1) for j in POOL if j != k])
                    y = np.concatenate([X[j]['r'][..., v].ravel() for j in POOL if j != k])
                    b = np.linalg.lstsq(A, y, rcond=None)[0]; bk.append(b)
                    Qn[..., v] += sum(bi * X[k][c][..., v] for bi, c in zip(b, cols))
                dl.append(sc(Qn, E[k]['Y']) - sc(E[k]['Q'], E[k]['Y'])); bs.append(bk)
            dl = np.array(dl); nm = f"{'+'.join(cols):8s} {'por píxel' if pp else 'mapa medio'}, {'por semana' if ps else 'todo el examen'}"
            bm = np.mean([[b[0] for b in bk] for bk in bs], 0)
            print(f'  {nm:42s}' + ' '.join(f'{x:+.4f}' for x in dl) + f'  prom {dl.mean():+.4f}  gana {(dl > 0).sum()}/4'
                  + '   b(gfs) por var ' + ' '.join(f'{VN[v]} {bm[v]:+.2f}' for v in range(4)))
