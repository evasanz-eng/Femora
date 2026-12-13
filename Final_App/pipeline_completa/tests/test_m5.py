import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import m5_grados as m5  # noqa: E402

CORTES = [5.0, 15.0, 30.0, 60.0]
INT_SMA = Path("/tmp/claude-1000/-home-pepe-Escritorio-01-Universidad-Hackthon/"
               "9419c060-0eb6-496c-9f27-cd0c42fa24bc/scratchpad/int_sma")
COLS = ["paciente", "serie", "region", "lado", "codigo_musclemap", "musculo", "n_vox", "volumen_mm3",
        "n_cortes", "pct_musculo", "pct_intermedio", "pct_grasa", "n_vox_erosion", "pct_musculo_erosion",
        "pct_intermedio_erosion", "pct_grasa_erosion", "ref_musculo", "ref_grasa", "umbral_a", "umbral_b",
        "rejilla", "qc"]


def test_grado():
    for v, g in [(4.9, 0), (5, 1), (14.99, 1), (15, 2), (29.9, 2), (30, 3), (59.9, 3), (60, 4)]:
        assert m5.grado(v, CORTES) == g
    assert m5.grado(14, CORTES) == 1
    assert m5.grado(14, [c * 0.9 for c in CORTES]) == 2
    assert m5.grado(14, [c * 1.1 for c in CORTES]) == 1


def test_es_dudoso():
    assert m5.es_dudoso(14, CORTES)
    assert not m5.es_dudoso(22, CORTES)
    assert m5.es_dudoso(4.6, CORTES)


def test_global():
    assert m5.estado_global("fiable", [], 0, 0, ["pocos_voxeles"])[0] == "dudoso (sin datos suficientes)"
    assert m5.estado_global("sin_datos", ["x"], 5, 0, [])[0] == "dudoso (sin datos suficientes)"
    assert m5.estado_global("dudosa", ["x"], 10, 0, [])[0] == "dudoso"
    assert m5.estado_global("fiable", [], 5, 5, [])[0] == "dudoso"
    assert m5.estado_global("fiable", [], 7, 3, [])[0] == "ok"


def montar(tmp_path, filas, validos, serie=None):
    with open(tmp_path / "porcentajes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        for cod, ero, bruto in filas:
            w.writerow({"codigo_musclemap": cod, "pct_grasa_erosion": ero, "pct_grasa": bruto})
    ms = [{"codigo": c, "sigla": f"S{c}", "lado": "izquierda", "region": r, "valido": ok, "motivo": mot}
          for c, r, ok, mot in validos]
    (tmp_path / "musculos_validos.json").write_text(json.dumps({"musculos": ms}))
    (tmp_path / "serie_qc.json").write_text(json.dumps(serie or {"estado": "fiable", "motivos": []}))


def test_no_evaluables(tmp_path):
    montar(tmp_path, [(1, "50.0", ""), (2, "", ""), (3, "", "20.0"), (4, "10.0", "")],
           [(1, "tronco", False, "region_rechazada"), (2, "muslo", True, None),
            (3, "muslo", True, None), (4, "muslo", True, None)])
    out = m5.ejecutar(tmp_path)
    por = {m["codigo"]: m for m in out["musculos"]}
    assert por[1]["estado"] == "no_evaluable" and por[1]["motivo"] == "region_rechazada"
    assert por[1]["valor_pct"] == 50.0 and por[1]["grado_provisional"] is None
    assert por[2]["estado"] == "no_evaluable" and por[2]["valor_pct"] is None
    assert por[3]["metrica_usada"] == "pct_grasa" and por[3]["grado_provisional"] == 2
    assert por[4]["relativo"]["mediana_resto"] == 20.0 and por[4]["relativo"]["diferencia_pp"] == -10.0


def test_claves_contrato(tmp_path):
    montar(tmp_path, [(1, "14.0", "")], [(1, "muslo", True, None)])
    out = m5.ejecutar(tmp_path)
    ej = json.loads((RAIZ / "contratos" / "grados.json").read_text())
    assert set(out) == set(ej)
    assert set(out["estandar"]) == set(ej["estandar"])
    assert set(out["musculos"][0]) == set(ej["musculos"][0])
    assert set(out["musculos"][0]["relativo"]) == set(ej["musculos"][0]["relativo"])
    assert set(out["sensibilidad"]) == set(ej["sensibilidad"])
    assert out["estandar"]["umbrales_pct"] == CORTES
    assert out["musculos"][0]["estado"] == "dudoso"
    assert out["sensibilidad"]["menos10"]["codigos"] == [1]
    assert json.loads((tmp_path / "grados.json").read_text()) == out


@pytest.mark.skipif(not INT_SMA.exists(), reason="no hay int_sma")
def test_caso_real(tmp_path, capsys):
    d = tmp_path / "int_sma"
    shutil.copytree(INT_SMA, d)
    out = m5.ejecutar(d)
    ms = out["musculos"]
    c = Counter(m["estado"] for m in ms)
    with capsys.disabled():
        print("\nestado_global:", out["estado_global"], out["motivos_global"])
        print("evaluables/dudosos/no_evaluables:", c["evaluable"], c["dudoso"], c["no_evaluable"])
        print("distribucion de grados:", dict(sorted(Counter(
            m["grado_provisional"] for m in ms if m["grado_provisional"] is not None).items())))
        print("sensibilidad:", out["sensibilidad"])
        print("siglas con grado>=2:", sorted(
            f"{m['sigla']}.{m['lado']}={m['grado_provisional']}" for m in ms
            if m["sigla"] and (m["grado_provisional"] or 0) >= 2))
    assert len(ms) == sum(1 for _ in open(d / "porcentajes.csv")) - 1
