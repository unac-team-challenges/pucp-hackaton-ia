"""Sin data/static.npz (Kaggle, no se sube) se saltan las pruebas que corren el motor; las del contrato corren siempre."""
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parents[1] / 'data' / 'static.npz'
NECESITAN_MOTOR = ('tests/test_api.py', 'test_producto.py::test_salida_forma_y_rango')


def pytest_collection_modifyitems(config, items):
    if STATIC.exists():
        return
    salto = pytest.mark.skip(reason='falta data/static.npz (Kaggle); en CI va como secreto STATIC_NPZ_B64')
    for it in items:
        if it.nodeid.startswith(NECESITAN_MOTOR):
            it.add_marker(salto)
