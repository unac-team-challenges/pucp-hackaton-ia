"""Pronóstico a 3 km con los mismos pesos del envío de Kaggle (v10a): GFS (n,17,13,4) -> Y (n,70,35,4).

Camino idéntico al de entrenamiento (`train/bench/train_nn.py` y `tablas.py`), con los parámetros que
`app/exportar_inferencia.py` guardó en `models/inferencia_v10a.npz`. `exportar_inferencia.py` comprueba que este
archivo reproduce las predicciones del test de Kaggle de cada miembro.

Viajan 9 de los 11 miembros de la mezcla: 8 archivos `.pt`, un MOS lineal por píxel y dos regresiones EOF
(`models/eof_v10a.npz`). No viajan `analog` ni `ext_linc_gf3`: necesitan muestras del train (data no redistribuible).
Los pesos de la mezcla se renormalizan sobre los que viajan; su score en val está en `app/salidas/confianza.json`.
Sin P14: es un ajuste de nivel elegido con el LB de julio, no se puede medir en val.

Uso:  python app/pronosticar.py --gfs app/datos_demo/gfs_demo.npz --salida app/salidas/pronostico.npz
"""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '2')   # antes de numpy: el álgebra de eof no debe tomar todos los núcleos
import numpy as np  # noqa: E402
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter

APP = Path(__file__).resolve().parent
RAIZ = APP.parent
sys.path.insert(0, str(RAIZ / 'train' / 'bench'))
from common import windows, wrf_grid, dem_feats, interp, hour  # noqa: E402  (mismas funciones que el entrenamiento)

MODELS = RAIZ / 'models'
STATIC = Path(os.environ.get('STATIC_NPZ', RAIZ / 'data' / 'static.npz'))
VARS = ['RH', 'T', 'U', 'V']
# Miembros que viajan al producto (nombre en mezcla_v10a.npz -> archivos .pt; st_full_e2 = promedio de 2 semillas)
VIAJAN = {'unet_nodoy': ['unet_nodoy'], 'mos_h_t60': [], 'unet_full_s0': ['unet_full_s0'],
          'st_full_e2': ['st_full_s0', 'st_full_s1'], 'fu_tau60_s0': ['fu_tau60_s0'], 'fu_dil_s0': ['fu_dil_s0'],
          'res_full_s0': ['res_full_s0'], 'eof': [], 'ext_eof_ncl10': []}
# Argumentos de cada red (de out/results.jsonl); los no listados quedan en el valor por defecto de train_nn.py
FULL = dict(fine='fis,ini', base='mos')
REDES = {'unet_nodoy': dict(arch='unet', nodoy=True, fine='', base='clim'),
         'unet_full_s0': dict(arch='unet', nodoy=True, **FULL),
         'st_full_s0': dict(arch='starter', **FULL), 'st_full_s1': dict(arch='starter', **FULL),
         'fu_tau60_s0': dict(arch='starter', **FULL), 'fu_dil_s0': dict(arch='starter', dil=True, **FULL),
         'res_full_s0': dict(arch='resunet', nodoy=True, drop=0.1, **FULL)}
NW = 3  # ventana t-2, t-1, t
GAM, HS = 6.5e-3, 8000.0


def cargar_static():
    if not STATIC.exists():
        sys.exit(f'Falta {STATIC}. Bájalo de Kaggle (competencia hackathon-ia-pucp-2026, pestaña Data) y ponlo en data/.')
    s = np.load(STATIC)
    return dict(dem=s['dem'].astype(np.float32), glat=s['gfs_lats'], glon=s['gfs_lons'], wlat=s['wrf_lats'], wlon=s['wrf_lons'])


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- tablas (copia de tablas.py, sin estado global)
def es(Tk):
    Tc = Tk - 273.15
    return 6.112 * np.exp(17.67 * Tc / (Tc + 243.5))


