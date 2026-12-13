# Cómo sacar grados 0-4 por músculo y los 5 signos para arbol.py

Fecha: 2026-12-12. Base: `NOTAS_OPUS_GRADOS.md` (citada como N §) y `LITERATURA_GRADOS.md` (citada como L). Todo lo que aquí se afirma sale de esas dos notas. No se ha ejecutado código ni `arbol.py`. Las horas son estimaciones de Opus.

## 1. Resumen

- **Recomendación:** (1) pedir hoy a Vall d'Hebron (VdH) el Mercuri por músculo o sus informes; (2) vía principal, lectura visual a ciegas por dos lectores con protocolo congelado, 14 músculos y 5 signos; (3) probar MuscleMap 1-2 h en CPU, solo como ayuda de localización; (4) no convertir ninguna medida automática en grado sin calibración.
- **Por qué:** es la única vía que alimenta `arbol.py` de forma defendible en 2-4 h (N §0, §3).
- **Presentación:** como "lectura de no expertos, a ciegas, con acuerdo medido", nunca como Mercuri clínico (N §0 punto 2).
- **Descartadas como fuente de grados:** clasificador directo, VLM/LLM y atlas o registro entre pacientes (N §2.4, §2.5, §2.6).

## 2. El problema

- `arbol.py` necesita grado 0-4 por músculo y lado (afectado si ≥2, conservado si ≤1, máximo de los dos lados) y 5 signos booleanos (N §1).
- Hoy no hay grado por músculo. EXP01/01b no dieron músculo individual; MuscleSense multiclase falló (N §1, §2.2).
- El IRG de EXP05b es por región y serie, relativo a la propia región, con lateralidad incoherente entre series (lmna) y valores >1 (ttn). No se puede graduar (N §1; AUDITORIA §2).
- No hay datasets públicos con imágenes de nuestras enfermedades en niños. Solo hay una tabla de TTN en adultos (N §1).
- Sin una lectura visual por músculo, el árbol no se puede aplicar a los pacientes reales (N §2.2 y §4).

## 3. Vías

| Vía | Viabilidad | Horas (estimación de Opus) | Riesgos | Validación | Qué desbloquea | Decisión |
|---|---|---|---|---|---|---|
| Lectura visual a ciegas, 2 lectores (N §2.1) | Alta | 0,75 h preparación; 1,5-4 h por lector (en paralelo); 0,5 h análisis | Lectores no expertos en la frontera 1 frente a 2; sesgo de confirmación; anclaje si ven una máscara antes; error de lado | Kappa ponderado, ±1, kappa intralector, estabilidad del ranking | Casi todo el árbol | **Adoptada** (MVP) |
| Variante: leída por un clínico de VdH (N §3) | Alta si hay tiempo del clínico | 1-1,5 h del clínico | Disponibilidad | Igual, más acuerdo con lectores del equipo | Igual, con más credibilidad | **Adoptada** si se consigue |
| Segmentación automática + medida + conversión (N §2.2) | Baja-media: MuscleSense ya falló; MuscleMap no probado | 1-2 h de prueba; 3-6 h los 9 casos y código | Infra-segmentación de músculos grasos; conversión sin calibrar; no validado en T1 TSE pediátrica (L10-L12 sin respuesta) | Inspección visual, coherencia L/R, correlación con la lectura. No valida el grado | Nada sin calibrar | **Probar** MuscleMap como ayuda y como índice relativo. MuscleSense **descartado**. nnUNet de pierna, secundario (CC BY-NC, entrenado con mDixon). TotalSegmentator de muslo, opcional (licencia) |
| Semiautomática: ROI manual + medida (N §2.3) | Media-alta | ~500 ROI; 4-6 h por persona (2-3 h con 1 corte) | Elección del corte; quien dibuja ve la imagen y también debe estar ciego | ICC entre dos dibujantes (reproducibilidad, no exactitud) | Medida semicuantitativa por músculo | **Probar** en el plan ideal, no en el MVP |
| Clasificador directo (N §2.5) | Nula: sin etiquetas de nuestras enfermedades | — | Circularidad; minúsculo | — | Nada | **Descartada** |
| VLM/LLM (N §2.6) | Prohibida por la regla (a) de `PLAN_EXPERIMENTOS.md` (nada sale a internet salvo MareNostrum5); sin validación en pierna pediátrica | 1-2 h | Alucinación en músculos finos; fuga del diagnóstico; no determinista | Solo como tercer lector local | Nada; no entra al árbol | **Descartada** como fuente. Experimento opcional solo en local y si el equipo lo autoriza |
| Atlas o registro entre pacientes (N §2.4) | Baja | 3-6 h | Falla en músculos patológicos (esperable, sin verificar) | Visual | Nada fiable | **Descartada**, salvo como inicialización para corregir a mano |
| Pedir a VdH Mercuri o informes (N §2.7) | Depende de VdH | 15 min de petición; 30-60 min de clínico | Retraso; informes escritos con el diagnóstico genético (sesgo de incorporación) | Es la propia referencia | Todo el árbol; valida el resto | **Adoptada**, en paralelo; la envía el usuario o el equipo |
| Híbridos (N §2.8) | Según vías | Según vías | Según vías | Según vías | H1 y H2 y H3 | **H1 adoptado** (lectura + VdH). **H2** en plan ideal. **H3** solo si la calibración pasa §6 |

