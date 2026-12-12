# Contrato JS ↔ Python de mioscan (firmado: Opus)

Estructura:
```
mioscan_app/
  app.py            # backend pywebview (Haiku A)
  web/index.html, web/styles.css, web/app.js   # frontend (Haiku B), sale de mockup.html
  resultados/<alias>/   # salida de la CLI (no se versiona)
  historial.json        # [{alias, estado_global, codigo, salida}] (no se versiona)
  tests/test_app.py
```
Arranque: `mioscan_app/.venv/bin/python mioscan_app/app.py`. El venv se crea con `python3 -m venv --system-site-packages` para usar el GTK/WebKit2 4.1 del sistema, y lleva `pywebview` instalado. La pipeline se llama por subprocess con `~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py`.

Métodos de `window.pywebview.api`. Todos devuelven JSON serializable y ninguno lanza excepciones hacia JS: los errores llegan como `{"error": "texto"}`.

| Método | Devuelve |
|---|---|
| `elegir_carpeta()` | `{"ruta": str}` o `{"ruta": null}` si se cancela (diálogo de carpeta nativo) |
| `elegir_dseg()` | `{"ruta": str|null}` (diálogo de fichero `.nii.gz`) |
| `analizar(carpeta, alias, dseg)` | `{"ok": true}` al lanzar la CLI en un hilo; `{"error": ...}` si ya hay un análisis en curso, si el alias no cumple `^[A-Za-z0-9_-]+$` o si la carpeta no existe. `dseg` puede ser `null`. La salida va a `resultados/<alias>/`, que se borra antes si ya existía |
| `estado()` | `{"en_curso": bool, "pasos": [{"paso": "m1_dicom", "segundos": 0.7}, …], "codigo": int|null, "salida": str|null, "stderr": str}`. Los pasos salen de las líneas `<paso>: <N> s` de la CLI. `codigo` es null mientras corre. El frontend llama a `estado()` cada 500 ms |
| `cargar(salida)` | `{"informe": <informe.json>, "codigo": int|null, "overlay": "data:image/png;base64,…" o null, "ranking": <ranking.json> o null, "grados": <grados.json> o null}`. Solo acepta rutas dentro de `resultados/` |
| `historial()` | lista de `{alias, estado_global, codigo, salida}`, la más reciente primero. Se añade una entrada (o se reemplaza la del mismo alias) al terminar cada análisis |

Códigos de la CLI: 0 ok, 10 dudoso, 20 sin datos, 2 entrada no válida, 1 error. La presentación de cada código está en `DISENO.md`. Nada de nombres ni fechas del paciente en `historial.json`.
