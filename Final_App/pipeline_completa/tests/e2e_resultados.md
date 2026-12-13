# Resultados extremo a extremo

Ejecución de `pipeline_completa/tests/e2e.py`: todas las series con DICOM, con `--dseg` (segmentación de MuscleMap ya existente). Salidas en la carpeta temporal de la sesión. Códigos: 0 ok, 10 dudoso, 20 dudoso (sin datos suficientes), 1 error inesperado, 2 entrada no válida.

| alias | código | estado_global | estado de la serie | nº músculos evaluables | conclusión del árbol | nivel 1 | tiempo total (s) | error literal |
|---|---|---|---|---|---|---|---|---|
| col6__MR_t1_tse_ax_2_blocs-2 | 10 | dudoso | dudosa | 14 | ranking | SEPN1 | 3.5 | - |
| col6__MR_t1_tse_ax_2_blocs-3 | 0 | ok | fiable | 9 | ranking | RYR1, SMA | 3.7 | - |
| col6__MR_t1_tse_ax_2_blocs-4 | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.4 | - |
| dmd__MR_AXIAL_T1_TIRM_CAMES | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 2.1 | - |
| dmd__MR_AXIAL_T1_TIRM_PEUS | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 2.2 | - |
| lama2__MR_TRAT1_TSE | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.9 | - |
| lama2__MR_TRAT1_TSE-3 | 10 | dudoso | dudosa | 40 | ranking | DNM2 | 4.3 | - |
| lmna__MR_t1_tse_TRA_448 | 10 | dudoso | dudosa | 5 | no concluyente | - | 3.1 | - |
| lmna_448-2 | 0 | ok | fiable | 26 | ranking | LMNA | 5.1 | - |
| lmna__MR_t1_tse_TRA_448-4 | 10 | dudoso | dudosa | 38 | ranking | SMA | 5.0 | - |
| ryr1__MR_t1_tse_TRA_448 | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.4 | - |
| ryr1__MR_t1_tse_TRA_448-2 | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.6 | - |
| sma_blocs | 0 | ok | fiable | 40 | no concluyente | - | 4.5 | - |
| sma__MR_t1_tse_ax_2_blocs-2 | 0 | ok | fiable | 22 | no concluyente | - | 4.1 | - |
| tk2_muslo | 0 | ok | fiable | 31 | ranking | COL6 | 3.9 | - |
| tk2_tibia | 0 | ok | fiable | 9 | no concluyente | - | 3.1 | - |
| tk2__MR_TRAT1_TSE_tibia-2 | 10 | dudoso | dudosa | 13 | ranking | DNM2 | 2.8 | - |
| tk2__MR_TRAT1_TSE_toraxabd | 0 | ok | fiable | 25 | ranking | COL6, SEPN1 | 4.1 | - |
| tpm3__MR_t1_tse_TRA_448-2 | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.7 | - |
| ttn__MR_t1_tse_ax_2_blocs | 20 | dudoso (sin datos suficientes) | sin_datos | 0 | no concluyente | - | 3.6 | - |
