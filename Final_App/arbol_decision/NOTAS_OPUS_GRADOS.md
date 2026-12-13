# Notas: cómo obtener grado Mercuri por músculo y los 5 signos (MuscleDecode)

Pensador/auditor: Opus. Fecha: 2026-12-12. No se ha escrito ni ejecutado código. Rutas relativas a `Hackthon/`.
Convención: lo que no sale de un fichero del proyecto va marcado **[sin verificar]** (memoria mía o suposición).

## 0. Resumen (la recomendación en 10 líneas)

1. **Pedid hoy mismo a Vall d'Hebron (VdH)** el Mercuri por músculo o, al menos, el informe radiológico de los 9 casos (`PLAN_EXPERIMENTOS.md` §"Preguntas", pregunta 1). Es la única referencia externa posible, cuesta 15 minutos y además sirve para el paso 5 del reto (comparar con descripciones existentes).
2. **Vía principal del hackathon: lectura visual a ciegas por dos lectores con protocolo fijo.** Es lo único que alimenta `arbol.py` de forma defendible en 2-4 h. Con lectores del equipo, hay que presentarlo como "lectura de no expertos con acuerdo medido", nunca como Mercuri clínico.
3. **Para reducir el sesgo de confirmación**, presentad cada región (pierna, muslo, pelvis) como un ítem independiente con un código aleatorio, mezclando pacientes. Así el lector no puede reconstruir el patrón global ni reconocer la enfermedad. Los lectores no deben ser quienes escribieron `criterios.json`.
4. **MVP: 14 músculos** (RF, VL, VM, AM, AL, GRAC, SART, SOL, MG, LG, TA, PL, GMAX, GMED) **y los 5 signos.** Con eso se pueden evaluar casi todos los criterios C01–C26. Quedan fuera C16 (LAMA2), C17 (TTN), C22 y C23 (ver §3.3).
5. **Validación sin verdad de referencia:** kappa ponderado entre lectores, acuerdo exacto y ±1, y sobre todo la **estabilidad del ranking del árbol** al correrlo con el lector A, el lector B y el consenso.
6. **Hallazgo importante:** **MuscleMap (v2.0, modelo de cuerpo entero) etiqueta los 20 músculos del árbol** (incluidos AL, GMAX, GMED y FDL) y se describe como "contrast agnostic". Spinal Cord Toolbox solo hace falta para el registro, no para segmentar. Se descartó por un motivo que no se sostiene (ver §2.2). Es el único segmentador automático que vale la pena probar (1-2 h en CPU, 1 caso).
7. **Ninguna medida automática debe convertirse en grado sin calibrar.** Con T1 TSE de TR/TE desconocidos, normalización de bobina y cortes de 8,4 mm, cualquier umbral es inventado. Si se mide, se llama `indice_relativo` y solo sirve como comprobación de coherencia con la lectura visual.
8. **Descartadas como fuente de grados:** el clasificador directo (no hay datos etiquetados de nuestras enfermedades), la lectura por VLM/LLM (no validada, no determinista y prohibida por la regla de privacidad (a): las imágenes de niños no salen a internet), y el atlas o registro entre pacientes.
9. **De los signos,** solo el trefoil se puede derivar de los grados (ya está en C05). El VL periférico y el target del RF se pueden apoyar con un perfil radial si hay máscara. El borde sóleo-gemelos y la hipertrofia del AL son de lectura visual.
10. **Anonimización:** una persona que no lee renombra los ítems y guarda la clave fuera del repo. Se congela con un commit el hash de `criterios.json` y de este protocolo antes de leer. Fugas que quedan: dmd se reconoce por el contraste TIRM y tpm3 por el tamaño (2 años). Hay que declararlo.

---

## 1. Punto de partida (comprobado en ficheros)

- **Lo que el árbol necesita:** grados 0-4 por músculo y lado (`afectado` ⇔ ≥2, `conservado` ⇔ ≤1, "X > Y" ⇔ diferencia ≥1, máximo de los dos lados), y 5 signos booleanos (`criterios.json: signos_validos`). `arbol.py` rechaza `origen_grados="irg"` y acepta `lectura_visual` y `segmentacion`.
- **MuscleSense multiclase:** FALLIDO (EXP01: rachas 0-1 y L/R indeterminado; EXP01b con recorte: racha 2 y fracción L/R 0,14-0,65). El modo binario `wholemuscle` funciona "con reservas", pero **no separa músculos**.
- **TotalSegmentator `total_mr`:** solo glúteos, iliopsoas y autochthon, con falsos positivos (EXP09). `thigh_shoulder_muscles_mr` exige licencia académica con registro (no se ha hecho).
- **IRG (EXP05b):** regional e intrapaciente. M_ref es el p10 de la propia región, la lateralidad es incoherente entre series (lmna) y hay valores >1 en ttn. **No se puede graduar con él** (AUDITORIA §2).
- **Datasets públicos:** no hay ninguno con imágenes de nuestras enfermedades en niños (`docs/analisis/DATASETS_ENCONTRADOS.md` §0 y §10). Solo hay tablas (TTN Mercuri en adultos, DMD y SMA cuantitativas).
- **Decisión previa del equipo:** "Sin lectura de imágenes por Claude" (`docs/planes/PLAN_musclesense_datos.md` §7) y "Que el LLM mire la imagen" descartado (`PLAN_EXPERIMENTOS.md`, ideas descartadas).
- **Calidad visual:** he mirado `EXP01b.../WM-crop-calf-col6_..._montaje.png`. En niños de 10 años la pantorrilla se lee bien, con grasa subcutánea brillante, fascias y huesos claros. Un humano puede distinguir los compartimentos a resolución nativa. Músculos finos como GRAC, SART, TP y FDL serán pequeños en los niños de 2-5 años.

