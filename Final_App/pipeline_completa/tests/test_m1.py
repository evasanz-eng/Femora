import json
import re
import sys
import time
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

AQUI = Path(__file__).resolve().parents[1]  # pipeline_completa
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import m1_dicom  # noqa: E402

SMA = RAIZ / "Dataset/casos/sma/MR t1_tse_ax 2 blocs"
DMD = RAIZ / "Dataset/casos/dmd/MR AXIAL T1 TIRM CAMES"
REF = RAIZ / "work/nifti/sma__MR_t1_tse_ax_2_blocs/t1.nii.gz"
CONTRATO = json.loads((AQUI / "contratos/meta.json").read_text(encoding="utf-8"))


def _cadenas(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _cadenas(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _cadenas(v)
    elif isinstance(obj, str):
        yield obj


def test_sma_coincide_con_referencia(tmp_path):
    m1_dicom.ejecutar(str(tmp_path), str(SMA), "sma_blocs")
    nuevo = nib.load(tmp_path / "t1.nii.gz")
    ref = nib.load(REF)
    assert nuevo.shape == ref.shape
    assert np.allclose(nuevo.affine, ref.affine, atol=1e-3)


def test_meta_tiene_claves_del_contrato_y_sin_fechas_ni_uids(tmp_path):
    m1_dicom.ejecutar(str(tmp_path), str(SMA), "sma_blocs")
    en_disco = json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))
    assert set(en_disco) == set(CONTRATO)
    assert set(en_disco["cabecera"]) == set(CONTRATO["cabecera"])
    malas = [c for c in _cadenas(en_disco) if re.search(r"\b(19|20)\d{6}\b", c) or "1.2.840." in c]
    assert malas == []


def test_dos_series_en_una_carpeta_es_entrada_invalida(tmp_path):
    carpeta = tmp_path / "dos_series"
    carpeta.mkdir()
    for i, origen in enumerate((SMA, DMD)):
        for f in origen.glob("*.dcm"):
            (carpeta / f"{i}_{f.name}").symlink_to(f)
    with pytest.raises(m1_dicom.EntradaInvalida, match="n_series_detectadas=2"):
        m1_dicom.ejecutar(str(tmp_path / "salida"), str(carpeta), "dos_series")


def test_dmd_tirm_imprime_meta(tmp_path):
    inicio = time.time()
    meta = m1_dicom.ejecutar(str(tmp_path), str(DMD), "dmd_tirm_cames")
    print("\nTiempo dmd:", round(time.time() - inicio, 2), "s")
    print(json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True))
    assert (tmp_path / "t1.nii.gz").exists()
