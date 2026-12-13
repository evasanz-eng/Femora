# Árbol de decisión de patrones de RM muscular

Demostrador explicable de la concordancia entre una lectura de RM muscular y los patrones
publicados (Quijano-Roy 2012, Tabla 2, y un resumen secundario del equipo). Ordena las
candidatas por una clave cualitativa, sin probabilidades. Herramienta de apoyo; no sustituye
la valoración clínica.

## Estado actual

Los 9 pacientes (col6, dmd, lama2, lmna, ryr1, sma, tk2, tpm3, ttn) **no tienen lectura
visual por músculo**. Ningún caso tiene grado por músculo, así que ninguna regla se puede
evaluar y el resultado es **no concluyente** en todos. Es una falta de dato, no una
respuesta del motor. El IRG de EXP05b se incluye como contexto, pero ninguna regla lo consume
(es un índice relativo intra-paciente, no un grado Mercuri).

## Cómo ejecutarlo

```bash
cd arbol_decision
python3 -m unittest test_arbol -v        # tests
python3 aplicar_pacientes.py            # genera RESULTADOS_PACIENTES.md y resultados_pacientes.json
python3 generar_criterios_md.py         # genera CRITERIOS.md desde criterios.json
python3 verificar_citas.py              # comprueba que cada cita está en su fuente
python3 arbol.py entrada.json           # una entrada; --json para salida JSON
```

## Entrada

Un objeto JSON por paciente (ver `pacientes/` y `plantilla_lectura_visual.json`):

```json
{
  "id": "P07",
  "meta": {"edad_anos": 6, "sexo": "M", "secuencia": "T1_TSE",
           "regiones_cubiertas": ["muslo", "pierna", "pelvis"],
           "origen_grados": "lectura_visual", "lector_ciego": true},
  "musculos": {"RF": {"derecha": 0, "izquierda": 1}, "TA": {"derecha": null, "izquierda": null}},
  "signos": {"borde_sol_gemelos": null, "target_RF": null,
             "VL_periferico_centro_respetado": null, "trefoil": null, "AL_hipertrofia": null},
  "regiones_grado": {"muslo": null, "pierna": null, "pelvis": null},
  "irg_region": {"muslo": [{"serie_orden": 1, "derecha": 0.263, "izquierda": 0.361,
                            "estable": true, "cortes_usados": 32}]}
}
```

- `musculos`: siglas TA, PL, LG, MG, SOL, TP, RF, VM, VI, VL, SM, ST, BF, AM, SART, GRAC, AL,
  GMAX, GMED, FDL. Grado 0-4 (escala de Mercuri) o `null`.
- `signos`: solo `true`, `false` o `null`.
- `origen_grados`: `lectura_visual` o `segmentacion`. **`irg` se rechaza**: no hay conversión
  definida de IRG a grado.
- `irg_region`: informativo. No lo lee ninguna regla.
- Se rechazan siglas desconocidas, grados fuera de 0-4 o no enteros, textos como "variable" y
  signos no booleanos (`EntradaInvalida`).

## Salida

`clasificar()` devuelve, entre otros campos:

- `conclusion`: `ranking` o `no concluyente`.
- `ranking`: niveles. Cada nivel tiene `empate` y sus candidatas, con `valoracion`,
  `a_favor`, `en_contra`, `no_evaluables` y `clave`.
- `incompatibles_con_los_datos`, `no_evaluables_con_estos_datos`,
  `sin_criterios_suficientes`: bloques auxiliares.
- `avisos` y `descargo`.

## Cómo funciona el ranking

1. Cada criterio de `criterios.json` tiene una condición en lógica de tres valores (cumplido,
   no cumplido, desconocido). Un criterio **desconocido no suma ni resta**.
2. Grado de un músculo = máximo de los dos lados (si uno es `null`, se usa el otro).
   Afectado = grado ≥ 2; conservado = grado ≤ 1.
3. Cada criterio cumplido suma en su tipo (P, D o S) a sus candidatas de "a favor", y suma X a
   las de "en contra". Todos los criterios evaluables suman E.
4. Clave por candidata, en orden lexicográfico (menor es mejor): **P** desc, **X** asc,
   **D** desc, **S** desc, **E** desc.
