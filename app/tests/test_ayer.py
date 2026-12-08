"""«¿Cómo le fue ayer?» (app/ayer.py) sin red: METAR guardados en app/tests/datos (SPHZ, 7 y 8-dic-2026)."""
import json
import sys
import urllib.error
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / 'app' / 'tests' / 'datos'
sys.path.insert(0, str(RAIZ / 'app'))
sys.path.insert(0, str(RAIZ / 'app' / 'tests'))
import ayer  # noqa: E402
from test_contrato import errores  # noqa: E402

FECHA = date(2026, 12, 7)
T = [f'202612{d:02d}{h:02d}' for d in (7, 8) for h in range(24)]


def utc(s):
    return datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc)


def test_noaa_parseo():
    obs = ayer.de_noaa((DATOS / 'sphz_noaa.json').read_bytes())
    assert len(obs) == 17
    o = next(o for o in obs if o[0] == utc('2026-12-07 21:00'))
    assert o[1:] == (18, 11, 17, 330)
    assert next(o for o in obs if o[0] == utc('2026-12-07 12:00'))[4] is None   # VRB: sin dirección


def test_iem_parseo_igual_a_noaa():
    noaa = sorted(ayer.de_noaa((DATOS / 'sphz_noaa.json').read_bytes()))
    iem = sorted(ayer.de_iem((DATOS / 'sphz_iem.csv').read_bytes()))
    assert [o[:4] for o in iem] == [o[:4] for o in noaa]   # mismas horas, T, Td y viento
    assert iem[0][4] is None   # 'M' = sin dato


def test_unidades():
    assert ayer.kmh(10) == pytest.approx(18.52)
    assert ayer.hr(20, 20) == pytest.approx(100)
    assert ayer.hr(23, 11) == pytest.approx(46.6, abs=0.5)   # Magnus, como app/validacion


def test_eleccion_por_hora():
    obs = [(utc('2026-12-07 14:40'), 1, 0, 1, None), (utc('2026-12-07 15:20'), 2, 0, 1, None),
           (utc('2026-12-07 15:10'), 3, 0, 1, None), (utc('2026-12-07 16:31'), 4, 0, 1, None)]
    o = ayer.elegir(obs, utc('2026-12-07 15:00'))
    assert o and o[1] == 3   # 15:10 gana a 14:40 y a 15:20
    assert ayer.elegir(obs, utc('2026-12-07 18:00')) is None


def test_eleccion_ventana_30_min():
    obs = [(utc('2026-12-07 16:31'), 4, 0, 1, None)]
    assert ayer.elegir(obs, utc('2026-12-07 16:00')) is None     # 31 min: fuera
    o = ayer.elegir(obs, utc('2026-12-07 17:00'))
    assert o and o[1] == 4     # 29 min: dentro


def serie(c):
    """Serie (n,4) RH, T(K), U, V con la clase c en todas las horas a 2 760 m."""
    P = {0: (60, 288.15, 2.0, 0), 1: (60, 288.15, 4.5, 0), 2: (60, 288.15, 8.0, 0)}[c]
    return np.tile(np.array(P, dtype=np.float64), (len(T), 1))


def test_series_de_prueba():
    import reglas
    for c in (0, 1, 2):
        assert (reglas.clase(serie(c), 2760.0) == c).all()


def test_documento_y_aciertos():
    obs = ayer.de_noaa((DATOS / 'sphz_noaa.json').read_bytes())
    doc = ayer.documento(FECHA, obs, T, serie(0), serie(2), 2760.0, 'NOAA')
    assert errores('ayer', doc) == []
    assert doc['fecha'] == '2026-12-07' and [h['h'] for h in doc['horas']] == list(range(6, 18))
    con = [h for h in doc['horas'] if h['obs']]
    assert len(con) == doc['resumen']['n'] == 11   # SPHZ reporta de 6 a 16 h de Lima
    assert doc['horas'][-1]['obs'] is None
    verdes = sum(h['obs']['clase'] == 0 for h in con)
    assert doc['resumen']['acierto_modelo'] == verdes          # el modelo dijo verde todo el día
    assert doc['resumen']['acierto_gfs'] == len(con) - verdes  # el GFS dijo rojo todo el día
    h16 = doc['horas'][10]   # 16 h de Lima = 21 UTC: 18 °C, Td 11, 17 kt de 330°
    assert h16['obs'] == dict(T=18.0, HR=64, v=31, d=330, clase=2)


def test_sin_metar_n_cero():
    doc = ayer.documento(FECHA, [], T, serie(0), serie(0), 2760.0, None)
    assert errores('ayer', doc) == []
    assert doc['resumen'] == dict(n=0, acierto_modelo=0, acierto_gfs=0, criterio=doc['resumen']['criterio'])
    assert all(h['obs'] is None for h in doc['horas'])
    assert 'sin METAR' in doc['fuente']


def test_fecha_de_ayer_en_lima():
    assert ayer.fecha_ayer('2026120816') == date(2026, 12, 7)
    assert ayer.fecha_ayer('2026120804') == date(2026, 12, 6)   # 23 h de Lima del día 7


@pytest.fixture
def sin_red(monkeypatch):
    def falla(*a, **k):
        raise urllib.error.URLError('sin red')
    monkeypatch.setattr(ayer.urllib.request, 'urlopen', falla)
    monkeypatch.setattr(ayer.time, 'sleep', lambda s: None)


def test_metar_sin_red(sin_red):
    assert ayer.metar(FECHA) == ([], None)


def fake(tmp_path, horas):
    st = dict(wlat=np.array([-9.4, -9.35, -9.3]), wlon=np.array([-77.65, -77.6, -77.55]), dem=np.full((3, 3), 2860.0))
    Y = np.broadcast_to(serie(1)[:len(horas), None, None], (len(horas), 3, 3, 4))
    np.savez(tmp_path / 'p.npz', Y=Y, G=Y, times=np.array(horas), descargado='2026120816')
    return st


def test_publicar_sin_red_no_rompe(tmp_path, sin_red):
    st = fake(tmp_path, T)
    doc = ayer.publicar(tmp_path / 'p.npz', tmp_path / 'v1', st)
    assert doc is not None and doc['resumen']['n'] == 0
    assert errores('ayer', json.loads((tmp_path / 'v1' / 'ayer.json').read_text())) == []


def test_publicar_sin_horas_de_ayer(tmp_path, sin_red):
    st = fake(tmp_path, T[24:])   # solo el día 8: el modelo no cubre ayer
    (tmp_path / 'v1').mkdir(); (tmp_path / 'v1' / 'ayer.json').write_text('{}')
    assert ayer.publicar(tmp_path / 'p.npz', tmp_path / 'v1', st) is None
    assert not (tmp_path / 'v1' / 'ayer.json').exists()   # no queda uno viejo
