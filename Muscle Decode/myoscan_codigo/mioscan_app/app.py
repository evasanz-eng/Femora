"""Backend de myoscan: clase Api (puente JS) y arranque de la ventana pywebview."""
import base64
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading

import webview

import exportar as exportacion

# AQUI es donde están los recursos (web/). En el binario PyInstaller __file__ apunta a la carpeta
# temporal de extracción, así que la raíz se busca subiendo desde la ubicación del ejecutable
# hasta encontrar la carpeta que contiene pipeline_completa/ (vale myoscan/ o myoscan/dist/).
AQUI = os.path.dirname(os.path.abspath(__file__))


def _raiz():
    if not getattr(sys, "frozen", False):
        return os.path.dirname(AQUI)
    carpeta = os.path.dirname(os.path.abspath(sys.executable))
    while carpeta != os.path.dirname(carpeta):
        if os.path.isdir(os.path.join(carpeta, "pipeline_completa")):
            return carpeta
        carpeta = os.path.dirname(carpeta)
    raise FileNotFoundError("no encuentro pipeline_completa/ junto al ejecutable")


RAIZ = _raiz()
DATOS = os.path.join(RAIZ, "mioscan_app")
RESULTADOS = os.path.join(DATOS, "resultados")
HISTORIAL = os.path.join(DATOS, "historial.json")


def _python_entorno(nombre):
    # Mismo orden que pipeline_completa/rutas.py: $MIOSCAN_ENTORNOS, <RAIZ>/entornos, ~/miniconda3.
    for base in (os.environ.get("MIOSCAN_ENTORNOS"), os.path.join(RAIZ, "entornos"),
                 os.path.expanduser("~/miniconda3/envs")):
        if base and os.path.isdir(os.path.join(base, nombre)):
            return os.path.join(base, nombre, "bin", "python")
    return os.path.join(RAIZ, "entornos", nombre, "bin", "python")


PY_PIPE = _python_entorno("muscledecode")
CLI = os.path.join(RAIZ, "pipeline_completa", "m9_cli.py")
PASO = re.compile(r"^(m\d_\w+): ([\d.]+) s$")


def _seguro(fn):
    # Ningún método deja escapar excepciones hacia JS: se devuelven como {"error": ...}.
    @functools.wraps(fn)
    def envoltura(self, *args):
        try:
            return fn(self, *args)
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}
    return envoltura


def _dentro(ruta, base):
    # realpath evita escapar de `base` con symlinks o rutas con "..".
    real, raiz = os.path.realpath(ruta), os.path.realpath(base)
    return real != raiz and os.path.commonpath([real, raiz]) == raiz


def _leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _leer_json_o_none(ruta):
    return _leer_json(ruta) if os.path.isfile(ruta) else None


def _leer_historial():
    return _leer_json(HISTORIAL) if os.path.isfile(HISTORIAL) else []


def _guardar_historial(lista):
    with open(HISTORIAL, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=2)


