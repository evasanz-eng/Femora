# AUDITORÍA — Fase 0 y módulos M1–M4

Firmado: Opus. Fecha: 2026-12-12.

## Fase 0 — APROBADA
- `DECISIONES.md`: P1a, P1 y P2–P8 firmados, cada uno con decisión, razón, prueba y consecuencia de un error.
- P1a: 14 candidatos. Los ≥ 8 pedidos se cumplen, con su rango y enlaces. Se elige Perry 2023 por ser de rango 1 y aplicable a T1 (motivo en DECISIONES). Opus no ha vuelto a abrir la cita.
- Incidencias de la búsqueda: Google Scholar bloquea a `obscura`, la página HTML de PubMed no carga y se usó la API de NCBI. No se encontró ninguna guía catalana o española con grados en porcentaje que sea reciente (solo la tesis de la UAB 2022, con corte del 50 %).

## M1 `m1_dicom.py` (Haiku) — APROBADO
- 4/4 tests. Forma y afín iguales al NIfTI de referencia. Detecta varias series y sale con código 2.
- Privacidad: lee solo 7 etiquetas técnicas y el NIfTI no lleva cabecera DICOM.
- Observación: TR, TE y TI vienen como `0` en la cabecera y salen `0.0`. M2 no los usa para decidir (el IR de la DMD se detecta por `scanning_sequence = SE\IR`). Sin cambios.
- Sin test: carpeta con 0 series y error de conversión.

## M2 `m2_triaje.py` (Haiku) — APROBADO
- 11/11 tests. El histograma solo detecta las dos DMD TIRM (−0,005 y −0,212). También marca `ryr1_448-2` (−0,145) y `ttn` (0,017), que ya eran series poco fiables conocidas. Saldrán `dudosa` con el motivo "discrepancia cabecera/histograma". Es lo que pide la prueba 4.

## M3 `m3_segmentacion.py` (Sonnet) — APROBADO
- 7/7 tests. `mm_segment` real sobre sma_blocs: 90,3 s, y el dseg es idéntico (fracción 1,0) al ya existente, así que MuscleMap es determinista en CPU (base de la prueba 8).
- P3: en sma_blocs se rechaza `tronco`. En `tk2_muslo` se **acepta** `pierna`, porque hay ≥ 2 músculos de pierna con ≥ 200 vóxeles contiguos. La regla de P3 no basta para quitar todas las etiquetas cruzadas de MuscleMap. Se deja así porque la regla es la firmada, y se anota como limitación.
- Overlay revisado por Opus en sma_blocs: la máscara cae sobre el músculo en los 3 cortes.
- Aviso de pytest por la marca `lento` sin registrar (cosmético).

## M4 `m4_porcentajes.py` (Sonnet) — APROBADO
- 7/7 tests. Regresión byte a byte con `porcentajes_tejido_por_musculo.csv` en sma_blocs (42 filas) y tk2_muslo (50).
- DMD TIRM: `sin_datos` sin porcentajes inventados (separación −0,08). ryr1_448: `sin_datos`, "ningún músculo etiquetado".

## Integración M1→M4 (Opus, sma_blocs desde DICOM)
Orden: triaje `fiable` (anillo 0,26) → regiones aceptadas pelvis y muslo → `serie_qc` `fiable`, separación 0,399, 40 músculos evaluables. Correcto.
