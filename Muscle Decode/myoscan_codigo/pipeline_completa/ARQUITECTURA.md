# ARQUITECTURA — pipeline completa (DICOM → porcentajes → candidatas)

Firmado: Opus (orquestador). Fecha: 2026-12-12.

## Principio
Cada módulo `mN_*.py` lee **ficheros** de una carpeta de trabajo y escribe **ficheros**. Ningún módulo importa a otro módulo `mN`. El código ya existente se importa como biblioteca (no se copia):

| Biblioteca existente | Uso |
|---|---|
| `work/tejidos/tejidos.py` | normalización, silueta, grasa subcutánea, referencias, umbrales, clasificación, porcentajes, erosión |
| `work/comparacion/musclemap_utils.py` | `mascara_musculo`, `pasar_a_otra_imagen`, `HUESOS`, `tabla_etiquetas` (`musclemap_labels.csv`) |
| `pipeline/dicom_to_nifti.py` | `con_simpleitk` (SimpleITK solo está en el entorno `totalseg`) |
| `arbol_decision/arbol.py` + `criterios.json` | `clasificar(entrada)` |

Intérpretes: `~/miniconda3/envs/muscledecode/bin/python -I` para todo, salvo:
- M1 llama por `subprocess` a `~/miniconda3/envs/totalseg/bin/python -I` (SimpleITK).
- M3 llama por `subprocess` a `~/miniconda3/envs/MuscleMap/bin/mm_segment` (CPU, una serie cada vez).

Como se ejecuta con `-I`, cada módulo añade las rutas de las bibliotecas a `sys.path` de forma explícita (constante `RAIZ = /home/pepe/Escritorio/01_Universidad/Hackthon`).

Cada módulo expone `ejecutar(trabajo: str, **opciones) -> dict` (lee y escribe en `trabajo/`, devuelve un resumen) y funciones puras testeables. Todos los JSON se escriben con `json.dump(..., ensure_ascii=False, indent=2, sort_keys=True)` para que la salida sea reproducible byte a byte.

## Flujo y ficheros (carpeta de trabajo = `--salida`)

```
carpeta DICOM ─M1→ t1.nii.gz, meta.json
t1.nii.gz, meta.json ─M2→ triaje.json
t1.nii.gz ─M3→ dseg.nii.gz, musculos_validos.json, overlay.png
t1, dseg, triaje, musculos_validos ─M4→ porcentajes.csv, serie_qc.json
porcentajes.csv, serie_qc.json, umbrales.json ─M5→ grados.json
grados.json, musculos_validos.json, triaje.json ─M6→ entrada_arbol.json
entrada_arbol.json, grados.json ─M7→ ranking.json
todo ─M8→ informe.md, informe.json (porcentajes.csv ya existe)
M9 = CLI que encadena M1…M8
```

Los ejemplos de cada contrato están en `contratos/*.json`. Los tests comprueban claves y tipos contra esos ejemplos con `tests/contratos.py` (no hay `jsonschema` instalado).

## Contratos

### M1 `meta.json`
```jsonc
{ "alias": "sma_blocs",               // lo da el usuario; nunca el nombre del paciente
  "n_series_detectadas": 1,           // >1 → error de entrada (P7)
  "forma": [384, 384, 22], "voxel_mm": [0.78, 0.78, 8.4],
  "orientacion": "LPS",               // códigos de eje de nibabel (aff2axcodes)
  "conversor": "simpleitk",
  "cabecera": {                        // SOLO estas etiquetas técnicas, nada más
    "descripcion_serie": "t1_tse_ax", "scanning_sequence": "SE", "sequence_variant": "SK\\SP",
    "scan_options": "", "tiempo_inversion_ms": null, "tr_ms": 600.0, "te_ms": 12.0 } }
```

### M2 `triaje.json`
```jsonc
{ "estado_previo": "fiable|dudosa|sin_datos",
  "secuencia": "T1_TSE|T1_TIRM|otra",        // vocabulario de arbol.py
  "grasa_suprimida": false,
  "grasa_suprimida_por": ["cabecera", "histograma"],  // qué indicios lo dicen (puede estar vacío)
  "anillo_menos_interior": 0.31,              // mediana(anillo subcutáneo) − mediana(interior), escala 0–1
  "motivos": ["..."] }
```
Regla: cabecera IR (`scanning_sequence` contiene `IR`, o `tiempo_inversion_ms > 0`, o la descripción contiene TIRM/STIR) o histograma con `anillo_menos_interior < 0,05` → `grasa_suprimida = true`, `secuencia = T1_TIRM`, `estado_previo = dudosa`. Si cabecera e histograma no coinciden, se anota en `motivos`.

### M3 `dseg.nii.gz` + `musculos_validos.json`
```jsonc
{ "forma_igual": true, "afin_igual": true, "rejilla": "igual|remuestreada",
  "regiones_aceptadas": ["muslo"], "regiones_rechazadas": [{"region": "pierna", "motivo": "..."}],
  "musculos": [ { "codigo": 7101, "nombre": "Vastus Lateralis", "sigla": "VL", "lado": "izquierda",
                  "region": "muslo", "n_vox": 5230, "n_cortes": 9, "valido": true, "motivo": null } ],
  "tiempo_segmentacion_s": 84.2 }
```
- Lado: código acabado en 1 → `izquierda`, en 2 → `derecha` (convención de MuscleMap, **no verificada**, P4).
- Región: miles del código: 5 `tronco`, 6 `pelvis`, 7 `muslo`, 8 `pierna`. El hueso (`HUESOS`) **no** se borra de `dseg.nii.gz` (si se pusiera a 0, la tibia junto a la piel contaría como grasa subcutánea en `tejidos.grasa_subcutanea`); se excluye de la lista `musculos` y de todos los porcentajes.
- Sigla del árbol (el resto → `null`, se mide pero no entra al árbol):

