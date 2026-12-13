# Auditoría y especificación: árbol de decisión de patrones (MuscleDecode)

Auditor: Opus. Fecha: 2026-12-12. No se ha escrito código. Rutas relativas a `Hackthon/`.
Convención: lo que no está en un fichero del proyecto va marcado **[sin verificar]**.

## Resumen

1. La "tabla de reconocimiento" es la **Tabla 2 de Quijano-Roy 2012** (`tabla_RMS_info.jpg` = escaneo; `Tabla2_WB-MRI.md` = transcripción). `informacion_claude/tabla_comparativa_RM.pdf` es un **resumen secundario hecho por el equipo** (fechado "11 de diciembre de 2026"), no una fuente primaria.
2. Tabla 2 cubre 4 de los 9 casos (COL6, LMNA, RYR1, SMA). La tabla comparativa añade DMD, LAMA2, TK2 y TTN. **TPM3 no tiene ningún criterio** en ninguna fuente. TK2 y TTN tienen criterios débiles.
3. Las "9 enfermedades" son las 9 carpetas con datos: col6, dmd, lama2, lmna, ryr1, sma, tk2, tpm3, ttn (`sepn1` está vacía). Recomiendo evaluar las 9 y además 4 filas de Tabla 2 como distractores (SEPN1, DNM2, TPM2, GAA).
4. **Hueco principal:** los únicos datos reales de los pacientes (IRG de EXP05b) son por región y lado, no por músculo. **Ningún criterio de músculo se puede evaluar con ellos.** Ni siquiera el gradiente muslo/pierna es fiable, porque M_ref se calcula por serie y región.
5. Por tanto, el árbol solo funciona si recibe una **lectura visual por músculo** (grado Mercuri 0-4 y signos), hecha a ciegas y con los criterios congelados antes de leer.
6. Diseño propuesto: una lista de reglas en orden fijo, con fuente y cita en cada regla, y un ranking por **clave lexicográfica**. Los empates comparten nivel. Hay bloques separados para "no evaluable" y "sin criterios". La salida no lleva probabilidades.
7. Riesgo mayor: circularidad. Hay 1 paciente por enfermedad y el diagnóstico se ve en el nombre de la carpeta. Si el equipo pone 9/9 en primer lugar, eso no demuestra nada.
8. Veredicto: la idea es viable como **demostrador explicable de la literatura**. No es viable como clasificador validado, y con los datos actuales no se puede aplicar a los pacientes.

---

## 1. Tabla de reconocimiento y cobertura

**Qué es.** `tabla_RMS_info.jpg` es la página S78 de Quijano-Roy et al., *Neuromuscul Disord* 22 (2012) S68–S84: "Table 2. Patterns of WB-MRI muscle involvement in different body regions, according to gene defect". `Tabla2_WB-MRI.md` la traduce. He comparado las celdas de muslo y pierna del JPG con el .md y coinciden en lo legible. Hay una excepción: la celda de pierna de SMN1 en el .md dice "**SPARED:** gracilis, MG, LG, TA". El gracilis no es un músculo de la pierna y en el JPG no se lee con claridad. Puede ser un error de transcripción **[sin verificar]**, así que hay que ignorar "gracilis" en la pierna. La escala es "Mercuri et al. [2], de 0 (normal) a 4" y es **relativa entre regiones**: "cuanto más oscuro, mayor afectación de los músculos respecto a las demás regiones".

`tabla_comparativa_RM.pdf` es idéntico a `experimentos/EXP02_matriz_patrones/fuentes/tabla_comparativa_RM.txt` (lo he comprobado con `pdftotext -layout | diff`). Su propio aviso dice: "No es una validación clínica" y "Ninguna característica de estos artículos debe usarse como verdad sin revisar el texto". Es una síntesis de PDF de `Info/`, que no he abierto.

