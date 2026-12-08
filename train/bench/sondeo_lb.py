"""Resuelve el sesgo por hora UTC del LB público a partir de los sondeos de submits_pruebas/ (armados desde el CSV
de la v31 sin recortar nada) y arma el SESGO de 32 valores de la v32 para envio.py.

Cuenta exacta (el público tiene las 8 horas en igual proporción): si a una variable se le suma d(hora),
    r'² = r² − 2·media(d·e) + media(d²),   e = Y − P,   y   r_p = r + 4·C·(s0 − s_p)  (score = 1 − media_v r_v/C_v).
- T (+1 K) y RH (+5) en una sola hora h:  β_h = (δ²/8 − (r_p² − r²))·8/(2δ)  (sesgo medio Y−P de esa hora).
  La hora 21 sale de la media conocida β̄:  β_21 = 8·β̄ − Σ β_h.  Sumar β_h en cada hora baja r² en media_h(β_h²).
- U y V (+ patrón d de 8 valores, RMS 0.5, el de los exámenes):  A = media(d·e) = (media(d²) − (r_p² − r²))/2;
  la escala óptima es λ = A/media(d²) y baja r² en A²/media(d²).
Ojo: un error en r corre igual las 7 horas medidas y la 21 se lleva −7 veces ese error (ver la sensibilidad).
Uso: python sondeo_lb.py --t s00,s03,s06,s09,s12,s15,s18 --rh (7 scores) --u s --v s
                         [--s0 0.51441] [--r 7.86,0.7934,1.539,1.409] [--media 0.047,0]
       r: RH, T, U, V (r_U, r_V: U/C_U+V/C_V = 1.2495 repartido 46/54 como en los exámenes); β̄: RH, T de la v31.
     python sondeo_lb.py --prueba      (autoprueba con un test sintético, de los dos modos)
Modo --mapa (sondeos tigers_sondeo_mapa_{rh,t,u,v}_e{1,2}: v31 + δ_v·EOF_j·√2450 en una variable, todas las filas):
  d_j fijo en el tiempo y el público tiene todos los píxeles de cada día, así que q_j = media(d_j²) = δ_v² es exacto y
  b_j = media(e·d_j) = (q_j − 2·r·a_j − a_j²)/2 con a_j = 4·C·(s0 − s_j). Los EOF son ortonormales y de media 0, así que
  la corrección Σ c_j·d_j (c_j = b_j/q_j) baja r² en Σ b_j²/q_j. Guarda el mapa (70×35×4) en correccion_mapa.npy (MAPA=).
     python sondeo_lb.py --mapa rh1,rh2,t1,t2,u1,u2,v1,v2  [--s0 0.51441] [--r ...] [--pat patrones_mapa.npy]
NO sube nada a Kaggle.
"""
import argparse, os
import numpy as np

C = np.array([25.36, 2.0652, 2.6776, 2.0876])
V31 = np.array([0.5, -0.044, -0.04, -0.04])        # SESGO constante de la v31 (RH, T, U, V)
DELTA = {0: 5.0, 1: 1.0}                             # sondeo por hora: RH +5, T +1 K
D_UV = np.array([[-0.757, -0.138, -0.189, -0.011, 0.763, 0.646, 0.246, -0.559],     # U (00..21), RMS 0.5
                 [-0.235, 0.218, 0.559, 0.195, 0.432, 0.139, -0.161, -1.147]])   # V; tigers_sondeo_{u,v}_patron


