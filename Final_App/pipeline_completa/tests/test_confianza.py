"""Índice de fiabilidad: casos sintéticos (sin datos de pacientes). Fórmulas en CONFIANZA.md."""
import copy, os, sys

RAIZ = "/home/pepe/Escritorio/01_Universidad/Hackthon"
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import confianza as cf

P, CORTES = cf.parametros()


def _mus(cod, v, g, gm, gp, estado="evaluable"):
    return {"codigo": cod, "estado": estado, "valor_pct": v, "grado_provisional": g, "grado_menos10": gm,
            "grado_mas10": gp, "sigla": "VL", "lado": "izquierda", "region": "muslo", "motivo": None}


def _caso(estado="fiable", sep=0.40, n_eval=20, valor=0.0):
    g = {"estado_global": "ok", "musculos": [_mus(7101, valor, 0, 0, 0), _mus(7102, valor, 0, 0, 0)]}
    qc = {"estado": estado, "separacion": sep, "n_musculos_evaluables": n_eval}
    filas = [{"codigo_musclemap": str(c), "n_vox": "2000", "n_cortes": "8", "rejilla": "igual"} for c in (7101, 7102)]
    return g, qc, filas, {"rejilla": "igual", "musculos": []}


def _medir(**kw):
    g, qc, filas, val = _caso(**kw)
    return cf.confianza_medicion(g, qc, filas, val, P, CORTES)


def test_serie_ok_confianza_alta_y_con_techo():
    r = _medir()
    assert r["serie"]["valor"] <= P["maximo"] and r["serie"]["nivel"] == "alta"
    assert r["musculos"][0]["valor"] == P["maximo"]          # todos los factores a 1 -> justo el techo
    assert r["musculos"][0]["valor"] < 100


def test_serie_dudosa_confianza_baja():
    r = _medir(estado="dudosa", sep=0.09)
    assert r["serie"]["nivel"] == "baja" and r["serie"]["valor"] < P["umbral_baja"]
    assert all(m["nivel"] == "baja" for m in r["musculos"])


def test_sin_datos_no_inventa_numero():
    g, qc, filas, val = _caso(estado="sin_datos", n_eval=0)
    g["musculos"] = []
    r = cf.confianza_medicion(g, qc, filas, val, P, CORTES)
    assert r["serie"]["valor"] is None and r["musculos"] == []
    assert any("sin datos" in m for m in r["serie"]["motivos"])


def test_factor_no_medible_vale_cero_y_se_dice():
    r = _medir(sep=None)
    assert r["serie"]["factores"]["separacion"] == 0.0
    assert any("no medible" in m for m in r["serie"]["motivos"])
    assert r["serie"]["valor"] < _medir()["serie"]["valor"]


def test_confianza_baja_al_acercarse_al_umbral():
    lejos, cerca = _medir(valor=0.0)["musculos"][0]["valor"], _medir(valor=5.2)["musculos"][0]["valor"]
    assert cerca < lejos
    f = cf.f_margen(5.2, CORTES, P)[0]
    assert abs(f - (abs(5.2 - 5) / 5) / P["margen"]["saturacion"]) < 1e-9


def test_reproducible():
    assert _medir() == _medir()


def test_recalculo_a_mano_de_un_musculo():
    m = _medir(valor=2.0)["musculos"][0]
    f, w = m["factores"], P["pesos_medicion"]
    a_mano = P["maximo"] * P["f_serie"]["fiable"] * sum(w[k] * f[k] for k in w) / sum(w.values())
    assert abs(a_mano - m["valor"]) < 0.06


def _ranking(estado, k1, k2=None, empate=False, sens=(True, True)):
    cand = lambda n, k: {"enfermedad": n, "clave": k, "a_favor": ["C24"], "no_evaluables": ["C22", "C01"]}
    n1 = [cand("DNM2", k1)] + ([cand("RYR1", k1)] if empate else [])
    niveles = [{"nivel": 1, "empate": empate, "candidatos": n1}]
    if k2:
        niveles.append({"nivel": 2, "empate": False, "candidatos": [cand("DMD", k2)]})
    fc = {"n_criterios": 28, "signos_nulos": [], "por_enfermedad": {
        e: {"criterios_que_la_mencionan": 6, "criterios_evaluados": k1["E"], "bloqueados_por_signos": 1,
            "genes_por_regla_a_favor": {"C24": 2}} for e in ("DNM2", "RYR1", "DMD")}}
    return {"estado_global": estado, "resultado": {"ranking": niveles}, "factores_conclusion": fc,
            "sensibilidad_ranking": {"menos10": {"igual_que_base": sens[0]}, "mas10": {"igual_que_base": sens[1]}}}


K1, K2 = {"P": 2, "X": 0, "D": 0, "S": 0, "E": 4}, {"P": 0, "X": 0, "D": 0, "S": 1, "E": 3}
GR = {"estado_global": "ok", "musculos": [_mus(7101, 3.0, 0, 0, 0)]}


def test_ranking_serie_dudosa_confianza_baja():
    ok = cf.confianza_conclusion(_ranking("ok", K1, K2), GR, P)
    dud = cf.confianza_conclusion(_ranking("dudoso", K1, K2), GR, P)
    assert dud["valor"] < P["umbral_baja"] <= 100 and dud["valor"] < ok["valor"]
    assert dud["valor"] <= P["maximo"] * P["f_estado_conclusion"]["dudoso"]


def test_ranking_sin_conclusion_no_tiene_numero():
    r = {"estado_global": "ok", "resultado": {"ranking": []}}
    assert cf.confianza_conclusion(r, GR, P)["valor"] is None


def test_empate_y_fragilidad_bajan_la_confianza():
    base = cf.confianza_conclusion(_ranking("ok", K1, K2), GR, P)["valor"]
    assert cf.confianza_conclusion(_ranking("ok", K1, K2, empate=True), GR, P)["valor"] < base
    assert cf.confianza_conclusion(_ranking("ok", K1, K2, sens=(False, False)), GR, P)["valor"] < base
    sin_2 = cf.confianza_conclusion(_ranking("ok", K1), GR, P)
    assert sin_2["valor"] < base and any("segundo nivel" in m for c in sin_2["candidatos"] for m in c["motivos"])


def test_sin_datos_conclusion():
    r = _ranking("dudoso (sin datos suficientes)", K1, K2)
    assert cf.confianza_conclusion(r, GR, P)["valor"] is None
