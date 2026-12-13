# Compara MuscleSense y MuscleMap con métricas SIN referencia manual (proxies).
# Uso: python -I comparar.py <salida.json>
# Rutas esperadas (ajustar RUTAS_* si el agente dejó otra estructura):
#   MuscleSense: work/comparacion/in_musclesense/<region>/<alias>/<region>_parcellation_t1.nii.gz
#   MuscleMap:   work/comparacion/musclemap/<alias>/*.nii.gz  (se elige la máscara multiclase; ver elige_mm)
# Métricas por (herramienta, caso, grupo):
#   vox          vóxeles etiquetados del grupo
#   fuera_cuerpo fracción de esos vóxeles fuera de la silueta de la pierna (menor = mejor)
#   compacidad   fracción de vóxeles en el mayor componente 3D de cada músculo, ponderada por tamaño (1 = sin manchas sueltas)
#   simetria     mediana de min/max de volumen izquierda/derecha por músculo (1 = simétrico; los pacientes pueden ser asimétricos)
#   cobertura    fracción de cortes con al menos un vóxel del grupo
# Acuerdo entre herramientas (solo grupos que ambas cubren): Dice por músculo y lado, con lados tal como se nombran
# y con lados intercambiados; se informa el mayor (acuerdo "agnóstico al lado") y si el intercambio mejora.
import glob, json, os, sys
import numpy as np, nibabel as nib
from scipy import ndimage as ndi

R = "/home/pepe/Escritorio/01_Universidad/Hackthon"
C = R + "/work/comparacion"
CASOS = {  # alias: (regiones MuscleSense)
    "tk2_muslo": ["thigh"], "tk2_tibia": ["calf"], "lmna_448-2": ["thigh", "calf"], "sma_blocs": ["thigh", "calf"]}

# nombre canónico -> (labels MuscleSense lado R, lado L, labels MuscleMap lado R, lado L)
MUSLO = {
    "Recto femoral": ([1], [21], [7132], [7131]), "Vasto medial": ([2], [22], [7122], [7121]),
    "Vasto intermedio": ([3], [23], [7112], [7111]), "Vasto lateral": ([4], [24], [7102], [7101]),
    "Semimembranoso": ([5], [25], [7162], [7161]), "Semitendinoso": ([6], [26], [7172], [7171]),
    "Biceps femoral": ([7], [27], [7182, 7192], [7181, 7191]), "Aductor mayor": ([8], [28], [7202], [7201]),
    "Sartorio": ([9], [29], [7142], [7141]), "Gracil": ([10], [30], [7152], [7151])}
PANT = {
    "Compartimento anterior": ([1], [11], [8102, 8192], [8101, 8191]), "Peroneo largo": ([2], [12], [8122], [8121]),
    "Gemelo lateral": ([3], [13], [8152], [8151]), "Gemelo medial": ([4], [14], [8142], [8141]),
    "Soleo": ([5], [15], [8132], [8131]), "Tibial posterior": ([6], [16], [8112], [8111])}
CADERA = {  # solo MuscleMap (MuscleSense no tiene etiquetas de cadera)
    "Gluteo menor": ([], [], [6102], [6101]), "Gluteo medio": ([], [], [6112], [6111]),
    "Gluteo mayor": ([], [], [6122], [6121]), "Tensor fascia lata": ([], [], [6132], [6131]),
    "Iliaco": ([], [], [6142], [6141]), "Piriforme": ([], [], [6182], [6181]), "Pectineo": ([], [], [6192], [6191]),
    "Obturador interno": ([], [], [6202], [6201]), "Obturador externo": ([], [], [6212], [6211]),
    "Gemelos y cuadrado femoral": ([], [], [6222], [6221]), "Psoas mayor": ([], [], [5122], [5121])}
GRUPOS = {"muslo": MUSLO, "pantorrilla": PANT, "cadera": CADERA}


def silueta(v):
    thr = .1 * np.percentile(v, 99.5)
    b = np.stack([ndi.gaussian_filter(v[:, :, z], 2) > thr for z in range(v.shape[2])], 2)
    return np.stack([ndi.binary_opening(b[:, :, z], iterations=3) for z in range(v.shape[2])], 2)


def compacidad(masks):
    tot = lg = 0
    for m in masks:
        n = int(m.sum())
        if not n: continue
        lab, k = ndi.label(m, structure=np.ones((3, 3, 3)))
        big = np.bincount(lab.ravel())[1:].max() if k else 0
        tot += n; lg += big
    return lg / tot if tot else None


def dice(a, b):
    s = a.sum() + b.sum()
    return 2 * (a & b).sum() / s if s else None


