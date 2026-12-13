# Dos CSV de resumen a partir de porcentajes_tejido_por_musculo.csv: por serie y por (serie, región). Porcentajes ponderados por vóxeles.
import csv, collections, os
A = os.path.dirname(os.path.abspath(__file__))
filas = list(csv.DictReader(open(f"{A}/porcentajes_tejido_por_musculo.csv")))
def pond(fs):
    fs = [f for f in fs if f["pct_grasa"] != "" and int(f["n_vox"]) >= 200]  # solo filas con porcentajes y con >=200 vóxeles
    n = sum(int(f["n_vox"]) for f in fs)
    return (n, *[round(sum(float(f[c]) * int(f["n_vox"]) for f in fs) / n, 2) for c in ("pct_musculo", "pct_intermedio", "pct_grasa")]) if n else (0, "", "", "")
def escribe(ruta, claves, grupos):
    with open(ruta, "w", newline="") as o:
        w = csv.writer(o); w.writerow(claves + ["n_musculos", "n_musculos_ok", "n_vox_usados", "pct_musculo", "pct_intermedio", "pct_grasa", "separacion_ref_grasa_musculo", "fiable", "secuencia_segun_nombre"])
        for k, fs in grupos.items():
            n, m, i, g = pond(fs); fiable = "no" if all(f["pct_grasa"] == "" for f in fs) else "si"
            sep = round(float(fs[0]["ref_grasa"]) - float(fs[0]["ref_musculo"]), 3) if fs[0]["ref_grasa"] else ""
            if fiable == "si" and sep != "" and sep < 0.15: fiable = "dudosa (separacion < 0.15)"  # umbrales muy juntos: el % de grasa depende mucho del umbral
            seq = "TIRM (grasa suprimida; no apta)" if "TIRM" in fs[0]["serie"] else "T1 TSE"
            w.writerow(list(k) + [len(fs), sum(f["qc"] == "ok" for f in fs), n, m, i, g, sep, fiable, seq])
ps, pr = collections.OrderedDict(), collections.OrderedDict()
for f in filas:
    ps.setdefault((f["paciente"], f["serie"]), []).append(f); pr.setdefault((f["paciente"], f["serie"], f["region"]), []).append(f)
escribe(f"{A}/resumen_por_serie.csv", ["paciente", "serie"], ps); escribe(f"{A}/resumen_por_serie_y_region.csv", ["paciente", "serie", "region"], pr)
print(len(ps), "series;", len(pr), "series-región")