def _png_b64(ruta):
    if not os.path.isfile(ruta):
        return None
    with open(ruta, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def _estado_global(salida):
    try:
        return _leer_json(os.path.join(salida, "informe.json")).get("estado_global")
    except (OSError, ValueError):
        return None


class Api:
    def __init__(self):
        self._lock = threading.Lock()
        self._estado = {"en_curso": False, "pasos": [], "codigo": None, "salida": None, "stderr": ""}

    @_seguro
    def elegir_carpeta(self):
        # pywebview 6: FOLDER_DIALOG y OPEN_DIALOG están deprecadas; usar webview.FileDialog.
        r = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
        return {"ruta": r[0] if r else None}

    @_seguro
    def elegir_dseg(self):
        r = webview.windows[0].create_file_dialog(
            webview.FileDialog.OPEN, file_types=("NIfTI (*.nii.gz)",))
        return {"ruta": r[0] if r else None}

    @_seguro
    def analizar(self, carpeta, alias, dseg):
        # fullmatch y no ^...$: con $ un "\n" final pasaría la validación.
        if not re.fullmatch(r"[A-Za-z0-9_-]+", alias or ""):
            raise ValueError("el alias solo puede tener letras, números, '_' y '-'")
        if not os.path.isdir(carpeta or ""):
            raise ValueError(f"no existe la carpeta: {carpeta}")
        if dseg and not os.path.isfile(dseg):
            raise ValueError(f"no existe el dseg: {dseg}")

        salida = os.path.join(RESULTADOS, alias)
        with self._lock:
            if self._estado["en_curso"]:
                raise RuntimeError("ya hay un análisis en curso")
            os.makedirs(RESULTADOS, exist_ok=True)
            if os.path.isdir(salida):
                if not _dentro(salida, RESULTADOS):
                    raise ValueError("la salida debe estar dentro de resultados/")
                shutil.rmtree(os.path.realpath(salida))
            self._estado = {"en_curso": True, "pasos": [], "codigo": None, "salida": salida, "stderr": ""}

        threading.Thread(target=self._correr, args=(carpeta, alias, dseg, salida), daemon=True).start()
        return {"ok": True}

    def _correr(self, carpeta, alias, dseg, salida):
        cmd = [PY_PIPE, "-I", CLI, carpeta, "--alias", alias, "--salida", salida]
        if dseg:
            cmd += ["--dseg", dseg]
        codigo, err = 1, ""
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            # stderr se lee en paralelo: si su pipe se llena, la CLI se bloquea y no cierra stdout.
            errores = []
            lector = threading.Thread(target=lambda: errores.append(proc.stderr.read()), daemon=True)
            lector.start()
            for linea in proc.stdout:
                m = PASO.match(linea.strip())
                if m:
                    with self._lock:
                        self._estado["pasos"].append({"paso": m.group(1), "segundos": float(m.group(2))})
            codigo = proc.wait()
            lector.join()
            err = errores[0] if errores else ""
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        try:
            entrada = {"alias": alias, "estado_global": _estado_global(salida),
                       "codigo": codigo, "salida": salida}
            with self._lock:
                _guardar_historial([entrada] + [h for h in _leer_historial() if h.get("alias") != alias])
        finally:
            # en_curso solo baja después de escribir el historial, para que la UI lo vea completo.
            with self._lock:
                self._estado.update(en_curso=False, codigo=codigo, stderr=err)

    @_seguro
    def estado(self):
        with self._lock:
            return dict(self._estado, pasos=list(self._estado["pasos"]))

    @_seguro
    def cargar(self, salida):
        if not _dentro(salida, RESULTADOS) or not os.path.isdir(salida):
            raise ValueError("la salida debe ser una carpeta dentro de resultados/")
        real = os.path.realpath(salida)
        with self._lock:
            codigo = next((h.get("codigo") for h in _leer_historial()
                           if os.path.realpath(h.get("salida") or "") == real), None)
        return {
            "salida": real,
            "informe": _leer_json(os.path.join(real, "informe.json")),
            "codigo": codigo,
            "overlay": _png_b64(os.path.join(real, "overlay.png")),
            "figura": _png_b64(os.path.join(real, "informe_visual.png")),
            "ranking": _leer_json_o_none(os.path.join(real, "ranking.json")),
            "grados": _leer_json_o_none(os.path.join(real, "grados.json")),
        }

    @_seguro
    def exportar(self, salida):
        if not _dentro(salida, RESULTADOS) or not os.path.isdir(salida):
            raise ValueError("la salida debe ser una carpeta dentro de resultados/")
        r = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
        if not r:
            return {"rutas": []}
        return {"rutas": exportacion.exportar(os.path.realpath(salida), r[0])}

    @_seguro
    def historial(self):
        with self._lock:
            return _leer_historial()


def main():
    html = os.path.join(AQUI, "web", "index.html")
    webview.create_window("myoscan", html, js_api=Api(), width=1280, height=800, min_size=(1024, 700))
    webview.start(gui="gtk")


if __name__ == "__main__":
    main()
