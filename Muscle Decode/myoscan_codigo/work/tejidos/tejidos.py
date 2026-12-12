"""Clasificación por intensidad T1 en tres bandas (músculo / intermedio / grasa) y porcentajes por máscara.

Todas las funciones son puras (sin efectos al importar). Convención de ejes: (x, y, z) con z = corte axial.
Clases: 1 = músculo, 2 = intermedio (mezcla/volumen parcial), 3 = grasa.
"""
import numpy as np
from scipy import ndimage as ndi

MUSCULO, INTERMEDIO, GRASA = 1, 2, 3


def normaliza_serie(vol):
    """Normaliza una serie a 0-1 con los percentiles 1 y 99,5 de toda la serie (recorta fuera de ese rango).
    Devuelve (n, p99_5) donde p99_5 es el percentil 99,5 de la intensidad original (se usa para la silueta)."""
    v = np.asarray(vol, dtype=np.float32)
    lo, hi = np.percentile(v, [1, 99.5])
    n = np.clip((v - lo) / (hi - lo), 0, 1).astype(np.float32)
    return n, float(hi)


def silueta_cuerpo(vol):
    """Máscara booleana del cuerpo, por corte: filtro gaussiano (sigma 2) > 0,1*p99,5, apertura (3 iter.) y relleno de huecos."""
    v = np.asarray(vol, dtype=np.float32)
    umbral = 0.1 * np.percentile(v, 99.5)
    sil = np.zeros(v.shape, dtype=bool)
    for z in range(v.shape[2]):
        s = ndi.binary_opening(ndi.gaussian_filter(v[:, :, z], 2) > umbral, iterations=3)
        sil[:, :, z] = ndi.binary_fill_holes(s)
    return sil


def grasa_subcutanea(sil, d, pixel_mm):
    """Máscara de grasa subcutánea: cuerpo dentro de ~8 mm del borde, a >= 2 vóxeles del borde y sin etiqueta de MuscleMap (d == 0)."""
    r = max(2, int(round(8 / pixel_mm)))
    dist = np.zeros(sil.shape, dtype=np.float32)
    for z in range(sil.shape[2]):
        dist[:, :, z] = ndi.distance_transform_edt(sil[:, :, z])
    return sil & (dist <= r) & (dist >= 2) & (np.asarray(d) == 0)


def referencias(n, mascara_musculo, subq):
    """Medianas de intensidad normalizada: (ref_musculo, ref_grasa). Devuelve nan si la máscara está vacía."""
    rm = float(np.median(n[mascara_musculo])) if mascara_musculo.any() else float("nan")
    rg = float(np.median(n[subq])) if subq.any() else float("nan")
    return rm, rg


def referencias_separables(ref_musculo, ref_grasa, margen=0.05):
    """True si la serie es fiable: ref_grasa > ref_musculo + margen (y ambas son números)."""
    return bool(np.isfinite(ref_musculo) and np.isfinite(ref_grasa) and ref_grasa > ref_musculo + margen)


def umbrales(ref_musculo, ref_grasa):
    """Umbrales a y b: tercios del segmento ref_musculo -> ref_grasa."""
    paso = (ref_grasa - ref_musculo) / 3.0
    return ref_musculo + paso, ref_musculo + 2 * paso


def clasifica(n, umbral_a, umbral_b):
    """Array uint8: 1 = músculo (n <= a), 2 = intermedio (a < n <= b), 3 = grasa (n > b)."""
    c = np.full(n.shape, INTERMEDIO, dtype=np.uint8)
    c[n <= umbral_a] = MUSCULO
    c[n > umbral_b] = GRASA
    return c


def porcentajes(clases, mascara):
    """Dict con n_vox (vóxeles de la máscara) y pct_musculo, pct_intermedio, pct_grasa (suman 100). Si n_vox = 0, porcentajes None."""
    cl = clases[mascara]
    n = int(cl.size)
    if n == 0:
        return {"n_vox": 0, "pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
    return {"n_vox": n,
            "pct_musculo": 100.0 * float((cl == MUSCULO).sum()) / n,
            "pct_intermedio": 100.0 * float((cl == INTERMEDIO).sum()) / n,
            "pct_grasa": 100.0 * float((cl == GRASA).sum()) / n}


def erosiona_en_plano(mascara):
    """Erosión de 1 vóxel en el plano (por corte), conectividad 4."""
    est = ndi.generate_binary_structure(2, 1)
    out = np.zeros(mascara.shape, dtype=bool)
    for z in range(mascara.shape[2]):
        if mascara[:, :, z].any():
            out[:, :, z] = ndi.binary_erosion(mascara[:, :, z], structure=est)
    return out
