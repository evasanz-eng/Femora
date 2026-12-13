"""Prueba de integración de la GUI de femora con la ventana pywebview real (GTK).

Crea la ventana como main() de app.py, pero arranca con webview.start(func=prueba).
En prueba() se maneja la interfaz por JS igual que un usuario: elegir carpeta y dseg,
escribir el alias, pulsar Analizar, esperar al Resultado y abrir el Historial.

Único desvío: el diálogo nativo de carpeta/fichero no se puede automatizar. Se sustituye
window.pywebview.api.elegir_carpeta / elegir_dseg por funciones que devuelven las rutas
de prueba. El frontend sigue leyéndolas por su camino normal (botón -> llamar -> campo).

Uso: timeout 180 femora_app/.venv/bin/python femora_app/tests/integracion_gui.py
Código de salida: 0 si todas las comprobaciones pasan, 1 si alguna falla.
"""
import json
import os
import shutil
import sys
import time
import traceback

RAIZ_APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HACKTHON = os.path.dirname(RAIZ_APP)
sys.path.insert(0, RAIZ_APP)

import webview  # noqa: E402
import app  # noqa: E402

CARPETA = os.path.join(HACKTHON, "Dataset", "casos", "sma", "MR t1_tse_ax 2 blocs")
DSEG = os.path.join(HACKTHON, "work", "comparacion", "musclemap", "sma_blocs", "sma_blocs_dseg.nii.gz")
ALIAS = "gui_sma"
TMP = os.environ.get(
    "FEMORA_GUI_IT_DIR",
    "/tmp/claude-1000/-home-pepe-Escritorio-01-Universidad-Hackthon/"
    "9419c060-0eb6-496c-9f27-cd0c42fa24bc/scratchpad/gui_it",
)
AVISO_INICIO = "Herramienta de apoyo en investigación"
TIMEOUT_RESULTADO = 120
TIMEOUT_CARGA = 60

resultados = []  # (nombre, ok, detalle)
codigo_final = 1


def anotar(nombre, ok, detalle=""):
    resultados.append((nombre, bool(ok), detalle))
    print(f"{'OK   ' if ok else 'FALLO'} {nombre}" + (f": {detalle}" if detalle else ""), flush=True)


def js(ventana, expr):
    return ventana.evaluate_js(expr)


def esperar(cond, timeout, paso=0.5):
    fin = time.monotonic() + timeout
    while time.monotonic() < fin:
        try:
            if cond():
                return True
        except Exception:
            pass  # la página puede estar recargándose; se reintenta
        time.sleep(paso)
    return False


STUB_DIALOGOS = """
(() => {
  const a = window.pywebview.api;
  const carpeta = () => Promise.resolve({ ruta: %(carpeta)s });
  const dseg = () => Promise.resolve({ ruta: %(dseg)s });
  carpeta.__stub = true;
  dseg.__stub = true;
  a.elegir_carpeta = carpeta;
  a.elegir_dseg = dseg;
  return a.elegir_carpeta.__stub === true && a.elegir_dseg.__stub === true;
})()
""" % {"carpeta": json.dumps(CARPETA), "dseg": json.dumps(DSEG)}


def prueba(ventana):
    try:
        ejecutar(ventana)
    except Exception:
        anotar("excepción no controlada", False, traceback.format_exc().strip().splitlines()[-1])
        traceback.print_exc()
    finally:
        ventana.destroy()


