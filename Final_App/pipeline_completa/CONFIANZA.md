# Índice de fiabilidad (CONFIANZA)

Cada resultado de MuscleDecode lleva un número de 0 a 100 en dos niveles separados: **A. confianza en la medición** (por serie y por músculo) y **B. confianza en la conclusión del ranking**.

> **Índice de fiabilidad de la medición o de la conclusión, no probabilidad de enfermedad. No calibrado.**

## Qué es y qué no es

- Es un **resumen ponderado de factores que se pueden comprobar** en el propio informe: estado de la serie, separación grasa–músculo, tamaño del músculo, distancia al umbral de grado, estabilidad con ±10 %, etc.
- **No es** una probabilidad de enfermedad, ni de acierto clínico, ni de que el grado sea el correcto. Nunca se debe escribir "85 % de probabilidad de LMNA".
- **No está calibrado.** No hay datos con verdad clínica por músculo ni series de referencia (ver `pruebas_ciegas/INFORME_PRUEBA_CIEGA.md`, sección 6). Todos los pesos y saturaciones son decisiones del equipo sin ajuste a datos; están en `umbrales.json` (clave `confianza`) con su justificación.
- Tiene un **techo de 90** (parámetro `maximo`): con una sola serie y sin calibración, un 100 % no sería razonable.
- Si un factor no se puede medir, **vale 0** y el motivo aparece en el informe. No se rellena con un valor por defecto.
- No cambia ningún grado, porcentaje, estado ni el árbol.

Niveles: **baja** < 40, **media**, **alta** ≥ 70 (`umbral_baja`, `umbral_alta`). Es solo un rótulo para leer el número; sin color verde.

Código: `pipeline_completa/confianza.py` (salida `confianza.json`). Parámetros: `pipeline_completa/umbrales.json`, clave `confianza`. Los factores de la conclusión que salen del árbol los expone `m7_ranking.py` en `ranking.json`, clave `factores_conclusion`.

## A. Confianza en la medición

### Por músculo

Solo para músculos `evaluable` o `dudoso`. Un músculo no evaluable no tiene índice.

```
C_músculo = 90 × f_serie × ( 0.25·f_sep + 0.20·f_tamaño + 0.25·f_margen + 0.20·f_estab + 0.10·f_rejilla )
```

(los pesos suman 1; `90` es el techo).

| Factor | Qué mide | Fórmula | Unidad / rango |
|---|---|---|---|
| `f_serie` | Estado de la serie (`serie_qc.estado`; ya incluye lo que decide el triaje) | fiable = 1.0, dudosa = 0.4, sin_datos = 0 (sin índice) | 0–1 |
| `f_sep` | Separación grasa–músculo (`separacion` en `serie_qc.json`) | rampa lineal: 0 en 0.15 (umbral de M4), 1 en 0.40 | 0–1; no medible → 0 |
| `f_tamaño` | Vóxeles y cortes del músculo | min( 0.5 + 0.5·rampa(vóxeles; 200 → 1000) , 0.5 + 0.5·rampa(cortes; 2 → 5) ) | 0.5–1 |
| `f_margen` | Distancia relativa del valor a su umbral de grado más cercano: d = min_k \|v − c_k\| / c_k | rampa(d; 0 → 0.30). El 0.10 de M5 marca "dudoso" | 0–1 |
| `f_estab` | Cuántos de los dos desplazamientos de umbral (−10 %, +10 %) cambian el grado | 0 cambios = 1.0; 1 cambio = 0.5; 2 cambios = 0 | 0–1 |
| `f_rejilla` | La segmentación ya estaba en la rejilla de la imagen (`igual`) o se remuestreó | igual = 1.0, remuestreada = 0.7 | 0–1 |

`rampa(x; a → b)` = 0 si x ≤ a, 1 si x ≥ b, lineal entre medias.

### Por serie

```
C_serie = 90 × f_serie × ( 0.4·f_sep + 0.3·f_cobertura + 0.3·f_músculos )
f_cobertura = 0.5 + 0.5·rampa(n_evaluables; 6 → 20)
f_músculos  = media de los (Σ peso·factor) de cada músculo, sin el factor f_serie
```

### Serie sin datos

No se calcula ningún número (ni de serie ni de músculo). El informe lo dice.

## B. Confianza en la conclusión del ranking

Se calcula para cada candidato del ranking; el número de la conclusión es el **menor** de los candidatos del nivel 1. Si el árbol no concluye, o la serie no tiene datos, **no hay número**.

```
C_candidato = 90 × f_estado × ( 0.20·b_cobertura + 0.10·b_signos + 0.20·b_unicidad
                              + 0.20·b_margen + 0.15·b_fragilidad + 0.15·b_reglas )
```

