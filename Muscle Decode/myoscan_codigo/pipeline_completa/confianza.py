"""Índice de fiabilidad (0-100) de la medición y de la conclusión. Fórmula y ejemplo a mano: CONFIANZA.md.

NO es una probabilidad de enfermedad ni de acierto clínico y NO está calibrado. No cambia grados, porcentajes,
estados ni el árbol: solo lee grados.json, serie_qc.json, porcentajes.csv, musculos_validos.json y ranking.json
y escribe confianza.json. Un factor que no se puede medir vale 0 y se anota en los motivos.
"""
import csv
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
AVISO = ("Índice de fiabilidad de la medición o de la conclusión, no probabilidad de enfermedad. No calibrado.")


def parametros(ruta=None):
    with open(ruta or os.path.join(AQUI, "umbrales.json"), encoding="utf-8") as f:
        d = json.load(f)
    return d["confianza"], d["cortes_pct"]


def _clip(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _rampa(x, minimo, saturacion):
    """0 en `minimo`, 1 en `saturacion`, lineal entre medias."""
    return _clip((x - minimo) / (saturacion - minimo))


def _media_ponderada(factores, pesos):
    return sum(pesos[k] * factores[k] for k in pesos) / sum(pesos.values())


def nivel(valor, P):
    if valor is None:
        return None
    return "baja" if valor < P["umbral_baja"] else ("alta" if valor >= P["umbral_alta"] else "media")


def _mas_pesan(factores, pesos, n=3):
    """Los factores que más bajan el índice: mayor peso × (1 − valor)."""
    perd = sorted(((pesos[k] * (1 - factores[k]), k) for k in pesos), reverse=True)
    return [k for p, k in perd[:n] if p > 1e-9]


# ------------------------------------------------------------------ A. medición
def f_separacion(sep, P):
    if sep is None:
        return 0.0, "separación grasa−músculo no medible (factor = 0)"
    return _rampa(sep, P["separacion"]["minimo"], P["separacion"]["saturacion"]), None


def f_tamano(n_vox, n_cortes, P):
    t = P["tamano"]
    fv = 0.5 + 0.5 * _rampa(n_vox, t["vox_min"], t["vox_sat"])
    fc = 0.5 + 0.5 * _rampa(n_cortes, t["cortes_min"], t["cortes_sat"])
    return min(fv, fc)


def f_margen(valor, cortes, P):
    """Distancia relativa mínima del valor a un corte de grado, saturada."""
    d = min(abs(valor - c) / c for c in cortes)
    return _rampa(d, 0.0, P["margen"]["saturacion"]), d


def f_estabilidad(g, gmenos, gmas, P):
    cambios = int(gmenos != g) + int(gmas != g)
    return {0: 1.0, 1: P["estabilidad"]["un_cambio"], 2: P["estabilidad"]["dos_cambios"]}[cambios], cambios


def confianza_medicion(grados, serie_qc, filas, validos, P, cortes):
    """grados = grados.json; serie_qc = serie_qc.json; filas = porcentajes.csv (dicts); validos = musculos_validos.json."""
    estado = serie_qc.get("estado")
    f_serie = P["f_serie"].get(estado, 0.0)
    sep = serie_qc.get("separacion")
    fsep, msep = f_separacion(sep, P)
    por_cod = {int(r["codigo_musclemap"]): r for r in filas}
    nombres = {m["codigo"]: m.get("nombre") for m in (validos or {}).get("musculos", [])}
    rejilla = (validos or {}).get("rejilla", "igual")
    pesos = P["pesos_medicion"]
    cap = P["maximo"]
    mus, motivos_serie = [], []
    if msep:
        motivos_serie.append(msep)
    if estado == "sin_datos" or f_serie == 0.0:
        return {"serie": {"valor": None, "nivel": None, "factores": {}, "entradas": {"estado_serie": estado},
                          "motivos": ["serie sin datos: no se calcula índice"] + motivos_serie},
                "musculos": []}
    for m in grados["musculos"]:
        base = {"codigo": m["codigo"], "sigla": m.get("sigla"), "nombre": nombres.get(m["codigo"]),
                "lado": m.get("lado"), "region": m.get("region")}
        if m["estado"] not in ("evaluable", "dudoso") or m.get("valor_pct") is None:
            mus.append(dict(base, valor=None, nivel=None, factores={}, entradas={},
                            motivos=[f"no evaluable ({m.get('motivo')}): sin índice"]))
            continue
        r = por_cod.get(m["codigo"], {})
        motivos = list(motivos_serie)
        try:
            n_vox, n_cortes = int(r["n_vox"]), int(r["n_cortes"])
            ftam = f_tamano(n_vox, n_cortes, P)
        except (KeyError, ValueError):
            n_vox = n_cortes = None
            ftam = 0.0
            motivos.append("vóxeles o cortes no medibles (factor = 0)")
        fmar, dist = f_margen(m["valor_pct"], cortes, P)
        fest, cambios = f_estabilidad(m["grado_provisional"], m["grado_menos10"], m["grado_mas10"], P)
        frej = P["rejilla"].get(r.get("rejilla") or rejilla)
        if frej is None:
            frej = 0.0
            motivos.append("rejilla desconocida (factor = 0)")
        fac = {"separacion": fsep, "tamano": ftam, "margen": fmar, "estabilidad": fest, "rejilla": frej}
        base_m = _media_ponderada(fac, pesos)
        valor = round(cap * f_serie * base_m, 1)
        mus.append(dict(base, valor=valor, nivel=nivel(valor, P),
                        factores={k: round(v, 6) for k, v in fac.items()},
                        entradas={"valor_pct": m["valor_pct"], "n_vox": n_vox, "n_cortes": n_cortes,
                                  "distancia_relativa_a_corte": round(dist, 4), "cambios_de_grado_con_10pc": cambios,
                                  "rejilla": r.get("rejilla") or rejilla},
                        motivos=motivos, mas_pesan=_mas_pesan(fac, pesos)))
    usables = [m for m in mus if m["valor"] is not None]
    n_eval = int(serie_qc.get("n_musculos_evaluables") or 0)
    cb = P["cobertura"]
    fcob = 0.5 + 0.5 * _rampa(n_eval, cb["minimo"], cb["saturacion"])
    if usables:
        media_m = sum(_media_ponderada(m["factores"], pesos) for m in usables) / len(usables)
    else:
        media_m = 0.0
        motivos_serie.append("ningún músculo con índice (factor = 0)")
    fs = {"separacion": fsep, "cobertura": fcob, "musculos": media_m}
    ps = P["pesos_serie"]
    valor_serie = round(cap * f_serie * _media_ponderada(fs, ps), 1)
    serie = {"valor": valor_serie, "nivel": nivel(valor_serie, P),
             "factores": {"estado_serie": f_serie, **{k: round(v, 6) for k, v in fs.items()}},
             "entradas": {"estado_serie": estado, "separacion": sep, "n_musculos_evaluables": n_eval},
             "motivos": motivos_serie, "mas_pesan": _mas_pesan(fs, ps)}
    return {"serie": serie, "musculos": mus}


# ------------------------------------------------------------------ B. conclusión
def _clave(k):
    return (k["P"], -k["X"], k["D"], k["S"], k["E"])


def f_margen_clave(k1, k2, P):
    """Peso de la primera componente de la clave (P, X, D, S, E) en la que k1 supera a k2."""
    if k2 is None:
        return P["margen_clave"]["sin_segundo_nivel"], "sin segundo nivel con el que comparar"
    m = P["margen_clave"]
    if k1["P"] != k2["P"]:
        return (m["P2_o_mas"] if abs(k1["P"] - k2["P"]) >= 2 else m["P1"]), None
    for comp in ("X", "D", "S", "E"):
        if k1[comp] != k2[comp]:
            return m[comp], None
    return 0.0, "clave idéntica a la del siguiente nivel"


def confianza_conclusion(ranking, grados, P):
    res = ranking.get("resultado") or {}
    niveles = res.get("ranking") or []
    estado = ranking.get("estado_global") or grados.get("estado_global") or "dudoso"
    base = {"valor": None, "nivel": None, "candidatos": [], "motivos": []}
    if not niveles:
        base["motivos"].append("sin ranking (no concluyente o sin datos): no hay conclusión que puntuar")
        return base
    if estado.startswith("dudoso (sin"):
        base["motivos"].append("sin datos suficientes: no se calcula índice")
        return base
    g_estado = P["f_estado_conclusion"]["ok" if estado == "ok" else "dudoso"]
    fc = ranking.get("factores_conclusion") or {}
    por_enf = fc.get("por_enfermedad", {})
    n_dud = sum(1 for m in grados["musculos"] if m["estado"] == "dudoso")
    n_use = sum(1 for m in grados["musculos"] if m["estado"] in ("evaluable", "dudoso"))
    sens = ranking.get("sensibilidad_ranking") or {}
    pesos, cap, out = P["pesos_conclusion"], P["maximo"], []
    for i, n in enumerate(niveles):
        sig = niveles[i + 1]["candidatos"][0]["clave"] if i + 1 < len(niveles) else None
        for c in n["candidatos"]:
            f, motivos = {}, []
            d = por_enf.get(c["enfermedad"])
            if not d or not d.get("criterios_que_la_mencionan"):
                d = {"criterios_que_la_mencionan": 0, "criterios_evaluados": 0, "bloqueados_por_signos": 0,
                     "genes_por_regla_a_favor": {}}
                motivos.append("factores del árbol no disponibles (factores = 0)")
            tot, ev, bloq = d["criterios_que_la_mencionan"], d["criterios_evaluados"], d["bloqueados_por_signos"]
            posibles = tot - bloq
            f["cobertura"] = ev / posibles if posibles > 0 else 0.0
            f["signos"] = 1 - bloq / tot if tot > 0 else 0.0
            f["unicidad"] = 1 / len(n["candidatos"])
            f["margen_clave"], mm = f_margen_clave(c["clave"], sig, P)
            if mm:
                motivos.append(mm)
            if not sens:
                f["fragilidad"] = 0.0
                motivos.append("sensibilidad del ranking no disponible (factor = 0)")
            else:
                iguales = sum(bool((sens.get(k) or {}).get("igual_que_base")) for k in ("menos10", "mas10"))
                f["fragilidad"] = {2: 1.0, 1: 0.5, 0: 0.0}[iguales]
            gr = list(d["genes_por_regla_a_favor"].values())
            f["reglas_compartidas"] = sum(1 / x for x in gr) / len(gr) if gr else 0.0
            if not gr:
                motivos.append("sin reglas a favor (factor = 0)")
            valor = round(cap * g_estado * _media_ponderada(f, pesos), 1)
            out.append({"enfermedad": c["enfermedad"], "nivel_ranking": n["nivel"], "valor": valor,
                        "nivel": nivel(valor, P), "factores": {k: round(v, 6) for k, v in f.items()},
                        "entradas": {"criterios_que_la_mencionan": tot, "criterios_evaluados": ev,
                                     "bloqueados_por_signos": bloq, "candidatos_en_su_nivel": len(n["candidatos"]),
                                     "genes_por_regla_a_favor": d["genes_por_regla_a_favor"]},
                        "motivos": motivos, "mas_pesan": _mas_pesan(f, pesos)})
    n1 = [c for c in out if c["nivel_ranking"] == 1]
    valor = min(c["valor"] for c in n1)
    motivos = [f"estado del informe {estado}: factor de estado {g_estado}"]
    if n_use and n_dud == n_use:
        motivos.append("todos los músculos con grado son dudosos")
    return {"valor": valor, "nivel": nivel(valor, P), "estado_informe": estado, "factor_estado": g_estado,
            "candidatos": out, "motivos": motivos}


# ------------------------------------------------------------------ API
def _leer(trabajo, nombre):
    ruta = os.path.join(trabajo, nombre)
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f)) if nombre.endswith(".csv") else json.load(f)


def ejecutar(trabajo):
    P, cortes = parametros()
    grados, qc = _leer(trabajo, "grados.json"), _leer(trabajo, "serie_qc.json")
    filas, validos = _leer(trabajo, "porcentajes.csv"), _leer(trabajo, "musculos_validos.json")
    try:
        ranking = _leer(trabajo, "ranking.json")
    except (OSError, ValueError):
        ranking = {}
    out = {"aviso": AVISO, "parametros": P,
           "medicion": confianza_medicion(grados, qc, filas, validos, P, cortes),
           "conclusion": confianza_conclusion(ranking, grados, P)}
    with open(os.path.join(trabajo, "confianza.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    return out
