"""Validación con varias estaciones: SPHZ (NOAA ISD) + 4 automáticas del SENAMHI (horarias) + 3 convencionales (diarias).
A) 16–30 jun 2024: val del reto (modelo con hueco, WRF y GFS), horas 7/10/13/16 de Lima.
B) jul-2024 a mar-2025: GFS histórico de Open-Meteo, fuera del entrenamiento, horas 7–16 de Lima.
Uso (desde producto_mvp, con BENCH_DATA, BENCH_OUT y PYTHONPATH=train/bench):
  python validar_estaciones.py DIR_GFS ISD.csv DIR_SENAMHI CACHE.npz SALIDA.json"""
import sys, os, csv, glob, json, datetime as dt, numpy as np
sys.path.insert(0, 'app'); import pronosticar as pr, reglas as R
from common import load, split, hour, interp
gdir, isd, sdir, cache, salida = sys.argv[1:6]

HORARIAS = {'SPHZ Anta (aeropuerto)': (-9.347, -77.598, None, 2760.0), 'Recuay': (-9.72925, -77.45369, '47259496', 3431.0),
            'Pachacoto': (-9.85243, -77.40607, '47E89394', None), 'Saucepampa': (-9.0309, -77.7763, '109091', None),
            'Chavín': (-9.58598, -77.17529, '4725A10C', None)}
DIARIAS = {'Piscobamba II': (-8.87045, -77.35072), 'Yungay': (-9.14189, -77.74998), 'Pomabamba': (-8.8217, -77.45733)}
st = pr.cargar_static(); dem = st['dem'].astype(float)
PIX = {n: R.pixel(v[0], v[1], st['wlat'], st['wlon']) for n, v in {**HORARIAS, **DIARIAS}.items()}
I = np.array([p[0] for p in PIX.values()]); J = np.array([p[1] for p in PIX.values()]); NOM = list(PIX)


def utc(fecha, hora):   # SENAMHI: dd/mm/aaaa y HH:MM en hora local (UTC-5)
    return (dt.datetime.strptime(f'{fecha} {hora}', '%d/%m/%Y %H:%M') + dt.timedelta(hours=5)).strftime('%Y%m%d%H')


def num(x, lo, hi):
    try: v = float(x)
    except ValueError: return None
    return v if lo <= v <= hi else None   # datos sin control de calidad: fuera de rango físico = sin dato


def ema(codigo):
    f = glob.glob(f'{sdir}/datos-{codigo}-202406-202503.csv')[0]; obs = {}
    for r in list(csv.reader(open(f, encoding='utf-8-sig')))[1:]:
        T, rh, v = num(r[2], -15, 40), num(r[4], 1, 100), num(r[6], 0, 40)
        if None not in (T, rh, v): obs[utc(r[0], r[1])] = (rh, T + 273.15, v, 0.0)
    return obs


def sphz():
    obs = {}
    q = lambda s: None if s.split(',')[0] in ('+9999', '9999') or s.split(',')[1] not in '01459ACIMPRU' else int(s.split(',')[0]) / 10
    es = lambda x: 6.112 * np.exp(17.62 * x / (243.12 + x))
    for r in csv.DictReader(open(isd)):
        T, D, w = q(r['TMP']), q(r['DEW']), r['WND'].split(',')
        if None in (T, D) or w[3] == '9999': continue
        d0 = dt.datetime.strptime(r['DATE'], '%Y-%m-%dT%H:%M:%S'); k = (d0.replace(minute=0) + dt.timedelta(hours=d0.minute >= 30)).strftime('%Y%m%d%H')
        if k in obs and r['REPORT_TYPE'].strip() != 'FM-15': continue
        obs[k] = (100 * es(D) / es(T), T + 273.15, int(w[3]) / 10, 0.0)
    return obs


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * p, 1), round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)]