def ejecutar(ventana):
    # 1. Carga de la página y de la API.
    if not ventana.events.loaded.wait(TIMEOUT_CARGA):
        anotar("carga de la página", False, f"no cargó en {TIMEOUT_CARGA} s")
        return
    api_lista = esperar(lambda: js(ventana, "!!(window.pywebview && window.pywebview.api)") is True, 30)
    anotar("window.pywebview.api disponible", api_lista)
    if not api_lista:
        return

    # 2. Sustituir solo los diálogos nativos; sin el marcador no se pulsa nada (evita abrir un diálogo real).
    if js(ventana, STUB_DIALOGOS) is not True:
        anotar("sustitución de diálogos nativos", False, "no se pudo sustituir elegir_carpeta/elegir_dseg")
        return
    anotar("sustitución de diálogos nativos", True, "solo diálogos; el resto es la app real")

    # Carpeta y dseg por el botón del frontend, como un usuario.
    js(ventana, "document.getElementById('b-carpeta').click()")
    ok_carpeta = esperar(lambda: js(ventana, "document.getElementById('carpeta').value") == CARPETA, 15)
    anotar("carpeta elegida en el frontend", ok_carpeta)
    js(ventana, "document.getElementById('b-dseg').click()")
    ok_dseg = esperar(lambda: js(ventana, "document.getElementById('dseg').value") == DSEG, 15)
    anotar("segmentación elegida en el frontend", ok_dseg)
    if not (ok_carpeta and ok_dseg):
        return

    # Alias por teclado simulado: valor + evento input.
    js(ventana, """
    (() => {
      const campo = document.getElementById('alias');
      campo.value = %s;
      campo.dispatchEvent(new Event('input', { bubbles: true }));
    })()
    """ % json.dumps(ALIAS))
    anotar("alias escrito", js(ventana, "document.getElementById('alias').value") == ALIAS)

    # 3. Analizar y esperar al Resultado (o a un error visible).
    js(ventana, "document.getElementById('b-analizar').click()")

    def fin_o_error():
        resultado = js(ventana, "!document.getElementById('v-resultado').hidden")
        banda = js(ventana, "!document.getElementById('banda').hidden")
        return resultado is True or banda is True

    if not esperar(fin_o_error, TIMEOUT_RESULTADO, paso=1.0):
        anotar("pantalla Resultado", False, f"no apareció en {TIMEOUT_RESULTADO} s")
        return
    texto_banda = js(ventana, "document.getElementById('banda-t').textContent") or ""
    if js(ventana, "!document.getElementById('v-resultado').hidden") is not True:
        anotar("pantalla Resultado", False, f"error en el frontend: {texto_banda!r}")
        return
    anotar("pantalla Resultado", True)
    anotar("sin banda de error", not texto_banda.strip(), texto_banda.strip())

    # 4. Comprobaciones del Resultado.
    estado = js(ventana, "document.getElementById('estado').textContent") or ""
    anotar("texto 'Estat global' (idioma por defecto catalán)", "Estat global" in estado, estado[:80])
    anotar("alias en el estado", ALIAS in estado)
    aviso = js(ventana, "document.getElementById('aviso').textContent") or ""
    anotar("aviso 'Herramienta de apoyo en investigación'", AVISO_INICIO in aviso, aviso.strip()[:80])
    src = js(ventana, "document.getElementById('overlay').getAttribute('src') || ''") or ""
    anotar("imagen overlay data:image/png;base64", src.startswith("data:image/png;base64,"), src[:30])
    filas = js(ventana, "document.querySelectorAll('#tbody tr').length")
    anotar("tabla de músculos con más de 20 filas", isinstance(filas, int) and filas > 20, f"{filas} filas")
    texto = js(ventana, "document.body.innerText") or ""
    anotar("sin la palabra 'probable'", not _tiene_probable(texto))

    # 5. Captura: pywebview con GTK no expone captura de la ventana.
    print("SALTADO captura de pantalla: pywebview/GTK no tiene API de captura y una captura de "
          "escritorio puede mostrar contenido ajeno a la app.", flush=True)

    # 6. Historial.
    js(ventana, "document.getElementById('t-historial').click()")
    en_historial = esperar(
        lambda: ALIAS in (js(ventana, "document.getElementById('hist').innerText") or ""), 30)
    anotar("alias en el Historial", en_historial)


def _tiene_probable(texto):
    import re
    return re.search(r"\bprobable\b", texto, re.IGNORECASE) is not None


def preparar_tmp():
    os.makedirs(TMP, exist_ok=True)
    app.RESULTADOS = os.path.join(TMP, "resultados")
    app.HISTORIAL = os.path.join(TMP, "historial.json")
    if os.path.isdir(app.RESULTADOS):
        shutil.rmtree(app.RESULTADOS)
    if os.path.isfile(app.HISTORIAL):
        os.remove(app.HISTORIAL)


def main():
    global codigo_final
    preparar_tmp()
    html = os.path.join(app.AQUI, "web", "index.html")
    ventana = webview.create_window(
        "Femora", html, js_api=app.Api(), width=1280, height=800, min_size=(1024, 700))
    webview.start(gui="gtk", func=prueba, args=(ventana,))
    fallos = [n for n, ok, _ in resultados if not ok]
    print(f"\nResumen: {len(resultados) - len(fallos)} OK, {len(fallos)} FALLO", flush=True)
    codigo_final = 0 if resultados and not fallos else 1
    return codigo_final


if __name__ == "__main__":
    sys.exit(main())
