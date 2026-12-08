"""La API estática (api/v1) que arma app/api.py desde una corrida real del motor cumple el contrato y la regla."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'app'))
sys.path.insert(0, str(RAIZ / 'tests'))
from test_contrato import errores  # noqa: E402


@pytest.fixture(scope='module')
def api(tmp_path_factory):
    """Corre el motor sobre el caché GFS de ejemplo una sola vez y publica la API en un directorio temporal."""
    import torch
    import api as A
    import reglas
    from pronosticar import cargar_static, pronosticar
    torch.set_num_threads(2)
    z = np.load(RAIZ / 'app' / 'datos_demo' / 'gfs_demo.npz')
    Y, G, t, fuera = pronosticar(z['X'], z['times'].astype(str))
    out = reglas.armar(Y, G, t, fuera, descargado='', segundos=1.0, huellas=['x'], st=cargar_static())
    destino = tmp_path_factory.mktemp('api')
    tt = z['times'].astype(str)
    A.exportar(out, Y, t, cargar_static(), destino, Xgfs=z['X'][np.isin(tt, t)])
    return destino / 'v1'


def test_archivos(api):
    for f in ('pronostico.json', 'grilla.json', 'validacion.json', 'openapi.json', 'pueblos/carhuaz.json', 'pueblos/san_luis.json'):
        assert (api / f).is_file(), f


def test_cumplen_el_contrato(api):
    assert errores('pronostico', json.loads((api / 'pronostico.json').read_text())) == []
    assert errores('grilla', json.loads((api / 'grilla.json').read_text())) == []
    assert errores('validacion', json.loads((api / 'validacion.json').read_text())) == []
    for p in (api / 'pueblos').glob('*.json'):
        assert errores('pueblo', json.loads(p.read_text())) == [], p.name


def test_regla_verde_coherente(api):
    """Toda hora verde cumple ΔT 2–8 y viento 3–15 (con el redondeo publicado)."""
    doc = json.loads((api / 'pronostico.json').read_text())
    horas = [h for p in doc['pueblos'].values() for d in p['dias'] for h in d['horas']]
    assert horas
    for h in horas:
        if h['c'] == 0:
            assert 1.95 <= h['dT'] <= 8.05 and 2.5 <= h['v'] <= 15.5, h


def test_ventana_dentro_del_dia(api):
    doc = json.loads((api / 'pronostico.json').read_text())
    for p in doc['pueblos'].values():
        for d in p['dias']:
            if d['ventana']:
                a, b = d['ventana']; hs = [h['h'] for h in d['horas']]
                assert min(hs) <= a < b <= max(hs) + 1
                assert all(h['c'] == 0 for h in d['horas'] if a <= h['h'] < b)


def test_grilla_tamano_razonable(api):
    assert (api / 'grilla.json').stat().st_size < 4_000_000


def test_direccion_del_viento():
    """Grados de donde viene: viento del norte (V<0) = 0, del este (U<0) = 90, del sur = 180, del oeste = 270."""
    import reglas
    P = np.zeros((4, 4))
    P[0, 3] = -5; P[1, 2] = -5; P[2, 3] = 5; P[3, 2] = 5
    assert reglas.direccion(P).tolist() == [0, 90, 180, 270]


def test_contrato_rechaza_fecha_invalida():
    doc = json.loads((RAIZ / 'contrato' / 'ejemplos' / 'pronostico_normal.json').read_text())
    doc['generado_utc'] = 'ayer'
    assert errores('pronostico', doc)