def fisica(G, t, st):
    """(n,6,70,35): T y RH llevadas a la altura real, rapidez, viento contra la ladera, coseno cenital, incidencia."""
    dem = st['dem'].astype(np.float64)
    zc = gaussian_filter(dem, 4, mode='nearest')
    dzy, dzx = np.gradient(dem, 3000.0)
    T = G[..., 1] - GAM * (dem - zc)
    e = G[..., 0] / 100 * es(G[..., 1]) * np.exp(-(dem - zc) / HS)
    RH = np.clip(100 * e / es(T), 0, 110)
    spd = np.hypot(G[..., 2], G[..., 3])
    up = G[..., 2] * dzx + G[..., 3] * dzy
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    doy = ts.day_of_year.values[:, None, None]; hr = ts.hour.values[:, None, None]
    LAT, LON = np.meshgrid(np.radians(st['wlat']), st['wlon'], indexing='ij')
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365)
    ha = np.radians(15 * (hr + LON / 15 - 12))
    cz = np.sin(LAT) * np.sin(dec) + np.cos(LAT) * np.cos(dec) * np.cos(ha)
    az = np.arctan2(np.sin(ha), np.cos(ha) * np.sin(LAT) - np.tan(dec) * np.cos(LAT)) + np.pi
    slope = np.arctan(np.hypot(dzx, dzy)); asp = np.arctan2(-dzx, -dzy) % (2 * np.pi)
    sz = np.sqrt(np.clip(1 - cz ** 2, 0, 1))
    inc = cz * np.cos(slope) + sz * np.sin(slope) * np.cos(az - asp)
    return np.stack([T, RH, spd, up, np.clip(cz, 0, None), np.clip(inc, 0, None) * (cz > 0)], 1)


def diseño(G):
    return np.concatenate([np.ones(G.shape[:3] + (1,)), G], -1)


def mos(G, h, beta, P):
    """Anomalía estandarizada del MOS lineal por píxel y hora UTC, (n,4,70,35) float16 como tab_mos*."""
    M = np.einsum('nijk,nijkv->nijv', diseño(G), beta[h])
    return ((M - P['clim'].astype(np.float64)[h]) / P['asd_tab']).transpose(0, 3, 1, 2).astype(np.float16)


def feats_eof(X, t, Xc, xs, lags=(3, 6)):
    """Entrada de los miembros eof (micro_estad.py::feats): anomalía estandarizada del GFS en t, t−3 y t−6."""
    A = (X - Xc[hour(t)]) / xs; ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(t)}
    out = [A] + [A[[pos.get(x, i) for i, x in enumerate((ts - pd.Timedelta(hours=g)).strftime('%Y%m%d%H'))]] for g in lags]
    return np.concatenate([o.reshape(len(t), -1) for o in out], 1)


def eof(nombre, X, t, P):
    F = feats_eof(X, t, P['Xc'], P['eof_xs']).astype(np.float64); h = hour(t); out = np.zeros((len(t), 9800))
    for k in np.unique(h):
        m = h == k; e = {n: P[f'{nombre}__{n}'][k].astype(np.float64) for n in ('mx', 'Kx', 'my', 'Uy')}
        out[m] = e['my'] + ((F[m] - e['mx']) @ e['Kx']) @ e['Uy']
    return (P['clim'].astype(np.float64)[h] + out.reshape(-1, 70, 35, 4) * P['asd_tab']).astype(np.float32)


def init00(A, t):
    """MOS de las 00 UTC del mismo día (estado inicial del WRF). Si falta esa hora usa la propia, como tablas.py,
    y lo marca en `ok`: esas horas no se publican."""
    pos = {k: i for i, k in enumerate(t)}
    ok = np.array([k[:8] + '00' in pos for k in t])
    return A[[pos.get(k[:8] + '00', i) for i, k in enumerate(t)]], ok