## 4. Plan

### 4.1 Plan mínimo viable (2-4 h)

| Paso | Qué | Quién | Tiempo |
|---|---|---|---|
| 0 | Pedir a VdH el Mercuri o los informes; 30-60 min de un clínico | Usuario | 15 min, en paralelo |
| 1 | Congelar: commit de `criterios.json`, `arbol.py`, el protocolo y los formularios vacíos; anotar el hash | Custodio | 10 min |
| 2 | Crear ítems por serie-región con códigos aleatorios; quitar metadatos; guardar la clave fuera del repo | Custodio | 30 min |
| 3 | Hoja de ayuda: escala, cortes, láminas de atlas público, instrucciones de lado | Quien no lee | 20 min, en paralelo con 2 |
| 4 | Lectura de L1 y L2 en paralelo, 14 músculos y 5 signos, sin máscara automática | L1, L2 | 1,5-3 h |
| 5 | Acuerdo y consenso (§5.5, §7) | Analista | 20 min |
| 6 | Desenmascarar; 3 JSON por paciente (L1, L2, consenso); `arbol.py` tres veces; tabla de estabilidad | Analista | 20 min |
| 7 | Texto para la presentación, con fugas declaradas | Equipo | 15 min |

En paralelo y sin bloquear el MVP, si hay CPU: MuscleMap sobre lmna (3 series), comprobando a ojo si etiqueta bien RF, AL, GRAC y SOL (N §6.1).

**Alcance del MVP (N §3.3, lectura de Opus sin ejecutar):**
- Músculos (14): RF, VL, VM, AM, AL, GRAC, SART, SOL, MG, LG, TA, PL, GMAX, GMED.
- Signos (5): `borde_sol_gemelos`, `target_RF`, `VL_periferico_centro_respetado`, `trefoil`, `AL_hipertrofia`.
- Criterios evaluables según N: C01 a C15 (C15a/b solo en casos con pelvis), C18, C19, C20, C21, C24, C25, C26.
- No evaluables: C16 (necesita VI y ST), C22 y C23 (necesita SM y ST).
- C17: la nota dice a la vez "no evaluable" y "evaluable si hay pelvis". Hay que aclararlo antes de ejecutar.
- TPM3 no tiene ningún criterio: va al bloque `sin_criterios_suficientes` (AUDITORIA §3).
- **Comprobación pendiente:** ejecutar `arbol.py` con la plantilla de lectura visual para confirmar esta lista. La plantilla (`plantilla_lectura_visual.json`) no se ha revisado en esta tarea.
- Si sobra tiempo: añadir VI, ST, SM, BF, TP y FDL para completar C16, C23 y C12 (N §3.3).

### 4.2 Plan ideal (días)

1. Mercuri por músculo de un radiólogo de VdH, a ciegas y con nuestro formulario, o sus informes, como referencia.
2. Dos lectores del equipo y un clínico: acuerdo entre los tres e intralector.
3. MuscleMap (y nnUNet de pierna como segunda opinión) en los 9 casos, con corrección manual de máscaras en 3D Slicer por una persona ciega.
4. Medida de §6 (N4, referencias locales, FAG) en los músculos; ICC entre dos correctores.
5. Calibración con validación cruzada por paciente frente al radiólogo, con el criterio de aceptación de §6.
6. Árbol con tres entradas (radiólogo, consenso, automática calibrada) y comparación del ranking.
7. Controles con el mismo protocolo, para una referencia externa de atrofia normal (pregunta a VdH).
8. Comparar las descripciones generadas con los informes reales de VdH (paso 5 del reto).

