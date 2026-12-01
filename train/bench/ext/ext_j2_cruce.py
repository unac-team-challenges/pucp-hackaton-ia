"""Revisión J2: costo de usar pesos de otro hueco, con R12 completo. Ajuste en una mitad de días, medida en la otra
(bloques 7+7, ambas direcciones). Filas = de dónde salen los pesos; columnas = val donde se mide."""
import os, sys
import numpy as np
from scipy.optimize import nnls
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer, split, hour, climatology, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr = hour(d['ttr']); Y = sc.y; hv = htr[ev]
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
day = np.array([k[:8] for k in d['ttr'][ev]]); ud = sorted(set(day)); half = np.isin(day, ud[:7])
R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
def vn(n):
    if n.startswith('mos_h'): return clim[hv] + np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
    return np.load(f'{OUT}/{n}.npz')['val']
def vg(n): return np.load(f'{OUT}/{n}_g0601' + ('_npz' if n.startswith('mos_h') else '') + '.npz')['val']
S = {'normal': np.stack([vn(n) for n in R12]), 'hueco': np.stack([vg(n) for n in R12])}
M = len(R12); WS = {}
def pred(Wfrom, Vapp, fit, app, shrink=0.3):
    P = np.zeros_like(Y)
    for v in range(4):
        for k in range(0, 24, 3):
            f, ap = fit & (hv == k), app & (hv == k)
            w, _ = nnls(Wfrom[..., v][:, f].reshape(M, -1).T.astype(np.float64), Y[f, ..., v].ravel().astype(np.float64))
            w = w / w.sum() if w.sum() > 0 else np.ones(M) / M; w = (1 - shrink) * w + shrink / M
            WS.setdefault(k, {})[v] = w
            P[ap, ..., v] = np.tensordot(w, Vapp[..., v][:, ap], 1)
    return P
sco = lambda P: 1 - (np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for sh in (0.3, 0.5):
    print(f'shrink {sh}')
    for wf in S:
        row = []
        for va in S:
            P = np.zeros_like(Y)
            for fit, app in [(half, ~half), (~half, half)]: P[app] = pred(S[wf], S[va], fit, app, sh)[app]
            row.append(sco(P))
        print(f'  pesos de {wf:6s} -> val normal {row[0]:.4f} | val hueco {row[1]:.4f}')
    # promedio de pesos (mitad y mitad): ¿cubre los dos regímenes?
    P = {va: np.zeros_like(Y) for va in S}
    for fit, app in [(half, ~half), (~half, half)]:
        for va in S: P[va][app] = 0.5 * pred(S['normal'], S[va], fit, app, sh)[app] + 0.5 * pred(S['hueco'], S[va], fit, app, sh)[app]
    print(f'  mitad y mitad    -> val normal {sco(P["normal"]):.4f} | val hueco {sco(P["hueco"]):.4f}')
# bootstrap por días (pareado): diferencia frente a los pesos normales, shrink 0.3
def oof(wsrc, va, mix=None):
    P = np.zeros_like(Y)
    for fit, app in [(half, ~half), (~half, half)]:
        P[app] = pred(S[wsrc], S[va], fit, app)[app] if mix is None else \
            (1 - mix) * pred(S['normal'], S[va], fit, app)[app] + mix * pred(S['hueco'], S[va], fit, app)[app]
    return P
err = lambda Q, i: 1 - (np.sqrt(((Q[i] - Y[i]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
rng = np.random.default_rng(0); B = [np.concatenate([np.where(day == x)[0] for x in rng.choice(ud, len(ud))]) for _ in range(1000)]
print('\nbootstrap por días, frente a pesos normales (media, IC90, P>0):')
for va in S:
    base = oof('normal', va)
    for nom, P in [('hueco', oof('hueco', va)), ('mezcla 0.25', oof(None, va, 0.25)), ('mezcla 0.5', oof(None, va, 0.5)), ('mezcla 0.75', oof(None, va, 0.75))]:
        o = np.array([err(P, i) - err(base, i) for i in B])
        print(f'  val {va:6s} pesos {nom:11s}: {o.mean():+.4f} [{np.quantile(o, .05):+.4f}, {np.quantile(o, .95):+.4f}] P>0 {(o > 0).mean():.2f}')
