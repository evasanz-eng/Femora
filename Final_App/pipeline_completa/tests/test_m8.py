import csv, json, os, sys
import pytest
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
sys.path.insert(0, os.path.join(RAIZ, "work", "tejidos"))
import m8_informe as m8
from porcentajes_tejido import COLUMNAS

CONTRATO = os.path.join(RAIZ, "pipeline_completa", "contratos")
UMB = json.load(open(os.path.join(RAIZ, "pipeline_completa", "umbrales.json"), encoding="utf-8"))
CITA = UMB["cita"]
AVISO = ("Herramienta de apoyo en investigación. No es un diagnóstico. Los porcentajes son semicuantitativos (T1), "
         "no una fracción grasa Dixon. El tercer grupo es una mezcla músculo–grasa, no agua. Los grados siguen el "
         "estándar " + CITA + " y no están calibrados con datos propios. La segmentación no está validada en niños.")
CLAVES_CONTRATO = set(json.load(open(os.path.join(CONTRATO, "informe.json"), encoding="utf-8")))


def ej(nombre):
    return json.load(open(os.path.join(CONTRATO, nombre), encoding="utf-8"))


def fila(codigo, lado, musculo, region, pct, ero):
    base = {c: "" for c in COLUMNAS}
    base.update({"paciente": "sma", "serie": "sma_blocs", "region": region, "lado": lado,
                 "codigo_musclemap": str(codigo), "musculo": musculo, "n_vox": "5230", "volumen_mm3": "1000.0",
                 "n_cortes": "9", "ref_musculo": "0.268", "ref_grasa": "0.667", "umbral_a": "0.4000",
                 "umbral_b": "0.6000", "rejilla": "igual", "qc": "ok", "n_vox_erosion": "4100"})
    base.update(pct)
    base.update(ero)
    return base


def filas_csv():
    return [
        fila(7101, "L", "Vastus Lateralis", "muslo",
             {"pct_musculo": "70.10", "pct_intermedio": "25.30", "pct_grasa": "4.60"},
             {"pct_musculo_erosion": "80.00", "pct_intermedio_erosion": "15.40", "pct_grasa_erosion": "4.60"}),
        fila(7102, "R", "Vastus Lateralis", "muslo",
             {"pct_musculo": "60.00", "pct_intermedio": "28.00", "pct_grasa": "12.00"},
             {"pct_musculo_erosion": "", "pct_intermedio_erosion": "", "pct_grasa_erosion": ""}),
    ]


def musculo(codigo, sigla, lado, grado, estado="evaluable", motivo=None, valor=4.6):
    return {"codigo": codigo, "sigla": sigla, "lado": lado, "region": "muslo", "valor_pct": valor,
            "metrica_usada": "pct_grasa_erosion", "estado": estado, "motivo": motivo,
            "grado_provisional": grado, "sin_calibrar": True, "grado_menos10": grado, "grado_mas10": grado,
            "relativo": {"mediana_resto": 4.1, "diferencia_pp": 0.5}}


def grados_ok(estado="ok", motivos=(), musculos=None):
    return {"estandar": {"id": "Perry2023_MMS", "cita": CITA, "umbrales_pct": [5.0, 15.0, 30.0, 60.0]},
            "metrica": "pct_grasa_erosion (si no hay, pct_grasa)", "estado_global": estado,
            "motivos_global": list(motivos),
            "musculos": musculos if musculos is not None else [
                musculo(7101, "VL", "izquierda", 1), musculo(7102, "VL", "derecha", 2, valor=12.0)],
            "sensibilidad": {"menos10": {"n_cambian": 0, "codigos": []}, "mas10": {"n_cambian": 0, "codigos": []}}}


def ranking_ok(motivos=(), ranking=None, conclusion="ranking", explicacion=()):
    cand = {"enfermedad": "COL6", "subtipo": None, "origen": "tabla2", "clave": {"P": 1, "X": 0, "D": 0, "S": 1, "E": 2},
            "a_favor": ["C04"], "en_contra": [], "no_evaluables": ["C09"], "sin_criterios": False,
            "valoracion": "compatible"}
    res = {"id": "sma_blocs", "conclusion": conclusion,
           "ranking": ([{"nivel": 1, "empate": False, "candidatos": [cand]}] if ranking is None else ranking),
           "incompatibles_con_los_datos": [], "no_evaluables_con_estos_datos": ["DMD"],
           "sin_criterios_suficientes": ["TPM3"], "avisos": [], "descargo": "Herramienta de apoyo; no sustituye la valoración clínica."}
    return {"resultado": res, "estado_global": "ok", "motivos_global": list(motivos),
            "explicacion": list(explicacion), "reglas_inaplicables_por_signos": ["C01"],
            "fuentes_por_regla": {"C04": ["T2", "TC"], "C01": ["T2", "TC"]},
            "fuente_por_candidata": {"COL6": "T2", "DMD": "TC", "TPM3": "sin criterios"},
            "sensibilidad_ranking": {"menos10": {"nivel1": ["COL6"], "igual_que_base": True},
                                     "mas10": {"nivel1": ["COL6"], "igual_que_base": True}}}