def metricas(seg, v, body, grupo, tool):
    idx = 0 if tool == "ms" else 2
    out, vols = {}, []
    todos_r, todos_l = [], []
    for nom, lab in GRUPOS[grupo].items():
        mr = np.isin(seg, lab[idx]) if lab[idx] else np.zeros_like(seg, bool)
        ml = np.isin(seg, lab[idx + 1]) if lab[idx + 1] else np.zeros_like(seg, bool)
        todos_r.append(mr); todos_l.append(ml)
        a, b = int(mr.sum()), int(ml.sum())
        if max(a, b): vols.append(min(a, b) / max(a, b))
    allm = np.zeros_like(seg, bool)
    for m in todos_r + todos_l: allm |= m
    n = int(allm.sum())
    out["vox"] = n
    out["fuera_cuerpo"] = round(float((allm & ~body).sum() / n), 4) if n else None
    c = compacidad(todos_r + todos_l)
    out["compacidad"] = None if c is None else round(c, 4)
    out["simetria"] = round(float(np.median(vols)), 4) if vols else None
    out["cobertura"] = round(float(allm.any((0, 1)).mean()), 4)
    return out


def acuerdo(ms, mm, grupo):
    res = {}
    for nom, lab in GRUPOS[grupo].items():
        d = {}
        for tag, (r, l) in {"mismo_lado": ((0, 2), (1, 3)), "lados_cruzados": ((0, 3), (1, 2))}.items():
            vals = []
            for (i, j) in (r, l):
                if lab[i] and lab[j]:
                    dv = dice(np.isin(ms, lab[i]), np.isin(mm, lab[j]))
                    if dv is not None: vals.append(dv)
            d[tag] = round(float(np.mean(vals)), 4) if vals else None
        res[nom] = d
    return res


def elige_mm(alias):
    cand = sorted(glob.glob(f"{C}/musclemap/{alias}/**/*.nii.gz", recursive=True))
    cand = [c for c in cand if "t1" not in os.path.basename(c).lower() or "seg" in os.path.basename(c).lower()]
    return cand[0] if cand else None


def main(salida):
    res = {}
    for alias, regs in CASOS.items():
        t1p = f"{R}/work/nifti/" + {"tk2_muslo": "tk2__MR_TRAT1_TSE_muslo", "tk2_tibia": "tk2__MR_TRAT1_TSE_tibia",
                                     "lmna_448-2": "lmna__MR_t1_tse_TRA_448-2", "sma_blocs": "sma__MR_t1_tse_ax_2_blocs"}[alias] + "/t1.nii.gz"
        v = nib.load(t1p).get_fdata().astype(np.float32)
        body = silueta(v)
        pm = elige_mm(alias)
        mm = np.asarray(nib.load(pm).dataobj).astype(int) if pm else None
        if mm is not None and mm.shape != v.shape:
            res.setdefault(alias, {})["musclemap_forma_distinta"] = [list(mm.shape), list(v.shape)]; mm = None
        for grupo, regs_g in (("muslo", "thigh"), ("pantorrilla", "calf"), ("cadera", None)):
            r = res.setdefault(alias, {}).setdefault(grupo, {})
            ms = None
            if regs_g and regs_g in regs:
                p = f"{C}/in_musclesense/{regs_g}/{alias}/{regs_g}_parcellation_t1.nii.gz"
                if os.path.exists(p):
                    ms = np.asarray(nib.load(p).dataobj).astype(int)
                    if ms.shape != v.shape: ms = None
            if ms is not None: r["musclesense"] = metricas(ms, v, body, grupo, "ms")
            if mm is not None: r["musclemap"] = metricas(mm, v, body, grupo, "mm")
            if ms is not None and mm is not None:
                r["acuerdo_dice"] = acuerdo(ms, mm, grupo)
                # acuerdo músculo/no-músculo del grupo (sin importar qué músculo ni el lado)
                u_ms = np.zeros(ms.shape, bool); u_mm = np.zeros(ms.shape, bool)
                for lab in GRUPOS[grupo].values():
                    u_ms |= np.isin(ms, lab[0] + lab[1]); u_mm |= np.isin(mm, lab[2] + lab[3])
                r["dice_union"] = round(float(dice(u_ms, u_mm) or 0), 4)
                # MuscleMap como detector débil de región: % de vóxeles de MuscleSense en cortes donde MM no ve ese grupo
                cz = u_mm.any((0, 1)); n_ms = u_ms.sum()
                r["musclesense_en_cortes_sin_grupo_segun_mm"] = round(float(u_ms[:, :, ~cz].sum() / n_ms), 4) if n_ms else None
    json.dump(res, open(salida, "w"), indent=1, ensure_ascii=False)
    print("guardado", salida)


if __name__ == "__main__":
    main(sys.argv[1])
