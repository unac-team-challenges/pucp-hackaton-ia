"""Verifica envíos candidatos (investigacion/30): zip con un solo CSV idéntico al local, filas, columnas, ids y orden
iguales al sample, sin NaN ni duplicados, rangos, y diferencias contra el mejor envío vigente. No sube nada.
Uso: python ext/ext_f_verifica.py REFERENCIA CAND1 [CAND2 ...]   (nombres en submits/ sin .csv.zip)"""
import sys, zipfile, io
import os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import DATA, SUBMITS
S = SUBMITS; V = ['RH', 'T', 'U', 'V']
samp = pd.read_csv(f'{DATA}/sample_submission.csv')
def lee(n):
    with zipfile.ZipFile(f'{S}/{n}.csv.zip') as z:
        nm = z.namelist(); assert len(nm) == 1 and nm[0] == f'{n}.csv', nm
        b = z.read(nm[0])
    assert b == open(f'{S}/{n}.csv', 'rb').read(), 'zip distinto del csv local'
    return pd.read_csv(io.BytesIO(b))
R = lee(sys.argv[1])
for n in sys.argv[2:]:
    x = lee(n)
    ok = [len(x) == 646800, list(x.columns) == ['id'] + V, (x['id'] == samp['id']).all(), not x[V].isna().any().any(),
          not x['id'].duplicated().any(), x['RH'].between(0, 100).all()]
    assert all(ok), (n, ok)
    d = x[V].values - R[V].values
    print(f'{n}: OK (646800 filas, ids/orden = sample, 0 NaN, 0 duplicados, RH en [0,100]) | rangos',
          {v: (round(x[v].min(), 2), round(x[v].max(), 2)) for v in V})
    print(f'   vs {sys.argv[1]}: RMS dif {np.sqrt((d ** 2).mean(0)).round(3).tolist()}  media dif {d.mean(0).round(3).tolist()}')
