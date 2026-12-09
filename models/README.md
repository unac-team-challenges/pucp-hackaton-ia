# models/

Pesos de la base de la mezcla final de TheTigers, la parte que corre el producto. Son los 10 primeros miembros de la v45
(envío final, LB público 0,51847, ver `train/bench/final_miembros.txt`) y forman por sí solos el envío 10 de Kaggle
(`tigers_p0_v10a_p14t09`, LB público 0,50622). Los pesos de las 19 redes que la v45 suma encima no están aquí: el notebook
`train/submission_notebook.ipynb` los regenera con `REUSA = 0`. Los de esta carpeta son las versiones P0 (`_todo`, entrenadas con todo el train hasta el 30-jun). Solo `state_dict`, sin estado
del optimizador; ninguno pasa de 100 MB.

| Archivo | Red | Arquitectura y receta (`train/bench/train_nn.py`) | MB | sha256 |
|---|---|---|---|---|
| `unet_nodoy_todo.pt` | unet_nodoy | U-Net, `--arch unet --nodoy` | 7,87 | `976eef7bcbc4d79d` |
| `unet_full_s0_todo.pt` | unet_full_s0 | U-Net, receta full (`--fine fis,ini --base mos --wmj 3`) | 7,89 | `beec85f74b01749c` |
| `st_full_s0_todo.pt` | st_full_s0 | Starter, receta full; las dos forman `st_full_e2` (promedio simple) | 0,62 | `886859ad3c5ccf94` |
| `st_full_s1_todo.pt` | st_full_s1 | Starter, receta full; las dos forman `st_full_e2` (promedio simple) | 0,62 | `60600aadfdfd68d3` |
| `fu_tau60_s0_todo.pt` | fu_tau60_s0 | Starter, receta full con `--tau 60` | 0,62 | `dfa6d79827cfef7f` |
| `fu_dil_s0_todo.pt` | fu_dil_s0 | Starter, receta full con `--dil` | 1,07 | `786870f61f676cb7` |
| `res_full_s0_todo.pt` | res_full_s0 | ResUNet, `--arch resunet --nodoy --drop 0,1 --wd 0,05 --fine fis,ini --base mos --wmj 3` | 8,22 | `8771165935607f8e` |

sha256 abreviado a 16 caracteres; los completos están en `SHA256SUMS`.

## Mezcla

`mezcla_v10a.npz` (se genera con `python train/bench/ext/ext_pesos.py v10a models/mezcla_v10a.npz ext_linc_gf3 ext_eof_ncl10`)
guarda:

- `pesos[h, v, m]`: peso F2 por hora UTC 3-horaria `h` (0, 3, …, 21), variable `v` (RH, T, U, V) y miembro `m`;
- `miembros` (11) y `p14_a` = [0,9; 1,15; 1; 1] (escala de la anomalía media semanal de RH y T).

## Parámetros de inferencia del producto (`inferencia_v10a.npz`, 8-dic)

`app/exportar_inferencia.py` guarda las estadísticas de normalización de las redes (`mu_x`, `sd_x`, `clim`, `anom_sd`),
la normalización de las tablas físicas y los coeficientes del MOS por píxel y hora (`beta_todo`, `beta_t60_todo`).
Con ellos, `app/pronosticar.py` reproduce las predicciones del test de Kaggle de los 7 miembros que viajan
(máx |dif| 0,0; 3e-5 en `fu_dil_s0`). Lo que sigue describe lo que faltaba antes de ese archivo.

## Lo que falta para predecir con un GFS nuevo

- Estadísticas de normalización de cada red (`mu_x`, `sd_x`, `CLIM`, `anom_sd`): `train_nn.py` las calcula al arrancar
  y no las guarda.
- Las tablas de entrada fina (`tab_fis`, `tab_ini`, `tab_mos`) para el GFS nuevo.
- Los 5 miembros estadísticos (`analog`, `eof`, `mos_h_t60`, `ext_linc_gf3`, `ext_eof_ncl10`):
  - hoy solo hay predicciones guardadas;
  - `analog` y la forma dual de `ext_linc_gf3` necesitan muestras del train al predecir, y eso es data oficial que no
    se puede redistribuir.