## 5. Protocolo de lectura a ciegas

**Roles (N §4.1)**
- **Custodio:** no lee. Prepara ítems, genera códigos y guarda la clave `clave_ciego.csv` fuera del repo, o cifrada.
- **L1 y L2:** no deben ser quienes redactaron `criterios.json` ni la tabla comparativa. Si solo hay miembros del equipo que conocen los patrones, se declara.
- **Analista:** recibe formularios, calcula el acuerdo y desenmascara al final.

**Congelación antes de leer (N §4.2)**
- Commit en `PP` con `criterios.json`, `arbol.py`, el protocolo y el formulario vacío. Se anota el hash.
- Las reglas de consenso se fijan antes de leer.
- Cualquier cambio posterior va a un log con su motivo, como "ajuste a posteriori".

**Qué recibe el lector (N §4.3)**
- Ítems = serie-región (pierna, muslo o pelvis, según el rango de cortes). Son unos 25-35.
- Cada ítem tiene un código aleatorio de 4 caracteres (generado con `secrets`, no derivado del nombre del caso). Se presentan en orden aleatorio, mezclando pacientes.
- Formato: NIfTI ya convertido, renombrado `<código>.nii.gz`, con la región recortada y R/L visibles.
- No se entregan: `SeriesDescription`, edad, sexo, peso, fecha, `StudyDescription`. Antes hay que comprobar que la cabecera NIfTI (`descrip`) no lleva descripción.
- Material: escala y descriptores (§5.3); una lámina por región con anatomía de atlas público o de un esquema, nunca de un paciente; instrucción de anotar el lado anatómico del paciente, no el de la pantalla (N §2.6 y §4.3).

**Cortes de referencia (N §4.4)**
- El lector recorre todos los cortes del ítem y gradúa la impresión global del músculo. Anota el índice del corte más representativo.
- Niveles orientativos: pelvis, ala ilíaca (GMED) y cabeza femoral (GMAX); muslo proximal (AL, AM, SART, GRAC, RF proximal); muslo medio (RF, VL, VI, AM, SM, BF, ST, SART, GRAC); muslo distal (VM); pierna proximal (MG, LG, SOL, TA, PL); pierna media (SOL, TA, FDL, PL).
- En niños pequeños los músculos finos ocupan pocos píxeles y cortes. Si el músculo no se distingue con seguridad, se anota **NE** (`null`). **Nunca 0.**

**Escala (N §4.5; ver aviso)**
- Escala entera 0-4 con descriptores basados en Mercuri. Grado 1 (trazas) es conservado; grado 2 (afectado) es el límite a vigilar. Si hay duda entre 1 y 2, se marca "dudosa".
- Los porcentajes de los descriptores son **[sin verificar]**.
- **Aviso de escala:** la versión de Fischer citada por Sakr 2021 tiene 6 niveles (0-5), con 5 = atrofia, y cortes distintos (2 = menos del 50 %; 3 = 50 % o más; 4 = 99 % o más) **[sin verificar: fuente secundaria]**. Antes de leer hay que decidir cómo se mapea a nuestro 0-4. Mercuri 2002 no está verificado (L §1).

**Formularios (N §4.6)**
- `grados_<lector>.csv`: `item, lector, musculo, lado, grado, seguridad, corte_ref, comentario`. Ejemplo: `K7Q2, L1, MG, derecho, 2, dudosa, 14, "borde más brillante"`.
- `signos_<lector>.csv`: `item, lector, signo, lado, valor, seguridad, corte_ref`. `valor` ∈ {si, no, NE}. Cada signo se lee en el ítem de su región.
- `comparaciones_<lector>.csv` (opcional): `>`, `=` o `<` para los pares de los criterios (MG frente a LG, GMED frente a GMAX, AM frente a RF, SM frente a ST). Sirve de control de coherencia.
- `item_meta_<lector>.csv`: calidad, artefactos, hora de inicio y fin.
- Si se usa MuscleMap: primero la lectura sin máscara, guardada. Después se ven los contornos y se corrigen solo errores de identificación, marcando `comentario: "corregido tras máscara"`.

