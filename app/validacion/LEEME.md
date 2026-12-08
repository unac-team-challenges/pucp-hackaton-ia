# Validación con estaciones reales

`resultado_estaciones.json` es la fuente de `api/v1/validacion.json` (lo arma `app/api.py`).

Periodo B (jul-2024 a mar-2025, fuera del entrenamiento, horas 7–16 de Lima), acierto de la clase de fumigación:

| Estación | Modelo | GFS crudo |
|---|---|---|
| Anta (SPHZ, NOAA ISD) | 71,6 % | 47,6 % |
| Pachacoto (SENAMHI) | 67,0 % | 53,6 % |
| Saucepampa (SENAMHI) | 64,8 % | 57,0 % |
| Recuay (SENAMHI) | 61,0 % | 47,8 % |
| Chavín (SENAMHI) | 59,7 % | 52,2 % |
| **Todas (13 216 h)** | **64,6 %** | **51,8 %** |

Rehacer (los CSV del SENAMHI no se suben: vienen «sin control de calidad» y se bajan a mano del portal de datos históricos):

```bash
RANGO=2024-07-01,2025-03-31 python app/validacion/bajar_gfs_historico.py /ruta/gfs_hist
BENCH_DATA=data BENCH_OUT=/ruta/out PYTHONPATH=train/bench \
  python app/validacion/validar_estaciones.py /ruta/gfs_hist /ruta/isd_sphz.csv /ruta/senamhi /ruta/cache.npz app/validacion/resultado_estaciones.json
```

En la interfaz: «comparado con 5 estaciones…»; nunca «validado con estaciones» ni «más preciso que SENAMHI».
