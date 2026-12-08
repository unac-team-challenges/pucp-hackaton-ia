"""El contrato (app/contrato/pronostico.schema.json) es válido y todo lo que publica el motor lo cumple."""
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

RAIZ = Path(__file__).resolve().parents[2]
ESQUEMA = json.loads((RAIZ / 'app' / 'contrato' / 'pronostico.schema.json').read_text())


def validador(tipo):
    return Draft202012Validator({**ESQUEMA, '$ref': f'#/$defs/{tipo}'}, format_checker=FormatChecker())


def errores(tipo, doc):
    return [f'{"/".join(map(str, e.absolute_path))}: {e.message}' for e in validador(tipo).iter_errors(doc)]


def test_esquema_valido():
    Draft202012Validator.check_schema(ESQUEMA)


EJEMPLOS = sorted((RAIZ / 'app' / 'contrato' / 'ejemplos').glob('*.json'))


@pytest.mark.parametrize('ruta', EJEMPLOS, ids=lambda p: p.name)
def test_ejemplos_cumplen(ruta):
    tipo = ruta.stem.split('_')[0]   # pronostico_normal.json -> pronostico
    assert tipo in ESQUEMA['$defs'], f'prefijo desconocido: {ruta.name}'
    assert errores(tipo, json.loads(ruta.read_text())) == []


def test_hay_ejemplos_de_cada_estado():
    nombres = {p.stem for p in EJEMPLOS}
    for e in ('normal', 'sin_ventana', 'todo_rojo', 'fuera_rango', 'viejo', 'muy_viejo', 'parcial'):
        assert f'pronostico_{e}' in nombres
    assert 'grilla_normal' in nombres and 'validacion_estaciones' in nombres
    assert 'ayer_normal' in nombres and 'ayer_sin_metar' in nombres


def test_esquema_rechaza_clase_invalida():
    doc = json.loads((RAIZ / 'app' / 'contrato' / 'ejemplos' / 'pronostico_normal.json').read_text())
    p = next(iter(doc['pueblos'].values()))
    p['dias'][0]['horas'][0]['c'] = 3
    assert errores('pronostico', doc)