| sigla | códigos | sigla | códigos |
|---|---|---|---|
| TA | 8101/8102 | RF | 7131/7132 |
| PL | 8121/8122 | VM | 7121/7122 |
| LG | 8151/8152 | VI | 7111/7112 |
| MG | 8141/8142 | VL | 7101/7102 |
| SOL | 8131/8132 | SM | 7161/7162 |
| TP | 8111/8112 | ST | 7171/7172 |
| FDL | 8201/8202 | BF | 7181/7182 (cabeza larga) |
| AM | 7201/7202 | SART | 7141/7142 |
| AL | 7211/7212 | GRAC | 7151/7152 |
| GMAX | 6121/6122 | GMED | 6111/6112 |

### M4 `porcentajes.csv` + `serie_qc.json`
`porcentajes.csv`: **las mismas 22 columnas** de `work/tejidos/porcentajes_tejido.py` (`COLUMNAS`), una fila por código de músculo, ordenadas por código. `paciente` = alias. A `qc` se añaden los avisos `serie_dudosa`, `serie_sin_datos`, `region_rechazada`.
```jsonc
// serie_qc.json
{ "ref_musculo": 0.268, "ref_grasa": 0.667, "separacion": 0.399,
  "n_musculos_evaluables": 41,           // n_vox ≥ 200, n_cortes ≥ 2, con porcentaje, región aceptada
  "estado": "fiable|dudosa|sin_datos", "motivos": ["..."] }
```

### M5 `grados.json`
```jsonc
{ "estandar": {"id": "...", "cita": "...", "umbrales_pct": [..]},   // copia de umbrales.json
  "metrica": "pct_grasa_erosion (si no hay, pct_grasa)",
  "estado_global": "ok|dudoso|dudoso (sin datos suficientes)", "motivos_global": ["..."],
  "musculos": [ { "codigo": 7101, "sigla": "VL", "lado": "izquierda", "region": "muslo",
                  "valor_pct": 4.6, "metrica_usada": "pct_grasa_erosion",
                  "estado": "evaluable|dudoso|no_evaluable", "motivo": null,
                  "grado_provisional": 1, "sin_calibrar": true,
                  "grado_menos10": 1, "grado_mas10": 1,
                  "relativo": {"mediana_resto": 4.1, "diferencia_pp": 0.5} } ],
  "sensibilidad": {"menos10": {"n_cambian": 0, "codigos": []}, "mas10": {"n_cambian": 0, "codigos": []}} }
```

### M6 `entrada_arbol.json`
Entrada válida de `arbol.py` más claves informativas que `arbol.py` ignora:
```jsonc
{ "id": "sma_blocs",
  "meta": {"origen_grados": "segmentacion", "secuencia": "T1_TSE"},
  "musculos": {"VL": {"derecha": 1, "izquierda": 1}},     // solo siglas evaluables o dudosas
  "signos": {"borde_sol_gemelos": null, "target_RF": null, "VL_periferico_centro_respetado": null, "trefoil": null, "AL_hipertrofia": null},
  "regiones_cubiertas": ["muslo"],
  "dudosos": ["VL.izquierda"], "excluidos": [{"musculo": "TA.derecha", "motivo": "..."}],
  "variantes": {"menos10": {"VL": {...}}, "mas10": {"VL": {...}}} }
```

### M7 `ranking.json`
```jsonc
{ "resultado": { /* salida literal de arbol.clasificar */ },
  "estado_global": "ok|dudoso|dudoso (sin datos suficientes)", "motivos_global": ["..."],
  "explicacion": ["por qué es no concluyente / qué falta"],
  "reglas_inaplicables_por_signos": ["C01", "..."],
  "fuentes_por_regla": {"C04": ["T2", "TC"]},
  "fuente_por_candidata": {"COL6": "T2", "DMD": "TC", "TPM3": "sin criterios"},
  "sensibilidad_ranking": {"menos10": {"nivel1": ["..."], "igual_que_base": true}, "mas10": {...}} }
```

### M8 `informe.md` + `informe.json`
`informe.json` = `{alias, estado_global, motivos_global, avisos_obligatorios, triaje, serie_qc, porcentajes: [filas], grados: [...], ranking: {...}, limitaciones: [...]}`. `informe.md` lo mismo en texto. Siempre lleva el aviso obligatorio literal (sección 6 del prompt, con la cita del estándar). Nunca contiene "diagnóstico" salvo dentro de la frase "No es un diagnóstico", ni "probable" ni probabilidades.

### M9 CLI
`python -I pipeline_completa/m9_cli.py <carpeta_dicom> --alias <alias> --salida <carpeta> [--dseg <dseg existente>]`
Códigos de salida: `0` ok, `10` dudoso, `20` sin_datos, `2` error de uso (entrada no válida). Ante un fallo inesperado escribe igualmente `informe.md`/`informe.json` con `estado_global = "dudoso (error)"`, el error literal, y sale con `1`. `--dseg` reutiliza una segmentación ya hecha (para no repetir 1–2 min de MuscleMap en pruebas); el informe dice si se reutilizó.