**Doble lectura e intralector (N §4.6)**
- L1 y L2 leen en paralelo, de forma independiente.
- El custodio repite el 20 % de los ítems con otro código, mezclados al final.

**Consenso (N §4.7, fijado antes)**
- Grado: si L1 = L2, ese valor. Si difieren en 1, una discusión breve sin desenmascarar; si no hay acuerdo, se toma el menor. Si difieren en 2 o más, NE.
- Un NE de un lector y un número del otro: se toma el número, con seguridad "dudosa".
- Signos: `true` solo si los dos dicen sí; `false` solo si los dos dicen no; en otro caso `null`.

**Fugas del ciego que no se pueden eliminar (declararlas, N §4.3 y §7)**
- dmd: el contraste TIRM se reconoce. Su ítem va al final, marcado como "contraste distinto". Su lectura se informa aparte.
- tpm3 (2 años): el tamaño delata al paciente.
- tk2: hay una serie `tibia-2` repetida. Leer solo una.
- sma: `StudyDescription` "whole body" frente a "extremitat inferior" delata el caso. Hay que quitarlo.
- Lectores que ya conocen los patrones del árbol: declararlo.

**Quién no puede leer:** el custodio; quien redactó `criterios.json` o la tabla comparativa; y el analista, que solo recibe formularios (N §4.1).

**Qué no debe afirmar el entregable (N §9):** que la lectura del equipo es un Mercuri clínico; que el índice automático es una fracción grasa o un grado sin calibrar; que la lectura fue ciega sin declarar las fugas; que un VLM ha leído o validado algo.

## 6. Convertir una medida automática en grado (solo si se hace)

> **Advertencia.** Ningún umbral de esta sección está validado. La T1 TSE no es cuantitativa: depende de TR y TE (desconocidos, `RepetitionTime`=0), de la inhomogeneidad B1, de la normalización de bobina y del volumen parcial de 8,4 mm. Mercuri es una valoración de extensión y textura, no de intensidad media (N §5 y AUDITORIA §1). Sin calibración externa, la salida se llama **`indice_relativo`** y **no entra al árbol**.

**Pasos (N §5.1 a §5.4)**
1. Entrada: máscara por músculo y lado (MuscleMap corregida o ROI manual), T1 y máscara de cuerpo. dmd (TIRM) excluido por defecto.
2. Corrección N4 por serie dentro de la máscara de cuerpo. Erosión en el plano (1-2 vóxeles, nunca en z). Descartar el primer y el último corte. Si quedan menos de 50 vóxeles, NE.
3. Comprobar el lado anatómico con la geometría LPS.
4. Referencia de grasa, F_ref: mediana del anillo de grasa subcutánea de la misma pierna y corte.
5. Referencia de músculo sano, M_ref, por orden de preferencia: (a) externa, de controles con el mismo protocolo, que es la única no circular; (b) mediana del músculo marcado como 0 por el lector, semicircular; (c) p10 automático, que falla en enfermedad difusa y mide heterogeneidad, no gravedad.
6. `s` = (I − M_ref) / (F_ref − M_ref), recortado a [−0,5; 1,5].
7. Medida preferida: FAG, fracción de área grasa (vóxeles con `s` > 0,5, o probabilidad > 0,5 en un GMM de 2-3 componentes). Secundaria: mediana de `s`. El área de sección solo sirve para comparar entre lados o músculos.

**Cortes provisionales (N §5.5):** la tabla de la nota son marcadores de posición, sin base. No se usan.

**Calibración (N §5.6)**
1. Referencia: el Mercuri de VdH (lo ideal) o el consenso L1 más L2 (aceptable, declarado).
2. Ajustar 4 cortes ordinales sobre FAG maximizando el kappa ponderado, o un modelo logit acumulado. Validación cruzada dejando **un paciente fuera** (no un músculo).
3. **Criterio de aceptación, fijado antes de ver datos:** kappa ponderado de la medida frente a la referencia ≥ kappa L1-L2 − 0,1, y kappa de la dicotomía afectado/conservado ≥ 0,6. El umbral es arbitrario y se declara. Si no se cumple: `indice_relativo`.
4. Con 9 pacientes la calibración es frágil. Se informa como "coherente con la lectura en estos casos", no como validada.
5. Con consenso como referencia, la medida hereda los sesgos de los lectores. Hay que decirlo.

