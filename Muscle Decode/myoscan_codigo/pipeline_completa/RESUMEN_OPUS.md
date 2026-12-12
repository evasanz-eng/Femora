# Resumen final (Opus)

## Qué se ha construido
`pipeline_completa/`: una orden lleva de una carpeta DICOM a `informe.md`, `informe.json` y `porcentajes.csv`:
```
~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py "<carpeta_dicom>" --alias <alias> --salida <carpeta>
```
Hay 9 módulos con contratos en `contratos/` y 73 tests. Ejemplos en `ejemplos/sma_blocs` (MuscleMap real) y `ejemplos/dmd_tirm_cames`.

## Qué se cambió respecto a lo que ya existía
- **Nada se reescribió.** Se importan `tejidos.py`, `porcentajes_tejido.py` (columnas), `musclemap_utils.py`, `dicom_to_nifti.py` y `arbol.py` tal cual. M4 reproduce `procesa_serie` byte a byte.
- **Nuevo:**
  - Triaje previo de la serie (cabecera y anillo subcutáneo).
  - Regla de región coherente (P3) y mapeo de código de MuscleMap a sigla del árbol.
  - Estado de la serie: fiable, dudosa o sin datos.
  - Conversión de porcentaje a grado con el estándar **Perry 2023**, con estado dudoso y sensibilidad ±10 %.
  - Fuente de cada candidata (T2 si tiene fila en la Tabla 2, TC si no).
  - Informe con avisos.
  - CLI con códigos 0 / 10 / 20 / 2 / 1.

## Qué falló durante el trabajo
- M7: dos vueltas para la fuente por candidata. Las citas de `criterios.json` son por regla y no permiten saber la fuente de cada enfermedad. Se resolvió con la fila de la Tabla 2 (y el alias SMA → SMN1).
- La búsqueda P1a no pudo usar Google Scholar (bloqueado). No hay ninguna guía catalana o española reciente con grados en porcentaje.
- Ningún fallo en la ejecución de extremo a extremo (20 de 20 series sin error).

## Resultado sobre los datos (no es validación)
20 series: 7 `ok`, 5 `dudoso` y 8 `dudoso (sin datos suficientes)`. Entre estas últimas están las 2 de DMD (TIRM), `tpm3` y `ttn`. En `sma_blocs`, la serie más fiable, **ningún músculo llega a grado 2**, así que el árbol da "no concluyente". Con umbrales −10 %, el nivel 1 pasa a SEPN1. No se informa de top-1 ni top-3.

## Qué no se ha validado
- No hay segmentación ni grados manuales de referencia.
- Son 9 pacientes, uno por enfermedad.
- MuscleMap no está validado en niños.
- Los cortes 30/60 de Perry son literales; los cortes 5/15 los fijó Opus. Nada está calibrado con datos propios.
- El lado L/R solo está verificado contra la cabecera DICOM, no contra la anatomía.
- Los 5 signos no se miden.
- P3 no elimina todas las etiquetas cruzadas.

## Qué haría falta para validarlo
1. Grados Mercuri/Perry leídos a ciegas por un radiólogo en las series fiables, por músculo y lado. Con eso se calibran los cortes 5/15 y se mide el acuerdo, con kappa ponderado.
2. Unas pocas segmentaciones manuales (2–3 series), para medir el Dice de MuscleMap en niños.
3. Más pacientes por enfermedad para poder medir el ranking.
4. Una secuencia Dixon o T2/STIR, para medir agua y grasa de verdad en lugar de bandas T1.
5. Comprobar la lateralidad con una serie que tenga un marcador o una asimetría conocida.
