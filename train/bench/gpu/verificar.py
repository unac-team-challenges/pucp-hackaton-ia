"""En la LAPTOP, tras traer la salida de la GPU. Comprueba cada .npz contra la data oficial y contra results.jsonl.
Uso: mkdir -p ~/TheTigers/borrador/gpu_vuelta && tar -xf traer.tar -C ~/TheTigers/borrador/gpu_vuelta
     cd ~/TheTigers/borrador/bench && OMP_NUM_THREADS=1 python gpu/verificar.py ~/TheTigers/borrador/gpu_vuelta/out
Comprueba: sha256, formas (val 3h y test), sin NaN/inf, rango físico, y que el score recalculado aquí con Scorer
coincide con el de results.jsonl (misma data, mismo código => diferencia < 1e-4). Con --todo el score de val no es
honesto (val entró al entrenamiento): solo se exige que coincida. No copia nada a out/: eso se hace a mano."""
import sys, json, glob, hashlib, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer

src = sys.argv[1]
d = load(); sc = Scorer(d)
nev, nte = sc.ev.sum(), len(d['tte'])
sha = os.path.join(src, '..', 'logs', 'sha256_out.txt')
ok = True
ymin, ymax = d['Ytr'].min((0, 1, 2)), d['Ytr'].max((0, 1, 2)); lo, hi = ymin - (ymax - ymin) / 2, ymax + (ymax - ymin) / 2
if os.path.exists(sha):
    for line in open(sha):
        h, f = line.split()
        if hashlib.sha256(open(os.path.join(src, f), 'rb').read()).hexdigest() != h: print('SHA256 MAL', f); ok = False
else: print('aviso: sin logs/sha256_out.txt')
res = {}
for line in open(os.path.join(src, 'results.jsonl')):
    r = json.loads(line); res[r['name']] = r
print(f"{'miembro':28s} {'score aquí':>10s} {'score GPU':>10s}  estado")
for f in sorted(glob.glob(os.path.join(src, 'k*_s*.npz'))):
    n = os.path.basename(f)[:-4]; z = np.load(f); v, t = z['val'], z['test']; err = []
    if v.shape != (nev, 70, 35, 4) or t.shape != (nte, 70, 35, 4): err.append(f'formas {v.shape} {t.shape}')
    if not (np.isfinite(v).all() and np.isfinite(t).all()): err.append('NaN/inf')
    if ((t.min((0, 1, 2)) < lo) | (t.max((0, 1, 2)) > hi)).any(): err.append('test fuera del rango físico del train')
    s = sc(v)['score']; g = res.get(n, {}).get('score', np.nan)
    if not abs(s - g) < 1e-4: err.append('score distinto (o sin línea en results.jsonl)')
    ok &= not err
    print(f"{n:28s} {s:10.4f} {g:10.4f}  {'OK' if not err else ', '.join(err)}")
print('TODO OK' if ok else 'HAY PROBLEMAS: no usar esos miembros')
sys.exit(0 if ok else 1)