---

## 2. Las vías, una a una

### 2.1 (a) Lectura visual a ciegas con protocolo y doble lectura

- **Viabilidad con nuestros datos:** alta. Es como se hace Mercuri en la práctica (lectura visual de T1 axial). El grosor de 8,4 mm es habitual en protocolos de cuerpo entero **[sin verificar]**. El TIRM de dmd se puede leer, pero con aviso.
- **Esfuerzo:** preparación ~45 min. Con el MVP de 14 músculos y 5 signos, unos 8-15 min por paciente para un lector entrenado y 20-30 min para un estudiante, es decir, unas 1,5-4 h por lector para 9 pacientes (estimación mía). Dos lectores en paralelo.
- **Riesgos:** (1) lectores no expertos dan baja fiabilidad, sobre todo en la frontera 1|2, que es justo la que usa el árbol; (2) sesgo de confirmación si el lector conoce el caso o los patrones; (3) anclaje si ve antes una máscara automática; (4) error de lado por la convención radiológica (pantalla izquierda = paciente derecho, `FORMATO_DATASET.md` §4.2).
- **Validación:** kappa ponderado cuadrático entre lectores (IC por bootstrap **por ítem o paciente**, no por músculo, porque las observaciones están agrupadas), acuerdo exacto y ±1, kappa intralector con un 20 % de ítems releídos, y estabilidad del ranking del árbol (A, B, consenso).
- **Qué desbloquea:** casi todo el árbol (ver §3.3).

### 2.2 (b) Segmentación automática por músculo + medida + conversión a grado

| Modelo | Etiquetas que da (comprobado en README o código local) | Encaje con nuestros datos | Veredicto |
|---|---|---|---|
| **MuscleSense** multiclase | Muslo: RF, VM, VI, VL, SM, ST, BF, AM, SART, GRAC. Pierna: compartimento anterior (agrupa TA y extensores), PL, LG, MG, SOL, TP (`mmseg_labels.py`). **No da AL, GMAX, GMED ni FDL.** | Ya ha fallado (EXP01/01b) | Descartado como fuente de grados |
| **MuscleMap** v2.0 cuerpo entero | Los 20 del árbol: VL 7101, VI 7111, VM 7121, RF 7131, SART 7141, GRAC 7151, SM 7161, ST 7171, BF 7181/7191, AM 7201, AL 7211, GMED 6111, GMAX 6121, TA 8101, TP 8111, PL 8121, SOL 8131, MG 8141, LG 8151, FDL 8201 (`MuscleMap/README.md` l.134-250). "contrast agnostic whole-body segmentation model". `mm_extract_metrics -m gmm` para T1w. También existe como extensión de 3D Slicer. | **No probado.** Requisitos: torch 2.4.1 (igual que el entorno `muscledecode`) y monai 1.3.2. SCT **solo para `mm_register_to_template`** (README paso 8). El motivo de descarte en `ELECCION.md` y `PLAN_EXPERIMENTOS.md` ("pesado, depende de SCT") no se sostiene para segmentar. Datos de entrenamiento, edades y licencia de los pesos en Zenodo: **[sin verificar]**. Es un modelo 3D; los cortes de 8,4 mm pueden perjudicarle **[sin verificar]**. | **Probar** (EXP10), 1 caso (lmna o col6), 1-2 h CPU |
| **nnUNet_MRI_leg_muscles** | Solo pierna: LG, MG, SOL (2 partes), plantar, TA, TP, EDL/EHL agrupados, peroneos, poplíteo, FDL, FHL. | Entrenado con agua mDixon 3D T1-FFE en niños; CC BY-NC. Idea **[sin verificar]**: en la imagen de agua el músculo graso se ve oscuro, igual que en la T1 **invertida** y enmascarada a la silueta. El salto de dominio podría ser menor de lo que se cree. Es especulativo. | Secundario, solo pierna |
| **TotalSegmentator** `thigh_shoulder_muscles_mr` | Clases de muslo **[sin verificar]** (no descargado) | Licencia académica con registro: decide el equipo (crear una cuenta lo hace el usuario) | Opcional |
| Modelos de muslo MONAI/Stanford, MedSegDiff (Zenodo 21670471) | Muslo de adulto (MyoSegmenTUM, Dixon) **[sin verificar]** | Adulto y Dixon | Bajo |

