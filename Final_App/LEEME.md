# Femora

**Instalación paso a paso (para principiantes): [GUIA_INSTALACION.md](GUIA_INSTALACION.md)**

Interfaz de escritorio para el análisis de resonancias musculares (MuscleDecode). Herramienta de apoyo a la investigación; no es un diagnóstico.

## Contenido de esta carpeta

- `femora` — binario de la interfaz (PyInstaller). **No está en git** por su tamaño (~215 MB). Descárgalo de la release: https://github.com/evasanz-eng/bits/releases/tag/v0.1-demo
- `femora.sh` — lanzador. Usa `./femora` si existe; si no, el entorno de desarrollo `femora_app/.venv`.
- `femora_app/` — código de la interfaz (`app.py`, `exportar.py`, `web/`, tests).
- `pipeline_completa/` — pipeline m1–m9 (código y contratos, sin datos de ejemplo).
- `work/`, `arbol_decision/` — código auxiliar que usa el pipeline.

## Cómo lanzarla

1. Descarga `femora` de la release (enlace arriba) y colócalo en esta carpeta, junto a `femora.sh`.
2. Dale permisos de ejecución una vez: `chmod +x femora femora.sh`.
3. Doble clic en `femora` o ejecuta `./femora.sh` desde un terminal.

Requiere WebKitGTK 4.1 en el sistema.

## Qué no incluye

- **Entornos conda** del pipeline (`muscledecode`, `totalseg`, `MuscleMap`). Son de varios GB y van aparte. Sin ellos la interfaz abre, pero el análisis no se puede ejecutar.
- **Datos de pacientes y ejemplos** (`pipeline_completa/ejemplos/`). No se suben a git.

## Idioma

La interfaz arranca en catalán. El selector de la cabecera permite cambiar a castellano o inglés.