| Caso | Tabla 2 | tabla_comparativa | Calidad de criterios |
|---|---|---|---|
| col6 | Sí (clásico + "fases tempranas") | Sí, "Alta (Bethlem…)" | Buena; tiene signos casi patognomónicos |
| lmna | Sí (EDMD + L-CMD) | Sí, "Media (sin imagen de RM…)" | Buena en pierna (MG>LG) |
| ryr1 | Sí (típico + atípico) | Sí, "Media-alta" | Buena; hay un conflicto en MG |
| sma | Sí (SMN1 tipo 3) | Sí, "Baja (solo pie…)" | Media; hay un conflicto proximal/distal |
| dmd | No | Sí, "Alta (2–9 años)" | Media (trefoil); la secuencia del caso es TIRM |
| lama2 | No | Sí, "Alta (LAMA2, 2 casos)" | Media-baja |
| tk2 | No | Sí, "Media" | Débil: 3 músculos y "Resto del muslo" conservado |
| ttn | No | Sí, "Baja (pies truncados)" | Débil y sin rasgo diferencial |
| tpm3 | No (Tabla 2 tiene **TPM2**, que es otro gen) | Solo "TPM3 / TPM2 / ACTA1 / NEB" agrupados; no hay músculos de TPM3 | **Ninguno** |

La propia tabla comparativa dice: "TTN, SMA, TK2: datos insuficientes en imagen para una característica diferencial fiable." EXP02 confirma "TPM3: 0" celdas con fuente.

**Conjunto de candidatas recomendado:**
- **Núcleo (9):** COL6, DMD, LAMA2, LMNA, RYR1, SMA, TK2, TPM3, TTN. Los subtipos se evalúan por separado (COL6 clásico/temprano, LMNA EDMD/L-CMD, RYR1 típico/atípico) y cada gen toma la clave de su mejor subtipo, indicando cuál es.
- **Distractores (4, activados por defecto, marcados `origen: "distractor_tabla2"`):** SEPN1, DNM2, TPM2 y GAA. Motivos: (a) un conjunto cerrado de 9 obliga a elegir entre ellas y da una seguridad falsa; (b) SEPN1 es el competidor natural de RYR1 (la tabla comparativa dice: "RYR1 y SEPN1: RF, gracilis y aductor largo conservados"); (c) todos tienen criterios con fuente en Tabla 2. **No hay que confundir TPM2 con TPM3.**

## 2. Datos del paciente: qué puede entrar sin inventar

Lo que existe (`Dataset/FORMATO_DATASET.md`, `EXP05b_grasa_region/perfiles/*.json`):

| Dato | Disponible | ¿Puede entrar al árbol? |
|---|---|---|
| Edad y sexo (`PatientAge`, `PatientSex`) | 9/9 | Solo como aviso. Se usa la edad para avisar en COL6 temprano/clásico y en DMD ("Alta (2–9 años)"). No para puntuar. |
| Secuencia | 8 casos T1 TSE; dmd **T1 TIRM** | Como flag. Si es TIRM, se añade el aviso "contraste distinto de las fuentes". Con IRG, el caso se excluye. |
| Cobertura (muslo, pierna, pelvis) | Desigual (tabla §3 del formato) | Sí: decide qué criterios se pueden evaluar |
| IRG por región y lado | 20 series-región; col6 muslo `sin_cortes_suficientes`; 6 inestables | **No como grado.** Ver abajo |
| Grado por músculo | **No existe.** EXP01/01b: "No da musculo individual" | Es la entrada necesaria |

