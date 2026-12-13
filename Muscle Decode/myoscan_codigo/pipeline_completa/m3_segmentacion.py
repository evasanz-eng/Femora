"""M3: segmentación muscular con MuscleMap (o dseg existente), mapeo a siglas y validación de regiones (P3)."""
import json, os, shutil, subprocess, sys, time

from rutas import RAIZ, entorno
sys.path.insert(0, os.path.join(RAIZ, "work", "comparacion"))
import numpy as np, nibabel as nib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from musclemap_utils import HUESOS, es_musculo, tabla_etiquetas, pasar_a_otra_imagen

MM_BIN = os.path.join(entorno("MuscleMap"), "bin")
MIN_VOX = 200
REGIONES = {5: "tronco", 6: "pelvis", 7: "muslo", 8: "pierna"}
_PARES = {"TA": 8101, "PL": 8121, "LG": 8151, "MG": 8141, "SOL": 8131, "TP": 8111, "FDL": 8201, "AM": 7201,
          "AL": 7211, "GMAX": 6121, "RF": 7131, "VM": 7121, "VI": 7111, "VL": 7101, "SM": 7161, "ST": 7171,
          "BF": 7181, "SART": 7141, "GRAC": 7151, "GMED": 6111}
SIGLAS = {c + d: s for s, c in _PARES.items() for d in (0, 1)}


def sigla_de(codigo):
    return SIGLAS.get(codigo)


def lado_de(codigo):
    return {1: "izquierda", 2: "derecha"}.get(codigo % 10)


def _racha(cortes):
    """Longitud del mayor bloque de cortes consecutivos."""
    mejor = act = 0
    prev = None
    for z in sorted(cortes):
        act = act + 1 if prev is not None and z == prev + 1 else 1
        mejor, prev = max(mejor, act), z
    return mejor


def estadisticas(dseg, eje_z=2):
    """{codigo: (n_vox, [cortes z])} para cada código de músculo (sin hueso) presente."""
    out = {}
    for c in np.unique(dseg):
        c = int(c)
        if c == 0 or not es_musculo(c):
            continue
        m = np.moveaxis(dseg == c, eje_z, 0)
        cortes = np.flatnonzero(m.reshape(m.shape[0], -1).any(axis=1)).tolist()
        out[c] = (int(m.sum()), cortes)
    return out


