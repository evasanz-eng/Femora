# Verifica con datos qué intensidad T1 tiene cada tejido, usando las etiquetas de MuscleMap como referencia anatómica.
# Normalización idéntica a la del repo del equipo (rama maria, preproc.py): min-max por imagen; aquí además p1-p99.5 por serie.
# Uso: python -I verifica_intensidades.py <salida.json> <figura.png>
import sys, os, json, numpy as np, nibabel as nib, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import ndimage as ndi
sys.path.insert(0, "/home/pepe/Escritorio/01_Universidad/Hackthon/work/comparacion")
from musclemap_utils import mascara_musculo, HUESOS
R = "/home/pepe/Escritorio/01_Universidad/Hackthon"
CASOS = {"tk2_muslo": "tk2__MR_TRAT1_TSE_muslo", "tk2_tibia": "tk2__MR_TRAT1_TSE_tibia",
         "lmna_448-2": "lmna__MR_t1_tse_TRA_448-2", "sma_blocs": "sma__MR_t1_tse_ax_2_blocs"}
res = {}; fig, ax = plt.subplots(1, 4, figsize=(18, 3.8))
for k, (a, nm) in enumerate(CASOS.items()):
    im = nib.load(f"{R}/work/nifti/{nm}/t1.nii.gz"); v = im.get_fdata().astype(np.float32)
    lo, hi = np.percentile(v, [1, 99.5]); n = np.clip((v - lo) / (hi - lo), 0, 1)           # 0 = oscuro, 1 = brillante
    d = np.asarray(nib.load(f"{R}/work/comparacion/musclemap/{a}/{a}_dseg.nii.gz").dataobj).astype(np.int32)
    musc = mascara_musculo(d); hueso = np.isin(d, list(HUESOS))
    sil = np.stack([ndi.binary_opening(ndi.gaussian_filter(v[:, :, z], 2) > .1 * np.percentile(v, 99.5), iterations=3) for z in range(v.shape[2])], 2)
    sil = np.stack([ndi.binary_fill_holes(sil[:, :, z]) for z in range(sil.shape[2])], 2)
    # grasa subcutánea: cuerpo dentro de ~8 mm del borde de la piel y sin etiqueta de MuscleMap
    px = float(im.header.get_zooms()[0]); r = max(2, int(round(8 / px)))
    dist = np.stack([ndi.distance_transform_edt(sil[:, :, z]) for z in range(sil.shape[2])], 2)
    subq = sil & (dist <= r) & (dist >= 2) & (d == 0)
    aire = ~ndi.binary_dilation(sil, iterations=5)
    med = lambda m: None if m.sum() < 50 else {"mediana": round(float(np.median(n[m])), 3), "p10": round(float(np.percentile(n[m], 10)), 3), "p90": round(float(np.percentile(n[m], 90)), 3), "vox": int(m.sum())}
    # oscuro dentro del cuerpo y fuera de músculo: hueso cortical, tendones, vasos, aire
    osc = sil & (n < .12) & ~musc
    res[a] = {"musculo_MuscleMap": med(musc), "grasa_subcutanea": med(subq), "hueso_etiquetado": med(hueso), "aire_fuera": med(aire),
              "pct_cuerpo_muy_oscuro_fuera_de_musculo": round(float(osc.sum() / sil.sum() * 100), 2)}
    ax[k].hist(n[musc], bins=60, range=(0, 1), alpha=.6, density=True, label="músculo", color="tab:gray")
    ax[k].hist(n[subq], bins=60, range=(0, 1), alpha=.6, density=True, label="grasa subcutánea", color="tab:orange")
    ax[k].hist(n[hueso & sil], bins=60, range=(0, 1), alpha=.5, density=True, label="hueso etiquetado", color="tab:blue")
    ax[k].set_title(a, fontsize=9); ax[k].set_xlabel("intensidad T1 normalizada (0 oscuro, 1 brillante)")
ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(sys.argv[2], dpi=70)
json.dump(res, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
for a, r_ in res.items(): print(a, {k: (v["mediana"] if isinstance(v, dict) else v) for k, v in r_.items() if v is not None})