**Por qué el IRG no se convierte a 0-4:**
- `nucleo.py:mide()` calcula `M = percentile(vm, pM)` sobre el músculo de **esa serie-región**. Por eso IRG mide la heterogeneidad dentro de la región respecto a su propio 10 % más oscuro, no la gravedad. Una región afectada de forma difusa puede dar un IRG bajo. El IRG no es comparable entre pacientes (lo dice el INFORME de EXP05b) ni, en sentido estricto, entre el muslo y la pierna del mismo paciente.
- No hay ninguna referencia para calibrarlo. EXP06 README: "Convertir la grasa relativa de EXP05 a escala 0-4 queda pendiente (no se ha definido)". Cualquier umbral sería inventado.
- La lateralidad no es coherente. En lmna muslo, la serie `-2` da D 0,263 / I 0,361 y la serie `-4` da D 0,365 / I 0,260: el lado dominante cambia según la serie. Por tanto, **la asimetría no se puede usar** (habría favorecido a TK2, "asimétrico").
- He revisado el gradiente muslo−pierna en los casos estables: lmna, sma, tk2 y tpm3 tienen diferencias de ≤0,15, que está dentro del rango de "estabilidad" (arbitrario) de EXP05b. Ningún caso da un gradiente claro. Aunque se permitiera, el criterio regional C22 no se activaría en ningún paciente real.

**Decisión:** el IRG se puede mostrar en el informe como contexto (`irg_region`, campo informativo), pero **ninguna regla lo consume**. El árbol se alimenta de una lectura visual por músculo:
- Grado ordinal 0-4 por músculo y lado, o `null`.
- Signos booleanos (`true`/`false`/`null`).
- La hace un miembro del equipo o un clínico **sin conocer el diagnóstico** (carpetas renombradas a códigos por otra persona) y con los criterios **congelados en un commit antes de leer**.
- Si Vall d'Hebron da Mercuri por músculo (pregunta 1 de `PLAN_EXPERIMENTOS.md` §393), se usa eso.

## 3. Diseño del árbol

**Forma.** No conviene un árbol binario estricto: con huecos, una rama sin dato bloquea todo lo que cuelga de ella. La forma adecuada es una **lista de decisión**: todos los criterios se evalúan, en un orden fijo de "nodos" que sirve para explicar el resultado, y el ranking sale de contar. Se puede dibujar como árbol en la presentación.

**Orden de nodos:**
- N0. Validación y calidad: esquema, secuencia, cobertura y edad. Solo produce avisos.
- N1. Signos de alta especificidad: C01–C06.
- N2. Músculos "centinela" de conservación y afectación (RF, AL, GRAC, SART, TA), que excluyen o discriminan: C07, C19–C21, C24, C26.
- N3. Patrón de muslo: C10, C11, C13, C16, C17.
- N4. Patrón de pierna: C08, C09, C12, C18, C25.
- N5. Pelvis y glúteos: C15a/b.
- N6. Gradiente regional (soporte; desactivado si el origen es IRG): C22.

**Definiciones de evaluación:**
- Grado de un músculo = **máximo de los dos lados**, porque Tabla 2 no distingue lado. Si un lado es `null`, se usa el otro. Si los dos son `null`, el grado es `null`.
- `afectado` ⇔ grado ≥ 2. `conservado` ⇔ grado ≤ 1. Es el mismo corte que EXP06 (`afectado`=[2,4], `conservado`=[0,1]).
- "X > Y" ⇔ grado(X) ≥ grado(Y) + 1.
- Un criterio es **evaluable** solo si todos sus músculos y signos obligatorios no son `null`. Si no es evaluable, no cuenta ni a favor ni en contra: se lista en `no_evaluables`.
- Un criterio que se cumple suma +1 en su tipo para las candidatas de "a favor" y +1 contradicción para las de "en contra". **Un criterio que no se cumple no suma nada.** La ausencia de un signo no es evidencia en contra, salvo en los criterios de exclusión, que ya están escritos como condición positiva (p. ej. "RF afectado").
- Las celdas `variable` y los conflictos entre fuentes no generan criterio. Prioridad: Tabla 2 (primaria, revisada por pares) por encima de la tabla comparativa (secundaria). Si las dos discrepan en una celda, esa celda queda fuera, como en EXP02. Casos: RYR1-MG, SMA-ST y SMA proximal/distal.

