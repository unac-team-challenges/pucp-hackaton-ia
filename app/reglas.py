"""Alli («¿A qué hora fumigo hoy?»). Regla de fumigación por pueblo sobre la salida del modelo y sobre el GFS crudo.

Verde: ΔT (T − bulbo húmedo, corregido por la presión de la altitud) 2–8 °C y viento 3–15 km/h. Ámbar: no verde, ΔT ≤ 10 y viento ≤ 20 km/h. Rojo: lo demás.
Ventana del día = tramo verde continuo más largo entre las 6 y las 17 h de Lima.
(investigacion/rubrica/01_valor_para_el_usuario/05 §4; misma regla que 99_recomendaciones/prueba_decision.py)

Uso:
  python app/reglas.py app/salidas/pronostico.npz      # JSON por pueblo + app/salidas/pronostico.js para la página
  python app/reglas.py --medir                          # rehace app/salidas/confianza.json (necesita data y out/)
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parent
SALIDAS = APP / 'salidas'
# Plaza de cada pueblo (coordenadas aproximadas); píxel WRF más cercano. Altitud del píxel en la nota.
PUEBLOS = {'Huaraz': (-9.527, -77.528), 'Carhuaz': (-9.280, -77.646), 'Yungay': (-9.139, -77.744),
           'Caraz': (-9.048, -77.810), 'Recuay': (-9.722, -77.456), 'Chacas': (-9.162, -77.367),
           'San Luis': (-9.094, -77.330), 'Huari': (-9.347, -77.171), 'Pomabamba': (-8.820, -77.460),
           'Piscobamba': (-8.862, -77.358)}
HORAS = range(6, 18)   # hora de Lima en que se fumiga
REGLA = dict(verde=dict(dT_min=2, dT_max=8, v_min=3, v_max=15), ambar=dict(dT_max=10, v_max=20), horas_lima=list(HORAS))


def tw(T, RH):
    """Bulbo húmedo (°C), Stull 2011."""
    return (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) + np.arctan(T + RH) - np.arctan(RH - 1.676331)
            + 0.00391838 * RH ** 1.5 * np.arctan(0.023101 * RH) - 4.686035)


def presion(z):
    """hPa de la atmósfera estándar a la cota z (m)."""
    return 1013.25 * (1 - 2.25577e-5 * z) ** 5.25588


def tw_psicro(T, RH, p, A=6.6e-4):
    """Bulbo húmedo (°C) por la ecuación psicrométrica e = es(Tw) − A·p·(T − Tw), Newton desde Tw = T."""
    es = lambda x: 6.112 * np.exp(17.67 * x / (x + 243.5))
    e, Tw = RH / 100 * es(T), np.array(T, dtype=np.float64)
    for _ in range(20):
        Tw = Tw - (es(Tw) - A * p * (T - Tw) - e) / (es(Tw) * 17.67 * 243.5 / (Tw + 243.5) ** 2 + A * p)
    return Tw


def campos(P, z):
    """P (...,4) físico y cota z (m, que se pueda difundir sobre P[..., 0]) -> ΔT (°C), viento (km/h), T (°C), RH (%).
    ΔT = Stull (nivel del mar) + efecto de la presión de la cota: a 3 000 m la ΔT sube ~1 °C en tardes secas
    (investigacion/rubrica/09_sustento_jurado_y_entidades/04)."""
    rh = np.clip(P[..., 0], 1, 100); T = P[..., 1] - 273.15; v = 3.6 * np.hypot(P[..., 2], P[..., 3])
    corr = tw_psicro(T, rh, 1013.25) - tw_psicro(T, rh, presion(z))
    return T - tw(T, rh) + corr, v, T, rh


def clase(P, z):
    """0 = verde, 1 = ámbar, 2 = rojo."""
    dT, v, _, _ = campos(P, z)
    g, a = REGLA['verde'], REGLA['ambar']
    verde = (dT >= g['dT_min']) & (dT <= g['dT_max']) & (v >= g['v_min']) & (v <= g['v_max'])
    ambar = ~verde & (dT <= a['dT_max']) & (v <= a['v_max'])
    return np.where(verde, 0, np.where(ambar, 1, 2))


def ventana(c, horas):
    """Tramo verde continuo más largo: (desde, hasta) en hora de Lima, `hasta` = fin de la última hora verde."""
    mejor, ini = None, None
    for k, h in enumerate(list(horas) + [None]):
        if h is not None and c[k] == 0:
            ini = h if ini is None else ini
            continue
        if ini is not None:
            fin = horas[k - 1] + 1
            if mejor is None or fin - ini > mejor[1] - mejor[0]:
                mejor = (ini, fin)
            ini = None
    return mejor


def motivo(dT, v):
    if v > 15: return f'viento de {v:.0f} km/h: el producto se va a otra parcela'
    if v < 3: return 'aire en calma: la gota queda flotando y deriva'
    if dT > 8: return f'aire muy seco (ΔT {dT:.0f} °C): la gota se evapora'
    if dT < 2: return 'aire muy húmedo: el producto escurre de la hoja'
    return ''


def pixel(lat, lon, wlat, wlon):
    L, O = np.meshgrid(wlat, wlon, indexing='ij')
    return np.unravel_index(np.argmin((L - lat) ** 2 + (O - lon) ** 2), L.shape)


def texto_ventana(w):
    return f'de {w[0]}:00 a {w[1]}:00' if w else 'sin hora buena'


ATRIBUCION = ('Pronóstico experimental (no oficial): modelo propio a 3 km a partir del GFS (NOAA) vía Open-Meteo '
              '(CC BY 4.0, uso no comercial). Avisos oficiales: SENAMHI.')


def ident(nombre):
    return nombre.lower().replace(' ', '_')


def direccion(P):
    """Grados de donde viene el viento (0 = norte, 90 = este) a partir de U, V (m/s)."""
    return np.rint(np.degrees(np.arctan2(-P[..., 2], -P[..., 3]))).astype(int) % 360


def armar(Y, G, t, fuera, descargado, segundos, huellas, st, conf=None):
    """Salida del motor -> documento del contrato v1 (app/contrato/pronostico.schema.json, $defs/pronostico)."""
    conf = conf or {}
    lima = [datetime.strptime(k, '%Y%m%d%H') - timedelta(hours=5) for k in t]
    bajado = datetime.strptime(descargado, '%Y%m%d%H') - timedelta(hours=5) if descargado else lima[0]
    dias = sorted({x.date() for x in lima if x.hour in HORAS and x.date() >= (bajado + timedelta(hours=6)).date()})  # sin días cuya jornada (hasta las 18 h) ya pasó
    out: dict = dict(version='1', generado_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                     descargado_utc=descargado or str(t[0]), horas_utc=[str(t[0]), str(t[-1])], segundos=float(segundos),
                     fuera_rango=dict(zip(['RH', 'T', 'U', 'V'], np.round(fuera, 3).tolist())),
                     huellas=[str(k) for k in huellas], modelo=conf.get('modelo', {}), regla=REGLA, atribucion=ATRIBUCION, pueblos={})
    for n, (la, lo) in PUEBLOS.items():
        i, j = pixel(la, lo, st['wlat'], st['wlon'])
        z = float(st['dem'][i, j])
        cm, cg = clase(Y[:, i, j], z), clase(G[:, i, j], z)
        dT, v, T, rh = campos(Y[:, i, j], z)
        dd = direccion(Y[:, i, j])
        pd_ = []
        for dia in dias:
            k = [q for q, x in enumerate(lima) if x.date() == dia and x.hour in HORAS]
            if len(k) < len(HORAS):
                continue   # día incompleto al borde del horizonte
            hs = [lima[q].hour for q in k]
            wm, wg = ventana(cm[k], hs), ventana(cg[k], hs)
            prim = next((q for q in k if cm[q] != 0 and (wm is None or lima[q].hour >= wm[1])), None)
            pd_.append(dict(fecha=dia.isoformat(), ventana=list(wm) if wm else None, ventana_gfs=list(wg) if wg else None,
                            texto=texto_ventana(wm), texto_gfs=texto_ventana(wg),
                            motivo=motivo(dT[prim], v[prim]) if prim is not None else '',
                            horas=[dict(h=lima[q].hour, c=int(cm[q]), cg=int(cg[q]), dT=round(float(dT[q]), 1),
                                        v=round(float(v[q])), d=int(dd[q]), T=round(float(T[q]), 1), RH=round(float(rh[q]))) for q in k]))
        out['pueblos'][n] = dict(id=ident(n), nombre=n, lat=la, lon=lo, pixel=[int(i), int(j)], alt_pixel=round(z),
                                 confianza=conf.get('pueblos', {}).get(n), dias=pd_)
    return out


def precalcular(src):
    sys.path.insert(0, str(APP))
    from pronosticar import cargar_static
    import api
    z = np.load(src, allow_pickle=False); Y, G, t = z['Y'], z['G'], z['times'].astype(str)
    Xgfs = z['Xgfs'] if 'Xgfs' in z else None
    if str(z['descargado']):   # se publica desde 24 h antes de la descarga; lo anterior es solo para app/ayer.py
        k = t >= (datetime.strptime(str(z['descargado']), '%Y%m%d%H') - timedelta(hours=24)).strftime('%Y%m%d%H')
        Y, G, t, Xgfs = Y[k], G[k], t[k], None if Xgfs is None else Xgfs[k]
    st = cargar_static()
    conf = json.loads((SALIDAS / 'confianza.json').read_text()) if (SALIDAS / 'confianza.json').exists() else {}
    out = armar(Y, G, t, z['fuera'], str(z['descargado']), float(z['segundos']), z['huellas'], st, conf)
    for n, p in out['pueblos'].items():
        (SALIDAS / f'{ident(n)}.json').write_text(json.dumps(p, ensure_ascii=False, indent=1))
    (SALIDAS / 'pronostico.json').write_text(json.dumps(out, ensure_ascii=False))
    (SALIDAS / 'pronostico.js').write_text('window.PRONOSTICO = ' + json.dumps(out, ensure_ascii=False) + ';\n')
    escritos = api.exportar(out, Y, t, st, SALIDAS / 'api', Xgfs=Xgfs, G=G)
    for n, p in out['pueblos'].items():
        print(f"{n:11s} " + ' | '.join(f"{x['fecha'][5:]}: {x['texto']} (GFS {x['texto_gfs']})" for x in p['dias']))
    print('escrito', SALIDAS / 'pronostico.js', 'y', len(escritos), 'archivos en', SALIDAS / 'api' / 'v1')


def medir():
    """Score en val del subconjunto que viaja y acierto de la regla por pueblo (modelo vs GFS crudo).
    Val 16–30 jun 2024 (horas 3-horarias). 'con hueco' = miembros entrenados hasta el 31-may (_g0601), como el test."""
    sys.path.insert(0, str(APP))
    import pronosticar as pr
    from common import load, split, hour, interp, climatology, Scorer
    OUT = os.environ['BENCH_OUT']
    d = load(); trn, val, ev = split(d['ttr']); sc = Scorer(d); hv = hour(d['ttr'][ev])
    clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[hour(d['ttr'][trn])]).std((0, 1, 2))

    def val_de(m, hueco):   # como ext/fus.py::Banco
        if m == 'mos_h_t60':
            if hueco: return np.load(f'{OUT}/mos_h_t60_g0601_npz.npz')['val']
            return clim[hv] + np.load(f'{OUT}/tab_mos_t60_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
        return np.load(f'{OUT}/{m}{"_g0601" if hueco else ""}.npz')['val']

    mz = np.load(pr.MODELS / 'mezcla_v10a.npz'); todos = [str(k) for k in mz['miembros']]
    slot = hv // 3

    def mezcla(nombres, w, hueco):
        S = np.stack([val_de(m, hueco) for m in nombres]).astype(np.float32)
        P = (S * w[slot].transpose(2, 0, 1)[:, :, None, None, :]).sum(0)
        P[..., 0] = np.clip(P[..., 0], 0, 100)
        return P

    res, P = {}, {}
    for nom, nombres, w in (('v10a_completa_11', todos, mz['pesos']), ('producto', list(pr.VIAJAN), pr.pesos_subconjunto(mz))):
        for hueco in (False, True):
            P[(nom, hueco)] = mezcla(nombres, w, hueco)
            s = sc(P[(nom, hueco)])
            res[f'{nom}_{"con" if hueco else "sin"}_hueco'] = dict(score=round(s['score'], 4), rmse=s['rmse'])
            print(nom, 'con hueco' if hueco else 'sin hueco', round(s['score'], 4), s['rmse'])
    Y, G = d['Ytr'][ev], interp(d['Xtr'][ev], d)
    print('GFS crudo bilineal', round(sc(G)['score'], 4))
    M = P[('producto', True)]
    hl = (hv - 5) % 24; dia = np.isin(hl, (7, 10, 13, 16)); fechas = np.array([k[:8] for k in d['ttr'][ev]])
    cY, cM, cG = (clase(x[dia], d['dem'].astype(np.float64)) == 0 for x in (Y, M, G))
    sierra = d['dem'] >= 2500
    conf = dict(fuente='app/reglas.py --medir', val='16–30 jun 2024, horas 7, 10, 13 y 16 de Lima (3-horarias), 15 días',
                regla='verde = ΔT 2–8 °C (bulbo húmedo corregido por la presión de la cota) y viento 3–15 km/h; acierto = verde/no verde igual que el WRF',
                modelo=dict(miembros=list(pr.VIAJAN), **res, gfs_crudo_score=round(sc(G)['score'], 4),
                            nota=('producto = pesos de mezcla_v10a renormalizados sobre los 9 miembros que viajan; sin P14; RH recortada a [0,100]. '
                                  'Pesos ajustados en esta misma val (optimista). Con pesos F2 por validación cruzada de bloques de 7 días '
                                  '(ext/fus.py::cv_mancomunado, 8-dic): 11 miembros 0.4896 / 0.4524; 9 miembros 0.4865 / 0.4467 (sin / con hueco)')),
                sierra=dict(celdas=int(sierra.sum()), acierto_modelo=round(float((cM == cY)[:, sierra].mean()), 3),
                            acierto_gfs=round(float((cG == cY)[:, sierra].mean()), 3)), pueblos={})
    fd = fechas[dia]
    for n, (la, lo) in PUEBLOS.items():
        i, j = pixel(la, lo, d['wlat'], d['wlon'])
        okm, okg = cM[:, i, j] == cY[:, i, j], cG[:, i, j] == cY[:, i, j]
        dm = np.mean([okm[fd == f].all() for f in np.unique(fd)]); dg = np.mean([okg[fd == f].all() for f in np.unique(fd)])
        conf['pueblos'][n] = dict(horas=int(len(okm)), acierto_modelo=round(float(okm.mean()), 3), acierto_gfs=round(float(okg.mean()), 3),
                                  dias_todo_bien_modelo=round(float(dm), 3), dias_todo_bien_gfs=round(float(dg), 3),
                                  verde_wrf=round(float(cY[:, i, j].mean()), 3))
        print(f"{n:11s} acierto horas modelo {okm.mean():.0%} / GFS {okg.mean():.0%} | días enteros {dm:.0%} / {dg:.0%}")
    print(f"sierra: modelo {conf['sierra']['acierto_modelo']:.0%} / GFS {conf['sierra']['acierto_gfs']:.0%}")
    SALIDAS.mkdir(exist_ok=True)
    (SALIDAS / 'confianza.json').write_text(json.dumps(conf, ensure_ascii=False, indent=1))
    print('escrito', SALIDAS / 'confianza.json')


if __name__ == '__main__':
    medir() if '--medir' in sys.argv else precalcular(sys.argv[1] if len(sys.argv) > 1 else SALIDAS / 'pronostico.npz')