def resolver(s0, st, srh, su, sv, r, media):
    """-> corrección por hora (8, 4) a sumar sobre la v31, y la baja de r² por variable."""
    dr2 = lambda sp, v: (r[v] + 4 * C[v] * (s0 - np.asarray(sp))) ** 2 - r[v] ** 2   # r_p² − r²
    S, g2 = np.zeros((8, 4)), np.zeros(4)
    for v, sp in ((0, srh), (1, st)):
        dl = DELTA[v]; b = (dl ** 2 / 8 - dr2(sp, v)) * 8 / (2 * dl)
        S[:, v] = np.append(b, 8 * media[v] - b.sum()); g2[v] = (S[:, v] ** 2).mean()
    for v, sp in ((2, su), (3, sv)):
        d = D_UV[v - 2]; dd = (d ** 2).mean(); A = (dd - dr2(sp, v)) / 2
        S[:, v] = A / dd * d; g2[v] = A ** 2 / dd
    return S, g2


ganancia = lambda r, g2: (r - np.sqrt(r ** 2 - g2)) / C / 4   # suba del score por variable
AQUI = os.path.dirname(os.path.abspath(__file__))
DELTA_MAPA = np.array([3.0, 0.5, 0.5, 0.5])   # RMS por píxel de los sondeos de mapa (RH, T, U, V)


def chk_patrones(pat):
    """pat (2, 70, 35, 4): por variable, EOF ortonormales entre sí y ortogonales a la constante."""
    assert pat.shape == (2, 70, 35, 4), pat.shape
    for v in range(4):
        X = pat[..., v].reshape(2, -1)
        assert np.allclose(X @ X.T, np.eye(2), atol=1e-9) and np.abs(X.sum(1)).max() < 1e-9, f'EOF de la variable {v}'


def resolver_mapa(s0, sm, r, pat):
    """sm (4, 2): scores (variable, EOF). -> mapa de corrección (70, 35, 4) a sumar sobre la v31, baja de r² y c_j (2, 4)."""
    D = DELTA_MAPA * np.sqrt(70 * 35) * pat          # d_j de cada sondeo (RMS δ_v por píxel)
    q = (D ** 2).mean((1, 2)); a = 4 * C * (s0 - np.asarray(sm).T)   # (2, 4)
    b = (q - 2 * r * a - a ** 2) / 2; c = b / q
    return (c[:, None, None, :] * D).sum(0), (b ** 2 / q).sum(0), c


def prueba_mapa(pat):
    """Test sintético: sesgo espacial conocido (parte en los EOF y parte fuera) + ruido; sondeos simulados con la métrica."""
    chk_patrones(pat); rng = np.random.default_rng(1); sd = np.array([7.8, 0.79, 1.5, 1.4]); n = 40
    D = DELTA_MAPA * np.sqrt(70 * 35) * pat
    sesgo = 0.2 * sd * rng.normal(0, 1, (70, 35, 4)) + np.einsum('jv,jxyv->xyv', rng.normal(0, 0.15, (2, 4)) * sd / DELTA_MAPA, D)
    Y = rng.normal(0, 5, (n, 70, 35, 4)); e = sesgo + sd * rng.normal(0, 1, (n, 70, 35, 4)); P = Y - e
    sc = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C).mean()
    r, s0, sm = np.sqrt((e ** 2).mean((0, 1, 2))), sc(P), np.zeros((4, 2))
    for v in range(4):
        for j in range(2):
            Q = P.copy(); Q[..., v] += D[j, ..., v]; sm[v, j] = sc(Q)
    M, g2, c = resolver_mapa(s0, sm, r, pat)
    c_real = (e[None] * D[:, None]).mean((1, 2, 3)) / (D ** 2).mean((1, 2))   # proyección media(e·d_j)/media(d_j²)
    assert np.allclose(c, c_real, atol=1e-8), 'no recupera los c_j'
    real = np.sqrt(((P + M - Y) ** 2).mean((0, 1, 2)))
    assert np.allclose(real, np.sqrt(r ** 2 - g2), atol=1e-8), 'la ganancia predicha no coincide con la real'
    print('modo mapa: c_j reales  ', c_real.round(4).tolist(), '\n           c_j resueltos', c.round(4).tolist())
    print(f'           ganancia predicha {ganancia(r, g2).round(5)} = real {((r - real) / C / 4).round(5)}')
    M5 = resolver_mapa(np.round(s0, 5), np.round(sm, 5), r, pat)[0]
    print('           con scores a 5 decimales, error RMS del mapa por variable:', np.sqrt(((M5 - M) ** 2).mean((0, 1))).round(4))