**Clave de ranking (lexicográfica, por candidata; se queda la mejor clave entre subtipos):**
1. `P` = nº de criterios patognomónicos o de alta especificidad cumplidos (desc).
2. `X` = nº de contradicciones (asc).
3. `D` = nº de discriminantes cumplidos (desc).
4. `S` = nº de soportes cumplidos (desc).
5. `E` = nº de criterios evaluables que mencionan a la candidata (desc). Con más evidencia se separan las filas, igual que en EXP06.

**Empates:** las claves idénticas comparten **nivel** (p. ej. "2="). Dentro de un nivel se ordenan alfabéticamente solo para mostrar, y se dice que es un empate. No se rompen empates con nada más.

**Bloques de salida, en este orden:**
- (A) `ranking`: candidatas con E ≥ 2.
- (B) `no_evaluables_con_estos_datos`: E < 2.
- (C) `sin_criterios_suficientes`: candidatas sin ningún criterio en la tabla, hoy **TPM3**. Siempre van al final y nunca se mezclan con el ranking.

Si el bloque A está vacío, se devuelve "no concluyente" **sin posición 1**. Esto corrige el defecto de EXP06, donde salía "posición 1 aunque todo es NO CONCLUYENTE".

**Etiqueta cualitativa por candidata** (sin números):
- `compatible`: P+D ≥ 1 y X = 0.
- `parcialmente compatible`: (P+D+S ≥ 1 y X ≥ 1) o solo S.
- `incompatible`: X ≥ 1 y P+D+S = 0.
- Si no, `no evaluable`.

## 4. Especificación para el programador

### Entrada (JSON)

```json
{
  "id": "P07",
  "meta": {
    "edad_anos": 6, "sexo": "M",
    "secuencia": "T1_TSE",            // "T1_TSE" | "T1_TIRM" | "otra"
    "regiones_cubiertas": ["muslo", "pierna", "pelvis"],
    "origen_grados": "lectura_visual", // "lectura_visual" | "segmentacion" | "irg"
    "lector_ciego": true
  },
  "musculos": {                         // claves = siglas de matriz_wide.csv
    "RF":  {"derecha": 0, "izquierda": 1},
    "TA":  {"derecha": 0, "izquierda": null},
    "SART": {"derecha": null, "izquierda": null}
  },
  "signos": {
    "borde_sol_gemelos": null, "target_RF": null, "VL_periferico_centro_respetado": null,
    "trefoil": null, "AL_hipertrofia": null
  },
  "irg_region": {"muslo": {"derecha": 0.26, "izquierda": 0.36, "estable": true}}  // solo informativo
}
```

Siglas válidas (las de `matriz_wide.csv`): TA, PL, LG, MG, SOL, TP, RF, VM, VI, VL, SM, ST, BF, AM, SART, GRAC, AL, GMAX, GMED, FDL. Hay que rechazar siglas desconocidas, grados no enteros o fuera de 0-4, y textos como "variable" (que deben ir como `null`).

### Salida (JSON y texto)

```json
{
  "ranking": [{"nivel": 1, "empate": false, "candidatos": [
    {"enfermedad": "COL6", "subtipo": "COL6 clásico", "origen": "nucleo",
     "valoracion": "compatible",
     "a_favor": ["C01", "C14"], "en_contra": [], "no_evaluables": ["C02"],
     "clave": {"P": 1, "X": 0, "D": 0, "S": 1, "E": 3}}]}],
  "no_evaluables_con_estos_datos": ["TTN", "TK2"],
  "sin_criterios_suficientes": ["TPM3"],
  "avisos": ["Secuencia T1_TIRM: contraste distinto del de las fuentes"],
  "descargo": "Ordenación por concordancia con patrones publicados. No es un diagnóstico ni una probabilidad."
}
```

Prohibido en la salida: `%`, "probabilidad", "confianza 0.x", puntuaciones decimales y "diagnóstico".

### Reglas de implementación

- Los criterios van en un **fichero de datos** (`criterios.json` o `.csv`) con: id, nodo, tipo, condición, a_favor, en_contra, fuente, cita_textual y confianza. No se escriben dentro del código.
- Un test comprueba que cada `cita_textual` aparece literalmente en su fuente (el mismo patrón que el `assert` de EXP02).
- Con `origen_grados == "irg"` se rechaza la entrada: no hay conversión definida.

