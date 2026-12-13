# AUDITORÍA — M5, M6, M7 (grados y árbol)

Firmado: Opus. Fecha: 2026-12-12.

## M5 `m5_grados.py` (Sonnet) — APROBADO
- 6/6 tests. Los cortes [5, 15, 30, 60] de `umbrales.json` se aplican como "nº de cortes ≤ valor". Las variantes ±10 % y la regla de "dudoso" siguen P1.
- sma_blocs real: 37 evaluables, 3 dudosos y 2 no evaluables. Grados: 31 con 0 y 9 con 1. **Ninguno ≥ 2.** Sensibilidad: con −10 % cambia 1 músculo (GMAX der., 6121) y con +10 % cambian 2.

## M6 `m6_entrada_arbol.py` (Sonnet) — APROBADO
- 6/6 tests. Valida la base y las dos variantes con `arbol.validar_entrada`. Los 5 signos se leen de `criterios.json` y todos son `null`. `tronco` se filtra de `regiones_cubiertas`.

## M7 `m7_ranking.py` (Sonnet) — APROBADO tras 2 vueltas y un cambio de Opus
- Vuelta 1, rechazada: `fuente_por_candidata` contaba las reglas en contra y daba T2 a DMD, LAMA2 y TTN.
- Vuelta 2, rechazada: solo con `a_favor` seguía dando T2 a DMD, LAMA2 y TK2. Las citas de `criterios.json` son **por regla**, no por candidata (por ejemplo, la cita T2 de C19 es de RYR1/SEPN1/COL6/LMNA, no de DMD). No se puede deducir de las citas.
- Simplificación de Opus: la candidata es `T2` si el gen tiene una fila propia en `Tabla2_WB-MRI.md`, `TC` si solo tiene reglas sin fila, y `sin criterios` si no tiene reglas a favor. Opus añadió el alias `SMA → SMN1` (la fila de la Tabla 2 se llama SMN1). Resultado: DMD, LAMA2, TK2 y TTN = TC; TPM3 = sin criterios; el resto = T2. Coincide con el hecho conocido del prompt.
- Opus añadió a la explicación de "no concluyente" cuántos músculos con grado están afectados. Sin ese dato no se ve que la causa es "todo conservado".
- Test 2 (cableado): un patrón sintético de COL6 sin signos lo deja en el nivel 1 con C14 (S) y C15b (D), ambas de T2. **Prueba el cableado, no la validez clínica.**
- 8/8 tests tras los cambios. M5–M7 juntos: 20/20.
- Reglas no aplicables por signos: C01–C05 y C26 (6 de 28).
- Uso de funciones privadas de `arbol` (`_Contexto`, `_expandir`, `evaluar`): se acepta, porque no se reescribe `arbol.py`. Si `arbol.py` cambia esas funciones, M7 se rompe.

## Cadena M1→M7 sobre sma_blocs (Opus)
`estado_global = ok`, conclusión **no concluyente**: 13 de 20 músculos del árbol tienen grado y 0 están afectados. Falta la pierna (TA, PL, LG, MG, SOL, TP, FDL). 13 de 28 criterios quedan sin evaluar.
Sensibilidad: con umbrales −10 % el nivel 1 pasa a SEPN1 (porque GMAX sube a grado 2). **El ranking es inestable en el borde.** El informe debe decirlo.

## Hallazgo científico a anotar en el README
Con la métrica de grasa T1 y los cortes de Perry, un paciente con SMA en una serie fiable no tiene ningún músculo afectado. Puede que la enfermedad sea leve en esta serie, que la métrica subestime (no se suma la banda intermedia) o que el corte del 15 % fijado por Opus sea alto. No hay referencia para decidir cuál de las tres es la causa.
