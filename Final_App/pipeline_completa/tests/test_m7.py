import json, os, sys
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import m7_ranking as m7

SIGNOS = {s: None for s in ("borde_sol_gemelos", "target_RF", "VL_periferico_centro_respetado", "trefoil", "AL_hipertrofia")}
GRADOS = {"estandar": {"id": "x", "cita": "", "umbrales_pct": []}, "metrica": "pct_grasa_erosion",
          "estado_global": "dudoso", "motivos_global": ["m"], "musculos": [],
          "sensibilidad": {"menos10": {"n_cambian": 0, "codigos": []}, "mas10": {"n_cambian": 0, "codigos": []}}}
CLAVES = set(json.load(open(f"{RAIZ}/pipeline_completa/contratos/ranking.json")))
# Patrón COL6 sin signos (reglas T2): C14 (TA<=1, SOL>=2) S y C15b (GMAX>GMED) D a favor de COL6_clasico;
# RF/GRAC/SART/AL conservados evitan las reglas en contra (C06, C20, C21, C24, C26).
COL6 = {"TA": 0, "SOL": 2, "GMAX": 2, "GMED": 0, "RF": 1, "GRAC": 0, "SART": 0, "AL": 0}


def entrada(grados=None, variantes=None):
    m = {s: {"derecha": g, "izquierda": g} for s, g in (grados or {}).items()}
    v = {k: {s: {"derecha": g, "izquierda": g} for s, g in d.items()} for k, d in (variantes or {}).items()}
    return {"id": "t", "meta": {"origen_grados": "segmentacion", "secuencia": "T1_TSE"}, "musculos": m, "signos": dict(SIGNOS),
            "regiones_cubiertas": ["muslo"], "dudosos": [], "excluidos": [],
            "variantes": v or {"menos10": m, "mas10": m}}


def corre(tmp_path, ent):
    json.dump(ent, open(tmp_path / "entrada_arbol.json", "w"))
    json.dump(GRADOS, open(tmp_path / "grados.json", "w"))
    return m7.ejecutar(str(tmp_path))


def test_sin_grados_no_concluyente(tmp_path):
    r = corre(tmp_path, entrada())
    assert r["resultado"]["conclusion"] == "no concluyente"
    txt = " ".join(r["explicacion"])
    assert r["explicacion"] and "signos" in txt and "null" in txt
    assert "0 de 20" in txt and "TA" in txt and "GMED" in txt
    assert r["estado_global"] == "dudoso" and r["motivos_global"][0] == "m" and len(r["motivos_global"]) == 2


def test_col6_nivel1(tmp_path):
    r = corre(tmp_path, entrada(COL6))
    assert r["resultado"]["conclusion"] == "ranking"
    n1 = r["resultado"]["ranking"][0]["candidatos"]
    print("NIVEL1", [g["enfermedad"] for g in n1], [(g["enfermedad"], g["a_favor"], g["en_contra"]) for g in n1])
    assert "COL6" in [g["enfermedad"] for g in n1]
    col6 = next(g for g in n1 if g["enfermedad"] == "COL6")
    assert col6["a_favor"] == ["C14", "C15b"] and col6["en_contra"] == []
    assert any("COL6" in e and "C14" in e for e in r["explicacion"])


def test_reglas_por_signos(tmp_path):
    r = corre(tmp_path, entrada())
    datos = m7.arbol.cargar_criterios()
    assert {"C01", "C02", "C03"} <= set(r["reglas_inaplicables_por_signos"])
    assert r["reglas_inaplicables_por_signos"] == sorted(r["reglas_inaplicables_por_signos"])
    for c in datos["criterios"]:  # contra criterios.json: C01-C05 y C26 usan un signo
        assert (c["id"] in r["reglas_inaplicables_por_signos"]) == ("signo" in json.dumps(c["condicion"]))


def test_fuente_por_candidata(tmp_path):
    r = corre(tmp_path, entrada())
    f = r["fuente_por_candidata"]
    print("FUENTE", f)
    assert f["TPM3"] == "sin criterios"
    assert set(f) == {c["gen"] for c in m7.arbol.cargar_criterios()["candidatas"]}
    assert all(v in ("T2", "TC", "sin criterios") for v in f.values())
    for g in ("DMD", "LAMA2", "TK2", "TTN"):
        assert f[g] == "TC"
    for g in ("COL6", "LMNA", "RYR1", "SEPN1", "DNM2", "TPM2", "GAA", "SMA"):
        assert f[g] == "T2"


def test_sensibilidad(tmp_path):
    r = corre(tmp_path, entrada(COL6))
    assert r["sensibilidad_ranking"]["menos10"]["igual_que_base"] is True
    cambia = dict(COL6, TA=3, SOL=3)  # TA afectado: salta C24/C14 y el nivel 1 pasa de COL6 a SEPN1
    r = corre(tmp_path, entrada(COL6, {"menos10": COL6, "mas10": cambia}))
    assert r["sensibilidad_ranking"]["menos10"]["igual_que_base"] is True
    assert r["sensibilidad_ranking"]["mas10"]["igual_que_base"] is False
    assert r["sensibilidad_ranking"]["mas10"]["nivel1"] != r["sensibilidad_ranking"]["menos10"]["nivel1"]


@pytest.mark.parametrize("g", [None, COL6])
def test_sin_palabras_prohibidas(tmp_path, g):
    corre(tmp_path, entrada(g))
    t = (tmp_path / "ranking.json").read_text(encoding="utf-8").lower()
    assert "probable" not in t and "diagnóstico" not in t and "diagnostico" not in t


def test_claves_contrato(tmp_path):
    r = corre(tmp_path, entrada())
    assert set(r) == CLAVES == set(json.load(open(tmp_path / "ranking.json")))