## 5. Tabla de criterios (verificables en ficheros del proyecto)

Fuentes: **T2** = `Tabla2_WB-MRI.md` / `tabla_RMS_info.jpg`; **TC** = `informacion_claude/tabla_comparativa_RM.pdf` (= `EXP02.../fuentes/tabla_comparativa_RM.txt`, número de línea). Tipos: **P** = patognomónico o alta especificidad, **D** = discriminante, **S** = soporte, **X** = exclusión (se cumple cuando se observa lo que la fuente niega).

| Id | Condición (evaluable si los datos no son null) | A favor | En contra | Tipo | Fuente y cita | Conf. |
|---|---|---|---|---|---|---|
| C01 | `borde_sol_gemelos` = true y TA conservado | COL6 clásico | — | P | T2 COL6 pierna: "Borde hiperintenso entre sóleo y MG-LG … SPARED: TA"; TC l.32: "gemelos (borde con sóleo)" | media |
| C02 | `target_RF` = true | COL6 clásico | — | P | T2: "RF (sombra vertical)"; TC l.133: "COL6: signo target / sandwich en RF" | media (solo PDF + T2 indirecta) |
| C03 | `VL_periferico_centro_respetado` = true | COL6 clásico | — | P | T2: "VL (banda en «rollo de bizcocho»)"; TC l.26-27: "Vasto lateral (VL) periférico"; "Centro del VL" | alta (Bethlem) |
| C04 | `AL_hipertrofia` = true | SMA | — | P | T2 SMN1: "AL (hipertrofia)", "Aductor largo aumentado de tamaño" | media |
| C05 | `trefoil` = true, o (AM afectado y SART, GRAC, AL conservados y AM > RF) | DMD | — | P | TC l.41-44: "Aductor mayor primero"; "Sartorio, gracilis, aductor largo"; "Patrón trefoil" | media; alta solo para 2-9 años (TC) |
| C06 | SART afectado y RF, AL, GRAC conservados | SEPN1 | COL6 clásico, COL6 temprano, LMNA-EDMD, SMA | P | T2 SEPN1 muslo: "Sartorius > GA, SM, BF, posible VL **SPARED:** RF, AL, gracilis" | media |
| C07 | RF, AL, GRAC conservados y al menos uno de VL, VM, AM afectado | RYR1, SEPN1 | DMD, COL6 clásico | D | T2 RYR1: "VL, VM, GA, SM … **SPARED:** RF, AL, gracilis"; TC l.135: "Diferencian de DMD y COL6 (RF afectado)" | media-alta |
| C08 | SOL afectado y TA, PL, LG conservados | RYR1 | DNM2, TPM2 | D | T2 RYR1 pierna: "Sóleo, TP, flex digit. **SPARED:** TA, peroneo, MG, LG" (MG no se usa por conflicto) | media |
| C09 | MG > LG y SOL afectado y TA conservado | LMNA-EDMD | TK2 | D | T2 LMNA pierna: "MG > LG, sóleo **SPARED:** TA, TP"; TC l.122: "MG > LG" | media |
| C10 | (VL o VM o VI) afectado y AM afectado y GRAC y SART conservados | LMNA-EDMD | — | S | T2 LMNA muslo: "Vastos, GA > RF, isquiotibiales **SPARED:** gracilis, sartorius" | media |
| C11 | GRAC y SART conservados y (RF, VL, VM o VI) afectado y AM afectado | SMA | SEPN1 | D | T2 SMN1 muslo: "GA, cuádriceps **SPARED:** gracilis, ST, sartorius" (ST se excluye por conflicto EXP02) | baja-media |
| C12 | SOL o FDL afectado y MG, LG y TA conservados | SMA | LMNA-EDMD, TK2 | D | T2 SMN1 pierna: "Sóleo, flexor digit. **SPARED:** … MG, LG, TA" | media |
| C13 | AM afectado y AM ≥ grado de todos los cuádriceps evaluables | DMD | — | S | TC l.41-42: "Aductor mayor primero; después cuádriceps" | media |
| C14 | TA conservado con SOL, MG o LG afectado | COL6, RYR1, LMNA-EDMD, SMA | — | S | T2: "SPARED: TA" en las filas COL6, LMNA, RYR1 y SMN1 | media (poco específico) |
| C15a | GMED > GMAX | LAMA2, SMA, LMNA-L-CMD | COL6 clásico, SEPN1 | D | TC l.58-59: "LAMA2: glúteo menor y medio > mayor"; T2 SMN1 pélvica "Glu med, m > GluM"; T2 L-CMD "Glu med, m > M"; T2 COL6 "Glu M > Glu med" | media |
| C15b | GMAX > GMED | COL6 clásico, SEPN1, TK2 | LAMA2, SMA, LMNA-L-CMD | D (TK2: S) | T2 COL6 "Glu M > Glu med"; T2 SEPN1 pélvica "Glu M"; TC l.82: "TK2 … Glúteo mayor" | media; baja para TK2 |
| C16 | RF, VL, VM y VI afectados y SART, GRAC y ST conservados | LAMA2 | — | S | TC l.60-61: "grasa difusa en cuádriceps"; l.58-59: "Sartorio, gracilis, semitendinoso (LAMA2-CMD)" | media-baja |
| C17 | GMAX, VL, AM y SOL afectados y GRAC y SART conservados | TTN | — | S | TC l.95-96: "Glúteos, VL, aductor mayor, sóleo, gemelos"; "Gracilis, sartorio" | baja |
| C18 | LG > MG y VL afectado | TK2 | LMNA-EDMD, DNM2 | S | TC l.82-84: "VL periférico, cabeza lateral del gemelo"; T2 LMNA y DNM2: "MG > LG" | baja |
| C19 | RF afectado (≥3) | COL6 clásico, DMD | RYR1, SEPN1, COL6 temprano, LMNA-L-CMD | X | T2: "SPARED: RF" en RYR1, SEPN1, COL6 temprano y L-CMD; TC l.135 | media-alta |
| C20 | GRAC afectado (≥3) | — | COL6, DMD, LAMA2, LMNA-EDMD, RYR1, SEPN1, SMA, TTN, DNM2 | X | T2 y TC: gracilis conservado en todas esas filas | media |
| C21 | SART afectado (≥2) | SEPN1, RYR1 atípico | COL6, DMD, LAMA2, LMNA-EDMD, SMA, TTN, DNM2 | X | T2 RYR1 atípico: "Sartorius, ST"; T2/TC: sartorio conservado en el resto | media |
| C22 | Gradiente regional pierna > muslo (solo con grados visuales por región; desactivado con IRG) | DNM2, TPM2, RYR1 atípico, LMNA-L-CMD | SEPN1, LMNA-EDMD, GAA, LAMA2 | S | T2 muslo/pierna: DNM2 2/3 vs 4; TPM2 1/2 vs 2/3; SEPN1 3 vs 1/2; LMNA-EDMD 3 vs 2; GAA 3 vs 2; TC l.61: LAMA2 "Afectación proximal" | baja |
| C23 | SM > ST y SART y GRAC conservados y MG > LG | DNM2 | — | S | T2 DNM2: "SM > ST > VI > VL **SPARED:** sartorius, gracilis"; "MG > LG" | media |
| C24 | TA afectado (≥2) | DNM2, RYR1 atípico | COL6 clásico, LMNA-EDMD, RYR1, SMA | D | T2 DNM2 pierna "Sóleo, TA, peroneo"; RYR1 atípico "Peroneo > TA"; "SPARED: TA" en COL6, LMNA, RYR1 y SMN1 | media |
| C25 | PL y SOL afectados con RF ≤ 2 | TPM2 | — | S | T2 TPM2: "Ext digit., sóleo, peroneo"; muslo "1/2 RF" | baja |
| C26 | AL afectado (≥2) y `AL_hipertrofia` ≠ true | GAA | COL6, DMD, RYR1, SEPN1 | D | T2 GAA: "GA, AL, BF, SM"; T2 y TC: AL conservado en COL6, RYR1 y SEPN1; TC l.42 DMD | media |

