# Cómo empaquetar myoscan en una copia autocontenida

Objetivo: una carpeta (o un zip) que se copie a otro equipo Linux x86_64 y funcione sin instalar Python ni conda. Esta guía recoge lo que se ha hecho y lo que queda por comprobar.

Carpeta resultante: `/home/pepe/Escritorio/myoscan/` (5,9 GB sin comprimir). Zip: `/home/pepe/Escritorio/myoscan.zip`.

## 0. Qué había y qué se ha cambiado

| Pieza | Origen | En la copia | Notas |
|---|---|---|---|
| Binario de la app | PyInstaller | `myoscan/myoscan` (199 MB) | Interfaz + Python + pywebview. No incluye la pipeline. |
| Lanzador | `mioscan.sh` | `myoscan/mioscan.sh` | Usa `./myoscan` si existe; si no, `mioscan_app/.venv` (modo desarrollo). |
| Interfaz | `mioscan_app/web/` | `myoscan/mioscan_app/` | Sin `resultados/` ni `.venv`. |
| Pipeline m1–m9 | `pipeline_completa/` | `myoscan/pipeline_completa/` | Sin tests. Incluye `ejemplos/sma_dicom/` (45 DICOM, 4,7 MB). |
| Trabajo auxiliar | `work/tejidos/`, `work/comparacion/`, `arbol_decision/` | `myoscan/work/`, `myoscan/arbol_decision/` | Solo lo que importa la pipeline. Incluye `musclemap_labels.csv`. |
| Entornos conda | `~/miniconda3/envs/{muscledecode,totalseg,MuscleMap}` | `myoscan/entornos/` | Empaquetados con conda-pack (ver paso 2). |

Rutas: ya no hay rutas fijas a `/home/pepe/...`.
- `pipeline_completa/rutas.py` (nuevo): `RAIZ` = carpeta padre de `pipeline_completa/`. `entorno(nombre)` busca `$MIOSCAN_ENTORNOS/<nombre>`, luego `<RAIZ>/entornos/<nombre>`, y por último `~/miniconda3/envs/<nombre>`.
- `m1_dicom.py`, `m2_triaje.py`, `m3_segmentacion.py`, `m7_ranking.py`, `mioscan_app/app.py` y `mioscan.sh` usan esas rutas relativas.

## 1. Entornos empaquetados

Hecho con conda-pack 0.9.2 (instalado en un venv en el scratchpad de la sesión).

```bash
conda-pack -n muscledecode -o muscledecode.tar.gz
conda-pack -n totalseg -o totalseg.tar.gz
conda-pack -n MuscleMap -o MuscleMap.tar.gz --ignore-editable-packages
```

Problemas encontrados:
- **`conda-unpack` falla** en el sistema de desarrollo porque su shebang es `#!/usr/bin/env python` y no existe `python`. Se ejecuta con el Python del propio entorno: `entornos/<E>/bin/python3 entornos/<E>/bin/conda-unpack`. Los tres scripts siguen con ese shebang; no afecta al uso normal.
- **MuscleMap no se podía empaquetar**: tenía el paquete `scripts` instalado en modo editable desde `repositorios_parecidos/MuscleMap/scripts`. Se empaquetó con `--ignore-editable-packages` y se copió `scripts/` dentro de `site-packages/scripts`. Sin esto `mm_segment` no encuentra `scripts.mm_segment`.

## 2. Comprobaciones hechas

1. Intérpretes: `muscledecode` y `totalseg` son Python 3.10.22; `MuscleMap` es 3.11.8. `import scripts.mm_segment` funciona con el de MuscleMap.
2. `m9_cli.py --help` se ejecuta desde la copia usando `entornos/muscledecode`.
3. **Caso completo desde la copia**: `pipeline_completa/ejemplos/sma_dicom` con `--alias prueba_copia`, salida fuera de la copia. Resultado: `estado_global: ok`, `EXIT=0`. Tiempos: m1 0,7 s, m2 1,0 s, m3 69,0 s, m4 2,1 s, m8 0,7 s.
4. No hay `.dcm` de pacientes fuera de `pipeline_completa/ejemplos/sma_dicom`, ni `t1.nii.gz` ni `dseg*` en la copia.

Un primer intento falló en m3 por `work/comparacion/musclemap_labels.csv`, que no se había copiado. Se añadió a la copia y el caso pasó.

## 3. Pasos para otro equipo

1. Descomprimir `myoscan.zip`.
2. Desde la carpeta `myoscan/`, ejecutar `./mioscan.sh` (necesita pantalla: `DISPLAY` o `WAYLAND_DISPLAY`) o `./myoscan`.
3. Para la pipeline en línea de comandos:
   ```bash
   cd myoscan
   entornos/muscledecode/bin/python3 -I pipeline_completa/m9_cli.py pipeline_completa/ejemplos/sma_dicom --alias prueba --salida ~/Escritorio/prueba_myoscan
   ```
   Códigos de salida: `0` correcto, `10`/`20` dudoso, `2` entrada no válida, `1` fallo.
4. Comprobar que en la salida aparecen `informe.md`, `informe.json`, `porcentajes.csv`, `overlay.png` y `estado_global` es `ok` o `dudoso`.

## 4. Excluir siempre del zip

`Dataset/`, `mioscan_app/resultados/`, `.dcm` y `t1.nii.gz` fuera de `ejemplos/`, `credentials.txt`, `.claude/`, `repo_bits_PP/`, `__pycache__/`, `.pytest_cache/`.

## 5. Limitaciones que siguen

- **Solo probado en el equipo de desarrollo** (Ubuntu, x86_64). En otro equipo hay que comprobar el punto 3.
- **El binario `myoscan` no se ha probado abriendo la ventana.** Depende de WebKitGTK 4.1 instalado en el sistema.
- Los entornos conda son de Linux x86_64 y llevan las rutas de la máquina de origen hasta que se ejecuta `conda-unpack`.
- MuscleMap tarda unos 70 s por serie y necesita RAM suficiente (7,6 GB bastan en el equipo de desarrollo).
- La copia no es un instalador: no crea accesos de escritorio.
- Zip de unos varios GB por la carpeta `entornos/`.
