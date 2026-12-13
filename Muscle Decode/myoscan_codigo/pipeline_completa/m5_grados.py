"""M5: porcentaje de grasa por músculo -> grado provisional (DECISIONES P1)."""
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

UMBRALES = Path(__file__).with_name("umbrales.json")
FACTOR_DUDOSO = 0.10


def grado(v, cortes):
    return sum(1 for c in cortes if c <= v)


def es_dudoso(v, cortes):
    return any(abs(v - c) < FACTOR_DUDOSO * c for c in cortes)


def estado_global(serie_estado, serie_motivos, n_eval, n_dud, no_eval_motivos):
    """-> (estado, motivos). no_eval_motivos: lista de motivos de los no evaluables."""
    n = n_eval + n_dud
    if serie_estado == "sin_datos" or n == 0:
        motivos = [f"serie: {m}" for m in serie_motivos] or ["serie sin datos"]
        if serie_estado == "sin_datos":
            motivos.insert(0, "serie_qc.estado = sin_datos")
        motivos.append("ningun musculo evaluable o dudoso" if n == 0 else f"{n} musculos evaluables o dudosos")
        motivos += [f"{k}: {c} musculos no evaluables" for k, c in sorted(Counter(no_eval_motivos).items())]
        return "dudoso (sin datos suficientes)", motivos
    motivos = [f"dudosos: {n_dud} de {n} ({100 * n_dud / n:.0f} %)"]
    if serie_estado == "dudosa":
        motivos = ([f"serie_qc.estado = dudosa: {m}" for m in serie_motivos] or ["serie_qc.estado = dudosa"]) + motivos
    if serie_estado == "dudosa" or n_dud > 0.4 * n:
        if n_dud > 0.4 * n:
            motivos.append("dudosos > 40 % de evaluables + dudosos")
        return "dudoso", motivos
    return "ok", motivos


def _num(s):
    s = (s or "").strip()
    return float(s) if s else None


def _r(x):
    return None if x is None else round(x, 2)


def ejecutar(trabajo, umbrales=UMBRALES):
    trabajo = Path(trabajo)
    est = json.loads(Path(umbrales).read_text(encoding="utf-8"))
    cortes = est["cortes_pct"]
    c_menos = [c * 0.9 for c in cortes]
    c_mas = [c * 1.1 for c in cortes]
    serie = json.loads((trabajo / "serie_qc.json").read_text(encoding="utf-8"))
    validos = {m["codigo"]: m for m in json.loads(
        (trabajo / "musculos_validos.json").read_text(encoding="utf-8"))["musculos"]}
    serie_dudosa = serie["estado"] == "dudosa"

    musculos = []
    with open(trabajo / "porcentajes.csv", newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            cod = int(fila["codigo_musclemap"])
            info = validos.get(cod, {})
            ero, bruto = _num(fila.get("pct_grasa_erosion")), _num(fila.get("pct_grasa"))
            if ero is not None:
                v, usada = ero, "pct_grasa_erosion"
            else:
                v, usada = bruto, "pct_grasa" if bruto is not None else None
            m = {"codigo": cod, "sigla": info.get("sigla"), "lado": info.get("lado"),
                 "region": info.get("region"), "valor_pct": _r(v), "metrica_usada": usada,
                 "estado": "evaluable", "motivo": None, "grado_provisional": None,
                 "sin_calibrar": True, "grado_menos10": None, "grado_mas10": None,
                 "relativo": {"mediana_resto": None, "diferencia_pp": None}}
            if info.get("valido") is False:
                m["estado"], m["motivo"] = "no_evaluable", info.get("motivo") or "no_valido"
            elif v is None:
                m["estado"], m["motivo"] = "no_evaluable", "sin_porcentaje"
            else:
                m["grado_provisional"] = grado(v, cortes)
                m["grado_menos10"] = grado(v, c_menos)
                m["grado_mas10"] = grado(v, c_mas)
                motivos = []
                if es_dudoso(v, cortes):
                    motivos.append("valor a menos de un 10 % relativo de un corte")
                if serie_dudosa:
                    motivos.append("serie_qc dudosa")
                if motivos:
                    m["estado"], m["motivo"] = "dudoso", "; ".join(motivos)
            musculos.append(m)

    usables = [m for m in musculos if m["estado"] in ("evaluable", "dudoso")]
    for m in musculos:
        if m["valor_pct"] is None:
            continue
        resto = [o["valor_pct"] for o in usables if o is not m]
        if resto:
            med = statistics.median(resto)
            m["relativo"] = {"mediana_resto": _r(med), "diferencia_pp": _r(m["valor_pct"] - med)}

    n_eval = sum(m["estado"] == "evaluable" for m in musculos)
    n_dud = sum(m["estado"] == "dudoso" for m in musculos)
    glob, motivos_g = estado_global(serie["estado"], serie.get("motivos", []), n_eval, n_dud,
                                    [m["motivo"] for m in musculos if m["estado"] == "no_evaluable"])
    sens = {}
    for clave in ("menos10", "mas10"):
        cods = [m["codigo"] for m in musculos
                if m["grado_provisional"] is not None and m[f"grado_{clave}"] != m["grado_provisional"]]
        sens[clave] = {"n_cambian": len(cods), "codigos": cods}

    out = {"estandar": {"id": est["id"], "cita": est["cita"], "umbrales_pct": cortes},
           "metrica": "pct_grasa_erosion (si no hay, pct_grasa)",
           "estado_global": glob, "motivos_global": motivos_g,
           "musculos": musculos, "sensibilidad": sens}
    with open(trabajo / "grados.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    return out