Notas:
- **SMA proximal/distal:** T2 (muslo 3 > pierna 2/3) y TC l.89 ("distal > proximal en figura 7 (no legible)") se contradicen. No genera criterio.
- **RYR1-MG:** TC l.65 dice "gemelo medial" y T2 dice "SPARED: … MG". No genera criterio.
- **TPM3:** no tiene ningún criterio, va al bloque C.
- **TK2 y TTN:** solo soporte. No pueden quedar por encima de una candidata con P o D salvo que esta tenga contradicciones.

### Conocimiento de literatura no incluido (para validar antes de añadir) **[sin verificar]**

- TPM3 (miopatía con desproporción de tipos de fibra): no recuerdo un patrón muscular fiable. No se añade nada.
- TK2: se ha descrito afectación precoz de sartorio y glúteo mayor (Domínguez-González et al., ~2019).
- Titinopatías: afectación de isquiotibiales y semitendinoso.
- DMD: el gracilis y el sartorio se conservan hasta tarde; los tres puntos de este bloque se han dado por sabidos, sin comprobarlos.
- Hay que comprobar cada uno contra los PDF de `Info/` antes de convertirlo en regla.

## 6. Auditoría de la idea: riesgos y trampas

1. **Circularidad (n=1 por enfermedad).** El diagnóstico está en el nombre de la carpeta. Si el equipo gradúa músculos o retoca reglas mirando a los 9 pacientes, el 9/9 está garantizado y no significa nada. Mitigación: congelar `criterios.json` (commit con hash) **antes** de leer, y hacer la lectura a ciegas con códigos. Todo cambio posterior va a un log con su motivo y se presenta como "ajuste a posteriori".
2. **Sin validación posible.** Con 9 casos de 9 clases no hay estimación de acierto. `PLAN_EXPERIMENTOS.md` l.38 ya lo prohíbe: "Prohibido reportar porcentajes de acierto…".
3. **Los datos no alimentan el árbol.** El IRG es regional, relativo a la propia región (M_ref por serie) e incoherente en lateralidad entre series (lmna). No hay grado por músculo (EXP01/01b no aprobados). Sin lectura visual, el árbol solo se puede demostrar con perfiles prototipo, que también son circulares.
4. **dmd con T1 TIRM.** El contraste no es el de las fuentes (la TC dice que la mayoría de imágenes de los artículos son T1 TSE). Hay que avisar y nunca usar su IRG. La lectura visual de grasa en TIRM puede no ser equivalente **[sin verificar]**.
5. **Edad y estadio.** Las fuentes describen estadios (COL6 temprano y clásico; DMD "progresivo con la edad"). Hay niños de 2 años (tpm3) y 5 años (dmd, tk2, ttn), en los que se esperan pocos cambios. Una ausencia de afectación no excluye. Por eso las exclusiones solo se disparan con afectación observada, nunca con conservación.
6. **Cobertura desigual.** tpm3 y ttn tienen una sola serie; col6 no tiene muslo medible por IRG; nadie tiene pelvis con IRG. Muchas candidatas caerán en "no evaluable". Es correcto y hay que mostrarlo, no esconderlo.
7. **Sesgo de cobertura de las fuentes.** Las candidatas con más criterios (COL6, RYR1, LMNA) tienen más oportunidades de puntuar. La clave pone primero P y X, no el total, pero el sesgo sigue ahí. Hay que mencionarlo.
8. **El ranking parece una probabilidad.** Prohibido dar números de confianza o porcentajes. Hay que mostrar empates, el nivel compartido y las razones (ids de criterio con cita).
9. **Fuente secundaria.** La TC es una síntesis del equipo. Si una TC entra en conflicto con T2, gana T2. Los criterios con solo TC llevan confianza ≤ media.
10. **Errores de transcripción.** Hay que ignorar el "gracilis" en la pierna de SMN1. "GA" = aductor mayor (EXP02).

