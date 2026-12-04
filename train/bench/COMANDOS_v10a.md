# Cómo regenerar la v10 A (envío 10, LB público 0,50622): comandos y comprobación

Comandos con que se generaron las 3 versiones (normal, `_g0601`, `_todo`) de cada miembro, y comprobación de punta a punta
hecha el 3-dic-2026. Las predicciones ya generadas (`out/`, ~1 GB) no van en git: están en el paquete
`paquete_out_v10a.tar` del Drive del equipo (carpeta `11_Paquete_out_v10a`, con su `LEEME.md` y `SHA256SUMS`).
Se descomprime dentro de `train/bench/`:

```bash
cd train/bench && tar -xf /ruta/paquete_out_v10a.tar && sha256sum -c SHA256SUMS
```

## Comprobación hecha con este mismo paquete (3-dic, todas pasaron)

Código: copia limpia de la rama `josue/modelo-v10a` (commit `496575c`). Datos: solo el paquete `out/` y la data oficial.
Variables: `BENCH_DATA=<data oficial>`, `BENCH_OUT=<train/bench/out>`, `BENCH_SUBMITS=<carpeta de salida>`.

| Paso | Comando | Resultado |
|---|---|---|
| 1 | `python ext/ext_pesos.py v10a mezcla.npz ext_linc_gf3 ext_eof_ncl10` | autocontrol 0.0; `mezcla.npz` **idéntico byte a byte** a `models/mezcla_v10a.npz` (sha256 `16ec975b…`) |
| 2 | aplicar `models/mezcla_v10a.npz` a los `_todo` (`Banco(miembros, test=True)`, suma ponderada por hora y variable) | igual a `out/p0_v10a.npz` del paquete, máx \|dif\| 0.0 |
| 3 | `python post_p14.py p0_v10a p0_v10a_p14t09 0.9 1.15` | igual a `out/p0_v10a_p14t09.npz`, máx \|dif\| 0.0 |
| 4 | `python envio.py p0_v10a_p14t09 tigers_p0_v10a_p14t09` | CSV **idéntico** al del envío 10: sha256 del CSV `81e9da24a7dc7cecc9f46764fe3146196675ae4168c4ba0cae3a114f2a6f66d6` |
| 5 | `Banco(V10A)` + `f2` + `p14` (como `ext/diag_redes.py`) | val sin hueco **0.4945**, con hueco **0.4613** |

- El zip del envío **no** tiene el mismo sha256 que el subido (`da0bd997…`) porque guarda la fecha del CSV.
  Para comparar, usar el sha256 del CSV: `unzip -p <zip> | sha256sum`.
- Para que el paso 4 funcione hace falta el arreglo de `envio.py` del commit `496575c`: antes usaba `os` sin
  importarlo y fallaba con `NameError`.
- `ext/ext_arma.py` **no** corre solo con este paquete: al importarse, `ext_arma_v9.py` ejecuta los autocontroles de
  R12 y de la v9, que piden `p0_r12_man.npz`, `p0_v9.npz` y 4 miembros más (`st_mos_s0`, `st_mos_s1`, `st_fis_s0`,
  `starter_ens3`, cada uno ×3; unos 400 MB). Para la v10 A basta con los pasos 1 a 4. Si se quieren esos
  autocontroles, se pasan aparte.

## Comandos con que se generaron (pregunta 1)

Todo desde `train/bench/`, con `NTHREADS=3 OMP_NUM_THREADS=3` en las redes y 1 hilo en los estadísticos.
Patrón de las 3 versiones de una red:

- normal: sin variables extra (entrena hasta el 15-jun);
- `_g0601`: `TRN_END=2024060100 TABSUF=_g0601` (entrena hasta el 31-may; el nombre recibe `_g0601` solo);
- `_todo`: `TABSUF=_todo` y `--todo` (entrena hasta el 30-jun).