**Signos con apoyo automático (N §5.7; nunca solos)**

| Signo | Automatizable | Cómo, si hay máscara | Fiabilidad esperada |
|---|---|---|---|
| `trefoil` | Sí, derivado de grados | Ya es la alternativa de C05 (AM afectado; SART, GRAC, AL conservados; AM > RF). Basta con los grados | Depende de los grados |
| `VL_periferico_centro_respetado` | Parcial | Perfil radial de `s` dentro del VL. El umbral de anillo frente a núcleo está inventado | Media, si la máscara del VL es buena |
| `target_RF` | Parcial, difícil | Perfil radial en la aponeurosis del RF. El RF de un niño mide 15-30 píxeles | Baja |
| `borde_sol_gemelos` | Difícil | Banda de 2-3 vóxeles en la interfaz. Se confunde con fascia por volumen parcial | Baja; mejor visual |
| `AL_hipertrofia` | Difícil | Razón de áreas AL frente a AM o al contralateral. Sin normas pediátricas | Baja; visual |

## 7. Validación sin verdad de referencia

- **Kappa ponderado cuadrático L1-L2** sobre pares (músculo, lado, ítem) con grado numérico en ambos. IC por bootstrap **por ítem o paciente**, no por músculo, porque las observaciones están agrupadas (L19 sin respuesta). También kappa de la dicotomía afectado/conservado, que es la que usa el árbol.
- **Acuerdo exacto y ±1.** Proporción de NE por músculo: indica qué músculos no se pueden leer en niños pequeños.
- **Kappa intralector** con el 20 % de ítems releídos.
- **Estabilidad del ranking** por paciente, con L1, L2 y consenso: igual; cambia el nivel 1; cambia otra cosa. **Un ranking que cambia entre lectores no es concluyente, y eso es un resultado** (N §4.7).
- Referencia de escala, no de nuestro caso: Lollert et al. 2018 da kappa de 0,85-0,89 para Mercuri en adultos (L §3).
- El kappa mide acuerdo, no exactitud. No se informan porcentajes de acierto (PLAN_EXPERIMENTOS, regla d).

## 8. Lo que dice la literatura

Todo lo de esta sección es **[abstract]** o **[snippet]** salvo que se indique. No se ha verificado ninguna cifra en texto completo (L, "Advertencia clave").

**8.1 Escala y variantes (L1)**
- Mercuri 2002, escala original: **no localizada** [no verificada]. Sin PMID.
- Mercuri E et al. 2005, PMID 15792870 [abstract]: 19 pacientes con COL6 (Ullrich y Bethlem), escala T1 en gemelos y muslos.
- Mercuri E et al. 2003, PMID 12921792, DOI 10.1016/s0960-8966(03)00091-9 [abstract]: patrón selectivo en muslo en Ullrich.
- Fischer 2008 (versión de 6 niveles): solo citada vía Sakr HM et al. 2021, PMID 34481707 [sin verificar: fuente secundaria]. Referencia completa [no visto]. Sakr 2021 usa esa versión en 37 músculos de niños con LAMA2 [abstract].
- Kim HK et al. 2013, PMID 23666207 [abstract]: escala 0-4 en pelvis y muslo en niños con DMD. Es la referencia pediátrica más directa de una escala 0-4.
- Polavarapu K et al. 2016, PMID 27666775 [abstract]: "Mercuri staging" en T1 en 50 niños con DMD.
- Goutallier: original no localizado [sin verificar]. Sus grados no equivalen a Mercuri en pierna.

**8.2 Equivalencia visual frente a fracción grasa (L2)**
- **No se encontraron umbrales de FF por grado** para pierna. Hay que calibrar con datos propios.
- Wokke BH et al. 2013, PMID 23292884 [abstract]: escala visual en T1 frente a Dixon en DMD. Sin cifras leídas.
- Alizai H et al. 2012, PMID 22411305 [abstract]: Goutallier en T1 frente a FF en pantorrilla, en adultas posmenopáusicas.
- Schlaeger S et al. 2021, PMID 34201303 [abstract, parcial]: PDFF de muslo frente a grado semicuantitativo. Cifras no leídas.
- Fischer MA et al. 2014, PMID 24604216 [abstract]: Dixon cuantifica mejor que la visual. Adultos.

