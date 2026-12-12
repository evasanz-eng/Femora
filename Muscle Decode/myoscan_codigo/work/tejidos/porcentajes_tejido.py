# Porcentaje de tejido (músculo / intermedio / grasa) por músculo de MuscleMap, según intensidad T1.
# Uso: ~/miniconda3/envs/muscledecode/bin/python -I porcentajes_tejido.py [--figura clases_tejido.png]
import sys, os, csv, argparse
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "comparacion"))
import numpy as np, nibabel as nib
import tejidos as tj
from musclemap_utils import mascara_musculo, es_musculo, HUESOS, tabla_etiquetas, pasar_a_otra_imagen

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # carpeta work/
# alias antiguos de las 4 primeras series; el resto usa el nombre de la carpeta como alias
ALIAS_PREVIO = {"tk2__MR_TRAT1_TSE_muslo": "tk2_muslo", "tk2__MR_TRAT1_TSE_tibia": "tk2_tibia",
                "lmna__MR_t1_tse_TRA_448-2": "lmna_448-2", "sma__MR_t1_tse_ax_2_blocs": "sma_blocs"}
CASOS = {}
for _c in sorted(os.listdir(f"{R}/nifti")) if os.path.isdir(f"{R}/nifti") else []:  # todas las series con salida de MuscleMap
    _a = ALIAS_PREVIO.get(_c, _c)
    if os.path.exists(f"{R}/comparacion/musclemap/{_a}/{_a}_dseg.nii.gz"):
        CASOS[_a] = _c
COLUMNAS = ["paciente", "serie", "region", "lado", "codigo_musclemap", "musculo", "n_vox", "volumen_mm3", "n_cortes",
            "pct_musculo", "pct_intermedio", "pct_grasa", "n_vox_erosion", "pct_musculo_erosion", "pct_intermedio_erosion",
            "pct_grasa_erosion", "ref_musculo", "ref_grasa", "umbral_a", "umbral_b", "rejilla", "qc"]
REGIONES = {6: "cadera", 7: "muslo", 8: "pierna", 5: "tronco"}


def nombre_limpio(nombre):
    for p in ("Left ", "Right "):
        if nombre.startswith(p):
            return nombre[len(p):]
    return nombre


def f(x, nd):
    return "" if x is None else f"{x:.{nd}f}"