def comparar(obs, t, series, zz, horas):
    """series: {'modelo': (n,4), 'gfs': (n,4), opcional 'wrf'}; solo horas de Lima en `horas` con observación."""
    hl = (hour(t) - 5) % 24; idx = [n for n, k in enumerate(t) if k in obs and hl[n] in horas]
    if len(idx) < 10: return {'n': len(idx)}
    O = np.array([obs[t[n]] for n in idx]); co = R.clase(O, zz) == 0; _, vo, To, rho = R.campos(O, zz)
    r = {'n': len(idx), 'verde_obs_%': round(100 * float(co.mean()), 1)}
    for nom, S in series.items():
        A = S[idx]; ca = R.clase(A, zz) == 0; _, v, T, rh = R.campos(A, zz)
        r[nom] = dict(acierto_IC=wilson(int((ca == co).sum()), len(idx)),
                      precision_verde=wilson(int((ca & co).sum()), int(ca.sum())) if ca.sum() else None,
                      verde_falso=int((ca & ~co).sum()), sesgo_T=round(float((T - To).mean()), 2), mae_T=round(float(np.abs(T - To).mean()), 2),
                      mae_HR=round(float(np.abs(rh - rho).mean()), 1), sesgo_v=round(float((v - vo).mean()), 1), mae_v=round(float(np.abs(v - vo).mean()), 1))
    return r


# --- B: correr el motor sobre el GFS histórico (se guarda en caché solo lo de los píxeles) ---
if not os.path.exists(cache):
    P = pr.parametros(); w = pr.pesos_subconjunto(np.load(pr.MODELS / 'mezcla_v10a.npz')); TT, MM, GG = [], [], []
    for f in sorted(glob.glob(f'{gdir}/gfs_*.npz')):
        z = np.load(f); X, t = z['X'], z['times'].astype(str)
        M, tab = pr.miembros(X, t, st, P); Y = pr.mezclar(M, t, w); k = tab['ok'] & (np.arange(len(t)) >= 6)
        TT.append(t[k]); MM.append(Y[k][:, I, J]); GG.append(tab['G'][k][:, I, J]); del M, Y, tab
        print(os.path.basename(f), flush=True)
    np.savez_compressed(cache, t=np.concatenate(TT), M=np.concatenate(MM), G=np.concatenate(GG))
c = np.load(cache); tB, MB, GB = c['t'].astype(str), c['M'].astype(np.float64), c['G'].astype(np.float64)

