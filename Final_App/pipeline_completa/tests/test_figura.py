"""Figura para el médico (informe_visual.png): series sintéticas ok / dudosa / sin_datos. No usa datos de pacientes."""
import json, os, sys
import numpy as np, nibabel as nib

RAIZ = "/home/pepe/Escritorio/01_Universidad/Hackthon"
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import m3_segmentacion as m3
import m8_informe

AVISO = "Herramienta de apoyo en investigación. No es un diagnóstico. Porcentajes semicuantitativos en T1, no fracción grasa Dixon."


def _musculo(cod, estado, valor, grado, sigla, region):
    return {"codigo": cod, "estado": estado, "grado_provisional": grado, "lado": "izquierda", "region": region,
            "motivo": None if estado == "evaluable" else ("valor a menos de un 10 % relativo de un corte" if estado == "dudoso" else "pocos_voxeles"),
            "sigla": sigla, "valor_pct": valor, "metrica_usada": "pct_grasa_erosion"}


def _trabajo(tmp_path, caso):
    t = tmp_path / caso
    t.mkdir()
    rng = np.random.default_rng(0)
    vol = rng.uniform(50, 100, (64, 64, 6)).astype(np.float32)
    dseg = np.zeros((64, 64, 6), np.uint16)
    if caso != "sin_datos":
        dseg[8:28, 10:50, 1:5] = 7101   # VL
        dseg[34:54, 10:50, 1:5] = 7111  # VI
    nib.save(nib.Nifti1Image(vol, np.eye(4)), t / "t1.nii.gz")
    nib.save(nib.Nifti1Image(dseg, np.eye(4)), t / "dseg.nii.gz")
    umb = json.load(open(os.path.join(RAIZ, "pipeline_completa", "umbrales.json")))
    if caso == "sin_datos":
        ms, estado, motivos, qc = [], "dudoso (sin datos suficientes)", ["serie_qc.estado = sin_datos"], "sin_datos"
    elif caso == "dudosa":
        ms = [_musculo(7101, "dudoso", 16.0, 2, "VL", "muslo"), _musculo(7111, "dudoso", 0.5, 0, "VI", "muslo")]
        estado, motivos, qc = "dudoso", ["serie_qc.estado = dudosa"], "dudosa"
    else:
        ms = [_musculo(7101, "evaluable", 40.0, 3, "VL", "muslo"), _musculo(7111, "dudoso", 5.2, 1, "VI", "muslo")]
        estado, motivos, qc = "ok", ["dudosos: 1 de 2 (50 %)"], "fiable"
    (t / "grados.json").write_text(json.dumps({"estado_global": estado, "motivos_global": motivos, "musculos": ms,
                                               "estandar": {"id": umb["id"], "cita": umb["cita"], "umbrales_pct": umb["cortes_pct"]}}))
    (t / "serie_qc.json").write_text(json.dumps({"estado": qc, "motivos": motivos}))
    (t / "triaje.json").write_text(json.dumps({"secuencia": "T1_TSE", "grasa_suprimida": False}))
    (t / "meta.json").write_text(json.dumps({"alias": caso}))
    (t / "musculos_validos.json").write_text(json.dumps({"musculos": [
        {"codigo": 7101, "nombre": "Vastus Lateralis"}, {"codigo": 7111, "nombre": "Vastus Intermedius"}]}))
    return str(t)


def test_serie_ok(tmp_path):
    t = _trabajo(tmp_path, "ok")
    r = m3.figura_medica(t)
    assert os.path.getsize(r["ruta"]) > 10_000 and r["estado"] == "ok"
    assert AVISO in r["textos"] and "Estado: ok" in r["textos"]
    assert any("G3" in s and "40" in s for s in r["textos"])            # etiqueta con % y grado
    assert any("†" in s for s in r["textos"])                            # el dudoso va marcado
    ms = {m["codigo"]: m for m in r["musculos"]}
    assert ms[7101]["valor_pct"] == 40.0 and ms[7101]["grado"] == 3 and not ms[7101]["dudoso"]
    assert ms[7111]["dudoso"]
    assert os.path.isfile(os.path.join(t, "informe_visual.json"))


def test_serie_dudosa_todo_marcado(tmp_path):
    r = m3.figura_medica(_trabajo(tmp_path, "dudosa"))
    assert r["estado"] == "dudoso" and all(m["dudoso"] for m in r["musculos"])
    assert AVISO in r["textos"]
    assert not any("ranking" in s.lower() and "candidat" in s.lower() for s in r["textos"])


def test_sin_datos_no_inventa_musculos(tmp_path):
    r = m3.figura_medica(_trabajo(tmp_path, "sin_datos"))
    assert r["estado"] == "sin datos" and r["musculos"] == [] and r["cortes"] == {}
    assert "Sin datos suficientes para medir por músculo" in r["textos"]
    assert AVISO in r["textos"]
    assert not any(s.startswith("G") and "%" in s and "·" in s and "grasa" not in s for s in r["textos"])


def test_informe_incrusta_la_figura(tmp_path):
    t = _trabajo(tmp_path, "ok")
    m3.figura_medica(t)
    for n in ("porcentajes.csv",):
        open(os.path.join(t, n), "w").write("codigo_musclemap\n")
    m8_informe.ejecutar(t)
    assert "![Figura de informe" in open(os.path.join(t, "informe.md"), encoding="utf-8").read()
    assert json.load(open(os.path.join(t, "informe.json")))["figura"] == "informe_visual.png"