**8.3 Fiabilidad (L3, L4)**
- Lollert A et al. 2018, PMID 29315315 [abstract]: kappa ponderado 0,85-0,89 para Mercuri (psoas y paraespinales). Adultos con Pompe.
- Slabaugh MA et al. 2012, PMID 22753846 [abstract]: Goutallier de hombro; interobservador 0,61 e intraobservador 0,70.
- Lee D et al. 2020, PMID 32517756 [abstract]: hombro; ICC 0,977 por umbral frente a 0,798 con Goutallier. Correlación con espectroscopia R² = 0,83.
- Morrow JM et al. 2024, PMID 39060637 [abstract]: umbrales de Dice entre observadores de segmentación manual de pierna: >0,87 en muslo y >0,92 en gemelos.
- **Pediatría:** ningún kappa para grados de grasa. L4 (lectura ciega y cambio de acuerdo) sin respuesta.

**8.4 Segmentación automática (L10 a L12, L14)**
- Hostin MA et al. 2023, PMID 37025028 [abstract]: cómo la grasa degrada la segmentación DL en enfermedad neuromuscular. **Leer primero**, en texto completo.
- Zhu J et al. 2021, PMID 34545647 [abstract]: niños; 11 músculos de pierna; DSC 0,90 en niños típicos y 0,85 con parálisis cerebral. Es la referencia pediátrica más útil.
- Gadermayr M et al. 2018, PMID 29269318 [abstract]: segmentación en T1 con infiltración grasa. Es la modalidad más cercana.
- Aringhieri G et al. 2024, PMID 39051284 [abstract]: muslo en T1 en distrofias, con grasa subcutánea.
- Verdu-Diaz J et al. 2026, DOI 10.1038/s41598-026-67926-8 [abstract]: generalización entre sitios. Revisar si hay código.
- Tam K et al. 2024, PMID 39731189 [abstract]: flujo de código abierto. Candidato sin entrenar.
- Agosti A et al. 2022, DOI 10.1007/s10334-021-00967-4 [abstract]: FSHD. Dataset Zenodo 6985330 [snippet]: **no está claro si tiene etiquetas de grasa**.
- **Sin buscar por nombre:** MuscleMap, TotalSegmentator MR y el modelo de Stanford. Sus datos de entrenamiento, edades y licencia de pesos siguen sin verificar (L10, L14 sin respuesta).

**8.5 Clasificación directa (L13)**
- Verdú-Díaz J et al. 2020, PMID 32029545 [abstract]: usa Mercuri por músculo como entrada de un clasificador de distrofias. Enfoque diagnóstico.
- Huysmans L et al. 2025, PMID 41074777 [abstract]: clasifica la enfermedad desde muslo, no el grado por músculo.
- **No se encontraron** modelos publicados que predigan Mercuri desde T1 con pesos abiertos.

**8.6 LLM o VLM**
- Kurtulus D et al. 2026, PMID 43046173 [abstract]: LLM frente a especialistas en graduación lumbar paraespinal. Ni pierna ni niños. Fiabilidad no leída en texto completo.
- No se encontró ningún estudio de VLM o LLM sobre Mercuri en pierna.

**8.7 Física de la señal (L5 a L9)**
- Larmour S et al. 2016, PMID 26860524 [abstract]: la grasa sesga la T1 medida con MOLLI y SASHA.
- Foulkes SJ et al. 2025, PMID 39854265 [snippet]: enmascarar la grasa de forma binaria en T1 es una aproximación poco precisa.
- **No se encontró** validación pediátrica de umbrales Otsu, k-means o GMM en T1 espín-eco frente a Dixon (L §6). Sin respuesta para L6 a L9.