- **Viabilidad:** baja-media. Ningún modelo está validado en T1 TSE pediátrica (es una pregunta para la literatura). Sin máscaras de referencia no hay Dice: la calidad solo se juzga visualmente.
- **Esfuerzo:** 1-2 h por modelo para un caso. Con los 9 casos y 20 series, 2-4 h de CPU en segundo plano. Medida y conversión, 1-2 h de código.
- **Riesgos:** infra-segmentación de los músculos muy grasos, que se confunden con la grasa subcutánea (`docs/planes/PLAN_musclesense_datos.md` §2 nº7). Es justo el sesgo que más daña: el músculo más afectado desaparece de la máscara. Error de lado silencioso, y la conversión a grado sin calibrar (§5).
- **Validación:** comprobación visual de las máscaras (montajes con contorno, no relleno), coherencia L/R, y correlación (Spearman por paciente) entre el índice automático y la lectura visual. **No valida el grado, solo la coherencia.**
- **Qué desbloquea:** nada directamente (sin calibrar no puede entrar al árbol). Indirectamente, (i) es una segunda fuente para detectar errores groseros de lectura y (ii) sirve de ayuda de localización para el lector (con riesgo de anclaje, ver §4.6).

### 2.3 (c) Semiautomática: ROI manual en cortes representativos + medida automática

- **Qué es:** en ITK-SNAP o 3D Slicer, un polígono por músculo y lado en 1-2 cortes de referencia (§4.4), y luego se calcula automáticamente el índice y la fracción de área grasa (§5). Variante: corregir a mano las máscaras de MuscleMap en vez de dibujar desde cero.
- **Viabilidad:** media-alta. Las ROI dentro del vientre muscular evitan el problema de que la segmentación pierda los músculos grasos.
- **Esfuerzo:** 14 músculos × 2 lados × 2 cortes × 9 pacientes ≈ 500 ROI, a unos 30-45 s cada una, son unas 4-6 h por persona. Con 1 corte, la mitad.
- **Riesgos:** el que dibuja ve la imagen, así que también necesita estar ciego. La elección del corte influye. La conversión a grado sigue necesitando calibración.
- **Validación:** dos personas dibujan sobre los mismos cortes y se calcula el ICC del índice (reproducibilidad de la medida, no exactitud).
- **Qué desbloquea:** una medida cuantitativa por músculo, presentable como "semicuantitativa". Junto a (a), permite mostrar "la medida y la lectura coinciden en orden". Es el mejor complemento del plan ideal.

### 2.4 (c') Atlas o registro entre pacientes

- Registrar un paciente etiquetado a mano a los demás para propagar etiquetas. Con niños de 2 a 11 años, anatomía y FOV distintos, músculos atrofiados o hipertrofiados, cortes de 8,4 mm y FrameOfReference distintos (col6 y sma), el registro deformable entre pacientes falla justo en los músculos patológicos **[sin verificar, pero esperable]**. No hay atlas pediátrico de T1 de piernas disponible localmente. **Descartada** salvo como inicialización para corregir a mano.

### 2.5 (d) Clasificación directa del grado por músculo con un modelo

- Necesita imágenes con Mercuri por músculo. Públicas: ninguna de nuestras enfermedades en niños. Lo único con Mercuri es TTN en adultos, y es una **tabla sin imágenes** (`docs/analisis/DATASETS_ENCONTRADOS.md` §10). Entrenar con nuestros 9 casos y nuestras propias etiquetas es circular y minúsculo. **Descartada.** Pregunta para la literatura: ¿existen modelos publicados que predigan Mercuri desde T1 con pesos abiertos?

### 2.6 (e) VLM o LLM multimodal leyendo cortes con la guía

Por qué **no** como fuente de grados:
1. **Privacidad:** la regla (a) de `PLAN_EXPERIMENTOS.md` dice que nada sale a internet salvo MareNostrum5. Enviar cortes de niños a una API externa la incumple.
2. **Decisión previa del equipo:** "Sin lectura de imágenes por Claude".
3. **Sin validación:** no hay estudio que demuestre la fiabilidad de un VLM general para graduar Mercuri en RM pediátrica **[sin verificar: pregunta para la literatura]**. Lo esperable es que se equivoque de lado, confunda músculos pequeños (GRAC, SART, TP) y alucine signos con seguridad.
4. **Fuga del diagnóstico:** si el prompt o el nombre del fichero contienen el caso, el VLM "lee" el patrón de la enfermedad. Incluso ciego, puede reconocer el contraste TIRM (dmd).
5. **No determinista:** el árbol exige que la misma entrada dé la misma salida.

Uso aceptable, y solo si el equipo lo autoriza y con un modelo local: como **tercer lector experimental**, midiendo su acuerdo con los humanos. Nunca como entrada al árbol.

### 2.7 (f) Pedir a Vall d'Hebron los Mercuri o informes existentes

- **Viabilidad:** depende de ellos. Proponen el reto y probablemente tienen informes radiológicos. **Esfuerzo:** 15 min. La petición la envía el usuario o el equipo, no un agente.
- **Qué pedir, por orden:** (1) Mercuri por músculo y lado de los 9 casos, aunque sea parcial; (2) el informe radiológico en texto libre (vale para el paso 5 del reto y como verdad cualitativa "afectado/conservado"); (3) 30-60 min de un radiólogo o neuropediatra para leer a ciegas con nuestro formulario; (4) TR, TE y equipo; (5) 2-3 controles con el mismo protocolo.
- **Riesgo:** los informes pueden estar escritos sabiendo el diagnóstico genético (sesgo de incorporación). Aun así, son la mejor referencia disponible.
- **Qué desbloquea:** todo el árbol y la validación de las vías (a), (b) y (c).

### 2.8 (g) Híbridos recomendados

