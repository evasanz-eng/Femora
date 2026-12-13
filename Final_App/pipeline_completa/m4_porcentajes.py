"""M4: porcentajes de tejido por músculo + estado de la serie. Reutiliza tejidos.py y la lógica de procesa_serie."""
import sys, os, csv, json
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (f"{RAIZ}/work/tejidos", f"{RAIZ}/work/comparacion"):
    if _p not in sys.path: sys.path.insert(0, _p)
import numpy as np, nibabel as nib
import tejidos as tj
from musclemap_utils import mascara_musculo, es_musculo, tabla_etiquetas
from porcentajes_tejido import COLUMNAS, REGIONES, nombre_limpio, f  # importar solo lista carpetas (CASOS)


def estado_serie(ref_musculo, ref_grasa, n_etiquetados, n_evaluables, triaje):
    """Función pura. Devuelve (estado, motivos, separacion) según P2."""
    ok = ref_musculo is not None and ref_grasa is not None
    sep = round(ref_grasa - ref_musculo, 4) if ok else None
    if n_etiquetados == 0 or n_evaluables == 0:
        return "sin_datos", ["ningún músculo etiquetado" if n_etiquetados == 0 else "ningún músculo evaluable"], sep
    mot = []
    if sep < 0.15: mot.append(f"separación grasa−músculo {sep:.2f} < 0.15")
    if n_evaluables < 6: mot.append(f"solo {n_evaluables} músculos evaluables (< 6)")
    if triaje.get("estado_previo") != "fiable":
        if triaje.get("grasa_suprimida"):
            mot.append(f"triaje: grasa suprimida ({', '.join(triaje.get('grasa_suprimida_por') or [])})")
        mot.append(f"triaje: estado previo {triaje.get('estado_previo')}")
        mot += [f"triaje: {m}" for m in triaje.get("motivos", [])]
    return ("dudosa" if mot else "fiable"), mot, sep


def _num(x): return None if x is None or not np.isfinite(x) else round(float(x), 4)


def ejecutar(trabajo):
    T = lambda n: os.path.join(trabajo, n)
    leer = lambda n: json.load(open(T(n), encoding="utf-8"))
    triaje, mv, alias = leer("triaje.json"), leer("musculos_validos.json"), leer("meta.json")["alias"]
    rechazadas = {r["region"] for r in mv.get("regiones_rechazadas", [])}
    im, dim = nib.load(T("t1.nii.gz")), nib.load(T("dseg.nii.gz"))
    d = np.asarray(dim.dataobj).astype(np.int32)
    v = im.get_fdata().astype(np.float32)
    n, _ = tj.normaliza_serie(v)
    subq = tj.grasa_subcutanea(tj.silueta_cuerpo(v), d, float(im.header.get_zooms()[0]))
    rm, rg = tj.referencias(n, mascara_musculo(d), subq)
    fiable = tj.referencias_separables(rm, rg)
    ua, ub = tj.umbrales(rm, rg) if fiable else (None, None)
    clases = tj.clasifica(n, ua, ub) if fiable else None
    vvox = float(abs(np.linalg.det(im.affine[:3, :3])))
    etiquetas = tabla_etiquetas()
    vacio = {"n_vox": 0, "pct_musculo": None, "pct_intermedio": None, "pct_grasa": None}
    filas, n_etiq, n_eval = [], 0, 0
    codigos = sorted(int(c) for c in np.unique(d) if c and es_musculo(int(c)))
    for cod in codigos:
        m = d == cod
        nv, ncor = int(m.sum()), int(m.any(axis=(0, 1)).sum())
        qc = []
        if nv < 200: qc.append("pocos_voxeles")
        if ncor == 1: qc.append("un_solo_corte")
        me = tj.erosiona_en_plano(m)
        nve = int(me.sum())
        if nve < 50: qc.append("sin_erosion")
        p, pe = dict(vacio), {**vacio, "n_vox": nve}
        if fiable:
            p = tj.porcentajes(clases, m)
            if nve >= 50: pe = tj.porcentajes(clases, me)
        else:
            qc.append("referencias_no_separables")
        region = REGIONES.get(cod // 1000, "otra")
        if region in rechazadas: qc.append("region_rechazada")
        n_etiq += 1
        n_eval += int(nv >= 200 and ncor >= 2 and p["pct_grasa"] is not None and region not in rechazadas)
        filas.append({"paciente": alias, "serie": alias, "region": region,
                      "lado": "L" if cod % 10 == 1 else ("R" if cod % 10 == 2 else ""), "codigo_musclemap": cod,
                      "musculo": nombre_limpio(etiquetas.get(cod, f"codigo_{cod}")), "n_vox": nv,
                      "volumen_mm3": f(nv * vvox, 1), "n_cortes": ncor,
                      "pct_musculo": f(p["pct_musculo"], 2), "pct_intermedio": f(p["pct_intermedio"], 2), "pct_grasa": f(p["pct_grasa"], 2),
                      "n_vox_erosion": pe["n_vox"], "pct_musculo_erosion": f(pe["pct_musculo"], 2),
                      "pct_intermedio_erosion": f(pe["pct_intermedio"], 2), "pct_grasa_erosion": f(pe["pct_grasa"], 2),
                      "ref_musculo": f(rm, 4), "ref_grasa": f(rg, 4), "umbral_a": f(ua, 4), "umbral_b": f(ub, 4),
                      "rejilla": mv.get("rejilla", "igual"), "qc": qc})
    for r in filas:
        for k in ("", "_erosion"):
            vals = [r["pct_musculo" + k], r["pct_intermedio" + k], r["pct_grasa" + k]]
            if all(x != "" for x in vals):
                assert abs(sum(float(x) for x in vals) - 100) <= 0.05, (r["codigo_musclemap"], vals)
    rm_j, rg_j = _num(rm), _num(rg)
    estado, motivos, sep = estado_serie(rm_j, rg_j, n_etiq, n_eval, triaje)
    aviso = {"dudosa": "serie_dudosa", "sin_datos": "serie_sin_datos"}.get(estado)
    for r in filas:
        q = r["qc"] + ([aviso] if aviso else [])
        r["qc"] = ";".join(q) if q else "ok"
    with open(T("porcentajes.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS); w.writeheader(); w.writerows(filas)
    qc = {"ref_musculo": rm_j, "ref_grasa": rg_j, "separacion": sep, "n_musculos_evaluables": n_eval,
          "estado": estado, "motivos": motivos}
    with open(T("serie_qc.json"), "w", encoding="utf-8") as fh:
        json.dump(qc, fh, ensure_ascii=False, indent=2, sort_keys=True)
    return qc
