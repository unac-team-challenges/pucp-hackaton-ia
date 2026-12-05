"""Banco de pruebas local: carga, split temporal, métrica, climatología, ventanas y writer de submission.

Orientación: X (GFS) fila 0 = norte; Y (WRF) fila 0 = sur. Todo lo que sale de aquí en grilla WRF
queda con fila 0 = sur (igual que Y y que los ids de la submission).
"""
import os
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

_AQUI = os.path.dirname(os.path.abspath(__file__))   # train/bench
DATA = os.environ.get('BENCH_DATA', os.path.join(_AQUI, '..', '..', 'data'))   # data/ del repo (se baja de Kaggle)
OUT = os.environ.get('BENCH_OUT', os.path.join(_AQUI, 'out'))                  # todo lo generado va aquí
SUBMITS = os.environ.get('BENCH_SUBMITS', os.path.join(_AQUI, 'submits'))      # CSV de envío
VARS = ['RH', 'T', 'U', 'V']
C_TEST = np.array([25.360, 2.0652, 2.6776, 2.0876], np.float32)  # RMSE climatología en el test (organizadores)
VAL_START = os.environ.get('VAL_START', '2024061600')   # backtest (bt.sh): otra ventana de val de 15 días
VAL_END = os.environ.get('VAL_END', '9999')             # val = [VAL_START, VAL_END); trn solo el pasado (< VAL_START)
# TRN_END (simulación honesta del hueco hasta el test): trn = horas < TRN_END; val sigue 16-30 jun. Vacío = sin hueco.
# Ej.: TRN_END=2024060100 -> hueco de 15 días (el test tiene 2-35 días, ~18 de media, desde el fin del train).
TRN_END = os.environ.get('TRN_END', '')
# Hold interno para elegir hiperparámetros: los últimos 15 días de trn (por defecto 1-15 jun).
INNER_START = (pd.Timestamp(TRN_END[:8]) - pd.Timedelta(days=15)).strftime('%Y%m%d00') if TRN_END else '2024060100'


def load():
    tr, te, st = (np.load(f'{DATA}/{n}.npz') for n in ('train', 'test', 'static'))
    d = dict(Xtr=tr['X'], Ytr=tr['Y'], ttr=tr['times'].astype(str), Xte=te['X'], tte=te['times'].astype(str),
             dem=st['dem'].astype(np.float32), glat=st['gfs_lats'], glon=st['gfs_lons'],
             wlat=st['wrf_lats'], wlon=st['wrf_lons'])
    assert d['Xtr'].shape[1:] == (17, 13, 4) and d['Ytr'].shape[1:] == (70, 35, 4)
    assert d['glat'][0] > d['glat'][-1], 'GFS fila 0 debe ser norte'
    assert d['wlat'][0] < d['wlat'][-1], 'WRF fila 0 debe ser sur'
    return d


def hour(t):
    return np.array([int(k[-2:]) for k in t])


def doy(t):
    return pd.to_datetime(t, format='%Y%m%d%H').dayofyear.values


def split(t):
    """trn = 18-feb..15-jun (o < TRN_END); val = 16..30-jun; ev = val y hora múltiplo de 3 (como el test)."""
    val = (t >= VAL_START) & (t < VAL_END)
    trn = (t < VAL_START) & (t < TRN_END) if TRN_END else t < VAL_START
    return trn, val, val & (hour(t) % 3 == 0)


def climatology(Y, t):
    h = hour(t)
    return np.stack([Y[h == k].mean(0) for k in range(24)]).astype(np.float32)  # (24,70,35,4)


def rmse(pred, true):
    return np.sqrt(((pred.astype(np.float64) - true) ** 2).mean(axis=(0, 1, 2)))


class Scorer:
    """Score en val 3-horario con c fijo (test) y con c de la climatología del propio split."""

    def __init__(self, d):
        trn, val, ev = split(d['ttr'])
        self.ev = ev
        self.y = d['Ytr'][ev]
        self.clim = climatology(d['Ytr'][trn], d['ttr'][trn])
        self.c_split = rmse(self.clim[hour(d['ttr'][ev])], self.y)

    def __call__(self, pred_ev):
        r = rmse(pred_ev, self.y)
        rat = r / C_TEST
        return dict(score=1 - rat.mean(), score_split=1 - (r / self.c_split).mean(),
                    ratio=rat.round(3).tolist(), ratio_split=(r / self.c_split).round(3).tolist(), rmse=r.round(3).tolist())


def fmt(name, s):
    return (f"{name:28s} score={s['score']:.4f} score_split={s['score_split']:.4f} "
            f"ratio(RH,T,U,V)={s['ratio']} ratio_split={s['ratio_split']}")