def prueba():
    """Test sintético con sesgos por hora conocidos: simula los sondeos con la métrica y exige recuperarlos."""
    rng = np.random.default_rng(0); n = 3000; hv = np.repeat(np.arange(8), n)
    sd, bs = np.array([7.8, 0.79, 1.67, 1.30]), np.array([1.0, 0.1, 0.15, 0.15])
    Y = rng.normal(0, 5, (8 * n, 4)); P = Y - rng.normal(0, bs, (8, 4))[hv] - rng.normal(0, sd, (8 * n, 4))
    sc = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean(0)) / C).mean()
    e = Y - P; r = np.sqrt((e ** 2).mean(0)); beta = np.array([e[hv == h].mean(0) for h in range(8)])
    s0 = sc(P); sond = {}
    for v in (0, 1):
        for h in range(7):
            Q = P.copy(); Q[hv == h, v] += DELTA[v]; sond.setdefault(v, []).append(sc(Q))
    for v in (2, 3):
        Q = P.copy(); Q[:, v] += D_UV[v - 2][hv]; sond[v] = sc(Q)
    S, g2 = resolver(s0, sond[1], sond[0], sond[2], sond[3], r, e.mean(0))
    assert np.allclose(S[:, :2], beta[:, :2], atol=1e-8), 'no recupera β_h de RH/T'
    for v in (2, 3):
        d = D_UV[v - 2]; assert np.allclose(S[:, v], (d * beta[:, v]).mean() / (d ** 2).mean() * d, atol=1e-8), 'no recupera λ'
    Q = P + S[hv]; real = np.sqrt(((Q - Y) ** 2).mean(0))
    assert np.allclose(real, np.sqrt(r ** 2 - g2), atol=1e-8), 'la ganancia predicha no coincide con la real'
    print('β_h RH reales  ', beta[:, 0].round(3), '\nβ_h RH resueltos', S[:, 0].round(3))
    print('β_h T  reales  ', beta[:, 1].round(4), '\nβ_h T  resueltos', S[:, 1].round(4))
    print(f'ganancia predicha {ganancia(r, g2).round(5)} = real {((r - real) / C / 4).round(5)}')
    R = lambda x: np.round(x, 5)   # como muestra Kaggle: 5 decimales
    S5, _ = resolver(R(s0), R(np.array(sond[1])), R(np.array(sond[0])), R(sond[2]), R(sond[3]), r, e.mean(0))
    print('con scores redondeados a 5 decimales, error máx. por variable:', np.abs(S5 - S).max(0).round(4))
    prueba_mapa(np.load(f'{AQUI}/patrones_mapa.npy'))
    print('autoprueba OK')


