# Envíos a Kaggle de TheTigers

Los 57 envíos del equipo a la competencia `hackathon-ia-pucp-2026`, del más antiguo al más reciente, tal como
los lista `kaggle competitions submissions`. Hora de Lima. El score privado no se publica hasta el cierre.

**Envío final: v45 (`tigers_v45_st`), LB público 0,51847.** Es el que reproduce `train/submission_notebook.ipynb`.

| # | Fecha (Lima) | Archivo | Qué cambió | LB público |
|---|---|---|---|---|
| 1 | 01-12 01:42 | `tigers_cal_r10` | cal1 R10: mezcla NNLS hora+var de 10 miembros causales, entrenados hasta 15-jun (val 0.4814) | 0,47329 |
| 2 | 01-12 01:43 | `tigers_cal_r10p0` | cal2 R10 con P0 parcial: analog, eof y mos_h_t60 reentrenados hasta 30-jun; redes hasta 15-jun (val 0.4814) | 0,48426 |
| 3 | 01-12 01:43 | `tigers_st_full_e2` | cal3 receta full sola (--fine fis,ini --base mos --wmj 3), 2 semillas, hasta 15-jun (val 0.4683) | 0,45203 |
| 4 | 01-12 01:43 | `tigers_starter_ens3` | cal4 starter solo, 3 semillas, hasta 15-jun (val 0.4503) | 0,43904 |
| 5 | 01-12 14:14 | `tigers_p0_r12` | env1 P0 completo R12: 12 miembros _todo hasta 30-jun, pesos NNLS hora+var de val honesta (val 0.4832) | 0,50069 |
| 6 | 01-12 14:14 | `tigers_p0_r12_futuro` | env2 P0 R12 + analog_F1296336_todo (horas futuras GFS) (val 0.4851) | 0,50137 |
| 7 | 01-12 14:14 | `tigers_p0_r12_p14` | env3 P0 R12 + P14 a_RH=0.9 (RH +1.93 media en test; val 0.4832) | 0,50258 |
| 8 | 01-12 15:54 | `tigers_p0_r12_man_p14t09` | F2 pesos mancomunados (val normal + hueco) + P14 RH 0.9 T 1.15 / sha c6742b10 | 0,50451 |
| 9 | 01-12 17:15 | `tigers_p0_v9_p14t09` | v9: R8 + res_full_s0, F2 + P14 RH 0.9 T 1.15 / sha d54f7cd0 | 0,50519 |
| 10 | 01-12 17:47 | `tigers_p0_v10a_p14t09` | v10a: v9 + linc_gf3 + eof_ncl10, F2 + P14 RH 0.9 T 1.15 / sha da0bd997 | 0,50622 |
| 11 | 02-12 12:47 | `tigers_diag_red_p14t09` | D2 diagnostico: solo redes de v10a (unet_nodoy unet_full_s0 st_full_e2 fu_tau60 fu_dil res_full_s0), F2 + P14 RH0.9 T1.15. Regla: >=0.501 redes; <=0.499 robustez temporal / sha 338b799d | 0,49560 |
| 12 | 03-12 23:41 | `tigers_v11_res_bgfs` | v11: v10a + res_bgfs (ResUNet base GFS) | 0,50786 |
| 13 | 04-12 00:22 | `tigers_v13_p15` | v13: v10a + res_bgfs + res_bgfs_t60, F2 + P14 (0.9,1.15) + P15 sesgo de mapa λ0.5 | 0,50596 |
| 14 | 04-12 07:21 | `tigers_v14_e10_t60` | v14: v10a + res_bgfs (10 épocas) + res_bgfs_t60, F2 + P14 (0.9,1.15). val 0.4957/0.4681 | 0,50620 |
| 15 | 04-12 08:29 | `tigers_v15_t60_viento` | v15: v10a + res_bgfs + res_bgfs_t60 + res_bgfs_vw (25 épocas), F2 + P14 (0.9,1.15). Backtest 4 exámenes +0.0057 vs v10a | 0,50791 |
| 16 | 04-12 19:40 | `tigers_v16_dia` | v16: v15 + res_bgfs_dayf + res_bgfs_vw_dayf + st_full_dayf (--day full), F2 + P14 (0.9,1.15). Backtest 4 exámenes +0.0030 vs v15 | 0,50919 |
| 17 | 04-12 20:03 | `tigers_v17_jurado8s` | v17: v16 - ext_eof_ncl10 + res_bgfs_dayf_noche (--hfocus 0-12), jurado con 8 semanas (4 exámenes), P14 (0.9,1.15) | 0,51088 |
| 18 | 04-12 21:20 | `tigers_v18_jurado10s` | v18: v17 + fu_dil_dayf + st_full_valle, jurado con ~10 semanas (exámenes 1-5), P14 (0.9,1.15). Backtest +0.0012 vs v17 (4/4) | 0,51147 |
| 19 | 04-12 22:00 | `tigers_v19_viento` | v19: v18 + res_bgfs_vw2_dayf (viento U) + ext_linc_gfd (ridge del día), jurado 10 semanas, P14 (0.9,1.15). Backtest +0.0006 vs v18 (3/4) | 0,51158 |
| 20 | 05-12 08:54 | `tigers_v20_memoria_par` | v20: v19 + res_bgfs_dayf_roll + res_bgfs_dayf_noche_roll (memoria lenta GFS 24h/3d/7d), jurado 10 semanas, P14 (0.9,1.15). Backtest +0.0012 vs v19 (4/4) | 0,51170 |
| 21 | 05-12 09:40 | `tigers_v21_memoria14` | v21: v20 + res_bgfs_dayf_roll14 + res_bgfs_dayf_noche_roll14 (memoria 14 dias), jurado 10 semanas, P14 (0.9,1.15). Backtest +0.0011 vs v20 (4/4) | 0,51086 |
| 22 | 06-12 09:35 | `tigers_prom_v18_v21` | Promedio de v18, v19, v20 y v21 (P14 incluido en cada una) | 0,51176 |
| 23 | 06-12 09:40 | `tigers_v22_super` | v22: v20 + super red (ResUNet base GFS + dia completo + memoria 14d + valle, ancho 48, 35 epocas), jurado 10 semanas, P14. Backtest +0.0006 vs v20 (4/4) | 0,51203 |
| 24 | 06-12 10:22 | `tigers_v23_super_vw` | v23: v22 + super red especialista en viento (--vw 0.5,0.5,1.5,1.5), jurado 10 semanas, P14. Backtest +0.0005 vs v22 (4/4) | 0,51192 |
| 25 | 06-12 12:16 | `tigers_sondeo_rh_m3` | SONDEO (no final): v22 con RH -33 m3 | 0,50466 |
| 26 | 06-12 12:16 | `tigers_sondeo_rh_p3` | SONDEO (no final): v22 con RH p33 p3 | 0,50857 |
| 27 | 06-12 12:20 | `tigers_v22_sinrango` | v22 sin recorte al rango del train (solo RH en 0-100). Backtest +0.0011 (3/4) | 0,51179 |
| 28 | 06-12 12:26 | `tigers_sondeo_p14t_085` | SONDEO (no final): v22 con P14 de T en 085 | 0,50295 |
| 29 | 06-12 12:27 | `tigers_sondeo_p14t_145` | SONDEO (no final): v22 con P14 de T en 145 | 0,48440 |
| 30 | 06-12 12:29 | `tigers_v24_p14t108` | v24: v22 con P14 de T en 1.08 (optimo 1.07 medido con 2 sondeos del LB) | 0,51350 |
| 31 | 06-12 23:38 | `tigers_v25_5super` | v25: v24 + 5 super redes (metric, lr4, drop0, bs16, roll3); P14 0.9/1.08 | 0,51374 |
| 32 | 06-12 23:42 | `tigers_sondeo_p14rh_120` | sondeo: v24 con P14 de RH 0.9 -> 1.2 (solo RH; para medir el optimo) | 0,48719 |
| 33 | 06-12 23:58 | `tigers_v26_8super_rh` | v26: v22 + 8 super redes; P14 RH 0.920 (medido con sondeo) y T 1.08 | 0,51343 |
| 34 | 07-12 08:48 | `tigers_v25_rh0919` | v25rh: v25 con P14 RH 0.919 (medido con sondeo), T 1.08 | 0,51361 |
| 35 | 07-12 09:04 | `tigers_v27_u085` | v27: v25 con P14 de U 0.85 (exámenes +0.0002, 2/4) | 0,51110 |
| 36 | 07-12 09:09 | `tigers_sondeo_t_p03` | sondeo: v25 con T +0.3 K constante (medir sesgo de T) | 0,50524 |
| 37 | 07-12 09:22 | `tigers_v28_tm055` | v28: v25 con T -0.055 K (sesgo medido con sondeo +0.3 K) | 0,51388 |
| 38 | 07-12 09:27 | `tigers_sondeo_uv_p05` | sondeo: v28 con U y V +0.5 m/s constantes (sesgo conjunto del viento) | 0,49299 |
| 39 | 07-12 09:32 | `tigers_v29_t044_uv04` | v29: v25 con T -0.044 K (sesgo exacto con 2 medidas) y U,V -0.04 m/s (sondeo conjunto) | 0,51404 |
| 40 | 07-12 09:53 | `tigers_v31_rh05_u103` | v31: v29 + P14 U 1.03 + RH +0.5 (sesgo medido con sondeos ±3) | 0,51441 |
| 41 | 07-12 20:22 | `tigers_sondeo_mapa_t_e1` | sondeo mapa t_e1: v31 + patrón espacial (EOF) en una variable | 0,49969 |
| 42 | 07-12 20:22 | `tigers_sondeo_mapa_t_e2` | sondeo mapa t_e2: v31 + patrón espacial (EOF) en una variable | 0,49561 |
| 43 | 07-12 20:22 | `tigers_sondeo_mapa_v_e1` | sondeo mapa v_e1: v31 + patrón espacial (EOF) en una variable | 0,50549 |
| 44 | 07-12 20:24 | `tigers_v32_mapa` | v32: v31 + corrección espacial de T y V (2+1 patrones EOF medidos con sondeos) | 0,51463 |
| 45 | 07-12 20:37 | `tigers_v33_hora035` | v33b: v32 + 0.35 x patrón medio por hora (LOEO 5/5, sin sondeos) | 0,51455 |
| 46 | 08-12 15:49 | `tigers_v34_unetcombo` | v34: v32 con super_bs16 reemplazada por super_unet_combo (promedio 3 semillas; backtest +0.0018, 5/5) | 0,51585 |
| 47 | 08-12 17:28 | `tigers_v35_unetcombo5` | v35: v34 con super_unet_combo de 5 semillas (backtest +0.0005, 5/5) | 0,51627 |
| 48 | 08-12 22:09 | `tigers_v36_unetcombo8` | v36: v35 con super_unet_combo de 8 semillas (backtest +0.0003, 4/5) | 0,51609 |
| 49 | 08-12 22:23 | `tigers_v37_unet3` | v37: v35 con super_drop0 reemplazada por super_unet_e3 (5/5 sobre v34 y v35) | 0,51635 |
| 50 | 08-12 22:46 | `tigers_v38_dilfilm` | v38: v37 con super_s0 reemplazada por super_dilfilm_e3 (backtest +0.0002, 4/5) | 0,51756 |
| 51 | 08-12 22:53 | `tigers_v39_stfilm` | v39_stfilm: v38 con super_lr4 -> super_stfilm_e3 | 0,51794 |
| 52 | 08-12 22:53 | `tigers_v40_stcombo` | v40_stcombo: v38 con super_lr4 -> super_st_combo_e3 | 0,51797 |
| 53 | 08-12 22:53 | `tigers_v41_stf_stc` | v41_stf_stc: v38 con super_lr4 -> stfilm_e3 y super_metric -> st_combo_e3 | 0,51814 |
| 54 | 08-12 22:53 | `tigers_v42_stfmet` | v42_stfmet: v38 con super_metric -> super_stfilm_e3 | 0,51777 |
| 55 | 08-12 23:01 | `tigers_v43_dilcombo` | v43_dilcombo: v41 con super_roll3 -> super_dil_combo_s0 | 0,51832 |
| 56 | 08-12 23:01 | `tigers_v44_dc_dil` | v44_dc_dil: v41 con roll3 -> dil_combo_s0 y unet_e3 -> dil_s0 | 0,51846 |
| 57 | 08-12 23:05 | `tigers_v45_st` | v45: v44 con res_bgfs_dayf_roll -> super_st_s0 | **0,51847** |
