"""M2: triaje de la serie T1 antes de segmentar (grasa suprimida y secuencia).

Lee trabajo/t1.nii.gz y trabajo/meta.json; escribe trabajo/triaje.json (contratos/triaje.json).
"""
import json
import os
import sys

from rutas import RAIZ
sys.path.insert(0, os.path.join(RAIZ, "work", "tejidos"))

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
import tejidos  # noqa: E402

UMBRAL_HISTOGRAMA = 0.05


def anillo_menos_interior(n, sil, pixel_mm):
    """Mediana del anillo subcutáneo menos la del interior (escala 0-1), o (None, motivo).

    Anillo: silueta a 2..round(8 mm) vóxeles del borde, por corte. Interior: a más de 20 mm;
    si está vacío en todos los cortes, a más de 10 mm.
    """
    dist = np.zeros(sil.shape, dtype=np.float32)
    for z in range(sil.shape[2]):
        dist[:, :, z] = ndi.distance_transform_edt(sil[:, :, z])
    anillo = sil & (dist >= 2) & (dist <= max(2, round(8 / pixel_mm)))
    for mm in (20, 10):
        interior = sil & (dist > mm / pixel_mm)
        if interior.any():
            break
    else:
        return None, "interior vacío también a 10 mm"
    if not anillo.any():
        return None, "anillo subcutáneo vacío"
    return round(float(np.median(n[anillo]) - np.median(n[interior])), 4), None


def indicios_cabecera(cab):
    """Indicios de grasa suprimida en la cabecera (lista de textos, vacía si no hay ninguno)."""
    scan = str(cab.get("scanning_sequence") or "").upper()
    desc = str(cab.get("descripcion_serie") or "").upper()
    ti = cab.get("tiempo_inversion_ms")
    out = []
    if "IR" in scan:
        out.append(f"scanning_sequence {scan}")
    if ti is not None and float(ti) > 0:
        out.append(f"tiempo_inversion_ms {ti}")
    out += [f"descripción {e}" for e in ("TIRM", "STIR") if e in desc]
    return out


def clasifica(vol, cabecera, voxel_mm):
    """Triaje de un volumen (x, y, z) con su cabecera (dict o None) y el tamaño de vóxel en mm."""
    cab = cabecera or {}
    desc = str(cab.get("descripcion_serie") or "").upper()
    scan = str(cab.get("scanning_sequence") or "").upper()
    n, _ = tejidos.normaliza_serie(vol)
    sil = tejidos.silueta_cuerpo(vol)
    if sil.any():
        anillo, motivo_anillo = anillo_menos_interior(n, sil, voxel_mm[0])
    else:
        anillo, motivo_anillo = None, "silueta vacía"

    ind = indicios_cabecera(cab)
    hist = anillo is not None and anillo < UMBRAL_HISTOGRAMA
    motivos = []
    if ind:
        motivos.append("cabecera de grasa suprimida: " + ", ".join(ind))
    if hist:
        motivos.append(f"anillo subcutáneo no más brillante que el interior ({anillo:.4f} < 0.05): grasa no brillante")
    if anillo is None:
        motivos.append(f"histograma no evaluable: {motivo_anillo}")
    elif ind and not hist:
        motivos.append(f"cabecera indica grasa suprimida pero el histograma no ({anillo:.4f} >= 0.05): discrepan")
    elif hist and not ind:
        motivos.append("histograma indica grasa suprimida pero la cabecera no: discrepan")

    grasa = bool(ind) or hist
    por = (["cabecera"] if ind else []) + (["histograma"] if hist else [])
    if grasa:
        secuencia, estado = "T1_TIRM", "dudosa"
    else:
        estado = "fiable"
        if "T1" in desc or scan == "SE":
            secuencia = "T1_TSE"
        else:
            secuencia = "otra"
            motivos.append(f"secuencia no reconocida (descripción {desc or 'vacía'}, scanning_sequence {scan or 'vacía'})")
    if vol.shape[2] < 3 or not sil.any():
        estado = "sin_datos"
        motivos.append(f"{vol.shape[2]} cortes o silueta vacía: sin datos")

    return {"estado_previo": estado, "secuencia": secuencia, "grasa_suprimida": grasa,
            "grasa_suprimida_por": por, "anillo_menos_interior": anillo, "motivos": motivos}


def ejecutar(trabajo):
    """Lee trabajo/t1.nii.gz y trabajo/meta.json, escribe trabajo/triaje.json y lo devuelve."""
    with open(os.path.join(trabajo, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    vol = nib.load(os.path.join(trabajo, "t1.nii.gz")).get_fdata()
    res = clasifica(vol, meta.get("cabecera"), meta["voxel_mm"])
    with open(os.path.join(trabajo, "triaje.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, sort_keys=True)
    return res


if __name__ == "__main__":
    print(json.dumps(ejecutar(sys.argv[1]), ensure_ascii=False, indent=2, sort_keys=True))
