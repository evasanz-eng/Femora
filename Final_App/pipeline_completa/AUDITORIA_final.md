# AUDITORÍA FINAL — integración, pruebas y entrega

Firmado: Opus. Fecha: 2026-12-12.

## M8 `m8_informe.py` (Haiku) — APROBADO
7/7 tests. El aviso es literal. "probable" no aparece, y "diagnóstico" solo dentro de "No es un diagnóstico". La salida es determinista. Opus quitó el punto final de la cita en `umbrales.json`, que dejaba "…'. y no están…".
Cosmético: la columna `región` del informe usa el vocabulario del CSV (`cadera`) y los JSON usan el del árbol (`pelvis`). Es la misma región (código 6xxx).

## M9 `m9_cli.py` (Haiku) — APROBADO
4/4 tests. Códigos 0 / 10 / 20 / 2 comprobados. Ante un fallo siempre deja `informe.md`.
Un alias inválido o una carpeta inexistente salen con código 2 **sin** informe (error de uso de argparse). Se acepta, porque no hay serie ni alias que informar.

## Pruebas del sistema (Haiku) — APROBADAS
| Prueba | Resultado |
|---|---|
| 1 unitarias, 2 contratos | 59 tests rápidos de M1–M9; claves de cada salida = `contratos/` |
| 3 geometría | t1 y dseg con igual forma y afín; overlay en cada serie (revisado por Opus en sma_blocs) |
| 4 calidad | 6 series poco fiables → código 10/20 con motivo; `ryr1_448` → 20, "ningún músculo etiquetado" |
| 5 lado | Ver abajo |
| 6 sensibilidad | sma_blocs: −10 % cambia 1 músculo y el nivel 1 (no concluyente → SEPN1). lmna_448-4: −10 % cambia 6 músculos, nivel 1 igual |
| 7 árbol | sin grados → no concluyente con explicación; COL6 sintético en el nivel 1 (cableado) |
| 8 reproducibilidad | .json/.csv/.md idénticos byte a byte; MuscleMap determinista en CPU (fracción 1,0) |
| 9 privacidad | 0 coincidencias de fechas, UIDs o etiquetas de paciente en 9 carpetas de salida |
| 10 extremo a extremo | 20 series con DICOM (no 19): 7 ok, 5 dudoso, 8 sin datos, **0 errores**, 2–5 s por serie con `--dseg`. Con MuscleMap real: 68–90 s por serie |

Recuento verificado por Opus: `pytest -m "not lento"` → **71 passed** (91,6 s). Los 2 tests `lento` (mm_segment real) los pasó el Haiku (código 0); Opus no los ha vuelto a ejecutar.

### Prueba 5 (lado)
Se volteó el eje x de la t1 de sma_blocs sin cambiar el afín y se re-segmentó. Los músculos `..1` ("Left") se quedan en la misma mitad de la imagen (centroide x 298,9 → 325,6; el espejo esperado era 148,1). MuscleMap decide el lado por coordenadas del escáner, no por forma. Con la orientación LPS, x > 224 es la izquierda del paciente, así que "Left" coincide con la izquierda de la cabecera DICOM. **Verificación parcial**: el lado es correcto si la cabecera es correcta. No se ha contrastado con marcas anatómicas. El informe sigue sin afirmar lateralidad.

## Criterios de aceptación (sección 8)
- Una sola orden de DICOM a informe y CSV: **sí** (`m9_cli.py`).
- Toda serie devuelve un informe con resultado: **sí**, 20 de 20. Las `sin_datos` explican qué falta.
- Sin probabilidades ni "diagnóstico", y cada regla con su fuente: **sí** (prueba 9 y M7).
- Avisos en cada informe: **sí**.
- DECISIONES, ARQUITECTURA y AUDITORIA por fase: **sí**.
- Tests pasan, y el README dice qué no está validado: **sí**.

## Riesgos abiertos
1. **Cortes 5 % y 15 %** fijados por Opus, no por el estándar. Deciden qué es "afectado". En sma_blocs ningún músculo llega a grado 2.
2. **8 de 20 series quedan sin datos.** El texto del prompt ("solo 8 de 19 series fiables") ya lo anticipaba. Entre ellas están todas las de DMD, TPM3 y TTN, así que esas enfermedades no se pueden probar con esta pipeline.
3. Las copias temporales de pytest (`/tmp/pytest-of-pepe/`) contienen `t1.nii.gz` de pacientes. Hay que borrarlas a mano. No se ha hecho.
