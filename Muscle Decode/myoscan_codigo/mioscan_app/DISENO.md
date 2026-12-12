# mioscan: diseño de la aplicación de escritorio

Herramienta de apoyo en investigación para MuscleDecode (Vall d'Hebron). Maqueta navegable: `mockup.html` (datos reales de `ejemplos/sma_blocs` y `ejemplos/dmd_tirm_cames`).

## 1. Base técnica y justificación

**pywebview (Python) + HTML/CSS/JS sin build**, siguiendo el patrón de `yphyphyph/opencode-go-gauge` (MIT, no Electron).

- La pipeline es Python. La app llama a `pipeline_completa/m9_cli.py` con `subprocess` (intérprete `~/miniconda3/envs/muscledecode/bin/python -I`) y lee sus ficheros de salida. Sin sidecar, sin Node, sin Rust.
- La interfaz es un único HTML con CSS y JS a mano. Sin bundler, sin CDN. Se abre en la ventana nativa de pywebview.
- Puente JS a Python (`window.pywebview.api`): `elegir_carpeta()`, `analizar(carpeta, alias, dseg)`, `estado()`, `cargar(salida)`, `historial()`. Nada más.
- Progreso: la CLI imprime `Mx: N s` al acabar cada paso (stdout). La app lee esas líneas; un paso en curso es el siguiente a la última línea leída. La CLI no imprime el inicio de cada paso, así que "en curso" se infiere.
- Del lenguaje visual de `kitlib/tauri-app-template` (shadcn/ui) se toma solo la inspiración: tarjetas, bordes finos, tipografía sobria. No se usa React.
- **Alternativa documentada**: Tauri 2 con sidecar Python (`dieharders/example-tauri-v2-python-server-sidecar`, Apache-2.0) si hace falta empaquetar en un instalador único. Reutilizaría este mismo HTML. Coste: toolchain de Rust y empaquetar los tres entornos conda (muscledecode, totalseg, MuscleMap), que es el verdadero problema de distribución, con cualquier framework.

## 2. Estilo

Blanco, limpio, ligeramente azulado. Contraste calculado con la fórmula WCAG 2.1 (texto normal exige 4.5:1).

| token | hex | uso y contraste |
|---|---|---|
| `--fondo` | `#F4F7FB` | fondo de la app |
| `--superficie` | `#FFFFFF` | tarjetas, tabla |
| `--borde` | `#D9E2EE` | bordes finos decorativos |
| `--borde-ctl` | `#7A8DA6` | borde de controles (selectores, entradas), contra `#FFFFFF` supera 3:1 (WCAG 1.4.11) |
| `--texto` | `#0F1B2D` | 17.3:1 sobre superficie, 16.1:1 sobre fondo |
| `--texto2` | `#4A5B72` | 6.9:1 sobre superficie, 6.5:1 sobre fondo |
| `--primario` | `#1F5FBF` | 6.1:1 sobre blanco y blanco sobre él (botón principal) |
| `--primario-suave` | `#E8F0FC` | pestaña activa; `#1F5FBF` sobre él: 5.3:1 |
| ok | texto `#17703F` sobre `#E6F4EC` | 5.4:1 |
| dudoso | texto `#8A5300` sobre `#FFF3DC` | 5.8:1 |
| sin datos | texto `#475467` sobre `#EEF1F5` | 6.8:1 |
| error | texto `#B42318` sobre `#FDECEA` | 5.8:1 |
| aviso fijo | `#FFFFFF` sobre `#0F1B2D` | 17.3:1 |

- Tipografía: Inter si está instalada, si no la del sistema (`system-ui`). Base 14 px, tablas 13 px, título de estado 18 px, aviso fijo 12 px. Cifras tabulares en tablas.
- Espaciado: escala 4, 8, 12, 16, 24, 32 px. Contenedor máximo 1200 px.
- Radios: 8 px tarjetas, 6 px controles, 999 px insignias.
- Sombra única: `0 1px 2px rgba(15,27,45,.06), 0 1px 3px rgba(15,27,45,.08)`. Sin degradados ni animaciones salvo un cambio de fondo de 120 ms (respeta `prefers-reduced-motion`).

## 3. Pantallas y flujo

Flujo: Inicio, Progreso, Resultado. Historial es accesible siempre desde la barra superior.

1. **Inicio.** Selector de carpeta DICOM (diálogo nativo), campo alias (`[A-Za-z0-9_-]+`, con la advertencia de no usar nombre ni fecha del paciente), selector opcional de `dseg` existente y botón Analizar. Antes de lanzar se valida el alias y que la carpeta exista. Una carpeta con varias series la rechaza la CLI (código 2).
2. **Progreso.** Lista de 8 pasos (M1 DICOM a NIfTI, M2 triaje, M3 segmentación, M4 porcentajes, M5 grados, M6 entrada del árbol, M7 ranking, M8 informe), cada uno con estado (hecho, en curso, pendiente: icono y texto) y tiempo tomado de las líneas `Mx: N s`. M3 dura unos 70 a 90 s sin `--dseg`, así que se avisa del tiempo esperado. Botón Cancelar.
3. **Resultado.** De arriba abajo:
   1. Estado global y sus motivos (`estado_global`, `motivos_global`) y el código de salida.
   2. Aviso obligatorio literal (`avisos_obligatorios`), barra fija al pie, siempre visible en todas las pantallas de resultado. No se acorta ni se reescribe.
   3. Calidad de la serie (`serie_qc`, `triaje`): estado, secuencia, grasa suprimida, nº de músculos evaluables, referencias y separación, regiones aceptadas y rechazadas, si la segmentación se reutilizó.
   4. Overlay de la máscara (`overlay.png`, 3 cortes) con texto alternativo.
   5. Tabla de músculos: sigla, músculo, lado, región, % de grasa (con erosión), grado provisional, estado. Filtros: región, estado, grado, lado, texto. Contador de filas filtradas. Cabecera fija y desplazamiento con teclado.
   6. Sensibilidad ±10 %: qué músculos cambian de grado y si el nivel 1 del ranking cambia.
   7. Ranking por niveles. Cada candidata va dentro de su nivel con criterios a favor y en contra y la fuente (T2 = Quijano-Roy 2012, revisada por pares; TC = resumen secundario del equipo). Si `ranking` está vacío, solo se muestra el caso vacío ("No hay candidatas ordenables con estos datos"), más las listas de incompatibles, no evaluables y sin criterios (con su fuente), las reglas no aplicables por signos no medidos y el descargo. Los dos ejemplos reales tienen el ranking vacío, así que la maqueta no dibuja niveles con datos.
   8. Limitaciones (`limitaciones`, completas).
4. **Historial.** Tabla con alias, estado, código de salida y nº de músculos evaluables; abrir un elemento carga su carpeta de salida. Se guarda en un JSON local (alias, estado, código, ruta). Nunca nombres ni fechas del paciente.

## 4. Cómo se muestra cada código de salida

| código | estado | presentación |
|---|---|---|
| 0 | ok | banda verde, icono de visto, "Estado global: ok". Si hay motivos (por ejemplo músculos dudosos), se listan igualmente |
| 10 | dudoso | banda ámbar, icono de triángulo. Se muestran los motivos del informe y el resultado completo |
| 20 | dudoso (sin datos suficientes) | banda gris, icono de círculo vacío. Motivos arriba. Tabla con "no evaluable" y su motivo, ranking vacío con la explicación de qué falta. Se muestra el overlay para revisar la segmentación |
| 2 | entrada no válida | banda roja con el motivo de `informe.md`; el usuario vuelve a Inicio con los campos conservados. No hay pantalla de resultado |
| 1 | fallo inesperado | banda roja "dudoso (error)" con el error literal del informe, sin resultados parciales como si fueran válidos. Enlace para abrir `informe.md` |

La app decide por el código de salida y comprueba que coincide con `estado_global` del informe; si no coinciden, lo trata como error.

## 5. Reglas de contenido

- Nunca la palabra "probable" ni probabilidades, porcentajes de confianza o puntuaciones que lo parezcan. La salida es una ordenación por **concordancia con el patrón publicado**.
- El lado L/R se marca siempre como no verificado: asterisco en la columna "Lado*" y nota al pie de la tabla. El informe no afirma lateralidad y el ranking no depende del lado.
- Los grados son provisionales y sin calibrar; el % de grasa es semicuantitativo (T1), no fracción grasa Dixon.
- El aviso obligatorio se pinta literal desde `avisos_obligatorios`.
- Todo texto de resultado viene del `informe.json`; la interfaz no genera frases clínicas propias.
- Cada fuente se etiqueta T2 o TC; las candidatas sin criterios suficientes se dicen como tales.

## 6. Accesibilidad

- Todo se maneja con teclado: pestañas y botones nativos, selectores nativos, tabla desplazable con `tabindex="0"`. Orden de tabulación = orden visual.
- Foco visible: contorno de 3 px `#1F5FBF` con separación de 2 px.
- El color nunca es la única señal: cada estado lleva icono y texto (visto "Evaluable/OK", triángulo "Dudoso", círculo "Sin datos / No evaluable", cruz "Error"); el grado es un número en recuadro.
- Contraste AA comprobado en la sección 2. Texto alternativo en el overlay. `role="status"` en el estado global y en el contador de filtros. Pestañas con `role="tablist"`/`tab`/`tabpanel` y `aria-selected`.
- Respeta `prefers-reduced-motion`. Usable a 1024 px de ancho (una columna) y a 1280 px (dos).

## 7. Fuera de esta versión

- Código de producción de la app (solo está la maqueta estática).
- Visor DICOM/NIfTI interactivo (hay un overlay estático de 3 cortes; referencia futura: `codingfisch/niftiview-app`).
- Edición o corrección manual de la segmentación, de grados o de umbrales.
- Procesado por lotes y comparación entre series o entre visitas.
- Exportar a PDF (se abre `informe.md` y se enseña la carpeta de salida).
- Informes con LLM, anonimización de DICOM, instalador y empaquetado (ver Tauri arriba).
- Los 5 signos (trefoil, target RF...) siguen sin medirse, y el ranking no está validado: la app no puede mejorar eso.
- Idioma único: español.
