"""¿Cómo le fue ayer? En el aeropuerto de Anta (SPHZ) compara, hora por hora de 6 a 17 de Lima, la clase de
fumigación observada (METAR) con la del modelo y la del GFS crudo, con la misma regla (app/reglas.py::clase).

Ayer = la fecha de Lima anterior a la descarga del GFS. El modelo y el GFS son los de esta misma corrida para esas
horas pasadas (bajar_gfs.py pide past_hours=54): es un repaso, no el pronóstico que se publicó el día anterior.
Si el METAR no responde se publica igual, con n = 0. Si la corrida no trae las horas de ayer no se publica.
(investigacion/rubrica/12_mejoras_adicionales/01 §5b)

Uso:  python app/ayer.py app/salidas/pronostico.npz app/salidas/api/v1
"""
import csv
import io
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

import reglas

ESTACION = dict(id='SPHZ', nombre='Aeropuerto de Anta', alt=2760, lat=-9.347, lon=-77.598)
NOAA = 'https://aviationweather.gov/api/data/metar?ids=SPHZ&format=json&hours=48'
IEM = ('https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=SPHZ&data=tmpc&data=dwpc&data=sknt&data=drct'
       '&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&report_type=3&report_type=4&sts={d}T10:00Z&ets={d}T23:00Z')
NOTA = ('Repaso, no pronóstico: comparamos lo que midió ayer el aeropuerto de Anta con lo que el modelo y el GFS dicen '
        'para esas mismas horas, calculado hoy con el GFS más reciente. No es el pronóstico que se publicó el día anterior. '
        'Es una sola estación y un solo día: sirve para ver cómo va, no para medir el acierto del modelo.')
CRITERIO = 'acierto = misma decisión que la estación: verde (fumigar) o no verde'


def bajar(url, intentos=2, espera=3, timeout=10):
    for k in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'fumigo-motor'}), timeout=timeout) as r:
                return r.read()
        except OSError:   # URLError, HTTPError y timeout
            if k == intentos - 1:
                raise
            time.sleep(espera)


# Observación: (hora UTC, T °C, punto de rocío °C, viento en nudos, dirección de donde viene en grados o None)
def de_noaa(datos):
    obs = []
    for o in json.loads(datos):
        if None in (o.get('temp'), o.get('dewp'), o.get('wspd')):
            continue
        d = o.get('wdir')
        obs.append((datetime.fromtimestamp(o['obsTime'], timezone.utc), float(o['temp']), float(o['dewp']), float(o['wspd']),
                    d % 360 if isinstance(d, int) else None))   # 'VRB' = sin dirección
    return obs


