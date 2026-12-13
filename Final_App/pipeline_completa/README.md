# pipeline_completa — DICOM de RM muscular a informe

Prototipo para el reto MuscleDecode (Vall d'Hebron). Dada una serie DICOM de RM T1 de pierna, segmenta los músculos con MuscleMap, mide la fracción de tejido graso por músculo, asigna un grado de infiltración según Perry et al. 2023, aplica un árbol de decisión sobre los patrones publicados y escribe un informe con avisos. Es una herramienta de apoyo en investigación: no es un diagnóstico.

Diseño y decisiones: `ARQUITECTURA.md`, `DECISIONES.md`. Auditorías por fase: `AUDITORIA_fase0_M1-M4.md`, `AUDITORIA_M5-M7.md`.

## Ejecución

Intérpretes (rutas fijas del entorno):

```bash
# 1. Pipeline completa sobre una carpeta DICOM (una serie)
~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py \
    "<carpeta_dicom>" --alias <alias> --salida <carpeta_salida> [--dseg <dseg_existente>]

# 2. Pruebas unitarias y de sistema (rápidas)
~/miniconda3/envs/muscledecode/bin/python -I -m pytest pipeline_completa/tests -q -m "not lento"

# 3. Todas las pruebas, incluida la que ejecuta MuscleMap real (~90 s por serie)
~/miniconda3/envs/muscledecode/bin/python -I -m pytest pipeline_completa/tests -q

# 4. Extremo a extremo sobre todas las series con DICOM (escribe tests/e2e_resultados.md)
~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/tests/e2e.py
```

Dentro de la CLI, M1 llama a `~/miniconda3/envs/totalseg/bin/python -I` (SimpleITK) y M3 a `~/miniconda3/envs/MuscleMap/bin/mm_segment` (CPU). Sin `--dseg`, M3 ejecuta MuscleMap (~70–90 s). Con `--dseg` reutiliza una segmentación ya hecha; el informe dice si se reutilizó. Ejemplo:

```bash
~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py \
    "Dataset/casos/sma/MR t1_tse_ax 2 blocs" --alias sma_blocs --salida /tmp/sma_blocs
```

El alias solo admite letras, números, `_` y `-`. Es el nombre con el que aparece el paciente; nunca se escriben nombres ni fechas del paciente.

## Códigos de salida

| código | significado |
|---|---|
| 0 | ok |
| 10 | dudoso: hay resultado, pero con avisos (serie poco fiable o músculos dudosos). El motivo está en el recuadro del informe |
| 20 | dudoso (sin datos suficientes): ningún músculo evaluable; el informe lista qué falta |
| 2 | entrada no válida (alias mal formado, carpeta inexistente, más de una serie en la carpeta). Escribe `informe.md` con el motivo |
| 1 | fallo inesperado. Escribe `informe.md` e `informe.json` con `estado_global = "dudoso (error)"` y el error literal |

## Ficheros de salida (carpeta `--salida`)

| fichero | contenido |
|---|---|
| `informe.md`, `informe.json` | informe con el aviso obligatorio, calidad de la serie, porcentajes, grados, sensibilidad, ranking, limitaciones |
| `porcentajes.csv` | 22 columnas por músculo (`codigo_musclemap`, `lado`, `pct_grasa_erosion`, ...) |
| `serie_qc.json` | referencias músculo/grasa, separación, estado de la serie, nº de músculos evaluables |
| `triaje.json` | secuencia (T1_TSE o T1_TIRM), grasa suprimida y los indicios que lo dicen |
| `musculos_validos.json` | músculos con etiqueta, lado, región, nº de vóxeles y cortes, validez y motivo |
| `grados.json` | grado provisional por músculo, estado, relativo al resto y sensibilidad ±10 % |
| `entrada_arbol.json`, `ranking.json` | entrada del árbol y su salida (nivel 1, fuentes T2/TC, explicación) |
| `meta.json`, `t1.nii.gz`, `dseg.nii.gz`, `overlay.png` | metadatos técnicos, volumen T1, segmentación (misma rejilla que T1) y figura de control de la máscara en 3 cortes |

`t1.nii.gz` es imagen del paciente: no se publica. En `_mm_in/` y `_mm_out/` (solo sin `--dseg`) quedan la entrada y el log de MuscleMap; se pueden borrar.

## Módulos y qué reutilizan

| módulo | función | reutiliza |
|---|---|---|
| `m1_dicom.py` | DICOM → `t1.nii.gz`, `meta.json`. Lee solo 7 etiquetas técnicas (SeriesDescription, ScanningSequence, SequenceVariant, ScanOptions, InversionTime, RepetitionTime, EchoTime). Varias series → código 2 | SimpleITK (entorno `totalseg`, por subproceso) |
| `m2_triaje.py` | fiabilidad previa: cabecera IR/TIRM e histograma del anillo subcutáneo | `work/tejidos/tejidos.py` (normalización, silueta) |
| `m3_segmentacion.py` | MuscleMap, región aceptada o rechazada (P3), `musculos_validos.json`, `dseg.nii.gz`, `overlay.png` | MuscleMap; `work/comparacion/musclemap_utils.py` (etiquetas, remuestreo) |
| `m4_porcentajes.py` | porcentajes de músculo, intermedio y grasa (con y sin erosión), `serie_qc.json` | `work/tejidos/tejidos.py`, `porcentajes_tejido.py` |
| `m5_grados.py` | grado 0–4 por músculo con `umbrales.json`, zona dudosa ±10 %, sensibilidad | `umbrales.json` (Perry 2023) |
| `m6_entrada_arbol.py` | entrada del árbol: siglas, lados, signos (siempre null), regiones | `arbol_decision/arbol.py` (`validar_entrada`) |
| `m7_ranking.py` | ranking, fuente de cada candidata (T2 o TC), reglas no aplicables, sensibilidad del nivel 1 | `arbol_decision/arbol.py`, `criterios.json` |
| `m8_informe.py` | `informe.md` e `informe.json` | — |
| `m9_cli.py` | encadena M1–M8 y devuelve el código de salida | — |

Ningún módulo importa a otro `mN`. Los contratos de cada salida están en `contratos/` (ejemplos JSON).

## Pruebas

- `tests/test_m1.py` … `tests/test_m9.py`: unitarias de cada módulo con datos sintéticos y contratos.
- `tests/test_sistema.py`: geometría (prueba 3), calidad de series poco fiables (prueba 4), lado L/R volteando la imagen y re-segmentando con MuscleMap (prueba 5, `lento`), sensibilidad (6), reproducibilidad byte a byte (8) y privacidad (9). La prueba 7 (árbol) está en `test_m7.py`.
- `tests/e2e.py`: extremo a extremo sobre las 20 series con DICOM (prueba 10). Resultado en `tests/e2e_resultados.md`.
- `tests/conftest.py` registra la marca `lento`.

Última ejecución: ver `tests/e2e_resultados.md` (tabla por serie) y la salida de pytest del resumen de Opus.

Ejemplos (salidas reales, sin imagen del paciente): `ejemplos/sma_blocs/` (serie fiable, código 0) y `ejemplos/dmd_tirm_cames/` (DMD T1 TIRM, `dudoso (sin datos suficientes)`, código 20).

## Qué NO se ha validado

- **Sin referencia manual.** Ningún músculo se ha comparado con una segmentación hecha a mano. No se conoce el error de MuscleMap ni de los porcentajes.
- **Muestra mínima.** 9 pacientes, uno por enfermedad. El ranking no está validado: no hay top-1 ni top-3 medidos.
- **MuscleMap no está validado en niños.** Tampoco se ha comprobado su comportamiento con T1 espín-eco de pierna pediátrica (el riesgo principal del reto: los modelos existentes se entrenaron con mDixon agua).
- **Umbrales sin calibrar.** Los grados vienen de Perry et al. 2023 (MMS en T1, miopatías congénitas). Los cortes 5 % y 15 % no los fija el estándar: los fijó Opus como la regla más conservadora que respeta el texto (`umbrales.json`). No se han calibrado con datos propios. Son los cortes más frágiles: afectan a qué músculo pasa de "conservado" a "afectado".
- **Lado L/R sin verificar.** La convención (código ..1 = izquierda) es de MuscleMap y no está comprobada. En la prueba 5 (sma_blocs) se volteó el eje x de la imagen y se re-segmentó con MuscleMap real. El centroide x de los músculos ..1 fue 298,9 px en la original y 325,6 px en la volteada (N = 448; mitad = 224). Si la etiqueta siguiera a la anatomía, el valor esperado sería 148,1 px: el músculo se queda en la mitad derecha de la imagen, no se espeja. Es decir, MuscleMap asigna el lado según la posición en coordenadas del escáner (afín), no según la forma anatómica. Al voltear los píxeles sin tocar el afín se le engaña, como era de esperar. Opus añade que la orientación es LPS (x creciente = izquierda del paciente) y que los ..1 tienen el centroide en x = 298,9 > 224. Así que, en la original, "izquierda" coincide con la izquierda que da la cabecera DICOM. Esto es una comprobación **parcial**: el lado es correcto si la cabecera lo es, y no se ha contrastado con marcas anatómicas ni con otras series. El informe dice que no afirma lateralidad. El ranking no depende del lado (usa el máximo de ambos lados).
- **Signos no medibles.** Los 5 signos (`borde_sol_gemelos`, `target_RF`, `VL_periferico_centro_respetado`, `trefoil`, `AL_hipertrofia`) siempre son `null`. Las reglas que dependen de ellos no se evalúan (C01–C05 y C26 en sma_blocs). Se pierde poder de discriminación, sobre todo en COL6.
- **Etiquetas cruzadas.** P3 no elimina todas las etiquetas de región cruzadas: en `tk2_muslo` se acepta la región pierna porque hay ≥ 2 músculos de pierna con ≥ 200 vóxeles contiguos.
- **Ranking inestable en el borde.** En sma_blocs, con umbrales −10 % el nivel 1 pasa de "no concluyente" a SEPN1 (GMAX sube a grado 2). Con +10 % no cambia.
- **Concordancia clínica no probada.** La prueba del árbol (test_m7) comprueba el cableado con un patrón sintético de COL6, no la validez clínica.