1. **H1 (MVP):** (a) con dos lectores + (f) en paralelo. Si llega el Mercuri de VdH, sustituye o valida la lectura.
2. **H2 (ideal):** (a) + MuscleMap como ayuda de localización (solo contornos, mostrados **después** de una primera lectura) + (c) sobre las máscaras corregidas para el índice semicuantitativo + calibración contra la lectura de VdH o el consenso.
3. **H3 (si MuscleMap funciona bien):** índice automático calibrado con validación cruzada dejando un paciente fuera, contra la lectura de consenso. Solo entra al árbol con `origen_grados="segmentacion"` si supera el criterio de aceptación de §5.6.

---

## 3. Tabla comparativa

| Vía | Viabilidad con nuestros datos | Horas (equipo) | Riesgo principal | Validación sin verdad de referencia | Qué desbloquea del árbol |
|---|---|---|---|---|---|
| (f) Pedir Mercuri o informes a VdH | Depende de VdH; si responden, la mejor | 0,25 (+ espera) | Retraso; sesgo de incorporación | Es la propia referencia | Todo; valida el resto |
| (a) Lectura visual a ciegas, 2 lectores | **Alta** | 0,75 prep + 1,5-4 por lector (en paralelo) + 0,5 análisis | Fiabilidad de no expertos en la frontera 1|2; fugas de ciego | κ ponderado, ±1, intralector, estabilidad del ranking | **Casi todo** (C01-C15, C18-C21, C24-C26) |
| (a) leída por un clínico de VdH | Alta si hay tiempo del clínico | 1-1,5 del clínico | Disponibilidad | Igual, más acuerdo con los lectores del equipo | Igual, con más credibilidad |
| (b) MuscleMap + índice + conversión | Media-baja (no probado, pediatría y 8,4 mm) | 1-2 prueba; 3-6 los 9 casos + código | Infra-segmentación de músculos grasos; umbrales sin calibrar | Inspección visual, coherencia L/R, Spearman con la lectura | Nada sin calibrar; con calibración, los grados (H3) |
| (b) MuscleSense multiclase | **Ya falló** | — | — | — | Nada |
| (b) nnUNet pierna (T1 invertida) | Baja-media, solo pierna | 1,5-2 | Dominio mDixon; CC BY-NC | Igual que MuscleMap | Solo pierna, si se calibra |
| (b) TotalSeg thigh MR | Baja-media | 1 + registro | Licencia y cuenta | Igual | Solo muslo |
| (c) ROI manual + medida | Media-alta | 4-6 por persona (2-3 con 1 corte) | Elección del corte; el que dibuja ve la imagen | ICC entre dos dibujantes; coherencia con (a) | Medida semicuantitativa; grado solo si se calibra |
| (c') Atlas o registro | Baja | 3-6 | Falla en músculos patológicos | Visual | Nada fiable |
| (d) Clasificador directo | Nula (sin etiquetas) | — | Circularidad | — | Nada |
| (e) VLM | Prohibida por privacidad; no validada | 1-2 | Alucinación, fuga, no determinista | Solo como tercer lector local | Nada (no debe entrar) |

### 3.3 Qué criterios quedan evaluables con el MVP de 14 músculos + 5 signos

Deducción mía a partir de la tabla de AUDITORIA §5 (no he ejecutado `arbol.py`):
- **Evaluables:** C01, C02, C03, C04 (signos); C05 (trefoil o AM/SART/GRAC/AL/RF); C06, C07, C08, C09; C10 y C11 (vastos, AM, GRAC, SART, RF); C12 (SOL o FDL afectado: con SOL basta en lógica de Kleene si está afectado); C13; C14; C15a/b (GMAX, GMED, solo en casos con pelvis: col6, lama2, lmna, ryr1, sma, tk2, tpm3 según `FORMATO_DATASET.md` §3); C18; C19, C20, C21; C24; C25; C26.
- **No evaluables:** C16 (necesita VI y ST → LAMA2 queda débil), C17 (GMAX + VL + AM + SOL; evaluable si hay pelvis, así que puede entrar), C22 (gradiente regional, desactivado), C23 (SM y ST, DNM2 distractor).
- **Si sobra tiempo**, añadir VI, ST, SM, BF, TP y FDL (completan C16, C23 y C12) y llegar a los 20.

---

## 4. Protocolo de lectura a ciegas

### 4.1 Roles
- **Custodio (C):** no lee. Prepara los ítems, genera los códigos y guarda la clave `clave_ciego.csv` **fuera del repo** (o cifrada). Hace el commit de congelación.
- **Lectores L1 y L2:** no deben ser quienes redactaron `criterios.json` ni la tabla comparativa. Si solo hay miembros del equipo que conocen los patrones, se declara así.
- **Analista (A):** recibe los formularios, calcula el acuerdo y desenmascara al final.

### 4.2 Congelación antes de leer
1. Commit en el branch `PP` con `criterios.json`, `arbol.py`, este protocolo y el formulario vacío. Se anota el hash en el formulario.
2. Regla de consenso fijada **antes** (§4.7).
3. Todo cambio posterior a `criterios.json` va a un log con su motivo y se presenta como "ajuste a posteriori".

### 4.3 Qué se le da al lector
- **Ítems = series-región, no pacientes.** Cada serie se parte en regiones (pierna, muslo, pelvis) por el rango de cortes. Hay unos 25-35 ítems. Cada ítem recibe un código aleatorio de 4 caracteres y se presentan **en orden aleatorio, mezclando pacientes**. El lector no sabe qué pierna va con qué muslo. Así se reduce el reconocimiento del patrón global.
- **Formato:** NIfTI ya convertido (`work/in/`) renombrado a `<código>.nii.gz`, con la región ya recortada. Se abre en ITK-SNAP o 3D Slicer con R/L visibles. **No se entregan** la `SeriesDescription` (CAMES, PEUS, muslo, tibia…), la edad, el sexo, el peso ni la fecha. Antes hay que comprobar que la cabecera NIfTI no lleva descripción (`descrip`) ni nombre de serie.
- **Material de ayuda:** (i) una hoja con la escala Mercuri y descriptores verbales (§4.5); (ii) una lámina por región con la anatomía axial de referencia, tomada de un atlas público o un esquema dibujado, **nunca de uno de nuestros pacientes**; (iii) instrucciones de lado: "anota el lado anatómico del paciente, no el de la pantalla".
- **Fugas que no se pueden eliminar (declararlas):** dmd se reconoce por el contraste TIRM; tpm3 (2 años) por el tamaño; tk2 tiene una serie `tibia-2` repetida (leer solo una). Para dmd se puede presentar su ítem al final y marcarlo como "contraste distinto". Su lectura se informa aparte.

### 4.4 Cortes de referencia por músculo

Regla general: el lector **recorre todos los cortes del ítem** y gradúa la impresión global del músculo (como en Mercuri). En el formulario anota el índice del corte donde la valoración es más representativa. Niveles orientativos (anatomía estándar):

| Región | Nivel | Músculos que se valoran mejor ahí |
|---|---|---|
| Pelvis | Ala ilíaca / por encima del acetábulo | GMED (y glúteo menor, no pedido) |
| Pelvis | Cabeza femoral / trocánter mayor | GMAX |
| Muslo proximal | Tercio superior (por debajo del trocánter menor) | AL, AM, SART, GRAC, RF proximal (signo target) |
| Muslo medio | Mitad entre trocánter y rodilla | RF, VL (signo de banda periférica), VI, AM, SM, BF, ST, SART, GRAC |
| Muslo distal | Tercio inferior | VM (su vientre es distal), SM, BF corta |
| Pierna proximal | Justo debajo de la rodilla, vientre máximo de gemelos | MG, LG, SOL (borde sóleo-gemelos), TA, PL |
| Pierna media | Tercio medio | SOL, TA, TP, FDL, PL |

En niños pequeños los músculos finos ocupan pocos píxeles y pocos cortes (8,4 mm). Si no se distingue el músculo con seguridad, se anota **NE** (no evaluable → `null`), **nunca 0**.

### 4.5 Escala (descriptores comunes a los dos lectores)

Se usa la escala entera 0-4 que espera el árbol. Descriptores verbales basados en Mercuri **[sin verificar: la versión exacta, si hay 2a/2b y los porcentajes los debe confirmar la literatura, pregunta L1]**:

| Grado | Descriptor | Nota para el lector |
|---|---|---|
| 0 | Aspecto normal | |
| 1 | Trazas: áreas pequeñas y dispersas de señal alta ("apolillado" inicial) | **Frontera crítica para el árbol: 1 = conservado** |
| 2 | Áreas numerosas que empiezan a confluir; menos de la mitad del músculo **[% sin verificar]** | **2 = afectado.** Si dudas entre 1 y 2, marca "dudosa" |
| 3 | Aspecto "lavado": confluente, más de la mitad **[% sin verificar]** | |
| 4 | Sustitución casi total por grasa; quedan fascia y vasos | |

Como el árbol solo usa la frontera ≤1 | ≥2 y las diferencias de ≥1 grado, el lector debe cuidar sobre todo esa frontera y el **orden relativo** entre músculos del mismo ítem.

### 4.6 Formulario (CSV, uno por lector)

`grados_<lector>.csv`:
```
item, lector, musculo, lado, grado, seguridad, corte_ref, comentario
K7Q2, L1, MG, derecho, 2, dudosa, 14, "borde más brillante"
```
- `grado` ∈ {0,1,2,3,4,NE}; `lado` ∈ {derecho, izquierdo} (anatómico); `seguridad` ∈ {segura, dudosa}.

`signos_<lector>.csv`:
```
item, lector, signo, lado, valor, seguridad, corte_ref
```
- `valor` ∈ {si, no, NE}. Los signos se leen en el ítem de la región donde existen: `borde_sol_gemelos` en la pierna; `target_RF`, `VL_periferico_centro_respetado`, `trefoil` y `AL_hipertrofia` en el muslo.

`comparaciones_<lector>.csv` (opcional, rápido y más fiable que el grado absoluto **[sin verificar]**): para los pares que usan los criterios (MG vs LG, GMED vs GMAX, AM vs RF, SM vs ST), el lector marca `>`, `=` o `<` por lado. Sirve como control de coherencia con los grados.

`item_meta_<lector>.csv`: `item, calidad (buena/aceptable/mala), artefactos, hora_inicio, hora_fin`.

**Ayuda automática:** si se usa MuscleMap, el lector hace **primero** la lectura sin máscara y la guarda. Después puede ver los contornos y corregir solo errores de identificación del músculo, marcando qué cambió (`comentario: "corregido tras máscara"`). Así se mide el efecto ancla.

**Intralector:** el custodio repite un 20 % de los ítems con otro código, mezclados al final.

### 4.7 Consenso y paso al árbol
1. Grado: si L1 = L2, ese valor. Si difieren en 1, discusión breve **sin desenmascarar**; si no hay acuerdo, se toma el **menor** (conservador: no crea afectación). Si difieren en ≥2, se marca NE y se anota. Un NE de un lector y un número del otro → se toma el número con seguridad "dudosa". Regla fijada antes de leer.
2. Signos: `true` solo si los dos dicen sí; `false` si los dos dicen no; en otro caso `null`.
3. El analista desenmascara y une los ítems por paciente, aplica `máximo de lados` (lo hace `arbol.py`) y genera 3 JSON por paciente (L1, L2, consenso) con `origen_grados="lectura_visual"`, `lector_ciego=true` y un campo de texto con las fugas conocidas.
4. Se corre `arbol.py` tres veces por paciente y se informa: nivel de cada candidata en L1, L2 y consenso, y qué criterios cambian. **Un ranking que cambia entre lectores no es concluyente, y eso es un resultado.**

### 4.8 Métricas a informar (sin porcentajes de acierto)
- κ ponderado cuadrático L1-L2 sobre todos los pares (músculo, lado, ítem) con grado numérico en ambos, con IC por bootstrap por ítem. También **κ sobre la dicotomía afectado/conservado**, que es la que usa el árbol.
- Acuerdo exacto y ±1. Proporción de NE por músculo (indica qué músculos no se pueden leer en niños pequeños).
- κ intralector.
- Estabilidad del ranking por paciente (igual / cambia el nivel 1 / cambia otra cosa).
- Nada de "acierto X/9" (`PLAN_EXPERIMENTOS.md` regla d; AUDITORIA §6).

---

## 5. Especificación: convertir una medida automática en grado (si se hace)

> **Advertencia de calibración.** Ningún umbral de esta sección está validado para nuestros datos. La T1 TSE no es cuantitativa: la señal depende de TR/TE (desconocidos, `RepetitionTime`=0), de la inhomogeneidad B1, de la normalización de bobina (`ImageType` incluye `NORM`) y del volumen parcial (8,4 mm), y la relación señal–fracción grasa no es lineal **[sin verificar: pregunta L5]**. Además, Mercuri es una valoración visual de **extensión y textura**, no de intensidad media, y en Quijano-Roy 2012 es **relativa entre regiones** (AUDITORIA §1). Sin calibración externa, la salida se llama `indice_relativo` / `grado_relativo` y **no entra al árbol**.

### 5.1 Entrada
Máscara por músculo y lado (MuscleMap corregida o ROI manual), T1 de la serie y máscara de cuerpo. dmd (TIRM) se excluye por defecto.

### 5.2 Preprocesado
1. Corrección de sesgo N4 por serie dentro de la máscara de cuerpo.
2. Erosión de la máscara en el plano (1-2 vóxeles; nunca en z), descartar el primer y el último corte del músculo y exigir ≥ 50 vóxeles tras erosionar (si no, NE).
3. Comprobar el lado (anatómico) con la geometría LPS antes de nombrar derecho e izquierdo.

### 5.3 Referencias (por corte y por pierna, locales)
- **F_ref (grasa):** mediana de un anillo de grasa subcutánea de la **misma pierna y el mismo corte** (local, para compensar B1 y la bobina). Es más robusto que el p75 global de EXP05b.
- **M_ref (músculo sano):** por orden de preferencia:
  1. **Externa:** intensidad de músculo normal en controles con el mismo protocolo (pregunta 2 a VdH). Es la única que no es circular.
  2. **Interna declarada:** mediana del músculo que el lector marcó como 0 en ese ítem. Es semicircular: usa la lectura para normalizar.
  3. **Interna automática:** p10 de todos los vóxeles musculares del corte (como EXP05b). **Falla en enfermedad difusa** y hace que el índice mida heterogeneidad, no gravedad (AUDITORIA §2).

### 5.4 Medidas por músculo y lado
- `s` por vóxel = (I − M_ref) / (F_ref − M_ref), recortado a [−0,5; 1,5].
- **FAG (fracción de área grasa)** = proporción de vóxeles con `s` > 0,5, o con probabilidad > 0,5 de la componente grasa en un GMM de 2-3 componentes (equivalente a `mm_extract_metrics -m gmm`). **Es la medida preferida**, porque Mercuri se define por la extensión del área afectada, no por la intensidad media.
- `mediana_s` como medida secundaria.
- Área de la sección (mm²) en el corte de referencia, para atrofia o hipertrofia. Sin normas pediátricas, solo sirve para comparar entre lados o entre músculos.

### 5.5 Conversión provisional (solo para depurar, no para el árbol)

| Grado provisional | FAG | Origen del corte |
|---|---|---|
| 0 | < 0,05 | inventado |
| 1 | 0,05 – < 0,30 | descriptor "trazas" + **[% sin verificar]** |
| 2 | 0,30 – < 0,60 | **[sin verificar]** |
| 3 | 0,60 – < 0,90 | **[sin verificar]** |
| 4 | ≥ 0,90 | "solo fascia y vasos" |

Estos cortes son **marcadores de posición**. Deben sustituirse por los de la literatura (pregunta L2) o por los calibrados (§5.6).

### 5.6 Calibración (la única forma defendible)
1. Referencia: el Mercuri de VdH (lo ideal) o el consenso L1+L2 (aceptable, declarado).
2. Ajustar 4 cortes ordinales sobre la FAG que maximicen el κ ponderado, o un modelo logit acumulado, con **validación cruzada dejando un paciente fuera** (no un músculo fuera: los músculos de un paciente no son independientes).
3. **Criterio de aceptación fijado antes:** κ ponderado auto-vs-referencia en los pacientes dejados fuera ≥ κ L1-L2 − 0,1, y κ de la dicotomía afectado/conservado ≥ 0,6. El umbral es arbitrario y se declara así. Si no se cumple, la medida queda como `indice_relativo` y no entra al árbol.
4. Aun aprobada, con 9 pacientes la calibración es frágil. Se informa como "coherente con la lectura en estos casos", no como validada.
5. Con la referencia consenso, la medida calibrada hereda los sesgos del lector (circularidad parcial). Hay que decirlo.

### 5.7 Signos con apoyo automático (nunca solos)
| Signo | ¿Automatizable? | Cómo, si hay máscara | Fiabilidad esperada |
|---|---|---|---|
| `trefoil` | **Sí, derivado de grados** | Ya es la alternativa de C05 (AM afectado; SART, GRAC, AL conservados; AM > RF). No necesita lectura aparte; la del lector es solo una confirmación | Depende de los grados |
| `VL_periferico_centro_respetado` | Parcial | Perfil radial de `s` dentro del VL (anillo externo frente a núcleo): FAG del anillo ≥ 2× la del núcleo **[umbral inventado]** | Media, si la máscara del VL es buena |
| `target_RF` | Parcial, difícil | Perfil radial alrededor de la aponeurosis central del RF: centro brillante con periferia más oscura. El RF de un niño mide 15-30 píxeles de ancho: es frágil | Baja |
| `borde_sol_gemelos` | Difícil | Banda de 2-3 vóxeles a cada lado de la interfaz sóleo-gemelos frente al interior. Se confunde con la fascia o septo normal por volumen parcial | Baja; mejor visual |
| `AL_hipertrofia` | Difícil | Razón del área del AL frente a AM o al contralateral, sin normas pediátricas | Baja; visual |

---

## 6. Planes

### 6.1 Plan mínimo viable (2-4 h)

| Paso | Qué | Quién | Tiempo |
|---|---|---|---|
| 0 | Pedir a VdH el Mercuri o los informes y 30-60 min de un clínico (en persona si hay mentores en el hackathon) | Usuario | 15 min, en paralelo |
| 1 | Congelar: commit de `criterios.json`, `arbol.py`, este protocolo y los formularios vacíos; anotar el hash | Custodio | 10 min |
| 2 | Crear los ítems: recortar las regiones de `work/in/*/t1.nii.gz` (los rangos de EXP05b sirven de partida), renombrar con códigos aleatorios, mezclar, comprobar que la cabecera NIfTI no lleva descripción; guardar la clave fuera del repo | Custodio | 30 min |
| 3 | Hoja de ayuda: escala §4.5, cortes §4.4, láminas de atlas público, instrucciones de lado | Cualquiera que no lea | 20 min, en paralelo con 2 |
| 4 | Lectura: L1 y L2 en paralelo, MVP de 14 músculos y 5 signos, sin máscara automática | L1, L2 | 1,5-3 h |
| 5 | Acuerdo y consenso (§4.7, §4.8) | Analista | 20 min |
| 6 | Desenmascarar, 3 JSON por paciente, `arbol.py` ×3, tabla de estabilidad | Analista | 20 min |
| 7 | Texto para la presentación: "lectura de no expertos, a ciegas, κ = X; el ranking es estable en N de 9 pacientes; fugas declaradas" | Equipo | 15 min |

En paralelo y en segundo plano, si hay CPU: **EXP10 MuscleMap** sobre lmna (3 series), comprobando visualmente si etiqueta bien RF, AL, GRAC y SOL. Esto **no** bloquea el MVP.

### 6.2 Plan ideal (días)
1. Mercuri por músculo de un radiólogo de VdH, a ciegas y con nuestro formulario (o sus informes), como referencia.
2. Dos lectores del equipo más un clínico: acuerdo entre los tres e intralector.
3. MuscleMap (y nnUNet en la pierna como segunda opinión) en los 9 casos, con corrección manual de las máscaras en 3D Slicer (hay extensión de MuscleMap) por una persona ciega.
4. Medida §5 (N4, referencias locales, FAG) en los 20 músculos; ICC entre dos correctores.
5. Calibración con validación cruzada por paciente contra el radiólogo; criterio de aceptación §5.6.
6. Árbol con tres entradas (radiólogo, consenso del equipo, automática calibrada) y comparación del ranking.
7. Controles con el mismo protocolo (pregunta 2 a VdH) para una M_ref externa.
8. Comparar las descripciones generadas (EXP08) con los informes reales de VdH (paso 5 del reto).

---

## 7. Anonimización (detalle)
- Códigos de ítem aleatorios (por ejemplo, 4 caracteres de `secrets`), **no derivados** del nombre del caso. Clave en un fichero fuera del repo (no en `Hackthon/` si se sincroniza ni en el branch `PP`).
- Quitar de lo que ve el lector: nombre de carpeta, `SeriesDescription`, edad, sexo, peso, `StudyDate` y `StudyDescription` ("whole body" frente a "extremitat inferior" delata a sma).
- Regla del proyecto: no subir imágenes ni NIfTI a GitHub (`PLAN_EXPERIMENTOS.md` regla a). El repo solo lleva formularios y resultados sin imágenes.
- Los formularios rellenos solo contienen códigos. El desenmascaramiento se hace en local y la salida usa el nombre de la enfermedad, como el resto de experimentos.

---

## 8. Preguntas concretas para la literatura (para otro agente)

Marcadas con lo que yo recuerdo, siempre **[sin verificar]**.

**Escala y fiabilidad**
- L1. ¿Cuál es la definición exacta de la escala de Mercuri original (Mercuri et al., 2002, *Neuromuscul Disord*) y de la modificada (¿Fischer 2008?, con 2a/2b)? ¿Qué versión usa Quijano-Roy 2012 Tabla 2 y cómo se pasa 2a/2b a 0-4 entero? [Recuerdo vago: estadios con "<30 %" y "30-60 %"; sin verificar.]
- L2. ¿Hay umbrales publicados de fracción grasa (Dixon) por grado Mercuri? ¿Qué rangos y qué solapamiento entre grados? (Buscar estudios que comparen Mercuri visual con Dixon en DMD, LGMD, Pompe o SMA.)
- L3. ¿Cuál es la fiabilidad interobservador e intraobservador de Mercuri (κ ponderado) en expertos y en no expertos, en niños y en adultos? ¿Qué grados concentran el desacuerdo (¿1 frente a 2?)?
- L4. ¿Hay estudios de lectura de Mercuri "por región aleatorizada" o a ciegas del diagnóstico, y cuánto cambia el acuerdo?

**Física de la señal**
- L5. ¿Se puede estimar la fracción grasa a partir de T1 espín-eco convencional? ¿Hay validaciones contra Dixon de la intensidad normalizada por la grasa subcutánea o de los métodos GMM/k-means (como `mm_extract_metrics -m gmm`)? ¿Qué error tienen?
- L6. ¿Es equivalente graduar grasa en T1 TIRM que en T1 TSE? ¿Cómo se ve la grasa en T1 TIRM de Siemens según el TI?
- L7. ¿Cuánto afecta el volumen parcial con cortes de 8-10 mm a la graduación de músculos finos (GRAC, SART, TP) en niños?
- L8. ¿Qué efecto tiene la corrección N4 en las medidas de grasa por intensidad T1?
- L9. ¿Es fiable la grasa subcutánea como referencia del 100 % de grasa en niños delgados (capa fina, volumen parcial)?

**Segmentación automática**
- L10. ¿Con qué datos se entrenó el modelo de cuerpo entero de MuscleMap (secuencias, edades, patología)? ¿Hay validación en niños o en T1 TSE? ¿Cuál es la licencia de los pesos en Zenodo?
- L11. ¿Qué dicen "Benchmarking open-source automated thigh muscle MRI segmentation algorithms" (PPR1325029), "A generalisation study … lower-limb muscles across different populations" (10.1038/s41598-026-57242-6) y "Generalizable lower-limb muscle MRI segmentation" (PMC13816776) sobre el rendimiento en T1 convencional, en niños y en músculos con mucha grasa?
- L12. ¿Los segmentadores infra-segmentan sistemáticamente los músculos muy infiltrados? ¿Hay cifras de Dice por grado de infiltración?
- L13. ¿Hay modelos publicados que predigan Mercuri por músculo directamente desde T1, con pesos abiertos?
- L14. ¿Qué etiquetas da TotalSegmentator `thigh_shoulder_muscles_mr` y en qué secuencias se validó?

**Signos y patrones pediátricos**
- L15. Definición operativa y fiabilidad de: borde sóleo-gemelos y "outside-in" en COL6; sombra central o target en RF; "sandwich" o banda periférica del VL; trefoil en DMD (¿qué músculos exactamente: SART, GRAC, AL, ST?); hipertrofia del AL en SMA. ¿A qué edad aparecen?
- L16. ¿Es normal encontrar grado 1 en niños sanos de 2-11 años? ¿Hay valores normales de área de sección por músculo y edad?
- L17. Patrones pediátricos de TPM3, TK2 y TTN (los huecos del árbol), y el de DMD en los menores de 5 años.
- L18. ¿VdH u otros centros han publicado series pediátricas con Mercuri por músculo de estas enfermedades (posible fuente de calibración)?

**Estadística**
- L19. ¿Cómo se calcula correctamente el IC del κ ponderado con observaciones agrupadas por paciente (bootstrap por grupo)? ¿Qué n mínimo hace falta para que sea informativo?

---

## 9. Lo que el entregable NO debe afirmar (añadido a AUDITORIA §6)
- Que la lectura del equipo es un Mercuri clínico.
- Que el índice automático (IRG, FAG) es una fracción grasa o un grado Mercuri si no se ha calibrado.
- Que la lectura fue ciega sin declarar las fugas (dmd TIRM, tamaño de tpm3, lectores que conocen los patrones).
- Que un VLM ha leído o validado algo.
