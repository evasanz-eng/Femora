"""Utilidades para usar la salida de MuscleMap (<caso>_dseg.nii.gz) sobre otras imágenes.

La salida es UN solo volumen de etiquetas (uint16), con la misma rejilla y afín que la imagen de entrada.
Cada vóxel vale 0 (fondo) o el código de un músculo/hueso (p. ej. 7202 = Right Adductor Magnus).
Convención del código (ver musclemap_labels.csv): miles = región (5 tronco, 6 cadera, 7 muslo, 8 pierna),
último dígito 1 = Left, 2 = Right (los huesos y el sacro no siguen del todo la regla).
"""
import csv, os
import numpy as np, nibabel as nib
from nibabel.processing import resample_from_to

AQUI = os.path.dirname(os.path.abspath(__file__))
HUESOS = {6151, 6152, 6160, 6171, 6172, 7231, 7232, 8161, 8162, 8171, 8172}  # ilion, sacro, fémur, rótula, tibia, peroné


def tabla_etiquetas(ruta=os.path.join(AQUI, "musclemap_labels.csv")):
    with open(ruta, newline="") as f:
        return {int(r["label"]): r["nombre"] for r in csv.DictReader(f)}


def es_musculo(codigo):
    return codigo not in HUESOS


def mascara_musculo(dseg, region=None, lado=None, codigos=None):
    """Máscara binaria (bool) de músculo a partir del volumen de etiquetas (array).
    region: 5 tronco, 6 cadera, 7 muslo, 8 pierna (o None = todas). lado: 'L', 'R' o None.
    codigos: lista explícita de códigos (tiene prioridad)."""
    if codigos is not None:
        return np.isin(dseg, list(codigos))
    labs = [c for c in np.unique(dseg) if c and es_musculo(int(c))]
    if region is not None:
        labs = [c for c in labs if int(c) // 1000 == region]
    if lado is not None:
        d = 1 if lado == "L" else 2
        labs = [c for c in labs if int(c) % 10 == d]
    return np.isin(dseg, labs)


def pasar_a_otra_imagen(mascara_img, imagen_destino):
    """Lleva una máscara/etiquetas (Nifti1Image) a la rejilla de OTRA imagen (otro tamaño, recorte, resolución),
    usando los afines de las dos. Vecino más próximo: no inventa códigos nuevos."""
    return resample_from_to(mascara_img, imagen_destino, order=0, mode="constant", cval=0)
