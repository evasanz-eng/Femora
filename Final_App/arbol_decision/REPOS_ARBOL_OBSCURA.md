# Repositorios de GitHub para el árbol de decisión (MuscleDecode) - búsqueda con obscura

Estado: **búsqueda incompleta**. GitHub limitó las peticiones (`Too many requests: secondary rate limit`) tras unas 12 búsquedas, y después se denegó un comando adicional. No se ha leído ningún README. Lo que sigue es solo lo que aparece en las páginas de resultados de búsqueda que sí se descargaron con obscura.

Leyenda: **listado** = visto solo en la página de resultados de GitHub (nombre y estrellas del listado). **sin verificar** = no abierto.

## Consultas lanzadas

Todas en `https://github.com/search?q=...&type=repositories`.

| Consulta | Resultado |
|---|---|
| neuromuscular disease differential diagnosis decision tree | 0 repos |
| muscle MRI pattern recognition | 0 repos |
| muscle MRI fatty infiltration | 0 repos |
| Mercuri scale muscle MRI | 0 repos |
| neuromuscular disease MRI | 1 repo |
| congenital myopathy MRI | 0 repos |
| rare disease phenotype ranking HPO | 1 repo |
| HPO phenotype ranking python | 0 repos |
| muscle MRI atlas | 0 repos |
| muscle MRI dataset | 3 repos |
| fat fraction MRI Dixon | rate limit (sin datos) |
| muscular dystrophy MRI classification | rate limit (sin datos) |
| muscle segmentation nnU-Net | rate limit (sin datos) |

No llegaron a lanzarse: "explainable decision tree rare disease ranking", "rule-based differential diagnosis ranking python", "muscle MRI segmentation" y "T1 MRI fatty infiltration muscle", porque el límite de GitHub y el bloqueo del comando impidieron seguir.

## Tabla de repositorios (todos en estado listado)

| Repositorio | Qué parece ser (según el nombre, sin abrir) | Estrellas (listado) | Licencia | Utilidad provisional (1-5) | Por qué |
|---|---|---|---|---|---|
| https://github.com/Hasan-Al-Hussein/dxvar-ai-genomic-variant-analysis | Análisis de variantes genómicas con IA; aparece con el tema `hpo` | 1 | no verificado | 2 | Único resultado relacionado con HPO. Es genómica, no ranking clínico por RM. Solo sirve como inspiración si su código ordena diagnósticos. [sin verificar] |
| https://github.com/reyuwei/PIANO_mri_data | Datos de RM (según el nombre, posiblemente músculo de adulto) | 8 | no verificado | 1 | Ya estaba en REPOS_DESCARTADOS.md como DTI/qMRI de adulto. No aporta al árbol. |
| https://github.com/Hirriririir/Multimodal-Multiethnic-Thigh-Muscle-MRI-analysis | Análisis multimodal de muslo | 11 | no verificado | 1 | Ya descartado en REPOS_DESCARTADOS.md. **Ojo:** el listado escribe `Hirriririir` (tres "i" seguidas), y el fichero de descartados tiene otra escritura. Conviene revisar qué URL es la correcta antes de cerrar ese caso. |
| https://github.com/StanfordNM/mri-opencap | Nombre sugiere RM combinada con OpenCap (biomecánica); no es seguro | 0 | no verificado | 1 [sin verificar] | Sin relación clara con patrones de RM muscular. Habría que abrir el README. |
| https://github.com/sidharthsreedar/Preoperative-Deep-Cervical-Muscle-Size-and-Neck-Pain-Improvement | Músculo cervical preoperatorio | 0 | no verificado | 1 | Músculo del cuello. No aporta a la pierna ni a la enfermedad neuromuscular pediátrica. |

Los temas de GitHub vistos en las páginas (`muscle-segmentation`, `mri`, `hpo`, `variant-analysis`, `bioinformatics`) son páginas de temas, no repositorios. Pueden servir para ampliar búsquedas más tarde.

## Datasets

No se ha verificado ningún dataset público de RM muscular ni de neuromuscular con obscura en esta sesión.

## Recomendación (5 líneas)