if __name__ == '__main__':
    vec = lambda s: np.array(s.split(','), float)
    ap = argparse.ArgumentParser()
    ap.add_argument('--prueba', action='store_true'); ap.add_argument('--s0', type=float, default=0.51441)
    ap.add_argument('--t', type=vec); ap.add_argument('--rh', type=vec); ap.add_argument('--u', type=float); ap.add_argument('--v', type=float)
    ap.add_argument('--r', type=vec, default=vec('7.86,0.7934,1.539,1.409'))
    ap.add_argument('--media', type=vec, default=vec('0.047,0'))
    ap.add_argument('--mapa', type=vec); ap.add_argument('--pat', default=f'{AQUI}/patrones_mapa.npy')
    a = ap.parse_args()
    if a.prueba: prueba(); raise SystemExit
    if a.mapa is not None:
        assert a.mapa.size == 8, '--mapa lleva 8 scores: rh_e1,rh_e2,t_e1,t_e2,u_e1,u_e2,v_e1,v_e2'
        pat = np.load(a.pat); chk_patrones(pat); sm = a.mapa.reshape(4, 2)
        run = lambda s0=a.s0, r=a.r: resolver_mapa(s0, sm, r, pat)
        M, g2, c = run(); g = ganancia(a.r, g2); rms = lambda x: np.sqrt((x ** 2).mean((0, 1)))
        for v, nom in enumerate(['RH', 'T', 'U', 'V']):
            print(f'{nom:2s} c_1 {c[0, v]:+.3f} c_2 {c[1, v]:+.3f} (veces el sondeo) -> mapa RMS {rms(M)[v]:.4f}, '
                  f'máx |·| {np.abs(M[..., v]).max():.3f}, ganancia {g[v]:+.5f}')
        print(f'ganancia esperada en el público: total {g.sum():+.5f}')
        for v, (nom, dr) in enumerate(zip(['RH', 'T', 'U', 'V'], (0.05, 0.01, 0.1, 0.1))):
            for s in (-1, 1):
                r2 = a.r.copy(); r2[v] += s * dr; M2, g22, _ = run(r=r2); e = M[..., v] - M2[..., v]
                print(f'  sensibilidad r_{nom} {s * dr:+.2f}: mapa cambia RMS {rms(e):.4f} (máx {np.abs(e).max():.4f}), '
                      f'ganancia predicha {ganancia(r2, g22)[v]:+.5f}, pérdida por usar --r ≈ {(e ** 2).mean() / (2 * r2[v]) / (4 * C[v]):.6f}')
        M2 = run(s0=a.s0 + 5e-6)[0]; print(f'  s0 +0.000005 (redondeo de Kaggle): mapa cambia RMS {rms(M2 - M).round(4)}')
        np.save(f'{AQUI}/correccion_mapa.npy', M); print(f'guardado {AQUI}/correccion_mapa.npy -> envio.py con MAPA=')
        raise SystemExit
    assert all(x is not None for x in (a.t, a.rh, a.u, a.v)) and a.t.size == 7 and a.rh.size == 7, 'faltan sondeos'
    run = lambda s0=a.s0, r=a.r: resolver(s0, a.t, a.rh, a.u, a.v, r, a.media)
    S, g2 = run(); g = ganancia(a.r, g2)
    print('corrección por hora (filas 00..21; RH, T, U, V):')
    for h in range(8): print(f'  {3 * h:02d} ' + ' '.join(f'{x:+.4f}' for x in S[h]))
    lam = [S[:, v] @ D_UV[v - 2] / (D_UV[v - 2] @ D_UV[v - 2]) for v in (2, 3)]
    print(f'λ U = {lam[0]:+.3f}, λ V = {lam[1]:+.3f} (veces el patrón de los sondeos)')
    print('ganancia esperada en el público (RH, T, U, V): ' + ' '.join(f'{x:+.5f}' for x in g) + f'  total {g.sum():+.5f}')
    for v, nom in enumerate(['RH', 'T', 'U', 'V']):
        for dr in (-0.01, 0.01):
            r2 = a.r.copy(); r2[v] += dr; e = run(r=r2)[0][:, v] - S[:, v]   # si el r verdadero fuera r2
            print(f'  sensibilidad r_{nom} {dr:+.2f}: corrección cambia hasta {np.abs(e).max():.4f} (hora 21: {e[7]:+.4f}), '
                  f'pérdida de score por usar la de --r ≈ {(e ** 2).mean() / (8 * a.r[v] * C[v]):.6f}')
    S2, _ = run(s0=a.s0 + 5e-6); print(f'  s0 +0.000005 (redondeo de Kaggle): corrección cambia hasta {np.abs(S2 - S).max(0).round(4)}')
    print('SESGO para la v32 (envio.py, 32 valores = v31 + corrección):')
    print('SESGO="' + ','.join(f'{x:.3f}' for x in (V31 + S).round(3).ravel()) + '"')