def de_iem(datos):
    obs = []
    for r in csv.DictReader(io.StringIO(datos.decode())):
        if 'M' in (r['tmpc'], r['dwpc'], r['sknt']):
            continue
        obs.append((datetime.strptime(r['valid'], '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc), float(r['tmpc']),
                    float(r['dwpc']), float(r['sknt']), None if r['drct'] == 'M' else int(float(r['drct'])) % 360))
    return obs


def metar(fecha):
    """Observaciones de SPHZ y el nombre de la fuente; si ninguna responde, ([], None)."""
    for nombre, url, leer in (('NOAA (aviationweather.gov)', NOAA, de_noaa),
                              ('IEM (Iowa Environmental Mesonet)', IEM.format(d=fecha.isoformat()), de_iem)):
        try:
            return leer(bajar(url)), nombre
        except (OSError, ValueError, KeyError) as e:
            print(f'aviso: METAR de {nombre} no disponible: {e}', file=sys.stderr)
    return [], None


def kmh(kt):
    return kt * 1.852


def hr(T, Td):
    """Humedad relativa (%) con Magnus, como app/validacion/validar_estaciones.py."""
    es = lambda x: 6.112 * np.exp(17.62 * x / (243.12 + x))
    return float(min(100.0, 100 * es(Td) / es(T)))


def elegir(obs, hora):
    """La observación más cercana a la hora en punto, a ±30 min; None si no hay."""
    cerca = [o for o in obs if abs(o[0] - hora) <= timedelta(minutes=30)]
    return min(cerca, key=lambda o: abs(o[0] - hora)) if cerca else None


def fecha_ayer(descargado):
    return (datetime.strptime(descargado, '%Y%m%d%H') - timedelta(hours=5)).date() - timedelta(days=1)


def horas_utc(fecha):
    return [datetime(fecha.year, fecha.month, fecha.day, h, tzinfo=timezone.utc) + timedelta(hours=5) for h in reglas.HORAS]


def documento(fecha, obs, t, M, G, z, fuente) -> dict:
    """M y G (n,4): modelo y GFS en la celda de SPHZ en las horas t ('AAAAMMDDHH' UTC); z = cota de la celda."""
    pos = {k: n for n, k in enumerate(t)}
    q = [pos[u.strftime('%Y%m%d%H')] for u in horas_utc(fecha)]
    cm, cg = reglas.clase(M[q], z), reglas.clase(G[q], z)   # cota de la celda, como grilla.json
    horas, n, am, ag = [], 0, 0, 0
    for h, u, m, g in zip(reglas.HORAS, horas_utc(fecha), cm.tolist(), cg.tolist()):
        o = elegir(obs, u)
        if o:
            _, T, Td, kt, d = o
            H = hr(T, Td)
            c = int(reglas.clase(np.array([H, T + 273.15, kt * 0.514444, 0.0]), float(ESTACION['alt'])))   # cota de la estación
            o = dict(T=round(T, 1), HR=round(H), v=round(kmh(kt)), d=d, clase=c)
            n += 1; am += (m == 0) == (c == 0); ag += (g == 0) == (c == 0)
        horas.append(dict(h=h, obs=o, modelo=m, gfs=g))
    return dict(version='1', fecha=fecha.isoformat(), estacion=ESTACION, horas=horas,
                resumen=dict(n=n, acierto_modelo=am, acierto_gfs=ag, criterio=CRITERIO),
                fuente=(f'METAR de SPHZ: {fuente}' if fuente else 'sin METAR: no respondieron aviationweather.gov ni el IEM')
                + '. Modelo y GFS (NOAA vía Open-Meteo): esta corrida.', nota=NOTA,
                generado_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))


def publicar(npz, destino, st=None) -> dict | None:
    """Escribe destino/ayer.json. Devuelve el documento, o None si la corrida no trae las horas de ayer."""
    if st is None:
        from pronosticar import cargar_static
        st = cargar_static()
    z = np.load(npz); t = z['times'].astype(str)
    fecha = fecha_ayer(str(z['descargado']))
    ruta = Path(destino) / 'ayer.json'
    faltan = [u.strftime('%Y%m%d%H') for u in horas_utc(fecha) if u.strftime('%Y%m%d%H') not in set(t)]
    if faltan:
        ruta.unlink(missing_ok=True)   # que no quede publicado uno de otro día
        print(f'aviso: la corrida no trae {len(faltan)} horas de ayer ({faltan[0]}…): no se publica ayer.json (¿past_hours?)', file=sys.stderr)
        return None
    i, j = reglas.pixel(ESTACION['lat'], ESTACION['lon'], st['wlat'], st['wlon'])
    obs, fuente = metar(fecha)
    doc = documento(fecha, obs, t, z['Y'][:, i, j].astype(np.float64), z['G'][:, i, j].astype(np.float64), float(st['dem'][i, j]), fuente)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    r = doc['resumen']
    print(f"ayer.json {doc['fecha']}: {r['n']} horas con METAR; acierto modelo {r['acierto_modelo']}, GFS {r['acierto_gfs']}")
    return doc


if __name__ == '__main__':
    publicar(sys.argv[1] if len(sys.argv) > 1 else reglas.SALIDAS / 'pronostico.npz',
             sys.argv[2] if len(sys.argv) > 2 else reglas.SALIDAS / 'api' / 'v1')
