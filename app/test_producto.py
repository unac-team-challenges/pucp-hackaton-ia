"""Prueba del producto: el caché GFS tiene el formato de train.npz y la salida tiene la forma y el rango físico.

Uso:  python app/test_producto.py      (también con pytest). Necesita data/static.npz; train.npz es opcional.
"""
import sys
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
DEMO = APP / 'datos_demo' / 'gfs_demo.npz'
TRAIN = APP.parent / 'data' / 'train.npz'


def test_cache_igual_formato_que_train():
    z = np.load(DEMO); X, t = z['X'], z['times'].astype(str)
    assert X.dtype == np.float32 and X.shape[1:] == (17, 13, 4) and np.isfinite(X).all()
    assert all(len(k) == 10 and k.isdigit() for k in t)
    h = np.array([np.datetime64(f'{k[:4]}-{k[4:6]}-{k[6:8]}T{k[8:]}') for k in t])
    assert (np.diff(h).astype('timedelta64[h]').astype(int) == 1).all(), 'horas no consecutivas'
    if TRAIN.exists():   # misma forma, tipo y unidades (RH %, T K, U/V m/s) que la entrada de Kaggle
        tr = np.load(TRAIN)
        assert tr['X'].dtype == X.dtype and tr['X'].shape[1:] == X.shape[1:] and tr['times'].astype(str)[0].isdigit()
        lo, hi = tr['X'].min((0, 1, 2)), tr['X'].max((0, 1, 2))
        span = hi - lo
        assert ((X.min((0, 1, 2)) > lo - span) & (X.max((0, 1, 2)) < hi + span)).all(), 'unidades distintas a train.npz'
    else:
        print('  (sin data/train.npz: se omite la comparación con el train)')


def test_salida_forma_y_rango():
    import torch
    from pronosticar import pronosticar
    torch.set_num_threads(2)
    z = np.load(DEMO)
    Y, G, t, fuera = pronosticar(z['X'], z['times'].astype(str))
    assert Y.shape == (len(t), 70, 35, 4) and G.shape == Y.shape and len(t) >= 72
    assert np.isfinite(Y).all()
    assert (Y[..., 0] >= 0).all() and (Y[..., 0] <= 100).all()            # RH %
    assert (Y[..., 1] > 240).all() and (Y[..., 1] < 320).all()            # T K
    assert (np.abs(Y[..., 2:]) < 40).all()                                # U, V m/s
    assert np.abs(Y[..., 1] - G[..., 1]).max() < 25, 'T a más de 25 K del GFS'
    assert fuera.shape == (4,)


if __name__ == '__main__':
    for f in (test_cache_igual_formato_que_train, test_salida_forma_y_rango):
        f(); print('ok', f.__name__)