def evaluar_regiones(stats):
    """P3 pura. stats = salida de estadisticas. Devuelve (aceptadas, rechazadas[{region,motivo}]) por nombre de región."""
    por_region = {}
    for c, (n, cortes) in stats.items():
        por_region.setdefault(c // 1000, []).append((n, cortes))
    ok, mal = [], []
    for r in sorted(por_region):
        buenos = [1 for n, cortes in por_region[r] if n >= MIN_VOX and _racha(cortes) >= 2]
        if len(buenos) >= 2:
            ok.append(REGIONES.get(r, str(r)))
        else:
            mal.append({"region": REGIONES.get(r, str(r)),
                        "motivo": "menos de 2 músculos con >= 200 vóxeles en cortes contiguos"})
    return ok, mal


def construir_musculos(stats, nombres, rechazadas):
    malas = {d["region"] for d in rechazadas}
    res = []
    for c in sorted(stats):
        n, cortes = stats[c]
        reg = REGIONES.get(c // 1000, str(c // 1000))
        if reg in malas:
            motivo = "region_rechazada"
        elif n < MIN_VOX:
            motivo = "pocos_voxeles"
        elif len(cortes) < 2:
            motivo = "un_solo_corte"
        else:
            motivo = None
        nombre = nombres.get(c, str(c)).removeprefix("Left ").removeprefix("Right ")
        res.append({"codigo": c, "nombre": nombre, "sigla": sigla_de(c), "lado": lado_de(c), "region": reg,
                    "n_vox": n, "n_cortes": len(cortes), "valido": motivo is None, "motivo": motivo})
    return res


def _segmentar(trabajo, alias):
    ent = os.path.join(trabajo, "_mm_in"); sal = os.path.join(trabajo, "_mm_out")
    os.makedirs(ent, exist_ok=True); os.makedirs(sal, exist_ok=True)
    shutil.copy(os.path.join(trabajo, "t1.nii.gz"), os.path.join(ent, alias + ".nii.gz"))
    env = dict(os.environ, PATH=MM_BIN + os.pathsep + os.environ.get("PATH", ""))
    log = os.path.join(sal, "log.txt")
    with open(log, "w") as f:
        rc = subprocess.run([os.path.join(MM_BIN, "mm_segment"), "-i", os.path.join(ent, alias + ".nii.gz"),
                             "-o", sal], stdout=f, stderr=subprocess.STDOUT, env=env).returncode
    if rc != 0:
        with open(log) as f:
            cola = "".join(f.readlines()[-20:])
        raise RuntimeError(f"mm_segment falló (código {rc}):\n{cola}")
    return os.path.join(sal, alias + "_dseg.nii.gz")


def _overlay(t1, dseg, ruta):
    mus = np.isin(dseg, [c for c in np.unique(dseg) if c and es_musculo(int(c))])
    zs = np.flatnonzero(mus.reshape(-1, mus.shape[2]).any(axis=0)) if mus.any() else np.array([0])
    cortes = [int(zs[0] + p * (zs[-1] - zs[0])) for p in (0.25, 0.5, 0.75)]
    vmax = np.percentile(t1, 99) or 1
    fig, ax = plt.subplots(1, 3, figsize=(12, 4))
    for a, z in zip(ax, cortes):
        a.imshow(np.clip(t1[:, :, z] / vmax, 0, 1).T, cmap="gray", origin="lower")
        m = mus[:, :, z].T
        a.imshow(np.ma.masked_where(~m, m), cmap="autumn", alpha=0.5, origin="lower")
        a.axis("off")
    fig.savefig(ruta, dpi=100, bbox_inches="tight"); plt.close(fig)


def ejecutar(trabajo, dseg_existente=None):
    with open(os.path.join(trabajo, "meta.json")) as f:
        alias = json.load(f)["alias"]
    img = nib.load(os.path.join(trabajo, "t1.nii.gz"))
    t0 = time.time()
    ruta = dseg_existente or _segmentar(trabajo, alias)
    tiempo = 0.0 if dseg_existente else round(time.time() - t0, 1)
    seg = nib.load(ruta)
    forma_igual = tuple(seg.shape) == tuple(img.shape)
    afin_igual = bool(np.allclose(seg.affine, img.affine, atol=1e-3))
    if forma_igual and afin_igual:
        dseg = np.asarray(seg.dataobj)
    else:
        dseg = np.asarray(pasar_a_otra_imagen(seg, img).dataobj)
    dseg = np.rint(dseg).astype(np.uint16)
    nib.save(nib.Nifti1Image(dseg, img.affine, dtype=np.uint16), os.path.join(trabajo, "dseg.nii.gz"))
    stats = estadisticas(dseg)
    ok, mal = evaluar_regiones(stats)
    res = {"forma_igual": forma_igual, "afin_igual": afin_igual,
           "rejilla": "igual" if forma_igual and afin_igual else "remuestreada",
           "regiones_aceptadas": ok, "regiones_rechazadas": mal,
           "musculos": construir_musculos(stats, tabla_etiquetas(), mal), "tiempo_segmentacion_s": tiempo}
    _overlay(np.asarray(img.dataobj, dtype=float), dseg, os.path.join(trabajo, "overlay.png"))
    with open(os.path.join(trabajo, "musculos_validos.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, sort_keys=True)
    return res


# ---------------------------------------------------------------- figura para el médico
AVISO_FIGURA = ("Herramienta de apoyo en investigación. No es un diagnóstico. "
                "Porcentajes semicuantitativos en T1, no fracción grasa Dixon.")
# Paleta secuencial (luminancia decreciente: se distingue también en escala de grises y con daltonismo).
COLOR_GRADO = {1: "#ffe066", 2: "#fb9a29", 3: "#d7301f", 4: "#67000d"}
GLOSA_GRADO = {0: "aspecto normal", 1: "infiltración incipiente", 2: "áreas confluyentes",
               3: "infiltración moderada", 4: "infiltración extensa"}
REGION_FIG = [(6, "pelvis"), (7, "muslo"), (8, "pierna")]
ALFA_CONF = {"alta": 0.70, "media": 0.45, "baja": 0.25}  # intensidad del color = índice de fiabilidad
AVISO_CONF = "Índice de fiabilidad de la medición, no probabilidad de enfermedad. No calibrado."
MAX_FILAS_TABLA = 14
MAX_ETIQUETAS_DIRECTAS = 8


def _corto(nombre):
    p = (nombre or "?").split()
    return (p[0] if len(p) == 1 else f"{p[0][0]}. {p[-1]}")[:13]


def _rango_grado(g, cortes):
    lo = f"{cortes[g - 1]:g}" if g > 0 else None
    hi = f"{cortes[g]:g}" if g < len(cortes) else None
    return (f"<{hi} %" if lo is None else f"≥{lo} %" if hi is None else f"{lo}–<{hi} %")


def _canonico_radiologico(ruta):
    """Volumen reorientado a RAS con x invertido: derecha del paciente a la izquierda de la imagen."""
    return np.asarray(nib.as_closest_canonical(nib.load(ruta)).dataobj)[::-1]


def _punto_interior(m):
    """Píxel del interior de la máscara más alejado del borde (el centroide puede caer fuera)."""
    from scipy import ndimage as ndi
    d = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    y, x = np.unravel_index(int(np.argmax(d)), d.shape)
    return int(x), int(y)


def _elegir_cortes(dseg, usables, resaltados):
    """Un corte axial por región con músculos usables: el que más músculos resaltados (o usables) tiene."""
    cortes = []
    for r, nombre in REGION_FIG:
        cods = [c for c in usables if c // 1000 == r]
        if not cods:
            continue
        pref = [c for c in cods if c in resaltados] or cods
        mejor = None
        for z in range(dseg.shape[2]):
            sl = dseg[:, :, z]
            pres = [c for c in pref if (sl == c).sum() >= 30]
            if not pres:
                continue
            clave = (len(pres), int(np.isin(sl, pres).sum()))
            if mejor is None or clave > mejor[0]:
                mejor = (clave, z)
        if mejor:
            cortes.append((nombre, mejor[1]))
    return cortes


def figura_medica(trabajo, ruta=None):
    """Figura de informe para el médico (informe_visual.png) + informe_visual.json con lo dibujado.

    Solo lee ficheros de `trabajo` (t1, dseg, grados, serie_qc, triaje, meta, musculos_validos).
    No recalcula grados ni porcentajes. Devuelve {ruta, estado, textos, musculos}.
    """
    import textwrap
    from matplotlib.patches import Patch, Rectangle
    import matplotlib.patheffects as pe

    def leer(n):
        with open(os.path.join(trabajo, n), encoding="utf-8") as f:
            return json.load(f)

    ruta = ruta or os.path.join(trabajo, "informe_visual.png")
    g, qc, tr = leer("grados.json"), leer("serie_qc.json"), leer("triaje.json")
    alias = leer("meta.json")["alias"]
    nombres = {m["codigo"]: m["nombre"] for m in leer("musculos_validos.json")["musculos"]}
    cortes_pct = g["estandar"]["umbrales_pct"]
    try:  # opcional: índice de fiabilidad por músculo (confianza.json)
        cj = leer("confianza.json")
        conf = {m["codigo"]: m for m in cj["medicion"]["musculos"] if m.get("valor") is not None}
        P_conf = cj["parametros"]
    except (OSError, ValueError, KeyError):
        conf, P_conf = {}, None
    t1 = _canonico_radiologico(os.path.join(trabajo, "t1.nii.gz")).astype(float)
    dseg = np.rint(_canonico_radiologico(os.path.join(trabajo, "dseg.nii.gz"))).astype(np.int64)
    vmax = np.percentile(t1[t1 > 0], 99.5) if (t1 > 0).any() else 1.0

    info = {}
    for m in g["musculos"]:
        if m["estado"] in ("evaluable", "dudoso"):
            info[m["codigo"]] = {"codigo": m["codigo"], "sigla": m["sigla"], "nombre": nombres.get(m["codigo"], str(m["codigo"])),
                                 "lado": {"izquierda": "L", "derecha": "R"}.get(m["lado"], "?"),
                                 "region": m["region"], "valor_pct": m["valor_pct"], "grado": m["grado_provisional"],
                                 "dudoso": m["estado"] == "dudoso", "motivo": m["motivo"]}
    for c, i in info.items():
        i["corto"] = i["sigla"] or _corto(i["nombre"])
        i["conf"] = conf[c]["valor"] if c in conf else None
        i["conf_nivel"] = conf[c]["nivel"] if c in conf else None
    sin_datos = not info
    resaltados = sorted((c for c, i in info.items() if i["grado"] >= 1),
                        key=lambda c: (c // 1000, info[c]["corto"], c))
    numero = {c: n for n, c in enumerate(resaltados, 1)}
    directas = len(resaltados) <= MAX_ETIQUETAS_DIRECTAS
    estado_inf = g.get("estado_global", "dudoso")
    est_txt = "sin datos" if (sin_datos or estado_inf.startswith("dudoso (sin")) else ("ok" if estado_inf == "ok" else "dudoso")
    textos = []

    def T(ax, x, y, s, **kw):
        textos.append(s)
        return ax.text(x, y, s, **kw)

    W, H = 11.69, 8.27
    fig = plt.figure(figsize=(W, H), dpi=150)
    fig.patch.set_facecolor("white")
    halo = [pe.withStroke(linewidth=2.5, foreground="white")]

    def panel(rect):
        a = fig.add_axes(rect)
        a.set_xlim(0, rect[2] * W); a.set_ylim(rect[3] * H, 0); a.axis("off")
        return a

    # ---- título
    ax = panel([0.03, 0.94, 0.94, 0.05])
    T(ax, 0, 0.30, f"MuscleDecode · serie {alias}", fontsize=14, fontweight="bold", va="center")
    color_est = {"ok": "#1b4f72", "dudoso": "#9c5700", "sin datos": "#555555"}[est_txt]
    T(ax, 0.94 * W, 0.30, f"Estado: {est_txt}", fontsize=13, fontweight="bold", va="center", ha="right", color=color_est)

    # ---- cortes
    izq = [0.03, 0.655, 0.20, 0.925]
    cw, ch, gap = (izq[1] - izq[0] - 0.015) / 2, (izq[3] - izq[2] - 0.045) / 2, 0.015
    celdas = [(izq[0], izq[3] - ch), (izq[0] + cw + gap, izq[3] - ch),
              (izq[0], izq[2]), (izq[0] + cw + gap, izq[2])]
    dibujados = {}

    def eje_corte(k, alto_extra=0.0):
        x, y = celdas[k]
        return fig.add_axes([x, y, cw, ch - 0.035 + alto_extra])

    def marcar_lados(a, ancho, alto):
        for x, s, ha in ((0.015, "R", "left"), (0.985, "L", "right")):
            textos.append(s)
            a.text(x, 0.93, s, transform=a.transAxes, fontsize=12, fontweight="bold", color="white",
                   ha=ha, va="center", path_effects=[pe.withStroke(linewidth=2.5, foreground="black")])

    if sin_datos:
        z = dseg.shape[2] // 2
        a = fig.add_axes([izq[0], izq[2], izq[1] - izq[0], izq[3] - izq[2] - 0.035])
        a.imshow(np.clip(t1[:, :, z] / vmax, 0, 1).T, cmap="gray", origin="lower", aspect="equal")
        a.axis("off"); marcar_lados(a, 0, 0)
        T(a, 0.5, 0.88, "Sin datos suficientes para medir por músculo", transform=a.transAxes, ha="center",
          va="center", fontsize=15, fontweight="bold", color="white",
          bbox=dict(boxstyle="round,pad=0.5", fc="black", ec="white", alpha=0.8))
        motivo = "; ".join(g.get("motivos_global") or ["sin motivo registrado"])
        T(a, 0.5, 0.78, "Motivo: " + textwrap.shorten(motivo, 160), transform=a.transAxes, ha="center", va="top",
          fontsize=9.5, color="white", bbox=dict(boxstyle="round,pad=0.4", fc="black", ec="none", alpha=0.8))
        a.set_title(f"Corte central de la serie (sin segmentación útil) · corte {z + 1}/{dseg.shape[2]}", fontsize=10)
        cortes = []
    else:
        cortes = _elegir_cortes(dseg, set(info), set(resaltados))
        for k, (reg, z) in enumerate(cortes):
            a = eje_corte(k)
            sl, im = dseg[:, :, z], t1[:, :, z]
            xs, ys = np.nonzero(sl > 0)
            mg = 12
            x0, x1 = max(xs.min() - mg, 0), min(xs.max() + mg, sl.shape[0] - 1)
            y0, y1 = max(ys.min() - mg, 0), min(sl.shape[1] - 1, ys.max() + mg)
            a.imshow(np.clip(im / vmax, 0, 1).T, cmap="gray", origin="lower", aspect="equal")
            a.set_xlim(x0, x1); a.set_ylim(y0, y1); a.axis("off")
            rgba = np.zeros(sl.shape + (4,))
            pres = []
            for c, i in info.items():
                m = sl == c
                if m.sum() < 30:
                    continue
                pres.append(c)
                if i["grado"] >= 1:
                    al = ALFA_CONF.get(i["conf_nivel"], 0.30 if i["dudoso"] else 0.60)
                    rgba[m] = matplotlib.colors.to_rgba(COLOR_GRADO[min(i["grado"], 4)], al)
                elif i["dudoso"]:
                    rgba[m] = (0.7, 0.7, 0.7, 0.25)
            a.imshow(np.transpose(rgba, (1, 0, 2)), origin="lower", aspect="equal", interpolation="nearest")
            for c in pres:
                i, m = info[c], (sl == c).T
                if i["grado"] >= 1 or i["dudoso"]:
                    col = COLOR_GRADO[min(i["grado"], 4)] if i["grado"] >= 1 else "#bbbbbb"
                    if i["dudoso"]:
                        a.contourf(m.astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"])
                        a.contour(m.astype(float), levels=[0.5], colors=["#ffffff"], linewidths=1.3, linestyles="--")
                    else:
                        a.contour(m.astype(float), levels=[0.5], colors=[col], linewidths=1.3)
            for c in pres:
                i = info[c]
                if c not in numero:
                    continue
                px, py = _punto_interior((sl == c).T)
                dud = " †" if i["dudoso"] else ""
                mx = np.flatnonzero((sl == c).any(axis=1))
                ancho_in = (mx.max() - mx.min() + 1) * (cw * W) / (x1 - x0)
                l1 = f"{numero[c]} {i['corto']} {i['lado']}"
                l2 = f"{i['valor_pct']:g} % · G{i['grado']}{dud}"
                cabe = directas and 0.9 * ancho_in >= 0.085 * max(len(l1), len(l2))
                s = f"{l1}\n{l2}" if cabe else f"{numero[c]}{dud}"
                textos.append(s)
                a.text(px, py, s, fontsize=9, fontweight="bold", color="black", ha="center", va="center",
                       path_effects=halo, clip_on=True)
            marcar_lados(a, 0, 0)
            a.set_title(f"{reg.capitalize()} · corte {z + 1}/{dseg.shape[2]}", fontsize=10, loc="left")
            dibujados[reg] = {"corte": int(z) + 1, "codigos": pres}

    # ---- resumen por región (celda libre)
    k_res = len(cortes) if not sin_datos else None
    if k_res is not None:
        x, y = celdas[k_res]
        ax = panel([x, y, cw, ch - 0.035])
        T(ax, 0, 0.18, "Resumen por región", fontsize=10, fontweight="bold", va="center")
        cols = [0, 0.75, 1.80, 2.95]
        for cx, s in zip(cols, ["región", "evaluables", "grado medio", "dudosos"]):
            T(ax, cx, 0.55, s, fontsize=9.5, fontweight="bold", va="center")
        y0 = 0.90
        for r, nom in REGION_FIG:
            fil = [i for i in info.values() if i["region"] == nom]
            gm = f"{np.mean([i['grado'] for i in fil]):.1f}" if fil else "—"
            fila = [nom, str(len(fil)) if fil else "0", gm, str(sum(i["dudoso"] for i in fil)) if fil else "—"]
            for cx, s in zip(cols, fila):
                T(ax, cx, y0, s, fontsize=9.5, va="center")
            y0 += 0.33
        nota = ("Serie no fiable: valores orientativos, sin ranking." if est_txt != "ok"
                else "Sin ranking en esta figura. Grado según escala provisional, no calibrada.")
        for k, linea in enumerate(textwrap.wrap(nota, 46)):
            T(ax, 0, y0 + 0.1 + 0.2 * k, linea, fontsize=9, va="center", style="italic")

    # ---- columna derecha: leyenda y tabla
    xr, wr = 0.675, 0.295
    ax = panel([xr, 0.20, wr, 0.725])
    wi, hi = wr * W, 0.725 * H
    y = 0.15
    if not sin_datos:
        T(ax, 0, y, "Grado provisional (Mercuri modificada)", fontsize=10, fontweight="bold", va="center")
        y += 0.27
        for gr in range(5):
            if gr:
                ax.add_patch(Rectangle((0, y - 0.09), 0.26, 0.18, fc=COLOR_GRADO[gr], ec="black", lw=0.6))
            else:
                ax.add_patch(Rectangle((0, y - 0.09), 0.26, 0.18, fc="#dddddd", ec="#888888", lw=0.6, ls=":"))
            T(ax, 0.34, y, f"G{gr} · {_rango_grado(gr, cortes_pct)} grasa · {GLOSA_GRADO[gr]}", fontsize=9, va="center")
            y += 0.25
        ax.add_patch(Rectangle((0, y - 0.09), 0.26, 0.18, fc="#999999", ec="black", lw=0.8, ls="--", hatch="////", alpha=0.6))
        T(ax, 0.34, y, "† dudoso: trama y contorno discontinuo", fontsize=9, va="center")
        y += 0.24
        if P_conf:
            for k, (niv, txt) in enumerate((("alta", f"alta (≥{P_conf['umbral_alta']})"), ("media", "media"),
                                            ("baja", f"baja (<{P_conf['umbral_baja']})"))):
                ax.add_patch(Rectangle((1.1 * k, y - 0.09), 0.2, 0.18, fc=(0.84, 0.19, 0.12, ALFA_CONF[niv]),
                                       ec="black", lw=0.5))
                T(ax, 1.1 * k + 0.26, y, txt, fontsize=9, va="center")
            y += 0.22
            for linea in textwrap.wrap("Intensidad y F = índice de fiabilidad de la medición (0–100). "
                                       "No es probabilidad de enfermedad. No calibrado.", 52):
                T(ax, 0, y, linea, fontsize=9, va="center", style="italic"); y += 0.19
            y += 0.05
        for linea in textwrap.wrap("Según la escala provisional, no calibrada (estándar Perry 2023 sobre % de vóxeles "
                                   "grasa en T1, con erosión del borde).", 52):
            T(ax, 0, y, linea, fontsize=9, va="center", style="italic"); y += 0.19
        y += 0.12
        T(ax, 0, y, "Resaltados (grado ≥ 1)" + ("" if directas else " · nº en imagen"),
          fontsize=10, fontweight="bold", va="center")
        y += 0.27
        if not resaltados:
            T(ax, 0, y, "Ningún músculo con grado ≥ 1 en esta serie.", fontsize=9.5, va="center"); y += 0.22
        n_filas = min(MAX_FILAS_TABLA, max(0, int((hi - y - 0.3) / 0.215)))
        for c in resaltados[:n_filas]:
            i = info[c]
            T(ax, 0, y, f"{numero[c]:>2}  {i['corto']} {i['lado']} ({i['region']})", fontsize=9, va="center")
            T(ax, wi, y, f"{i['valor_pct']:g} % · G{i['grado']}" + (" †" if i["dudoso"] else "")
              + (f" · F{i['conf']:.0f}" if i["conf"] is not None else ""),
              fontsize=9, va="center", ha="right")
            y += 0.215
        if len(resaltados) > n_filas:
            T(ax, 0, y, f"+{len(resaltados) - n_filas} más: ver informe.json", fontsize=9, va="center")
    else:
        T(ax, 0, y, "Motivos", fontsize=10, fontweight="bold", va="center"); y += 0.28
        for mot in (g.get("motivos_global") or ["sin motivo registrado"])[:6]:
            for linea in textwrap.wrap("· " + str(mot), 50):
                T(ax, 0, y, linea, fontsize=9, va="center"); y += 0.19

    # ---- pie fijo
    ax = panel([0.03, 0.01, 0.94, 0.18])
    mot = list(dict.fromkeys(g.get("motivos_global") or []))
    mot_txt = "; ".join(mot) if mot else "sin avisos"
    sec = tr.get("secuencia", "—")
    sup = "sí" if tr.get("grasa_suprimida") else "no"
    lineas = [f"Estado de la serie ({qc.get('estado', '—')}) y del informe ({est_txt}): " + mot_txt,
              f"Secuencia detectada: {sec} · grasa suprimida: {sup}. Lado L/R de los músculos según MuscleMap; "
              "lateralidad no verificada (las letras R/L de la imagen vienen de la orientación del fichero).",
              AVISO_FIGURA]
    yy = 0.12
    for k, linea in enumerate(lineas):
        for sub in textwrap.wrap(linea, 165):
            T(ax, 0, yy, sub, fontsize=9, va="center", fontweight="bold" if k == 2 else "normal"); yy += 0.20
        yy += 0.04
    ax.plot([0, 0.94 * W], [0.02, 0.02], color="#999999", lw=0.8)

    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    musculos = [{"codigo": c, "sigla": i["sigla"], "lado": i["lado"], "valor_pct": i["valor_pct"],
                 "grado": i["grado"], "dudoso": i["dudoso"], "numero": numero.get(c), "confianza": i["conf"]}
                for c, i in sorted(info.items())]
    out = {"ruta": ruta, "estado": est_txt, "textos": textos, "musculos": musculos,
           "cortes": {k: v["corte"] for k, v in dibujados.items()}}
    with open(os.path.splitext(ruta)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump({k: out[k] for k in ("estado", "musculos", "cortes")}, f, ensure_ascii=False, indent=2, sort_keys=True)
    return out
