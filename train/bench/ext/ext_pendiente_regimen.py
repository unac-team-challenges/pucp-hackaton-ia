"""ext P4. Corrección condicional al régimen (no un sesgo de nivel): el residuo de la mezcla R10 (fuera de pliegue)
depende de la anomalía media del dominio del GFS (sesgo_seco.py: pendiente −0.24 a −0.41 en RH).
Modelo: pred' = pred + b_v · z, z = anomalía media del dominio del GFS (misma variable, estandarizada por hora),
b_v ajustado en una mitad (bloques) y aplicado en la otra. Variante campo: b por píxel (encogido).
Se informa también el rango de z en val y en el test (extrapolación)."""
import numpy as np
from common import load, split, hour, OUT, C_TEST
d = load(); trn, val, ev = split(d['ttr']); h = hour(d['ttr']); hte = hour(d['tte'])
Y = d['Ytr'][ev].astype(np.float64); P = np.load(f'{OUT}/ext_r10cv.npz')['val'].astype(np.float64); hv = h[ev]
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
z = ((d['Xtr'][ev] - Xc[hv]) / xs).mean((1, 2)); zt = ((d['Xte'] - Xc[hte]) / xs).mean((1, 2))
dd = np.array([k[:8] for k in d['ttr'][ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
s = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
print('base', round(s(P), 4))
for v, nm in enumerate('RH T U V'.split()):
    print(f'z {nm}: val [{z[:, v].min():+.2f}, {z[:, v].max():+.2f}] media {z[:, v].mean():+.2f} | test [{zt[:, v].min():+.2f}, {zt[:, v].max():+.2f}] media {zt[:, v].mean():+.2f}')
R = Y - P
for nom, campo in [('escalar por variable', False), ('por píxel (encogido 50 %)', True)]:
    Q = P.copy(); bs = []
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            zz = z[fit, v] - z[fit, v].mean(); rr = R[fit][..., v] - R[fit][..., v].mean(0)
            if campo:
                b = 0.5 * np.einsum('n,nij->ij', zz, rr) / (zz ** 2).sum() + 0.5 * (np.einsum('n,nij->ij', zz, rr) / (zz ** 2).sum()).mean()
            else:
                b = (zz[:, None, None] * rr).sum() / ((zz ** 2).sum() * rr[0].size)
            Q[app, ..., v] += np.multiply.outer(z[app, v] - z[fit, v].mean(), b if campo else np.full((70, 35), b))
            bs.append(round(float(np.mean(b)), 3))
    print(f'{nom}: {s(Q):.4f} ({s(Q) - s(P):+.4f}) | b medios (mitad1 RH,T,U,V; mitad2) {bs}')
# Variante prudente: solo RH y T (signo estable entre mitades) y z recortado al rango de val (no extrapolar en el test)
for vs in ([0], [1], [0, 1]):
    Q = P.copy()
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in vs:
            zz = z[fit, v] - z[fit, v].mean(); rr = R[fit][..., v] - R[fit][..., v].mean(0)
            b = (zz[:, None, None] * rr).sum() / ((zz ** 2).sum() * rr[0].size)
            za = np.clip(z[app, v], z[fit, v].min(), z[fit, v].max())
            Q[app, ..., v] += (za - z[fit, v].mean())[:, None, None] * b
    print(f'solo vars {vs} con z recortado: {s(Q):.4f} ({s(Q) - s(P):+.4f})')