def procesa_serie(alias, carpeta, etiquetas):
    im = nib.load(f"{R}/nifti/{carpeta}/t1.nii.gz")
    dim = nib.load(f"{R}/comparacion/musclemap/{alias}/{alias}_dseg.nii.gz")
    if im.shape == dim.shape and np.allclose(im.affine, dim.affine):
        rejilla = "igual"
        d = np.asarray(dim.dataobj).astype(np.int32)
    else:
        rejilla = "remuestreada"
        d = np.asarray(pasar_a_otra_imagen(dim, im).dataobj).astype(np.int32)
    v = im.get_fdata().astype(np.float32)
    n, _ = tj.normaliza_serie(v)
    musc_total = mascara_musculo(d)
    sil = tj.silueta_cuerpo(v)
    px = float(im.header.get_zooms()[0])
    subq = tj.grasa_subcutanea(sil, d, px)
    rm, rg = tj.referencias(n, musc_total, subq)
    fiable = tj.referencias_separables(rm, rg)
    if fiable:
        ua, ub = tj.umbrales(rm, rg)
        clases = tj.clasifica(n, ua, ub)
    else:
        ua = ub = None
        clases = None
    vvox = float(abs(np.linalg.det(im.affine[:3, :3])))
    filas = []
    for cod in sorted(int(c) for c in np.unique(d) if c and es_musculo(int(c))):
        m = d == cod
        nv = int(m.sum())
        ncor = int(m.any(axis=(0, 1)).sum())
        qc = []
        if nv < 200: qc.append("pocos_voxeles")
        if ncor == 1: qc.append("un_solo_corte")
        pe = {"n_vox": 0, "pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
        p = {"pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
        me = tj.erosiona_en_plano(m)
        pe["n_vox"] = int(me.sum())
        if pe["n_vox"] < 50:
            qc.append("sin_erosion")
        if fiable:
            p = tj.porcentajes(clases, m)
            if pe["n_vox"] >= 50:
                pe = tj.porcentajes(clases, me)
            else:
                pe = {"n_vox": pe["n_vox"], "pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
        else:
            qc.append("referencias_no_separables")
            pe = {"n_vox": pe["n_vox"], "pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
        if not qc: qc = ["ok"]
        nom = etiquetas.get(cod, f"codigo_{cod}")
        lado = "L" if cod % 10 == 1 else ("R" if cod % 10 == 2 else "")
        filas.append({"paciente": alias.split("_")[0], "serie": alias, "region": REGIONES.get(cod // 1000, "otra"),
                      "lado": lado, "codigo_musclemap": cod, "musculo": nombre_limpio(nom), "n_vox": nv,
                      "volumen_mm3": f(nv * vvox, 1), "n_cortes": ncor,
                      "pct_musculo": f(p["pct_musculo"], 2), "pct_intermedio": f(p["pct_intermedio"], 2), "pct_grasa": f(p["pct_grasa"], 2),
                      "n_vox_erosion": pe["n_vox"],
                      "pct_musculo_erosion": f(pe["pct_musculo"], 2), "pct_intermedio_erosion": f(pe["pct_intermedio"], 2), "pct_grasa_erosion": f(pe["pct_grasa"], 2),
                      "ref_musculo": f(rm, 4), "ref_grasa": f(rg, 4), "umbral_a": f(ua, 4), "umbral_b": f(ub, 4),
                      "rejilla": rejilla, "qc": ";".join(qc)})
    info = {"rm": rm, "rg": rg, "ua": ua, "ub": ub, "fiable": fiable, "rejilla": rejilla}
    return filas, info, (n, d, clases)


def figura(datos, ruta):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    nc = 5; nf = -(-len(datos) // nc)  # rejilla de 5 columnas para muchas series
    fig, ax = plt.subplots(nf, nc, figsize=(4.6 * nc, 4.2 * nf + 0.6), squeeze=False)
    ax = ax.ravel()
    for a in ax[len(datos):]: a.axis("off")
    cmap = ListedColormap(["dimgray", "gold", "red"])
    for a, (alias, (n, d, clases)) in zip(ax, datos.items()):
        m = mascara_musculo(d)
        zs = np.where(m.any(axis=(0, 1)))[0]
        z = int(zs[len(zs) // 2]) if len(zs) else n.shape[2] // 2
        a.imshow(n[:, :, z].T, cmap="gray", vmin=0, vmax=1, origin="lower")
        if clases is not None:
            ov = np.ma.masked_where(~m[:, :, z].T, clases[:, :, z].T)
            a.imshow(ov, cmap=cmap, vmin=1, vmax=3, alpha=0.6, origin="lower", interpolation="nearest")
        a.set_title(f"{alias} (corte {z})" + ("" if clases is not None else "\nreferencias no separables"), fontsize=9)
        a.axis("off")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color="dimgray", label="músculo"), Patch(color="gold", label="intermedio"), Patch(color="red", label="grasa")],
               loc="lower center", ncol=3)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(ruta, dpi=110)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figura", default=None, help="PNG de comprobación visual")
    ap.add_argument("--salida", default=os.path.join(AQUI, "porcentajes_tejido_por_musculo.csv"))
    args = ap.parse_args()
    etiquetas = tabla_etiquetas()
    todas, datos = [], {}
    for alias, carpeta in CASOS.items():
        filas, info, dat = procesa_serie(alias, carpeta, etiquetas)
        todas += filas; datos[alias] = dat
        print(f"{alias}: {len(filas)} filas | rejilla={info['rejilla']} ref_musculo={info['rm']:.4f} ref_grasa={info['rg']:.4f} "
              f"umbral_a={'-' if info['ua'] is None else format(info['ua'], '.4f')} umbral_b={'-' if info['ub'] is None else format(info['ub'], '.4f')} fiable={info['fiable']}")
    todas.sort(key=lambda r: (r["serie"], r["codigo_musclemap"]))
    for r in todas:
        for k in ("", "_erosion"):
            vals = [r["pct_musculo" + k], r["pct_intermedio" + k], r["pct_grasa" + k]]
            if all(x != "" for x in vals):
                assert abs(sum(float(x) for x in vals) - 100) <= 0.05, (r["serie"], r["codigo_musclemap"], vals)
    print("Comprobación: los tres porcentajes suman 100 ± 0,05 en todas las filas con valores.")
    with open(args.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS); w.writeheader(); w.writerows(todas)
    print("CSV:", args.salida, "filas:", len(todas))
    if args.figura:
        figura(datos, args.figura); print("Figura:", args.figura)


if __name__ == "__main__":
    main()
