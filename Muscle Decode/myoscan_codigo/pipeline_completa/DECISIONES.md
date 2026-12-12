# DECISIONES — Fase 0

Firmado: Opus (orquestador). Fecha: 2026-12-12. Cada entrada: decisión, razón, cómo se prueba, qué pasa si se equivoca.

Nota de orden: P2–P8 se firman antes de cerrar P1a porque M1–M4 no dependen del estándar. **M5 (grados) no empieza hasta que P1a y P1 estén firmados.**

---

## P1a — Estándar de grado de infiltración grasa
**Decisión: Perry et al., Ann Clin Transl Neurol 2023 (DOI 10.1002/acn3.51816), tabla 1 "Modified Mercuri score (MMS) description".** Es el estándar oficial del proyecto y no se mezcla con otras escalas.
Cita literal: 2 "Numerous discrete areas of T1 high signal with beginning confluence <30% of the volume"; 3 "Fat infiltration 30–60% of volume"; 4 "Fat infiltration >60% of the volume"; 5 "End stage, no residual muscle tissue"; 0 "Normal appearance"; 1 "Early fat infiltration, scattered areas of T1 high signal".
**Razón.** Rango 1 (2020 o después, internacional). Entre los tres candidatos de rango 1: Schlaeger 2021 (más citado, 22–35) puntúa sobre **Dixon** en **adultos**, así que no es aplicable a T1; ENMC 247 (2020) **no da porcentajes**; Perry 2023 sí los da, en **T1 de pierna** y en miopatías neuromusculares congénitas (incluye TPM3), de un centro pediátrico (GOSH/UCL). Entre los dos aplicables gana el de T1. La regla de "el más citado" no puede imponerse a la condición de que sea aplicable a T1. Los cortes 30/60 coinciden con los de casi todos los candidatos (Schlaeger, JCSM 2026, SERAM 2018, Ortega 2018).
**Lo que el estándar no da** (los fija Opus con la regla más conservadora que respeta el texto, anotado en `umbrales.json`): el porcentaje entre 0 y 1 (5 %) y el límite inferior del grado 2 (15 %, la mitad del tramo "<30%"). Los grados 4 y 5 se juntan en el 4 porque `arbol.py` solo admite 0–4.
**Verificación.** La cita la leyó el Haiku en el texto completo de PMC10351659. Opus no la ha vuelto a abrir. No se ha comprobado la edad de la población de Perry.
**Si se equivoca.** Los cortes 5 y 15 son los más frágiles. Afectan a qué músculo pasa de "conservado" (≤1) a "afectado" (≥2). La prueba de sensibilidad ±10 % lo mide. Alternativas descartadas: `estandares_descartados.md`.

## P1 — De porcentaje a grado
Umbrales en `umbrales.json`: < 5 → 0; 5–<15 → 1; 15–<30 → 2; 30–<60 → 3; ≥ 60 → 4. Además:
- **Métrica** que se compara con los umbrales: `pct_grasa_erosion` y, si falta (menos de 50 vóxeles tras erosionar), `pct_grasa`. **No** se suma la banda intermedia. Razón: el intermedio es una mezcla de proporción desconocida; sumarlo inventaría grasa. La erosión quita el borde, donde el volumen parcial infla el intermedio y la grasa. Prueba: unitaria sintética (bloque con un 10 % de grasa conocida da un grado conocido). Si es un error, se subestima la infiltración leve: la sensibilidad ±10 % y el criterio relativo lo ponen a la vista.
- **Evaluable** si `n_vox ≥ 200`, `n_cortes ≥ 2`, hay porcentaje y la región está aceptada (P3). Si no, `no_evaluable` con el motivo y no entra al árbol.
- **Dudoso** si el valor está a menos de un ±10 % relativo de cualquier umbral (`|v − u| < 0,10·u`) o si la serie es `dudosa` (P2). Un músculo dudoso entra al árbol con su grado (el más cercano, es decir, el que da la regla) y queda marcado.
- **Global `dudoso`** si los dudosos son más del 40 % de los evaluables+dudosos, o si la serie es `dudosa`. **`dudoso (sin datos suficientes)`** si no hay ningún músculo evaluable ni dudoso.
- **Criterio relativo**: para cada músculo, `diferencia_pp = valor − mediana(resto de músculos evaluables de la serie)`. Se informa; no cambia el grado.
- **Sensibilidad**: se recalcula el grado con todos los umbrales ×0,9 y ×1,1 (`grado_menos10`, `grado_mas10`). M7 vuelve a ejecutar el árbol con ambas variantes y compara el nivel 1.
- **Alternativa de un motor sin grados: descartada.** `arbol.py` ya acepta `null` por músculo (lógica de Kleene) y solo usa el corte ≥2 / ≤1, así que no hace falta.