# --- A: validación del reto (16–30 jun 2024), como app/reglas.py::medir ---
OUT = os.environ['BENCH_OUT']; d = load(); trn, val, ev = split(d['ttr']); hv = hour(d['ttr'][ev]); tA = d['ttr'][ev].astype(str)
mz = np.load(pr.MODELS / 'mezcla_v10a.npz'); wA = pr.pesos_subconjunto(mz)[hv // 3]   # (n,4,k)
def val_de(m): return np.load(f'{OUT}/{"mos_h_t60_g0601_npz" if m == "mos_h_t60" else m + "_g0601"}.npz')['val'][:, I, J]
SA = np.stack([val_de(m) for m in pr.VIAJAN]).astype(np.float64)   # (k,n,p,4)
MA = np.einsum('knpc,nck->npc', SA, wA); MA[..., 0] = np.clip(MA[..., 0], 0, 100)
YA = d['Ytr'][ev][:, I, J].astype(np.float64); GA = interp(d['Xtr'][ev], d)[:, I, J].astype(np.float64)

res = {'nota': 'acierto_IC = [%, IC95 inferior, superior] (Wilson). Cota de la regla = la de la estación si se conoce; si no, la del píxel.',
       'horarias': {}, 'diarias': {}}
for n, (la, lo, cod, alt) in HORARIAS.items():
    p = NOM.index(n); zz = alt or float(dem[I[p], J[p]]); obs = sphz() if cod is None else ema(cod)
    res['horarias'][n] = {'pixel': [int(I[p]), int(J[p])], 'cota_pixel': round(float(dem[I[p], J[p]])), 'cota_estacion': alt,
        'A_jun2024_con_wrf': comparar(obs, tA, {'modelo': MA[:, p], 'wrf': YA[:, p], 'gfs': GA[:, p]}, zz, (7, 10, 13, 16)),
        'B_jul24_mar25': comparar(obs, tB, {'modelo': MB[:, p], 'gfs': GB[:, p]}, zz, range(7, 17))}

# --- diarias: Tmáx, Tmín y HR media por día de Lima (jul–mar) ---
dias = np.array([(dt.datetime.strptime(k, '%Y%m%d%H') - dt.timedelta(hours=5)).strftime('%d/%m/%Y') for k in tB])
def diario(S, p):
    out = {}
    for dd in np.unique(dias):
        m = dias == dd
        if m.sum() == 24: T = S[m, p, 1] - 273.15; out[dd] = (T.max(), T.min(), np.clip(S[m, p, 0], 0, 100).mean())
    return out
def lee_diaria(cod):
    o = {}
    for r in list(csv.reader(open(f'{sdir}/datos-{cod}-202406-202503.csv', encoding='utf-8-sig')))[1:]:
        o[r[0]] = (num(r[1], -15, 45), num(r[2], -20, 35), num(r[3], 1, 100))
    return o
def errores(obs, mod):
    k = [x for x in obs if x in mod]; r = {}
    for i, var in enumerate(('Tmax', 'Tmin', 'HR')):
        pares = [(mod[x][i], obs[x][i]) for x in k if obs[x][i] is not None]
        if pares: a = np.array(pares); r[var] = dict(n=len(a), mae=round(float(np.abs(a[:, 0] - a[:, 1]).mean()), 2), sesgo=round(float((a[:, 0] - a[:, 1]).mean()), 2))
    return r
desconocidas = {c: lee_diaria(c) for c in ('000443', '000444')}
asig = {}
for c, o in desconocidas.items():   # identificar Yungay/Pomabamba: la que mejor sigue la Tmáx diaria del modelo
    corr = {}
    for n in ('Yungay', 'Pomabamba'):
        md = diario(MB, NOM.index(n)); k = [x for x in o if x in md and o[x][0] is not None]
        corr[n] = float(np.corrcoef([o[x][0] for x in k], [md[x][0] for x in k])[0, 1])
    asig[c] = corr
res['identificacion_000443_000444'] = asig
codigos = {'Piscobamba II': '108103'}
best = max(asig['000443'], key=asig['000443'].get); codigos[best] = '000443'; codigos['Pomabamba' if best == 'Yungay' else 'Yungay'] = '000444'
for n, cod in codigos.items():
    p = NOM.index(n); o = lee_diaria(cod)
    res['diarias'][n] = {'codigo': cod, 'cota_pixel': round(float(dem[I[p], J[p]])), 'modelo': errores(o, diario(MB, p)), 'gfs': errores(o, diario(GB, p))}
json.dump(res, open(salida, 'w'), ensure_ascii=False, indent=1)

for n, r in res['horarias'].items():
    for per in ('A_jun2024_con_wrf', 'B_jul24_mar25'):
        x = r[per]
        if 'modelo' in x:
            print(f"{n:24s} {per:18s} n={x['n']:5d} verde_obs={x['verde_obs_%']:4.1f}% | modelo {x['modelo']['acierto_IC']} prec {x['modelo']['precision_verde']} sesgoT {x['modelo']['sesgo_T']:+.1f} sesgo_v {x['modelo']['sesgo_v']:+.1f}"
                  + (f" | wrf {x['wrf']['acierto_IC']}" if 'wrf' in x else '') + f" | gfs {x['gfs']['acierto_IC']} prec {x['gfs']['precision_verde']}")
        else: print(n, per, 'n =', x['n'])
    print(f"   píxel {r['pixel']} a {r['cota_pixel']} m; estación {r['cota_estacion']}")
print('identificación:', asig)
for n, r in res['diarias'].items(): print(n, r)
