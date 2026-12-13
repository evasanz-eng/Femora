import os
import sys
import time
import zipfile

import pytest
from PIL import Image

RAIZ_APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HACKTHON = os.path.dirname(RAIZ_APP)
sys.path.insert(0, RAIZ_APP)
import app  # noqa: E402
import exportar as exportacion  # noqa: E402

CASO = os.path.join(HACKTHON, "Dataset", "casos", "sma", "MR t1_tse_ax 2 blocs")
DSEG = os.path.join(HACKTHON, "work", "comparacion", "musclemap", "sma_blocs", "sma_blocs_dseg.nii.gz")
ALIAS = "test_sma"


@pytest.fixture
def aislado(monkeypatch, tmp_path):
    # resultados e historial van a tmp_path: no se toca femora_app/resultados ni historial.json reales.
    monkeypatch.setattr(app, "RESULTADOS", str(tmp_path / "resultados"))
    monkeypatch.setattr(app, "HISTORIAL", str(tmp_path / "historial.json"))
    return app.Api()


def esperar(api, timeout=120):
    fin = time.time() + timeout
    while api.estado()["en_curso"]:
        assert time.time() < fin, "timeout esperando al análisis"
        time.sleep(0.5)
    return api.estado()


def test_alias_invalido(aislado):
    assert "error" in aislado.analizar(CASO, "mal alias!", None)


def test_carpeta_inexistente(aislado):
    assert "error" in aislado.analizar("/no/existe", ALIAS, None)


def test_analizar_real(aislado):
    assert aislado.analizar(CASO, ALIAS, DSEG) == {"ok": True}
    est = esperar(aislado)
    assert est["codigo"] == 0, est["stderr"]
    assert len(est["pasos"]) == 8

    hist = aislado.historial()
    assert hist[0]["alias"] == ALIAS
    assert hist[0]["codigo"] == 0

    carga = aislado.cargar(est["salida"])
    assert "error" not in carga, carga
    assert carga["informe"]["estado_global"]
    assert carga["codigo"] == 0
    assert carga["overlay"].startswith("data:image/png;base64,")
    assert carga["figura"].startswith("data:image/png;base64,")
    assert "confianza" in carga["informe"]


def test_cargar_fuera_de_resultados(aislado):
    assert "error" in aislado.cargar("/etc")


def test_exportar(tmp_path):
    salida = tmp_path / "caso"
    salida.mkdir()
    (salida / "informe.json").write_text('{"alias": "sint"}', encoding="utf-8")
    (salida / "informe.md").write_text(
        "# Informe\n\n> aviso ≥ Σ\n\n## Figura\n\n![f](informe_visual.png)\n\n"
        "| a | b |\n|---|---|\n| **x** | — |\n\n- uno\n  - dos\n", encoding="utf-8")
    for nombre in ("informe_visual.png", "overlay.png"):
        Image.new("RGB", (40, 20)).save(salida / nombre)

    pdf, paquete = exportacion.exportar(str(salida), str(tmp_path))
    assert open(pdf, "rb").read(5) == b"%PDF-"
    with zipfile.ZipFile(paquete) as z:
        assert set(z.namelist()) == {"informe.md", "informe.json",
                                     "imagenes/informe_visual.png", "imagenes/overlay.png"}
        md = z.read("informe.md").decode("utf-8")
    assert "](imagenes/informe_visual.png)" in md and "](imagenes/overlay.png)" in md
    assert exportacion.exportar(str(salida), str(tmp_path))[0].endswith("sint_informe_2.pdf")


def test_segundo_analisis_mientras_corre(aislado):
    assert aislado.analizar(CASO, ALIAS, DSEG) == {"ok": True}
    assert "error" in aislado.analizar(CASO, "otro", DSEG)
    esperar(aislado)