5. Claves idénticas comparten nivel (`empate: true`). Claves distintas no comparten nivel.
6. Bloques:
   - **A (ranking)**: E ≥ 2 y al menos un P, D o S cumplido.
   - **Incompatibles**: E ≥ 2, sin P/D/S y con X.
   - **B (no evaluables)**: el resto con evidencia insuficiente.
   - **C (sin criterios)**: candidatas sin ningún criterio en las fuentes. Hoy, TPM3.
7. Etiqueta cualitativa: `compatible`, `parcialmente compatible`, `incompatible` o
   `no evaluable`. Sin números ni porcentajes.

Hay 16 candidatas: 12 del núcleo (9 genes, con subtipos en COL6, LMNA y RYR1) y 4
distractores de Tabla 2 (SEPN1, DNM2, TPM2 y GAA). Cada gen toma la clave de su mejor subtipo.

## Desviaciones respecto a la especificación (AUDITORIA_OPUS.md)

Las tres están en la cabecera de `arbol.py`:

1. **Evaluable = valor determinado (lógica de tres valores).** La especificación pedía que
   todos los datos estuvieran presentes. Aquí, un `false` dentro de un `all` ya determina el
   resultado aunque otro músculo sea `null`.
2. **Bloque extra y bloque B ampliado.** Hay un bloque de incompatibles, y el ranking (A) solo
   contiene candidatas con un P, D o S cumplido. Así un paciente con todo normal no produce un
   "nivel 1" engañoso.
3. **Los a favor de un criterio de exclusión (X) puntúan como soporte (S).**

## Defectos detectados por los tests y ya corregidos

- **C14 usaba MG con RYR1 en a favor** (MG es el músculo en conflicto entre T2 y TC). Ahora C14 es
  "TA conservado y SOL afectado"; se retiran MG y LG (T2 da LG conservado en RYR1).
- **`mayor_igual_todos` ignoraba músculos `null`**, así que C13 (DMD) podía dar `True` con un
  cuádriceps desconocido. Ahora devuelve falso si un comparador conocido supera al músculo, y
  desconocido si quedan huecos.

Estado actual: 19 tests, todos pasan (`python3 -m unittest test_arbol`).

## Limitaciones

- Ningún criterio está validado clínicamente.
- Con 9 casos de 9 enfermedades, no hay validación posible. Un 9/9 con los perfiles prototipo
  sería circular.
- Los perfiles de prototipos (`prototipos.py`) salen de la misma tabla que las reglas. Solo
  comprueban la consistencia interna del motor.
- Fuentes T2 (publicada) y TC (síntesis del equipo). Las reglas solo con TC tienen confianza
  baja o media-baja.
- El gracilis de la pierna de SMN1 se ignora por duda de transcripción.
- TPM3 no tiene criterios. Está siempre en "sin criterios suficientes".
- dmd está en T1 TIRM: el contraste no es el de las fuentes. El aviso aparece en la salida.
- La edad ≤ 3 años es un aviso de estadio temprano. No excluye ninguna enfermedad.

## Lo que el entregable NO debe afirmar

- Que diagnostica o "acierta X de 9".
- Que da una probabilidad o confianza numérica.
- Que el IRG es una fracción grasa o un grado Mercuri.
- Que TPM3, TK2 o TTN se distinguen.
- Que las reglas están validadas clínicamente.
- Que lo leído en dmd (TIRM) equivale a T1 TSE.

## Estructura de ficheros

```
arbol_decision/
├── arbol.py                    motor (no modificar aquí)
├── criterios.json              reglas con fuente y cita (no modificar aquí)
├── verificar_citas.py          comprueba citas literales
├── test_arbol.py               tests (15 obligatorios + extra)
├── prototipos.py               perfiles CIRCULAR desde Tabla 2
├── aplicar_pacientes.py        aplica el árbol a pacientes/
├── generar_criterios_md.py     genera CRITERIOS.md
├── CRITERIOS.md                tabla de criterios (generada)
├── pacientes/                  9 entradas, una por gen
├── plantilla_lectura_visual.json   plantilla para una lectura a ciegas (todo null)
├── RESULTADOS_PACIENTES.md     resultado por paciente (generado)
├── resultados_pacientes.json   resultado por paciente en JSON (generado)
├── AUDITORIA_OPUS.md           especificación
└── README.md                   este fichero
```