def windows(X, t, offsets=(-2, -1, 0)):
    """(n, len(offsets), 17, 13, 4). Hora faltante (hueco o borde) -> se repite X[i], como el starter."""
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(X), len(offsets)) + X.shape[1:], np.float32)
    for i, k in enumerate(ts):
        for j, o in enumerate(offsets):
            idx = pos.get(k + pd.Timedelta(hours=o))
            out[i, j] = X[idx if idx is not None else i]
    return out


def roll_mean(X, t, hours=24):
    """Media de X en [t-hours+1, t] con las horas disponibles (huecos ignorados). (n,17,13,4)"""
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    full = pd.DataFrame(np.nan, index=pd.date_range(ts[0], ts[-1], freq='h'), columns=range(X[0].size))
    full.loc[ts] = X.reshape(len(X), -1)
    return full.rolling(hours, min_periods=1).mean().loc[ts].values.reshape(X.shape).astype(np.float32)


def wrf_grid(d):
    """Grilla de muestreo para grid_sample GFS->WRF (1,70,35,2), fila 0 = sur."""
    LAT, LON = np.meshgrid(d['wlat'], d['wlon'], indexing='ij')
    gy = (LAT - d['glat'][0]) / (d['glat'][-1] - d['glat'][0]) * 2 - 1
    gx = (LON - d['glon'][0]) / (d['glon'][-1] - d['glon'][0]) * 2 - 1
    return torch.tensor(np.stack([gx, gy], -1)[None], dtype=torch.float32)


def interp(X, d, bs=512):
    """GFS (n,17,13,4) -> bilineal en grilla WRF (n,70,35,4), fila 0 = sur."""
    g = wrf_grid(d)
    out = []
    with torch.no_grad():
        for s in range(0, len(X), bs):
            x = torch.from_numpy(np.ascontiguousarray(X[s:s + bs])).permute(0, 3, 1, 2)
            out.append(F.grid_sample(x, g.expand(len(x), -1, -1, -1), align_corners=True).permute(0, 2, 3, 1).numpy())
    return np.concatenate(out)


def dem_feats(d):
    """DEM normalizado, pendiente y orientación (sin/cos) en grilla WRF. (4,70,35)"""
    dem = d['dem']
    dy = np.gradient(dem, axis=0) / 3000.0  # fila hacia el norte, ~3 km
    dx = np.gradient(dem, axis=1) / 3000.0
    slope = np.hypot(dx, dy)
    asp = np.arctan2(dx, dy)
    return np.stack([(dem - dem.mean()) / dem.std(), slope / slope.std(), np.sin(asp), np.cos(asp)]).astype(np.float32)


def write_submission(P, tte, path):
    """P: (horas_test, 70, 35, 4) fila 0 = sur, en unidades físicas. Verifica ids y orden contra sample."""
    sample = pd.read_csv(f'{DATA}/sample_submission.csv')
    assert len(sample) == 646800 and list(sample.columns) == ['id'] + VARS
    pos = {k: i for i, k in enumerate(tte)}
    parts = sample['id'].str.split('_', expand=True)
    ti = parts[0].map(pos)
    assert ti.notna().all(), 'id con hora fuera del test'
    ti = ti.values.astype(int); r = parts[1].astype(int).values; c = parts[2].astype(int).values
    assert r.max() == 69 and c.max() == 34
    sub = pd.DataFrame({'id': sample['id']})
    for k, v in enumerate(VARS):
        sub[v] = P[ti, r, c, k].round(3)
    assert sub[VARS].notna().all().all() and (sub['id'] == sample['id']).all() and len(sub) == 646800
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sub.to_csv(path, index=False)
    return sub


def save_preds(name, Pval_ev, Pte):
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f'{OUT}/{name}.npz', val=Pval_ev.astype(np.float32), test=Pte.astype(np.float32))


if __name__ == '__main__':  # self-check: orientación, writer y baseline climatología
    d = load()
    sc = Scorer(d)
    print('c_split (clim del split en val 3h):', sc.c_split.round(4), ' c_test:', C_TEST)
    print('val 3h horas:', sc.ev.sum())
    print(fmt('climatologia', sc(sc.clim[hour(d['ttr'][sc.ev])])))
    # sample_submission está lleno de climatología con fila 0 = sur: comparar con nuestra clim de todo train
    clim_all = climatology(d['Ytr'], d['ttr'])
    sub = write_submission(clim_all[hour(d['tte'])], d['tte'], f'{OUT}/_clim_check.csv')
    samp = pd.read_csv(f'{DATA}/sample_submission.csv')
    print('max |clim_all - sample| por var:', np.abs(sub[VARS].values - samp[VARS].values).max(0).round(3))