1. No hay todavía ningún repositorio nuevo que sustituya o complemente lo ya elegido (`ELECCION.md`) para el árbol de decisión.
2. El único candidato con lógica de ranking por fenotipo es `dxvar-ai-genomic-variant-analysis`, y solo como idea de HPO; hay que leer su README antes de usarlo.
3. Para el árbol basado en literatura (patrones Mercuri, reglas por músculo), la búsqueda no encontró repositorios útiles; esto apunta a que el hueco es real y el árbol se construye con reglas propias.
4. Cuando el límite de GitHub se levante, relanzar las consultas pendientes y leer README de los 5 candidatos con `obscura fetch ... --dump markdown`.
5. Aclarar la URL de `Hirriririr` antes de actualizar REPOS_DESCARTADOS.md.

## Segunda pasada

Fecha: 12-dic-2026. Las 8 consultas pendientes se completaron una a una, con 30 s de pausa entre peticiones. GitHub no devolvió "Too many requests" en esta pasada. El número es el de repositorios que muestra la página de búsqueda (`--dump text`).

### Consultas lanzadas

| # | Consulta | Resultado |
|---|---|---|
| 1 | "explainable decision tree" rare disease | Completada. 0 repos |
| 2 | "rule-based differential diagnosis" ranking | Completada. 0 repos |
| 3 | muscle MRI fat fraction Dixon | Completada. 0 repos (4 issues y 1 PR, que no son repos) |
| 4 | nnU-Net muscle segmentation MRI | Completada. 1 repo: ParaspinalSeg |
| 5 | "muscle MRI" pattern neuromuscular diagnosis | Completada. 0 repos |
| 6 | "decision tree" "differential diagnosis" python | Completada. 0 repos |
| 7 | phenotype ranking HPO rare disease | Completada. 1 repo: dxvar (ya listado en la primera pasada) |
| 8 | "muscle MRI" "fatty infiltration" Mercuri | Completada. 0 repos |

Ninguna consulta quedó sin completar. Las páginas de issues y "AI resources" no se han abierto: no son repositorios.

### Repositorios nuevos (README leído con `obscura fetch --dump markdown`)

| Repositorio | Qué hace | Licencia | Utilidad (1-5) | Por qué |
|---|---|---|---|---|
| https://github.com/LukasSchoennagel/ParaspinalSeg | nnU-Net v2 (2D) para segmentar psoas, cuadrado lumbar, erector espinal, multífido y grasa epifascial en T2 axial lumbar. Entrenado y evaluado con 664 RM lumbares (5 folds). Dice: erector 0.945, psoas 0.940, multífido 0.928, cuadrado 0.889, grasa epifascial 0.564. Incluye un script de postprocesado para separar izquierda y derecha. Último commit: 25-ago-2026. | Apache-2.0 (indicada en la página) | 2 | Es T2 lumbar, no T1 de pierna, y el README no indica la población. No sirve para el árbol. Sí es una referencia de empaquetado de un modelo nnU-Net (instalación con `nnUNetv2_install_pretrained_model_from_zip`, convención de nombres `_0000`) y de métricas Dice por estructura. |
| https://github.com/Hasan-Al-Hussein/dxvar-ai-genomic-variant-analysis | Prototipo de priorización de diagnóstico en enfermedades raras: extracción de HPO desde texto clínico, ranking con Exomiser, re-ranking con LLM y evidencia bibliográfica, interfaz Streamlit. Último commit: 31-jul-2026. 1 estrella, 12 commits. | No se ve licencia en la página | 2 | Es genómico (variantes), no RM. Lo útil es la arquitectura de ranking en varias fases: fenotipo, candidatos, re-ranking con evidencia. Sin licencia clara: tomar la idea, no el código. |

### Recomendación

1. La segunda pasada confirma que GitHub apenas indexa RM muscular pediátrica o ranking de enfermedades neuromusculares: 8 consultas, 2 repos en total y ninguno nuevo con utilidad alta para la pierna en T1.
2. El árbol de decisión no tiene código reutilizable en GitHub. Las reglas (patrón de músculos afectados a enfermedad) hay que construirlas desde literatura (Mercuri, Carlier, etc.) en una tabla de reglas propia.
3. ParaspinalSeg (Apache-2.0) sirve como plantilla de empaquetado y postprocesado con nnU-Net, pero su T2 lumbar no encaja con la T1 de pierna.
4. dxvar aporta el patrón de ranking en varias fases (fenotipo, candidatos, re-ranking con evidencia). Se toma la idea, no el código, porque no tiene licencia visible.
5. Siguiente paso: buscar las tablas de patrón por enfermedad en literatura (PubMed) y no en GitHub, y valorar consultas con nombres de enfermedad concretos (Duchenne, SMA, miopatía congénita) solo si hace falta.