def tablas(X, t, st, P):
    G = interp(X, st).astype(np.float64); h = hour(t)
    Fz = fisica(G, t, st)
    Fz[:, :4] -= P['fis_clim'][h]
    reg = (X - P['Xc'][h]).mean((1, 2))
    Fz = np.concatenate([Fz, np.broadcast_to(reg[:, :, None, None], (len(X), 4, 70, 35))], 1)
    fis = ((Fz - P['fis_mu']) / P['fis_sd']).astype(np.float16)
    m0 = mos(G, h, P['beta_todo'], P)
    ini, ok = init00(m0, t)
    return dict(fis=fis, ini=ini, ok=ok, mos=m0, mos_t60=mos(G, h, P['beta_t60_todo'], P), G=G)


# ---------------------------------------------------------------- redes (mismas clases que train_nn.py)
def cyc(v, period):
    ang = 2 * np.pi * v / period
    return torch.stack([torch.sin(ang), torch.cos(ang)], 1)


class Starter(nn.Module):
    def __init__(self, c, NF, GRID, DEM, w=64):
        super().__init__()
        self.c, self.GRID, self.DEM = c, GRID, DEM
        self.enc = nn.Sequential(nn.Conv2d(NW * 4 + 2, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        cd = w + 9 + NF
        if c.get('dil'):
            self.din = nn.Sequential(nn.Conv2d(cd, w, 3, padding=1), nn.GELU())
            self.dres = nn.ModuleList([nn.Sequential(nn.Conv2d(w, w, 3, padding=r, dilation=r), nn.GELU()) for r in (1, 2, 4, 8)])
            self.dout = nn.Conv2d(w, 4, 1)
        else:
            self.dec = nn.Sequential(nn.Conv2d(cd, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, 4, 1))

    def forward(self, x, h, fz=None):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, NW * 4, 17, 13)
        f = self.enc(torch.cat([x, cyc(h.float(), 24)[..., None, None].expand(B, -1, 17, 13)], 1))
        f = F.grid_sample(f, self.GRID.expand(B, -1, -1, -1), align_corners=True)
        z = [f, self.DEM[:, :1].expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)] + ([fz.float()] if fz is not None else [])
        f = torch.cat(z, 1)
        if not self.c.get('dil'):
            return self.dec(f).permute(0, 2, 3, 1)
        f = self.din(f)
        for blk in self.dres:
            f = f + blk(f)
        return self.dout(f).permute(0, 2, 3, 1)


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.GELU(), nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.GELU())


class RBlock(nn.Module):
    def __init__(self, i, o, drop=0):
        super().__init__()
        gn = lambda c: nn.GroupNorm(8 if c % 8 == 0 else 1, c)
        self.b = nn.Sequential(nn.Conv2d(i, o, 3, padding=1), gn(o), nn.SiLU(), nn.Dropout2d(drop), nn.Conv2d(o, o, 3, padding=1), gn(o))
        self.skip = nn.Conv2d(i, o, 1) if i != o else nn.Identity()

    def forward(self, x):
        return F.silu(self.b(x) + self.skip(x))


