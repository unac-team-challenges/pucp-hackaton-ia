"""Arma contrato/ejemplos/ (fixtures de la web) a partir de una API real: python app/contrato/generar_ejemplos.py app/salidas/api/v1

Hora de referencia de los ejemplos: AHORA = 2026-12-08T15:00:00Z (10:00 en Lima). La web debe fijar ese reloj en sus pruebas.
"""
import copy
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent / 'ejemplos'
AHORA = '2026-12-08T15:00:00Z'


def guardar(nombre, doc):
    (AQUI / f'{nombre}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')


def horas(doc):
    return (h for p in doc['pueblos'].values() for d in p['dias'] for h in d['horas'])


def sin_ventanas(doc, motivo):
    for p in doc['pueblos'].values():
        for d in p['dias']:
            d.update(ventana=None, texto='sin hora buena', motivo=motivo)


def main(api):
    api = Path(api); AQUI.mkdir(exist_ok=True)
    base = json.loads((api / 'pronostico.json').read_text())
    base.update(generado_utc='2026-12-08T14:00:00Z', descargado_utc='2026120813')   # 1 h antes de AHORA
    guardar('pronostico_normal', base)

    d = copy.deepcopy(base)
    for h in horas(d):
        h['c'] = 1 if h['c'] == 0 else h['c']
    sin_ventanas(d, 'viento de 18 km/h: el producto se va a otra parcela'); guardar('pronostico_sin_ventana', d)

    d = copy.deepcopy(base)
    for h in horas(d):
        h['c'] = 2
    sin_ventanas(d, 'viento de 25 km/h: el producto se va a otra parcela'); guardar('pronostico_todo_rojo', d)

    d = copy.deepcopy(base); d['fuera_rango'] = {'RH': 0.31, 'T': 0.12, 'U': 0.0, 'V': 0.02}; guardar('pronostico_fuera_rango', d)
    d = copy.deepcopy(base); d.update(generado_utc='2026-12-08T01:00:00Z', descargado_utc='2026120800'); guardar('pronostico_viejo', d)   # 14 h
    d = copy.deepcopy(base); d.update(generado_utc='2026-12-07T05:00:00Z', descargado_utc='2026120704'); guardar('pronostico_muy_viejo', d)   # 34 h

    d = copy.deepcopy(base)   # parcial: un solo día en todos y un pueblo sin días
    for p in d['pueblos'].values():
        p['dias'] = p['dias'][:1]
    next(iter(d['pueblos'].values()))['dias'] = []
    guardar('pronostico_parcial', d)

    guardar('pueblo_carhuaz', base['pueblos']['Carhuaz'])
    g = json.loads((api / 'grilla.json').read_text())
    # Solo las 12 horas de fumigación (6–17 de Lima = 11–22 UTC) del primer día publicado, para que el ejemplo pese poco
    dia = base['pueblos']['Carhuaz']['dias'][0]['fecha'].replace('-', '')
    quedan = {f'{dia}{h:02d}' for h in range(11, 23)}
    g['horas'] = [h for h in g['horas'] if h['t'] in quedan]
    g['gfs']['horas'] = [h for h in g['gfs']['horas'] if h['t'] in quedan]
    assert len(g['horas']) == 12, f'la grilla no cubre {dia} 6–17 h de Lima'
    (AQUI / 'grilla_normal.json').write_text(json.dumps(g, separators=(',', ':')) + '\n')
    guardar('validacion_estaciones', json.loads((api / 'validacion.json').read_text()))
    ayer(api)


def ayer(api):
    """ayer_normal y ayer_sin_metar desde el ayer.json de una corrida con red (make live); sin él no se tocan."""
    if not (api / 'ayer.json').exists():
        print('sin ayer.json (make demo no lo genera): ayer_* quedan como estaban'); return
    a = json.loads((api / 'ayer.json').read_text()); a['generado_utc'] = '2026-12-08T14:00:00Z'
    guardar('ayer_normal', a)
    a = copy.deepcopy(a)
    for h in a['horas']:
        h['obs'] = None
    a['resumen'].update(n=0, acierto_modelo=0, acierto_gfs=0)
    a['fuente'] = 'sin METAR: no respondieron aviationweather.gov ni el IEM' + a['fuente'][a['fuente'].index('. Modelo'):]
    guardar('ayer_sin_metar', a)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'app/salidas/api/v1')
