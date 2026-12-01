"""¿Persiste el sesgo de un periodo en las semanas siguientes? (decide si corregir sesgo sirve para el test,
que cae 0.5-5 semanas después del train). Usa el MOS por hora fuera de pliegue (out/tab_mos_tr.npy) en TODO el train.
Para cada semana w y cada distancia L: sesgo hora×píxel (o var×hora) estimado en w, aplicado a w+L con factor α."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
clim = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
M = clim[h] + np.load(f'{OUT}/tab_mos_tr.npy').astype(np.float32).transpose(0, 2, 3, 1) * asd
E = (M - d['Ytr']).astype(np.float64)                                   # error del MOS (n,70,35,4)
wk = (pd.to_datetime(t, format='%Y%m%d%H') - pd.Timestamp('2024-02-18')).days.values // 7
m3 = h % 3 == 0
sk = lambda e: 1 - (np.sqrt((e ** 2).mean((0, 1, 2))) / C_TEST).mean()
W = sorted(set(wk)); print('semanas', len(W))
for tipo in ('hora×píxel', 'var×hora'):
    for L in (1, 2, 3, 5):
        for al in (0.25, 0.5):
            g = []
            for w in W:
                if w + L not in W: continue
                a_, b_ = (wk == w) & m3, (wk == w + L) & m3
                e = E[b_].copy()
                for k in range(0, 24, 3):
                    ma, mb = h[a_] == k, h[b_] == k
                    if ma.sum() == 0: continue
                    bias = E[a_][ma].mean(0) if tipo == 'hora×píxel' else E[a_][ma].mean((0, 1, 2))
                    e[mb] -= al * bias
                g.append(sk(e) - sk(E[b_]))
            g = np.array(g); print(f'{tipo:10s} L={L} sem α={al}: Δ medio {g.mean():+.4f}  mediana {np.median(g):+.4f}  P(>0) {(g > 0).mean():.2f}  n={len(g)}')
