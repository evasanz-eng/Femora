# Cómo lanzar MuscleDecode

Hay dos formas de usarlo: la **app de escritorio mioscan** y la **CLI** de la pipeline. Las dos hacen lo mismo: reciben una serie DICOM de RM de piernas y devuelven el informe, el CSV de porcentajes por músculo y el ranking de candidatas. Todas las órdenes se lanzan desde la raíz del proyecto:

```bash
cd /home/pepe/Escritorio/01_Universidad/Hackthon
```

## 1. App de escritorio (mioscan)

Instalación (una vez):
```bash
python3 -m venv --system-site-packages mioscan_app/.venv
```
```bash
mioscan_app/.venv/bin/pip install -r mioscan_app/requirements.txt
```

Arranque (desde la carpeta del proyecto, o con doble clic en `myoscan.desktop`):
```bash
./mioscan.sh
```
`mioscan.sh` usa el binario empaquetado `dist/myoscan` si existe y, si no, el entorno de desarrollo `mioscan_app/.venv`. Para lanzar el entorno de desarrollo a mano: `mioscan_app/.venv/bin/python mioscan_app/app.py`.

Uso:
1. **Inicio:** elige la carpeta de la serie DICOM y escribe un alias. El alias solo admite letras sin acentos, números, `_` y `-`; nunca el nombre del paciente. Pulsa **Analizar**.
2. **Progreso:** muestra los pasos M1 a M8. Si no das una segmentación ya hecha, MuscleMap tarda unos 70–90 s.
3. **Resultado:** estado global, calidad de la serie, imagen de control, tabla por músculo y ranking.
4. **Historial:** reabre análisis anteriores.

Los resultados quedan en `mioscan_app/resultados/<alias>/`.

## 2. CLI (sin interfaz)

```bash
~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py "Dataset/casos/sma/MR t1_tse_ax 2 blocs" --alias sma_blocs --salida /tmp/mioscan_sma
```
- `--dseg <fichero.nii.gz>` (opcional) reutiliza una segmentación ya hecha y se salta MuscleMap.
- Los resultados quedan en la carpeta `--salida`: `informe.md`, `informe.json`, `porcentajes.csv`, `overlay.png`, etc.
- Códigos de salida:

| Código | Significado |
|---|---|
| 0 | ok |
| 10 | dudoso, con su motivo |
| 20 | sin datos suficientes |
| 2 | entrada no válida (varias series en la carpeta o alias incorrecto) |
| 1 | error inesperado; deja igualmente un informe con el error |

## 3. Requisitos

- Entornos conda: `muscledecode`, `MuscleMap` (segmentación) y `totalseg` (lectura DICOM con SimpleITK).
- GTK con WebKit2 4.1 del sistema (solo para la app).
- 7,6 GB de RAM bastan. Analiza **una serie cada vez**, porque MuscleMap no cabe dos veces en memoria.

## 4. Tests

```bash
~/miniconda3/envs/muscledecode/bin/python -I -m pytest pipeline_completa/tests -q -m "not lento"
```
```bash
mioscan_app/.venv/bin/python -m pytest mioscan_app/tests -q
```
```bash
timeout 180 mioscan_app/.venv/bin/python mioscan_app/tests/integracion_gui.py
```

## 5. Más información

- Pipeline, módulos y qué no está validado: `pipeline_completa/README.md`
- App: `mioscan_app/README.md`, `mioscan_app/DISENO.md`

Es una herramienta de apoyo en investigación. **No es un diagnóstico.**