def escribe(tmp, quitar=(), grados=None, ranking=None, triaje=None):
    tmp = str(tmp)
    os.makedirs(tmp, exist_ok=True)
    docs = {"meta.json": ej("meta.json"), "triaje.json": triaje or ej("triaje.json"),
            "musculos_validos.json": ej("musculos_validos.json"), "serie_qc.json": ej("serie_qc.json"),
            "grados.json": grados or grados_ok(), "ranking.json": ranking or ranking_ok()}
    for nombre, v in docs.items():
        if nombre not in quitar:
            with open(os.path.join(tmp, nombre), "w", encoding="utf-8") as f:
                json.dump(v, f, ensure_ascii=False)
    if "porcentajes.csv" not in quitar:
        with open(os.path.join(tmp, "porcentajes.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS)
            w.writeheader()
            w.writerows(filas_csv())
    return tmp


def leer_md(t):
    return open(os.path.join(t, "informe.md"), encoding="utf-8").read()


def leer_json(t):
    return json.load(open(os.path.join(t, "informe.json"), encoding="utf-8"))


def seccion(md, inicio, fin):
    return md[md.index(inicio):md.index(fin)]


def test_1_caso_ok(tmp_path):
    t = escribe(tmp_path / "ok")
    m8.ejecutar(t)
    md = leer_md(t)
    assert "# Informe MuscleDecode — sma_blocs" in md
    assert AVISO in md                                   # aviso literal con la cita del estándar
    assert CITA in md
    assert "probable" not in md.lower()
    assert md.lower().count("diagnóstico") == md.count("No es un diagnóstico") == 1
    assert "> **Estado" not in md                        # ok: sin recuadro
    assert leer_json(t)["avisos_obligatorios"] == [AVISO]


def test_2_caso_dudoso_recuadro_antes_del_aviso(tmp_path):
    motivos = ["Separación de referencias cercana al corte de 0,15"]
    t = escribe(tmp_path / "dudoso",
                grados=grados_ok("dudoso", motivos, musculos=[
                    musculo(7101, "VL", "izquierda", 1),
                    musculo(7102, "VL", "derecha", 2, estado="dudoso", motivo="a menos de un 10 % de un umbral", valor=12.0)]),
                ranking=ranking_ok(motivos=["Ranking con reserva por músculos dudosos"]),
                triaje=dict(ej("triaje.json"), motivos=["Cabecera e histograma no coinciden"]))
    m8.ejecutar(t)
    md = leer_md(t)
    assert "> **Estado: dudoso**" in md
    assert md.index("> **Estado: dudoso**") < md.index("Herramienta de apoyo en investigación.")
    recuadro = seccion(md, "> **Estado: dudoso**", "## Aviso obligatorio")
    for mot in motivos + ["Ranking con reserva por músculos dudosos", "Cabecera e histograma no coinciden"]:
        assert f"> - {mot}" in recuadro
    assert "**Vastus Lateralis**" in md and "dudoso †" in md   # el dudoso va marcado y explicado
    assert "a menos de un 10 % de un umbral" in md


def test_3_sin_datos_suficientes_no_muestra_ranking(tmp_path):
    t = escribe(tmp_path / "sindatos",
                grados=grados_ok("dudoso (sin datos suficientes)", ["No hay músculos evaluables ni dudosos."], musculos=[]))
    m8.ejecutar(t)
    md = leer_md(t)
    ranking = seccion(md, "## Ranking", "## Reglas no aplicables")
    assert "### Nivel" not in ranking
    assert "COL6" not in ranking
    assert "No hay músculos evaluables" in ranking
    assert "- No hay músculos evaluables ni dudosos." in ranking
    assert "> **Estado: dudoso (sin datos suficientes)**" in md


def test_4_faltan_grados_y_ranking_no_falla(tmp_path):
    t = escribe(tmp_path / "faltan", quitar=("grados.json", "ranking.json"))
    res = m8.ejecutar(t)
    md = leer_md(t)
    inf = leer_json(t)
    assert res["estado_global"] != "ok"
    assert inf["estado_global"] != "ok"
    assert any("grados.json" in m for m in inf["motivos_global"])
    assert any("ranking.json" in m for m in inf["motivos_global"])
    assert "Falta grados.json" in md and "Falta ranking.json" in md
    assert "No hay ranking: falta ranking.json." in md
    assert inf["grados"] == [] and inf["ranking"] == {}


def test_5_informe_de_error_escribe_ambos(tmp_path):
    t = str(tmp_path / "error")
    os.makedirs(t)
    json.dump(ej("meta.json"), open(os.path.join(t, "meta.json"), "w", encoding="utf-8"))
    error = "RuntimeError: fallo de prueba (código 7) en m3"
    m8.informe_de_error(t, "sma_blocs", error)
    md = leer_md(t)
    inf = leer_json(t)
    assert inf["estado_global"] == "dudoso (error)"
    assert error in inf["motivos_global"][0]
    assert error in md
    assert "> **Estado: dudoso (error)**" in md
    assert AVISO in md
    assert "No se genera ranking" in md


def test_6_dos_ejecuciones_identicas(tmp_path):
    t = escribe(tmp_path / "det")
    m8.ejecutar(t)
    a = (open(os.path.join(t, "informe.json"), "rb").read(), open(os.path.join(t, "informe.md"), "rb").read())
    m8.ejecutar(t)
    b = (open(os.path.join(t, "informe.json"), "rb").read(), open(os.path.join(t, "informe.md"), "rb").read())
    assert a == b


def test_7_claves_de_informe_json_son_las_del_contrato(tmp_path):
    t = escribe(tmp_path / "claves")
    m8.ejecutar(t)
    assert set(leer_json(t)) == CLAVES_CONTRATO
