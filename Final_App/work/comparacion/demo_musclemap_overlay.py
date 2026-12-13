# Demo: salida de MuscleMap -> máscara de músculo -> superpuesta en una imagen preprocesada por nosotros (recortada,
# remuestreada a 1,5 mm en plano y con la intensidad normalizada). Uso: python -I demo_musclemap_overlay.py <alias> <png>
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, nibabel as nib, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from nibabel.processing import resample_to_output
from musclemap_utils import *
alias, png = sys.argv[1:3]
R = "/home/pepe/Escritorio/01_Universidad/Hackthon/work/comparacion"
img = nib.load(f"{R}/in_musclemap/{alias}/{alias}.nii.gz"); seg = nib.load(f"{R}/musclemap/{alias}/{alias}_dseg.nii.gz")
d = np.asarray(seg.dataobj).astype(np.int32)
# 1) máscaras: todo el músculo, y solo muslo derecho
m_todo = mascara_musculo(d); m_muslo_der = mascara_musculo(d, region=7, lado="R")
print("vóxeles músculo total", int(m_todo.sum()), "| muslo derecho", int(m_muslo_der.sum()))
# 2) 'nuestra' imagen preprocesada: recorte por la silueta + remuestreo + normalización de intensidad (otra rejilla y otro afín)
v = img.get_fdata(); sil = v > .1 * np.percentile(v, 99.5)
xs, ys = np.where(sil.any(2)); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
rec = img.slicer[x0:x1, y0:y1, :]
pre = resample_to_output(rec, voxel_sizes=(1.5, 1.5, 8.4), order=1)
a = pre.get_fdata(); lo, hi = np.percentile(a, [1, 99.5]); pre = nib.Nifti1Image(np.clip((a - lo) / (hi - lo), 0, 1).astype(np.float32), pre.affine)
print("original", img.shape, "| preprocesada", pre.shape, nib.aff2axcodes(pre.affine))
# 3) llevar etiquetas y máscaras a la rejilla preprocesada
seg_pre = pasar_a_otra_imagen(nib.Nifti1Image(d.astype(np.int16), seg.affine), pre)
dp = np.asarray(seg_pre.dataobj).astype(np.int32)
mp = mascara_musculo(dp)
print("vóxeles músculo en rejilla preprocesada", int(mp.sum()), "| etiquetas distintas antes/después", len(np.unique(d)) - 1, len(np.unique(dp)) - 1)
nib.save(nib.Nifti1Image(mp.astype(np.uint8), pre.affine), f"{R}/demo_{alias}_musculo_sobre_preprocesada.nii.gz")
nib.save(nib.Nifti1Image(m_todo.astype(np.uint8), seg.affine), f"{R}/demo_{alias}_musculo_original.nii.gz")
# 4) figura
zs = [int(img.shape[2] * f) for f in (.2, .5, .8)]; zp = [int(pre.shape[2] * f) for f in (.2, .5, .8)]
fig, ax = plt.subplots(3, 3, figsize=(15, 9)); rng = np.random.default_rng(3); lut = rng.random((10000, 3))
pa = pre.get_fdata()
for r in range(3):
    im = v[:, :, zs[r]]
    ax[r, 0].imshow(im.T, cmap="gray", origin="lower", vmax=np.percentile(im, 99.5)); ax[r, 0].set_title(f"Original + etiquetas MuscleMap (corte {zs[r]})", fontsize=9)
    s = d[:, :, zs[r]]; ov = np.zeros(s.shape + (4,)); ov[s > 0, :3] = lut[s[s > 0] % 10000]; ov[s > 0, 3] = .6
    ax[r, 0].imshow(np.transpose(ov, (1, 0, 2)), origin="lower", interpolation="nearest")
    ax[r, 1].imshow(im.T, cmap="gray", origin="lower", vmax=np.percentile(im, 99.5)); ax[r, 1].set_title("Máscara binaria de músculo (sin hueso)", fontsize=9)
    mm = m_todo[:, :, zs[r]]; ov = np.zeros(mm.shape + (4,)); ov[mm] = (1, .2, .2, .55); ax[r, 1].imshow(np.transpose(ov, (1, 0, 2)), origin="lower", interpolation="nearest")
    ip = pa[:, :, zp[r]]; ax[r, 2].imshow(ip.T, cmap="gray", origin="lower"); ax[r, 2].set_title(f"Imagen NUESTRA (recortada, 1,5 mm, normalizada) corte {zp[r]}", fontsize=9)
    mm = mp[:, :, zp[r]]; ov = np.zeros(mm.shape + (4,)); ov[mm] = (1, .2, .2, .55); ax[r, 2].imshow(np.transpose(ov, (1, 0, 2)), origin="lower", interpolation="nearest")
    for a_ in ax[r]: a_.axis("off")
fig.tight_layout(); fig.savefig(png, dpi=60)