class UNet(nn.Module):
    def __init__(self, c, NF, GRID, DEM, w=32):
        super().__init__()
        blk = (lambda i, o: RBlock(i, o, c.get('drop', 0))) if c['arch'] == 'resunet' else block
        self.GRID, self.DEM = GRID, DEM
        LL = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 35), indexing='ij')
        self.LL = torch.tensor(np.stack(LL), dtype=torch.float32)[None]
        assert c.get('nodoy'), 'las U-Net de la v10a no usan el día del año'
        cin = NW * 4 + 4 + 2 + 2 + 8 + NF
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        self.e0, self.e1, self.e2, self.bt = blk(cin, w), blk(w, 2 * w), blk(2 * w, 4 * w), blk(4 * w, 8 * w)
        self.u2, self.d2 = nn.ConvTranspose2d(8 * w, 4 * w, 2, 2), blk(8 * w, 4 * w)
        self.u1, self.d1 = nn.ConvTranspose2d(4 * w, 2 * w, 2, 2), blk(4 * w, 2 * w)
        self.u0, self.d0 = nn.ConvTranspose2d(2 * w, w, 2, 2), blk(2 * w, w)
        self.out = nn.Conv2d(w, 4, 1)

    def forward(self, x, h, fz=None):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, NW * 4, 17, 13)
        x = F.grid_sample(x, self.GRID.expand(B, -1, -1, -1), align_corners=True)
        z = [x, self.DEM.expand(B, -1, -1, -1), cyc(h.float(), 24)[..., None, None].expand(B, 2, 70, 35),
             self.LL.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)] + ([fz.float()] if fz is not None else [])
        z = F.pad(torch.cat(z, 1), (0, 5, 0, 2), mode='replicate')
        e0 = self.e0(z); e1 = self.e1(F.max_pool2d(e0, 2)); e2 = self.e2(F.max_pool2d(e1, 2))
        b = self.bt(F.max_pool2d(e2, 2))
        y = self.d2(torch.cat([self.u2(b), e2], 1))
        y = self.d1(torch.cat([self.u1(y), e1], 1))
        y = self.d0(torch.cat([self.u0(y), e0], 1))
        return self.out(y)[:, :, :70, :35].permute(0, 2, 3, 1)


def red(nombre, X, t, tab, st, P, bs=128):
    """Predicción física (n,70,35,4) de una red, igual que train_nn.py::predict."""
    c = REDES[nombre]
    TABS = [k for k in c['fine'].split(',') if k] + ([c['base']] if c['base'] != 'clim' and c['base'] not in c['fine'] else [])
    Fz = torch.tensor(np.concatenate([tab[k] for k in TABS], 1)) if TABS else None
    NF = 0 if Fz is None else Fz.shape[1]
    im = sum(10 if k == 'fis' else 4 for k in TABS[:TABS.index(c['base'])]) if c['base'] in TABS else None
    GRID, DEM = wrf_grid(st), torch.tensor(dem_feats(st))[None]
    m = (Starter if c['arch'] == 'starter' else UNet)(c, NF, GRID, DEM)
    m.load_state_dict(torch.load(MODELS / f'{nombre}_todo.pt', map_location='cpu', weights_only=True), strict=True)
    m.eval()
    x = torch.tensor((windows(X, t, (-2, -1, 0)) - P['mu_x']) / P['sd_x'], dtype=torch.float32)
    H = torch.tensor(hour(t)); CLIM = torch.tensor(P['clim']); ASD = torch.tensor(P['anom_sd'])
    out = []
    with torch.no_grad():
        for s in range(0, len(x), bs):
            h = H[s:s + bs]; fz = None if Fz is None else Fz[s:s + bs]
            base = fz[:, im:im + 4].float().permute(0, 2, 3, 1) if im is not None else 0
            out.append((CLIM[h] + (m(x[s:s + bs], h, fz) + base) * ASD).numpy())
    return np.concatenate(out)


def miembros(X, t, st, P):
    """Predicción física de cada miembro que viaja: {nombre_en_mezcla: (n,70,35,4)} y las tablas."""
    tab = tablas(X, t, st, P)
    out = {'mos_h_t60': P['clim'][hour(t)] + tab['mos_t60'].astype(np.float32).transpose(0, 2, 3, 1) * P['anom_sd'],
           'eof': eof('eof', X, t, P), 'ext_eof_ncl10': eof('ext_eof_ncl10', X, t, P)}
    for m, archivos in VIAJAN.items():
        if archivos:
            out[m] = np.mean([red(a, X, t, tab, st, P) for a in archivos], 0)
    return out, tab


def parametros():
    return {**np.load(MODELS / 'inferencia_v10a.npz'), **np.load(MODELS / 'eof_v10a.npz')}