**8.8 Patrones de afectación (L15 a L18)**
- Son hipótesis orientativas. La mayoría vienen de adultos o de pacientes mixtos. No usarlas como reglas sin revisar el texto (AUDITORIA §5).
- COL6: Fu J et al. 2016, PMID 27453230 [abstract]: aductor mayor y glúteo mayor muy infiltrados; recto interno, aductor largo y sartorio con infiltración baja.
- DMD, trefoil: Xie Z et al. 2019, PMID 31747956 [abstract]: 21 de 22 DMD. Definición de la hoja y el fruto: Xie Z et al. 2024, PMID 38486238 [snippet].
- RYR1: Klein A et al. 2011, PMID 21911697 [abstract]: vastos y glúteo afectados; recto anterior y aductor largo preservados.
- LMNA: Gómez-Andrés D et al. 2018, PMID 30066418 [abstract]: gemelo medial y vastos.
- TK2: Domínguez-González C et al. 2022, PMID 35286480 [abstract]: glúteo mayor, gemelo medial y sartorio.
- TPM3: Perry L et al. 2023, PMID 37265148 [abstract]: difuso en muslo; sóleo y tibial anterior afectados.
- TTN: Gómez-Andrés D et al. 2025, DOI 10.1111/ene.70348 [abstract]: TMD con tibial anterior; HMERF con semitendinoso.
- LAMA2: Sakr HM et al. 2021, PMID 34481707 [abstract].
- SMA: Otto LAM et al. 2020, DOI 10.1002/nbm.4357 [abstract]: patrón anterior en tipo 2, con vastos muy afectados.
- **No encontrado:** definiciones operativas en niños de los signos (L15); si el grado 1 aparece en niños sanos (L16); patrones pediátricos de TPM3, TK2 y TTN (L17).

**8.9 Estadística (L19)**
- **No encontrado** cómo calcular el IC del kappa ponderado con datos agrupados por paciente, ni el n mínimo.

**8.10 Lo que NO se encontró (resumen)**
1. Mercuri 2002, con definiciones exactas por grado.
2. Referencia completa de Fischer 2008 (solo citada).
3. Umbrales de FF por grado Mercuri en pierna.
4. Kappa de Mercuri en pediatría.
5. El repositorio `nnUNet_MRI_leg_muscles` por ese nombre. Hay que comprobarlo en `ELECCION.md`.
6. MuscleMap, TotalSegmentator MR y Stanford: no buscados por nombre.
7. Goutallier pediátrico.
8. Clasificación DL de pierna pediátrica.
9. Dataset público con etiquetas por músculo.

## 9. Acciones concretas

**Para el usuario:**
1. Pedir a VdH, por orden: (a) Mercuri por músculo y lado de los 9 casos, aunque sea parcial; (b) el informe radiológico en texto libre; (c) 30-60 min de un radiólogo o neuropediatra para leer a ciegas con nuestro formulario; (d) TR, TE y equipo; (e) 2-3 controles con el mismo protocolo (N §2.7).
2. Probar MuscleMap 1-2 h en CPU con lmna (3 series). Comprobar a ojo RF, AL, GRAC y SOL. No bloquea el MVP.
3. Confirmar el nombre exacto de `nnUNet_MRI_leg_muscles` en `ELECCION.md`.
4. Antes de leer: decidir el mapeo de la escala 0-4 frente a la versión de Fischer, y fijar el criterio de aceptación de la calibración (§6).

**Próximos pasos**

| Próximo paso | Responsable sugerido | Dependencia |
|---|---|---|
| Enviar la petición a VdH (§9, punto 1) | Usuario o equipo | Ninguna; hoy |
| Congelar `criterios.json`, `arbol.py`, protocolo y formularios; anotar hash | Custodio | Antes de leer |
| Crear ítems, códigos aleatorios y clave fuera del repo | Custodio | Congelación |
| Lectura de L1 y L2 (14 músculos, 5 signos) | L1 y L2 (no redactores de criterios) | Ítems listos |
| Acuerdo, consenso y desenmascaramiento | Analista | Fin de lectura |
| `arbol.py` tres veces por paciente y tabla de estabilidad | Analista | Desenmascaramiento |
| Aclarar C17 y comprobar la lista de criterios evaluables | Equipo | Antes de la lectura |
| Probar MuscleMap en lmna | Miembro con CPU | En paralelo |
| Leer en texto completo Hostin 2023, Zhu 2021 y Gadermayr 2018 | Equipo | En paralelo |
| Revisar la ficha de Zenodo 6985330 | Equipo | En paralelo |
| Texto de presentación con fugas declaradas y kappa | Equipo | Final |
