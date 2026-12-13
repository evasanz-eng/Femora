import json
import os
import sys

import pytest

RAIZ = "/home/pepe/Escritorio/01_Universidad/Hackthon"
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
sys.path.insert(0, os.path.join(RAIZ, "arbol_decision"))
import arbol  # noqa: E402
import m6_entrada_arbol as m6  # noqa: E402

CONTRATO = os.path.join(RAIZ, "pipeline_completa", "contratos", "entrada_arbol.json")


def mus(sigla, lado, g=1, estado="evaluable", motivo=None, m10=None, p10=None, codigo=7101):
    return {"codigo": codigo, "sigla": sigla, "lado": lado, "region": "muslo", "valor_pct": 4.6,
            "metrica_usada": "pct_grasa_erosion", "estado": estado, "motivo": motivo,
            "grado_provisional": g, "sin_calibrar": True,
            "grado_menos10": g if m10 is None else m10, "grado_mas10": g if p10 is None else p10,
            "relativo": {"mediana_resto": 4.1, "diferencia_pp": 0.5}}


def preparar(tmp_path, musculos):
    def w(n, d):
        (tmp_path / n).write_text(json.dumps(d), encoding="utf-8")
    w("grados.json", {"estandar": {}, "metrica": "x", "estado_global": "ok", "motivos_global": [],
                      "musculos": musculos, "sensibilidad": {}})
    w("musculos_validos.json", {"regiones_aceptadas": ["muslo", "tronco"], "regiones_rechazadas": [], "musculos": []})
    w("triaje.json", {"estado_previo": "fiable", "secuencia": "T1_TSE", "motivos": []})
    w("meta.json", {"alias": "sma_blocs"})
    return tmp_path


def test_dos_lados_y_lado_faltante(tmp_path):
    t = preparar(tmp_path, [mus("VL", "derecha", 1), mus("VL", "izquierda", 3), mus("RF", "derecha", 2)])
    e = m6.ejecutar(t)
    assert e["musculos"]["VL"] == {"derecha": 1, "izquierda": 3}
    assert e["musculos"]["RF"] == {"derecha": 2, "izquierda": None}
    assert e["variantes"]["mas10"]["RF"] == {"derecha": 2, "izquierda": None}
    assert e["regiones_cubiertas"] == ["muslo"]
    assert json.load(open(t / "entrada_arbol.json"))["id"] == "sma_blocs"


def test_exclusion_sin_sigla_y_dudoso(tmp_path):
    sin = mus("VL", "derecha", None, estado="no_evaluable", motivo="pocos_voxeles")
    sin_sigla = mus(None, "derecha", 2, codigo=9999)
    dud = mus("RF", "izquierda", 2, estado="dudoso")
    e = m6.ejecutar(preparar(tmp_path, [sin, sin_sigla, dud, mus("TA", "derecha", 0)]))
    assert e["excluidos"] == [{"musculo": "VL.derecha", "motivo": "pocos_voxeles"}]
    assert "VL" not in e["musculos"]
    assert "None" not in json.dumps(e["excluidos"]) and len(e["musculos"]) == 2
    assert e["musculos"]["RF"]["izquierda"] == 2
    assert e["dudosos"] == ["RF.izquierda"]


def test_signos_cinco_null(tmp_path):
    e = m6.ejecutar(preparar(tmp_path, [mus("VL", "derecha")]))
    esperados = arbol.cargar_criterios()["signos_validos"]
    assert len(esperados) == 5 and set(e["signos"]) == set(esperados)
    assert all(v is None for v in e["signos"].values())


def test_arbol_acepta(tmp_path):
    e = m6.ejecutar(preparar(tmp_path, [mus("VL", "derecha", 3), mus("VL", "izquierda", 3), mus("TA", "derecha", 0)]))
    c = arbol.cargar_criterios()
    arbol.validar_entrada(e, c)
    res = arbol.clasificar(e, c)
    print("conclusion:", res["conclusion"])
    assert "conclusion" in res


def test_grado_fuera_de_rango(tmp_path):
    with pytest.raises(arbol.EntradaInvalida, match=r"VL\.derecha.*7"):
        m6.ejecutar(preparar(tmp_path, [mus("VL", "derecha", 7)]))
    with pytest.raises(arbol.EntradaInvalida, match=r"variante mas10.*VL\.izquierda"):
        m6.ejecutar(preparar(tmp_path, [mus("VL", "izquierda", 1, p10=5)]))


def test_claves_contrato(tmp_path):
    e = m6.ejecutar(preparar(tmp_path, [mus("VL", "derecha")]))
    assert set(e) == set(json.load(open(CONTRATO)))
    assert set(e["variantes"]) == {"menos10", "mas10"}
