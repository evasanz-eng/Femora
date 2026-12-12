"""M1: convierte una serie DICOM en trabajo/t1.nii.gz y escribe trabajo/meta.json.

SimpleITK solo existe en el entorno totalseg. ejecutar() se llama desde muscledecode
y lanza este mismo fichero con ese Python en modo --interno.
"""
import json
import os
import subprocess
import sys

# Se ejecuta también como script con -I (sin la carpeta en sys.path): la añadimos a mano.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rutas import entorno  # noqa: E402

SITK_PY = os.path.join(entorno("totalseg"), "bin", "python")

# Solo estas etiquetas DICOM (P8). Nada de nombre, fechas, IDs ni UIDs.
ETIQUETAS = {
    "descripcion_serie": "0008|103e",
    "scanning_sequence": "0018|0020",
    "sequence_variant": "0018|0021",
    "scan_options": "0018|0022",
    "tiempo_inversion_ms": "0018|0082",
    "tr_ms": "0018|0080",
    "te_ms": "0018|0081",
}
NUMERICAS = {"tiempo_inversion_ms", "tr_ms", "te_ms"}


class EntradaInvalida(Exception):
    pass


def _numero(texto):
    try:
        return float(texto)
    except ValueError:
        return None


def _interno(carpeta, trabajo):
    import SimpleITK as sitk

    ids = sitk.ImageSeriesReader.GetGDCMSeriesIDs(carpeta)
    if len(ids) != 1:
        raise EntradaInvalida(
            f"n_series_detectadas={len(ids)}: la carpeta debe contener exactamente una serie DICOM")
    ficheros = sitk.ImageSeriesReader.GetGDCMSeriesFileNames(carpeta, ids[0])
    lector = sitk.ImageSeriesReader()
    lector.SetFileNames(ficheros)
    sitk.WriteImage(lector.Execute(), os.path.join(trabajo, "t1.nii.gz"))

    primero = sitk.ImageFileReader()
    primero.SetFileName(ficheros[0])
    primero.ReadImageInformation()
    cabecera = {}
    for clave, etiqueta in ETIQUETAS.items():
        texto = primero.GetMetaData(etiqueta).strip() if primero.HasMetaDataKey(etiqueta) else ""
        cabecera[clave] = _numero(texto) if clave in NUMERICAS else texto
    return {"n_series_detectadas": 1, "cabecera": cabecera}


def ejecutar(trabajo, carpeta_dicom, alias):
    import nibabel as nib

    os.makedirs(trabajo, exist_ok=True)
    p = subprocess.run(
        [SITK_PY, "-I", os.path.abspath(__file__), "--interno", carpeta_dicom, trabajo],
        capture_output=True, text=True)
    if p.returncode == 2:
        raise EntradaInvalida(p.stderr.strip())
    if p.returncode != 0:
        raise RuntimeError(f"conversion DICOM fallo: {p.stderr.strip()}")
    interno = json.loads(p.stdout.strip().splitlines()[-1])

    imagen = nib.load(os.path.join(trabajo, "t1.nii.gz"))
    meta = {
        "alias": alias,
        "n_series_detectadas": interno["n_series_detectadas"],
        "forma": list(imagen.shape),
        "voxel_mm": [float(z) for z in imagen.header.get_zooms()[:3]],
        "orientacion": "".join(nib.aff2axcodes(imagen.affine)),
        "conversor": "simpleitk",
        "cabecera": interno["cabecera"],
    }
    with open(os.path.join(trabajo, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=True)
    return meta


if __name__ == "__main__":
    if sys.argv[1:2] != ["--interno"]:
        sys.exit("uso interno: m1_dicom.py --interno <carpeta_dicom> <trabajo>")
    _, _, carpeta, trabajo = sys.argv
    try:
        resultado = _interno(carpeta, trabajo)
    except EntradaInvalida as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(resultado))