**Lo que el entregable NO debe afirmar:**
- Que diagnostica o "acierta X de 9".
- Que da una probabilidad o confianza numérica.
- Que el IRG es una fracción grasa o un grado Mercuri.
- Que TPM3, TK2 o TTN se distinguen.
- Que las reglas están validadas clínicamente.
- Que lo leído en dmd (TIRM) equivale a T1 TSE.

## 7. Veredicto

**Viable con cambios, como demostrador explicable. No viable tal como está si se espera aplicarlo a los 9 pacientes con los datos actuales.** Cambios:
1. Entrada = lectura visual por músculo (Mercuri 0-4 + 5 signos), a ciegas y con los criterios congelados antes. El IRG solo como contexto.
2. Lista de decisión con clave lexicográfica, niveles con empate y 3 bloques (ranking, no evaluable, sin criterios), en lugar de un árbol rígido.
3. Añadir los distractores de Tabla 2 (SEPN1, DNM2, TPM2, GAA).
4. Criterios en un fichero de datos, con cita literal comprobada por un test.
5. La demostración tiene dos partes, (a) perfiles prototipo de T2, etiquetados "consistencia interna, circular", y (b) los pacientes leídos a ciegas, explicados uno a uno, sin agregar.

## 8. Tests obligatorios

1. **Determinismo:** la misma entrada da la misma salida, byte a byte (JSON con `sort_keys`).
2. **Invarianza a permutaciones:** el resultado no cambia al reordenar las claves de `musculos`, `signos`, las filas de `criterios.json` o la lista de candidatas.
3. **Invarianza de lado:** intercambiar derecha e izquierda no cambia el ranking (se usa el máximo de los lados).
4. **Sin probabilidades:** una regex sobre la salida (JSON y texto) no encuentra `%`, `probab`, `confianza: 0.` ni decimales en el ranking.
5. **Citas:** cada `cita_textual` aparece literalmente en su fuente (`Tabla2_WB-MRI.md` o `fuentes/tabla_comparativa_RM.txt`), y cada criterio tiene fuente y al menos una candidata.
6. **Entrada vacía** (todo `null`): el bloque A está vacío, la salida dice "no concluyente" y nadie tiene nivel 1.
7. **TPM3 siempre** en `sin_criterios_suficientes`, con cualquier entrada.
8. **Huecos:** un criterio con un músculo obligatorio `null` aparece en `no_evaluables` y no cambia P, X, D ni S.
9. **Monotonía:** pasar un músculo de `null` a un valor que cumple un criterio a favor de K nunca baja a K de nivel. Uno que dispara una exclusión de K nunca la sube.
10. **Empates:** dos candidatas con la misma clave comparten nivel y llevan `empate: true`. Las claves distintas no comparten nivel.
11. **Prototipos (circular, declarado):** el perfil construido desde la fila T2 de COL6 clásico, RYR1, LMNA-EDMD, SMN1, SEPN1 y DNM2 deja a esa candidata en el nivel 1 (sola o con empate declarado).
12. **Validación de entrada:** se rechazan siglas desconocidas, grados de 5, 2.5 o −1, el texto "variable" como grado y `origen_grados = "irg"`.
13. **Avisos:** con `secuencia = "T1_TIRM"` aparece el aviso de contraste. Con edad ≤ 3 aparece el aviso de estadio temprano.
14. **Subtipos:** el gen toma la mejor clave de sus subtipos e informa `subtipo`. COL6 temprano y COL6 clásico no aparecen como dos genes.
15. **Conflictos:** no existe ningún criterio que use RYR1-MG, SMA-ST, el gradiente de SMA ni el gracilis en la pierna de SMN1.
