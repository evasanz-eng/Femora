"""Prueba extremo a extremo (PROMPT §7, prueba 10). No es pytest.

Recorre todas las series de Dataset/casos que tienen .dcm, ejecuta la CLI m9_cli.py con --dseg
(segmentación de MuscleMap ya existente en work/comparacion/musclemap) y escribe la tabla en
pipeline_completa/tests/e2e_resultados.md.

Uso:
    ~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/tests/e2e.py
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]  # pipeline_completa
RAIZ = AQUI.parent
CLI = AQUI / "m9_cli.py"
CASOS = RAIZ / "Dataset/casos"
MUSCLEMAP = RAIZ / "work/comparacion/musclemap"
SCRATCH = Path("/tmp/claude-1000/-home-pepe-Escritorio-01-Universidad-Hackthon/"
               "9419c060-0eb6-496c-9f27-cd0c42fa24bc/scratchpad/e2e")
SALIDA_MD = AQUI / "tests" / "e2e_resultados.md"

# Mismo criterio que pipeline/dicom_to_nifti.py::sanear. Excepciones de MuscleMap (alias fijados).
EXCEPCIONES = {
    "tk2__MR_TRAT1_TSE_muslo": "tk2_muslo",
    "tk2__MR_TRAT1_TSE_tibia": "tk2_tibia",
    "lmna__MR_t1_tse_TRA_448-2": "lmna_448-2",
    "sma__MR_t1_tse_ax_2_blocs": "sma_blocs",
}

CABECERA = ("| alias | código | estado_global | estado de la serie | nº músculos evaluables | "
            "conclusión del árbol | nivel 1 | tiempo total (s) | error literal |")


def sanear(nombre):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", nombre).strip("_")


def series_dicom():
    """Lista (alias, carpeta DICOM) de todas las series con .dcm."""
    lista = []
    for caso in sorted(p for p in CASOS.iterdir() if p.is_dir()):
        for serie in sorted(p for p in caso.iterdir() if p.is_dir()):
            if not any(serie.glob("*.dcm")):
                continue
            nombre = sanear(f"{caso.name}__{serie.name}")
            lista.append((EXCEPCIONES.get(nombre, nombre), serie))
    return lista


def _json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _ultima_linea(texto):
    lineas = [l for l in (texto or "").strip().splitlines() if l.strip()]
    return lineas[-1] if lineas else ""


def correr(alias, carpeta):
    dseg = MUSCLEMAP / alias / f"{alias}_dseg.nii.gz"
    salida = SCRATCH / alias
    fila = {"alias": alias, "codigo": "-", "estado": "-", "serie": "-", "n_eval": "-",
            "conclusion": "-", "nivel1": "-", "tiempo": "-", "error": ""}
    if not dseg.exists():
        fila["error"] = f"no existe {dseg}"
        fila["codigo"] = "-"
        return fila
    shutil.rmtree(salida, ignore_errors=True)
    inicio = time.time()
    r = subprocess.run(
        [sys.executable, "-I", str(CLI), str(carpeta), "--alias", alias,
         "--salida", str(salida), "--dseg", str(dseg)],
        cwd=RAIZ, capture_output=True, text=True, timeout=1800)
    fila["tiempo"] = f"{time.time() - inicio:.1f}"
    fila["codigo"] = str(r.returncode)
    if r.returncode not in (0, 10, 20):
        fila["error"] = _ultima_linea(r.stderr) or _ultima_linea(r.stdout) or "(sin salida)"

    informe = _json(salida / "informe.json")
    qc = _json(salida / "serie_qc.json")
    rank = _json(salida / "ranking.json")
    if informe:
        fila["estado"] = informe.get("estado_global", "-")
    if qc:
        fila["serie"] = qc.get("estado", "-")
        fila["n_eval"] = str(qc.get("n_musculos_evaluables", "-"))
    if rank:
        res = rank["resultado"]
        fila["conclusion"] = res["conclusion"]
        if res["ranking"]:
            fila["nivel1"] = ", ".join(sorted(g["enfermedad"] for g in res["ranking"][0]["candidatos"]))
    return fila


def tabla(filas):
    out = [CABECERA, "|" + "---|" * 9]
    for f in filas:
        celdas = [f["alias"], f["codigo"], f["estado"], f["serie"], f["n_eval"], f["conclusion"],
                  f["nivel1"], f["tiempo"], f["error"].replace("|", "/") or "-"]
        out.append("| " + " | ".join(celdas) + " |")
    return "\n".join(out)


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    filas = []
    for alias, carpeta in series_dicom():
        print(f"ejecutando {alias} ...", flush=True)
        f = correr(alias, carpeta)
        print(f"  codigo={f['codigo']} estado={f['estado']} t={f['tiempo']} s", flush=True)
        filas.append(f)
    texto = tabla(filas)
    SALIDA_MD.write_text(
        "# Resultados extremo a extremo\n\n"
        "Ejecución de `pipeline_completa/tests/e2e.py`: todas las series con DICOM, con `--dseg` "
        "(segmentación de MuscleMap ya existente). Salidas en la carpeta temporal de la sesión. "
        "Códigos: 0 ok, 10 dudoso, 20 dudoso (sin datos suficientes), 1 error inesperado, 2 entrada no válida.\n\n"
        + texto + "\n", encoding="utf-8")
    print(texto)
    print(f"escrito: {SALIDA_MD}")


if __name__ == "__main__":
    main()