```bash
# Tablas base
python tab_gfs.py                                   # tab_gfs_{tr,te}
python tablas.py                                    # tab_fis, tab_mos, tab_ini
TAU=60 python tablas.py                             # tab_mos_t60, tab_ini_t60
TAU=60 TODO=1 python tablas.py                      # ..._t60_todo
TAU=60 TRN_END=2024060100 python tablas.py          # ..._t60_g0601

# res_full_s0 (los 3 con los mismos argumentos)
A="--arch resunet --nodoy --drop 0.1 --wd 0.05 --fine fis,ini --base mos --wmj 3"
python train_nn.py --name res_full_s0 $A
TRN_END=2024060100 TABSUF=_g0601 python train_nn.py --name res_full_s0_g0601 $A
TABSUF=_todo python train_nn.py --name res_full_s0_todo --todo $A

# fu_tau60_s0: OJO, sin --wmj 3 (queda en 1, a diferencia de las demás redes "full")
B="--fine fis,ini --base mos --tau 60"
python train_nn.py --name fu_tau60_s0 $B
TRN_END=2024060100 TABSUF=_g0601 python train_nn.py --name fu_tau60_s0_g0601 $B
TABSUF=_todo python train_nn.py --name fu_tau60_s0_todo --todo $B

# mos_h_t60: normal y _todo salen de tab_mos_t60*; solo _g0601 se guarda como archivo
TRN_END=2024060100 python maestro.py mos_h_t60_g0601_npz mos_h_t60_g0601

# ext_eof_ncl10: analog OOF -> base apilada stk (la M de NCL) -> EOF con objetivo (1+λ)·Y − λ·M
FIN=2024-06-16 PYTHONPATH=. python ext/ext_analog_oof.py    # escribe en "out/" literal: correr desde train/bench
FIN=2024-06-01 PYTHONPATH=. python ext/ext_analog_oof.py
python ext/ext_stk_tabs.py                                   # hace normal y _g0601 en una corrida
cd ext
NCL_LAMBDA=1.0 python ext_f_eof.py --model eof --name ext_eof_ncl10
NCL_LAMBDA=1.0 TRN_END=2024060100 python ext_f_eof.py --model eof --name ext_eof_ncl10
TODO=1 NCL_LAMBDA=1.0 python ext_f_eof.py --model eof --name ext_eof_ncl10
# --hp y --lags: por defecto (80,20,0.1 y 3,6), los mismos de eof. "ncl10" = λ 1,0 ("ncl05" era 0,5)

# ext_linc_gf3 (desde ext/)
python ext_f_linc.py gf3                 # normal y _g0601; necesita ya creados los .npz de los 9 miembros de v9
TODO=0 python ext_f_linc_todo.py gf3     # control: reproduce la val de ext_linc_gf3.npz (|dif| máx 5e-4)
TODO=1 python ext_f_linc_todo.py gf3     # _todo

# Mezcla, P14 y envío (ext_arma.py pide además los miembros de R12: ver «Comprobación»)
python ext/ext_arma.py v10a ext_linc_gf3 ext_eof_ncl10
python ext/ext_pesos.py v10a ../../models/mezcla_v10a.npz ext_linc_gf3 ext_eof_ncl10
python post_p14.py p0_v10a p0_v10a_p14t09 0.9 1.15
python envio.py p0_v10a_p14t09 tigers_p0_v10a_p14t09
```

Notas:

- `ext_analog_oof_lags.py` **no** entra en la v10 A: es de las variantes `analog_F*`, cerradas.
- Fuentes de los comandos: `run_lote4.sh`, `run_lote7.sh`, `run_lote9.sh`, `despues_lote9.sh` (orquestación local,
  no subidos al repo), `results.jsonl` (argumentos de cada red) y el registro de las sesiones del 1-dic.
- Sin registro directo: `res_full_s0_g0601` y `res_full_s0_todo` los lanzó la cola. Sus argumentos están en
  `results.jsonl` y coinciden; las variables `TRN_END`/`TABSUF` no se guardan ahí (se asume el patrón de arriba;
  `train_nn.py` exige `TABSUF=_g…` cuando hay `TRN_END`).
- `ext_f_eof.py` y `ext_f_linc.py` se editaron después de generar estos `.npz` (se agregaron opciones apagadas por
  defecto: `BASE_LINC`, variantes de `linc`). No se volvieron a correr para confirmar que dan lo mismo.
- Los miembros `unet_nodoy`, `unet_full_s0`, `st_full_e2`, `fu_dil_s0`, `analog` y `eof` siguen las recetas de
  `train/bench/README.md` y `models/README.md`.