| Factor | Qué mide | Fórmula |
|---|---|---|
| `f_estado` | Estado del informe | ok = 1.0; dudoso = 0.4 (**un ranking sobre una serie dudosa, o con más de un 40 % de dudosos, queda en 36 como máximo**) |
| `b_cobertura` | Criterios evaluados frente a los que se podrían evaluar | E / (criterios que mencionan al candidato − los bloqueados por signos nulos) |
| `b_signos` | Peso de los signos no medidos | 1 − (criterios bloqueados por signos nulos) / (criterios que lo mencionan) |
| `b_unicidad` | Nivel 1 único o empatado | 1 / (candidatos en su nivel) |
| `b_margen` | Distancia a la clave del siguiente nivel (clave de orden P, X, D, S, E) | primera componente distinta: P con diferencia ≥ 2 → 1.0; P con diferencia 1 → 0.6; X → 0.4; D → 0.3; S → 0.2; E → 0.1; clave idéntica → 0; sin segundo nivel → 0 (no hay con quién comparar) |
| `b_fragilidad` | Si el nivel 1 cambia con los umbrales ±10 % (`sensibilidad_ranking`) | iguales ambos = 1.0; uno = 0.5; ninguno = 0 |
| `b_reglas` | Las reglas a favor que lo apoyan, ¿son compartidas por varias enfermedades? | media de 1 / (nº de enfermedades que comparten la regla); sin reglas a favor → 0 |

## Ejemplo a mano A (músculo)

Serie `sma_blocs`, Semimembranosus derecho (SM R). Entradas del informe: valor 5.19 % de grasa, 19 703 vóxeles, 23 cortes, rejilla igual, separación 0.3987, serie fiable.

| Factor | Cuenta | Valor |
|---|---|---|
| f_serie | fiable | 1.0 |
| f_sep | (0.3987 − 0.15) / (0.40 − 0.15) | 0.9948 |
| f_tamaño | vóxeles ≥ 1000 → 1.0; cortes ≥ 5 → 1.0 | 1.0 |
| f_margen | d = \|5.19 − 5\| / 5 = 0.038; 0.038 / 0.30 | 0.1267 |
| f_estab | con −10 % (cortes 4.5, …) el grado sigue siendo 1; con +10 % (5.5) pasa a 0: un cambio | 0.5 |
| f_rejilla | igual | 1.0 |

Σ peso·factor = 0.25·0.9948 + 0.20·1.0 + 0.25·0.1267 + 0.20·0.5 + 0.10·1.0 = 0.2487 + 0.2 + 0.0317 + 0.1 + 0.1 = **0.6804**

C = 90 × 1.0 × 0.6804 = **61.2** (nivel media). Lo que más lo baja: el margen al umbral (el valor está a un 3.8 % del corte de 5 %) y la estabilidad.

## Ejemplo a mano B (conclusión)

Serie `lama2__MR_TRAT1_TSE-3`, candidato DNM2, nivel 1 único (informe dudoso). Entradas: 7 criterios lo mencionan, 6 evaluados, 0 bloqueados por signos; su única regla a favor (C24) la comparten 2 enfermedades; el siguiente nivel difiere de él solo en E; el ranking no cambia con ±10 %.

| Factor | Cuenta | Valor |
|---|---|---|
| f_estado | informe dudoso | 0.4 |
| b_cobertura | 6 / (7 − 0) | 0.8571 |
| b_signos | 1 − 0 / 7 | 1.0 |
| b_unicidad | 1 / 1 | 1.0 |
| b_margen | primera diferencia en E | 0.1 |
| b_fragilidad | ambos iguales | 1.0 |
| b_reglas | 1 / 2 | 0.5 |

Σ peso·factor = 0.20·0.8571 + 0.10·1.0 + 0.20·1.0 + 0.20·0.1 + 0.15·1.0 + 0.15·0.5 = 0.1714 + 0.1 + 0.2 + 0.02 + 0.15 + 0.075 = **0.7164**

C = 90 × 0.4 × 0.7164 = **25.8** (nivel baja): el nivel 1 se marca como confianza baja.

## Sensibilidad del propio índice

Medido en `pruebas_confianza/INFORME_CONFIANZA.md` (sección 5): al mover un peso ±0.10 (con los demás renormalizados), el índice de un músculo cambia como máximo unos 6 puntos de 100. El peso del margen al umbral es el que más mueve en las series ok. Los pesos no son neutros, pero ninguno cambia el nivel (baja/media/alta) de una serie entera.

## Qué se necesitaría para calibrarlo

Una colección de series con grado por músculo asignado por clínicos (idealmente varios lectores) y resultado de enfermedad conocido; con ella se podría ajustar pesos y comprobar si "alta" acierta más que "baja". Hoy no existe.
