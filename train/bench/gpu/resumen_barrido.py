"""Ranking del barrido (gpu/barrido.sh): media de semillas por configuración, sin hueco y con hueco, frente a bz000."""
import json, re, sys, collections, numpy as np
args = sys.argv[1:]; top = None   # --top N: solo los ids de las N mejores (fase 5 de run_gpu.sh), sin bz000 ni las incompletas
if '--top' in args: i = args.index('--top'); top = int(args[i + 1]); del args[i:i + 2]
f = args[0] if args else 'out/results.jsonl'
S = collections.defaultdict(list); A = {}
for l in open(f):
    r = json.loads(l); m = re.fullmatch(r'(bz\d{3})_s\d+(_g0601)?', r['name'])
    if m: S[(m[1], bool(m[2]))].append(r['score']); A[m[1]] = r['args']
ids = sorted({k for k, _ in S}); b0, b1 = np.mean(S.get(('bz000', False), [np.nan])), np.mean(S.get(('bz000', True), [np.nan]))
rows = []
for i in ids:
    s0, s1 = np.mean(S.get((i, False), [np.nan])), np.mean(S.get((i, True), [np.nan]))
    rows.append((min(s0 - b0, s1 - b1), i, s0, s1, len(S.get((i, False), [])), len(S.get((i, True), []))))
rows.sort(key=lambda x: -np.nan_to_num(x[0], nan=-9))
if top is not None: print(' '.join([i for w, i, *_ in rows if i != 'bz000' and np.isfinite(w)][:top])); sys.exit()
print(f'referencia bz000: sin hueco {b0:.4f} | con hueco {b1:.4f}')
print('config  sin_hueco  d       con_hueco  d       n  gana_ambos  flags')
for worst, i, s0, s1, n0, n1 in rows:
    a = A[i]; fl = ' '.join(f'{k}={a[k]}' for k in ('arch', 'swidth', 'width', 'epochs', 'lr', 'wd', 'drop', 'wmj', 'tau', 'dil'))
    print(f'{i}  {s0:.4f}  {s0 - b0:+.4f}  {s1:.4f}  {s1 - b1:+.4f}  {n0}/{n1}  {"SÍ" if worst > 0 else "no":3s}  {fl}')