def pesos_subconjunto(mz):
    """Pesos (8 horas 3-horarias, 4 variables, miembros que viajan) renormalizados a suma 1 sobre los que viajan."""
    nombres = [str(k) for k in mz['miembros']]
    idx = [nombres.index(k) for k in VIAJAN]
    w = mz['pesos'][:, :, idx]
    return w / w.sum(-1, keepdims=True)


def mezclar(M, t, w):
    """Suma ponderada por hora y variable; las horas no 3-horarias usan los pesos de la 3-horaria más cercana
    (decisión no medida: la val solo tiene horas 3-horarias)."""
    slot = np.rint(hour(t) / 3).astype(int) % 8
    S = np.stack([M[k] for k in VIAJAN])                 # (miembros,n,70,35,4)
    W = w[slot].transpose(2, 0, 1)[:, :, None, None, :]  # (miembros,n,1,1,4)
    Y = (S * W).sum(0).astype(np.float32)
    Y[..., 0] = np.clip(Y[..., 0], 0, 100)   # el WRF nunca sale de [0, 100]: recortar solo baja el error
    return Y


def pronosticar(X, t, st=None):
    """X (n,17,13,4) GFS en unidades físicas, t 'YYYYMMDDHH' UTC horario consecutivo.
    Devuelve Y (k,70,35,4) a 3 km (fila 0 = sur), G (GFS bilineal, misma grilla), las k horas publicadas y la
    fracción de la entrada fuera del rango p1–p99 del train por variable. Se publican solo las horas con t-2 y con
    las 00 UTC de su día en la entrada; las anteriores sirven de contexto."""
    st = st or cargar_static()
    P = parametros()
    M, tab = miembros(X, t, st, P)
    Y = mezclar(M, t, pesos_subconjunto(np.load(MODELS / 'mezcla_v10a.npz')))
    k = tab['ok'] & (np.arange(len(t)) >= 6)   # con t−2 (redes) y t−6 (eof) dentro de la entrada
    assert k.any() and k[np.argmax(k):].all(), 'horas sin sus 00 UTC en medio del pronóstico: revisa past_hours de bajar_gfs.py'
    fuera = ((X < P['Xp01']) | (X > P['Xp99'])).mean((0, 1, 2))
    return Y[k], tab['G'][k].astype(np.float32), t[k], fuera


def huellas():
    return {p.name: sha256(p) for p in sorted(MODELS.glob('*_todo.pt')) + [MODELS / f'{n}_v10a.npz' for n in ('mezcla', 'inferencia', 'eof')]}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--gfs', required=True, help='npz con X (n,17,13,4), times y descargado (de app/bajar_gfs.py)')
    ap.add_argument('--salida', default=str(APP / 'salidas' / 'pronostico.npz'))
    a = ap.parse_args()
    torch.set_num_threads(int(os.environ.get('NTHREADS', 2)))
    z = np.load(a.gfs); X, t = z['X'], z['times'].astype(str); t_gfs = t
    hs = huellas()
    print('SHA-256 de los pesos:'); [print(f'  {v}  {k}') for k, v in hs.items()]
    t0 = time.time(); Y, G, t, fuera = pronosticar(X, t); seg = time.time() - t0
    print(f'{len(t)} horas ({t[0]}..{t[-1]} UTC) en {seg:.1f} s; entrada fuera de p1–p99 del train (RH,T,U,V): {np.round(fuera, 3).tolist()}')
    os.makedirs(os.path.dirname(a.salida), exist_ok=True)
    np.savez_compressed(a.salida, Y=Y, G=G, times=t, descargado=str(z['descargado']) if 'descargado' in z else '',
                        fuera=fuera, huellas=np.array([f'{v}  {k}' for k, v in hs.items()]), segundos=seg,
                        Xgfs=X[np.isin(t_gfs, t)])   # GFS crudo de las horas publicadas (comparador del mapa)
    print('guardado', a.salida)
