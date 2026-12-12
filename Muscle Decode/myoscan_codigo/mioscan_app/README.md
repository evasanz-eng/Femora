# mioscan

Aplicación de escritorio (pywebview + GTK) que lanza la pipeline de MuscleDecode sobre una serie de RM muscular y muestra el resultado: calidad de la serie, porcentaje de grasa por músculo, grados provisionales, control visual de la segmentación y ranking de candidatas.

Es una herramienta de apoyo en investigación. **No diagnostica.** Lo que no está validado se describe en `pipeline_completa/README.md`.

## Requisitos

- Entornos conda de la pipeline. El intérprete que usa la CLI es `~/miniconda3/envs/muscledecode/bin/python`.
- Sistema con GTK y WebKit2 4.1 (`gir1.2-webkit2-4.1` y `python3-gi` en Ubuntu 24.04).
- Un venv con pywebview. Se crea con `--system-site-packages` para ver `gi` del sistema.

## Instalación

```bash
python3 -m venv --system-site-packages mioscan_app/.venv
mioscan_app/.venv/bin/pip install -r mioscan_app/requirements.txt
```

## Arranque

```bash
mioscan_app/.venv/bin/python mioscan_app/app.py
```

## Uso

La app tiene cuatro pantallas, en las pestañas de arriba:

1. **Inicio**: elige la carpeta DICOM (una sola serie), escribe un alias (solo letras sin acentos, números, `_` y `-`; no escribas nombre ni fecha del paciente) y, si quieres, una segmentación `.nii.gz` ya existente. Sin segmentación, MuscleMap tarda unos 70 a 90 s. Pulsa **Analizar**.
2. **Progreso**: muestra los pasos M1 a M8 con su tiempo.
3. **Resultado**: estado global, calidad de la serie, sensibilidad ±10 %, control visual de la segmentación, tabla de músculos con filtros, ranking de candidatas y limitaciones.
4. **Historial**: los análisis guardados. Un clic en una fila reabre su resultado.

## Dónde quedan los resultados

- `mioscan_app/resultados/<alias>/`: salida de la CLI (informe, CSV, overlay, ranking, etc.). Se borra y se regenera si se vuelve a analizar el mismo alias.
- `mioscan_app/historial.json`: alias, estado global, código de salida y carpeta. No guarda nombres ni fechas del paciente.

Ambos están en `.gitignore`.

## Tests

```bash
mioscan_app/.venv/bin/python -m pytest mioscan_app/tests -q
timeout 180 mioscan_app/.venv/bin/python mioscan_app/tests/integracion_gui.py
```

- `test_app.py` prueba la API Python. Usa un directorio temporal, no toca los resultados ni el historial reales.
- `integracion_gui.py` abre la ventana real, elige carpeta y segmentación, analiza, comprueba la pantalla de Resultado y el Historial, y termina con código 0 si todo pasa. Necesita pantalla gráfica. Sustituye solo el diálogo nativo de carpeta y fichero, porque no se puede automatizar. Escribe en un directorio de scratchpad, no en la carpeta de la app.

## Limitaciones

- No se puede cancelar un análisis en curso. Hay que esperar a que termine.
- Es una herramienta de apoyo en investigación y no diagnostica.
- Lo que no está validado, incluidas las limitaciones de la pipeline y de los modelos de segmentación, está en `pipeline_completa/README.md`.