## P2 — Fiabilidad de la serie (aviso, no bloqueo)
**Decisión.** Se calcula en dos pasos:
1. M2, antes de segmentar: cabecera (IR/TI/TIRM/STIR) e histograma sin máscara (`mediana(anillo subcutáneo) − mediana(interior del cuerpo) < 0,05` ⇒ grasa no brillante). Si hay grasa suprimida, `estado_previo = dudosa` y `secuencia = T1_TIRM`.
2. M4, con la segmentación: `separacion = ref_grasa − ref_musculo`. `fiable` si `separacion ≥ 0,15`, hay ≥ 6 músculos evaluables y `estado_previo = fiable`. `dudosa` si `0,05 ≤ separacion < 0,15`, hay menos de 6 evaluables, hay grasa suprimida o falta la región de pierna/muslo. `sin_datos` si `separacion < 0,05` (no se calculan porcentajes, como ya hace `tejidos.referencias_separables`) **y** no queda ningún músculo evaluable, o si no hay ningún músculo etiquetado.

**Razón.** Los cortes 0,05 y 0,15 son los que ya usa el proyecto (`tejidos.py` y `resumen_por_serie.csv`). Con TIRM los porcentajes por intensidad no tienen sentido y no se inventan.
**Prueba.** Test 4: las series poco fiables conocidas salen `dudosa` o `sin_datos`, nunca con error. `ryr1_448` sale `sin_datos`.
**Si se equivoca.** Una serie útil puede quedar marcada `dudosa`. El informe se emite igualmente con su motivo, así que no se pierde nada.

## P3 — Región incoherente
**Decisión.** Una región (`pelvis` 6, `muslo` 7, `pierna` 8, `tronco` 5) se acepta si tiene ≥ 2 músculos con `n_vox ≥ 200` cuyos cortes forman un bloque contiguo de ≥ 2 cortes. Los músculos de una región rechazada se miden en el CSV (`qc` con `region_rechazada`) pero no entran al árbol.
**Razón.** MuscleMap pone etiquetas de pierna en series de muslo. Unos pocos vóxeles sueltos no representan una región.
**Prueba.** Unitaria con un dseg sintético: región con un único músculo grande y otra con vóxeles dispersos → rechazadas. Sobre `tk2_muslo`, se informan las regiones rechazadas.
**Si se equivoca.** Se pierde algún músculo real en el borde de la cobertura. Es preferible a meter etiquetas falsas en el ranking.

## P4 — Lado L/R sin verificar
**Decisión.** Se usa la convención de MuscleMap (código ..1 = izquierda), se escribe tal cual en el CSV y el árbol usa el máximo de ambos lados (ya lo hace `arbol._Contexto.grado`). El informe **no afirma lateralidad** y lo dice. La prueba T3.3 (test 5) voltea el eje x del NIfTI y comprueba que la columna `lado` del CSV cambia.
**Si se equivoca.** No afecta al ranking (máximo de ambos lados). Solo los lados del CSV podrían estar invertidos, y eso ya se avisa.

## P5 — Signos no medibles
**Decisión.** Los 5 signos (`borde_sol_gemelos`, `target_RF`, `VL_periferico_centro_respetado`, `trefoil`, `AL_hipertrofia`) siempre son `null`. M7 lista los criterios de `criterios.json` cuya condición depende de un signo y que, por eso, quedan sin evaluar.
**Si se equivoca.** No aplica: no se inventa nada. Se pierde poder de discriminación (sobre todo en COL6) y se documenta.

## P6 — Cobertura de enfermedades
**Decisión.** Cada candidata lleva su fuente: `T2` (Tabla 2, Quijano-Roy 2012, revisada por pares), `TC` (resumen secundario del equipo) o `sin criterios` (TPM3). Se deduce de las `citas` de las reglas de `criterios.json` que mencionan a la candidata. El texto usa "concordancia con el patrón publicado" y nunca "probable".
**Prueba.** `grep` de "probable" y de probabilidades (`%` junto a un nombre de enfermedad) en los informes.

## P7 — Contrato de entrada
**Decisión.** La entrada es una carpeta con los `.dcm` de **una serie**. Si SimpleITK detecta más de un SeriesInstanceUID, sale con código `2` y escribe un informe que lo explica (no elige una serie por su cuenta). Combinar series de un estudio queda fuera de esta versión porque nadie lo ha pedido. `regiones_cubiertas` = regiones aceptadas en P3.

## P8 — Privacidad y entorno
**Decisión.** M1 lee de la cabecera **solo** `SeriesDescription`, `ScanningSequence`, `SequenceVariant`, `ScanOptions`, `InversionTime`, `RepetitionTime` y `EchoTime`. Ningún nombre, fecha, ID ni UID se escribe en las salidas. El NIfTI de SimpleITK no lleva cabecera DICOM. El paciente se identifica por `--alias`. No hay red: MuscleMap ya tiene los pesos. No se hace push a `evasanz-eng/bits`.
**Prueba.** Test 9: `grep` en todas las salidas de fechas (`\b(19|20)\d{6}\b`, `\d{4}-\d{2}-\d{2}` salvo la fecha de ejecución, que no se escribe), de nombres de las etiquetas DICOM (`PatientName`, `PatientID`, `StudyDate`, `0010,`) y de los UIDs (`1.2.840.`).
