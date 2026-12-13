import json
import os
import sys

import nibabel as nib
import numpy as np
import pytest

RAIZ = "/home/pepe/Escritorio/01_Universidad/Hackthon"
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import m2_triaje as m2  # noqa: E402

NIFTI = os.path.join(RAIZ, "work", "nifti")
CONTRATO = os.path.join(RAIZ, "pipeline_completa", "contratos", "triaje.json")
SIN_SUPRESION = ["sma__MR_t1_tse_ax_2_blocs", "lmna__MR_t1_tse_TRA_448-2", "tk2__MR_TRAT1_TSE_muslo"]
TIRM = ["dmd__MR_AXIAL_T1_TIRM_CAMES", "dmd__MR_AXIAL_T1_TIRM_PEUS"]


def cilindro(ring, centro, z=4, n=100):
    """Cilindro de radio 40 vóxeles: anillo (r >= 30) con valor ring, centro con valor centro."""
    yy, xx = np.mgrid[:n, :n]
    r = np.hypot(xx - n / 2, yy - n / 2)
    capa = np.where(r >= 30, ring, centro) * (r < 40)
    return np.repeat(capa[:, :, None], z, axis=2).astype(np.float32)


def triaje_serie(serie, tmp_path):
    """Triaje de work/nifti/<serie> con un meta.json mínimo (solo descripcion_serie; el resto null)."""
    carpeta = tmp_path / serie
    carpeta.mkdir()
    origen = os.path.join(NIFTI, serie, "t1.nii.gz")
    os.symlink(origen, carpeta / "t1.nii.gz")
    img = nib.load(origen)
    meta = {"alias": serie, "n_series_detectadas": 1, "forma": list(img.shape),
            "voxel_mm": [float(z) for z in img.header.get_zooms()[:3]],
            "orientacion": None, "conversor": None,
            "cabecera": {"descripcion_serie": serie.split("__", 1)[1], "scanning_sequence": None,
                         "sequence_variant": None, "scan_options": None, "tiempo_inversion_ms": None,
                         "tr_ms": None, "te_ms": None}}
    (carpeta / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return m2.ejecutar(str(carpeta))


def test_sintetico_anillo_brillante_es_fiable():
    r = m2.clasifica(cilindro(1.0, 0.2), {"descripcion_serie": "t1_tse_ax", "scanning_sequence": "SE"}, [1.0, 1.0, 5.0])
    assert r["anillo_menos_interior"] > 0.05
    assert r["estado_previo"] == "fiable"
    assert not r["grasa_suprimida"]
    assert r["secuencia"] == "T1_TSE"


def test_sintetico_anillo_oscuro_es_grasa_suprimida_por_histograma():
    r = m2.clasifica(cilindro(0.2, 1.0), None, [1.0, 1.0, 5.0])
    assert r["anillo_menos_interior"] < 0.05
    assert r["grasa_suprimida"]
    assert r["grasa_suprimida_por"] == ["histograma"]
    assert r["secuencia"] == "T1_TIRM"
    assert r["estado_previo"] == "dudosa"


def test_cabecera_tirm_discrepa_del_histograma():
    r = m2.clasifica(cilindro(1.0, 0.2), {"descripcion_serie": "MR_AXIAL_T1_TIRM"}, [1.0, 1.0, 5.0])
    assert r["grasa_suprimida_por"] == ["cabecera"]
    assert any("pero el histograma no" in m for m in r["motivos"])


def test_menos_de_tres_cortes_sin_datos():
    r = m2.clasifica(cilindro(1.0, 0.2, z=2), {"descripcion_serie": "T1_TSE"}, [1.0, 1.0, 5.0])
    assert r["estado_previo"] == "sin_datos"


@pytest.mark.parametrize("serie", SIN_SUPRESION)
def test_real_sin_supresion(serie, tmp_path):
    r = triaje_serie(serie, tmp_path)
    print(serie, r["anillo_menos_interior"], r["grasa_suprimida"], r["grasa_suprimida_por"], r["secuencia"])
    assert not r["grasa_suprimida"]


@pytest.mark.parametrize("serie", TIRM)
def test_real_tirm_grasa_suprimida_por_cabecera(serie, tmp_path):
    r = triaje_serie(serie, tmp_path)
    print(serie, r["anillo_menos_interior"], r["grasa_suprimida"], r["grasa_suprimida_por"], r["secuencia"])
    assert r["grasa_suprimida"]
    assert "cabecera" in r["grasa_suprimida_por"]


def test_tabla_anillo_20_series_sin_assert(tmp_path):
    for serie in sorted(os.listdir(NIFTI)):
        if not os.path.isdir(os.path.join(NIFTI, serie)):
            continue
        r = triaje_serie(serie, tmp_path)
        print(f"{serie:34s} anillo={r['anillo_menos_interior']} histograma={r['anillo_menos_interior'] is not None and r['anillo_menos_interior'] < 0.05}")


def test_claves_coinciden_con_contrato(tmp_path):
    nib.save(nib.Nifti1Image(cilindro(1.0, 0.2), np.eye(4)), str(tmp_path / "t1.nii.gz"))
    (tmp_path / "meta.json").write_text(json.dumps({"voxel_mm": [1.0, 1.0, 5.0], "cabecera": None}), encoding="utf-8")
    res = m2.ejecutar(str(tmp_path))
    with open(tmp_path / "triaje.json", encoding="utf-8") as f:
        escrito = json.load(f)
    with open(CONTRATO, encoding="utf-8") as f:
        contrato = json.load(f)
    assert set(escrito) == set(contrato) == set(res)
