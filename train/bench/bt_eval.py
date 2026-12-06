"""Evalúa el backtest de bt.sh: en cada examen (15 días con hueco de 15) arma la mezcla con el jurado de siempre
(pesos NNLS por hora 3-horaria y variable, shrink 0.3, ajustados en una semana y aplicados a la otra) + P14 (0.9, 1.15),
y compara variantes contra la base. Una mejora real gana en la mayoría de los exámenes, no solo en el 4 (16-30 jun).
Uso: python bt_eval.py"""
import os, numpy as np
from scipy.optimize import nnls
from common import load, hour, climatology, C_TEST, interp

EX = {1: ('2024050100', '2024051600', '2024041600'), 2: ('2024051600', '2024060100', '2024050100'),
      3: ('2024060100', '2024061600', '2024051600'), 4: ('2024061600', '9999', '2024060100')}
BASE = ['unet_nodoy_s0', 'unet_full_s0', 'st_full_e2', 'fu_dil_s0', 'res_full_s0', 'fu_tau60_s0',
        'analog', 'eof', 'mos_h_t60', 'ext_linc_gf3']          # v10a sin ext_eof_ncl10 (su cadena es larga)
V15 = BASE + ['res_bgfs_s0', 'res_bgfs_t60_s0', 'res_bgfs_vw_s0']
D3 = ['res_bgfs_dayf_s0', 'res_bgfs_vw_dayf_s0', 'st_full_dayf_s0']
V16 = V15 + D3
V17 = V16 + ['res_bgfs_dayf_noche_s0']
V18 = V17 + ['fu_dil_dayf_s0', 'st_full_valle_s0']
V19 = V18 + ['res_bgfs_vw2_dayf_s0', 'ext_linc_gfd']
V20 = V19 + ['res_bgfs_dayf_roll_s0', 'res_bgfs_dayf_noche_roll_s0']
V22 = V20 + ['super_s0']
EX_TODOS = {**EX, 5: ('2024041600', '2024050100', '2024040100'), 6: ('2024040100', '2024041600', '2024031600')}
VARIANTES = {'v15 (envío 0.50791)': V15,
             'v16 = v15 + 3 del día': V16,
             'v16 + unet_full_dayf': V16 + ['unet_full_dayf_s0'],
             'v16 + fu_dil_dayf': V16 + ['fu_dil_dayf_s0'],
             'v16 + res_full_dayf': V16 + ['res_full_dayf_s0'],
             'v16 + res_bgfs_t60_dayf': V16 + ['res_bgfs_t60_dayf_s0'],
             'v16 + las 4 nuevas': V16 + ['unet_full_dayf_s0', 'fu_dil_dayf_s0', 'res_full_dayf_s0', 'res_bgfs_t60_dayf_s0']}
REF = os.environ.get('REF', 'base v10a')   # contra qué se comparan las diferencias
A8 = np.array([0.9, 1.15, 1, 1], np.float32)
d = load(); t = d['ttr']; h = hour(t)


def miembro(D, n, g, ev, cl, asd):
    if n == 'clim':      # la climatología del train como miembro (el jurado puede "no creerle a nadie")
        return cl[h[ev]].astype(np.float32)
    if n == 'gfs_bil':   # el GFS interpolado tal cual
        return interp(d['Xtr'][ev], d)
    if n == 'mos_h_t60':
        return cl[h[ev]] + np.load(f'{D}/tab_mos_t60{g}_tr.npy')[ev].astype(np.float32).transpose(0, 2, 3, 1) * asd
    if n == 'st_full_e2':
        return (miembro(D, 'st_full_s0', g, ev, cl, asd) + miembro(D, 'st_full_s1', g, ev, cl, asd)) / 2
    f = f'{D}/{n}{g}.npz' if os.path.exists(f'{D}/{n}{g}.npz') else f'{D}/{n}.npz'
    return np.load(f)['val'].astype(np.float32)


def mezcla(V, Y, hv, bl, shrink=0.3, por_hora=True):
    P = np.zeros_like(Y); M = len(V)
    for fit in (bl, ~bl):
        for v in range(4):
            Vv, Yv = V[..., v], Y[..., v]      # en dos pasos: V[:, s, ..., v] reordena los ejes
            for k in (range(0, 24, 3) if por_hora else [None]):
                s, a = (fit & (hv == k), ~fit & (hv == k)) if por_hora else (fit, ~fit)
                w, _ = nnls(Vv[:, s].reshape(M, -1).T.astype(np.float64), Yv[s].reshape(-1).astype(np.float64))
                w = (1 - shrink) * (w / w.sum() if w.sum() > 0 else np.ones(M) / M) + shrink / M
                P[a, ..., v] = np.tensordot(w, Vv[:, a], 1)
    return P


def p14(P, cl, hv, bl, a=None):
    a = A8 if a is None else np.asarray(a, np.float32)
    Q = P.copy()
    for b in (bl, ~bl):
        for k in range(0, 24, 3):
            s = b & (hv == k); Q[s] += (a - 1) * (P[s] - cl[s]).mean(0)
    return Q


score = lambda P, Y: 1 - (np.sqrt(((P.astype(np.float64) - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
if __name__ == '__main__':
    R = {}
    for k, (vs, ve, te) in EX.items():
        D = f'out_bt/{k}'; g = '_g' + te[4:8]
        ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
        cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
        Y, hv = d['Ytr'][ev].astype(np.float32), h[ev]
        dia = np.array([x[:8] for x in t[ev]]); bl = np.isin(dia, sorted(set(dia))[:7])
        try:
            cache = {n: miembro(D, n, g, ev, cl, asd) for n in set(sum(VARIANTES.values(), BASE))}
        except FileNotFoundError as e:
            print(f'examen {k}: falta {os.path.basename(str(e.filename))}'); continue
        for nom, mem in [('base v10a', BASE)] + list(VARIANTES.items()):
            R.setdefault(nom, {})[k] = score(p14(mezcla(np.stack([cache[n] for n in mem]), Y, hv, bl), cl[hv], hv, bl), Y)
    ks = sorted(R.get('base v10a', {}))
    print(f"{'variante':26s}" + ''.join(f'  examen {k}' for k in ks) + '   promedio  gana en')
    for nom, r in R.items():
        dif = [r[k] - R[REF][k] for k in ks]
        txt = ''.join(f'  {r[k]:.4f}  ' if nom == REF else f'  {x:+.4f}  ' for k, x in zip(ks, dif))
        pro = np.mean([r[k] for k in ks]) if nom == REF else np.mean(dif)
        print(f'{nom:26s}{txt}  {pro:+.4f}' + ('' if nom == REF else f'   {sum(x > 0 for x in dif)}/{len(ks)}'))
    print(f'({REF}: puntaje; las demás: diferencia contra {REF} en cada examen)')
