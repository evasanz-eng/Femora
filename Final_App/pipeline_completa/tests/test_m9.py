"""Pruebas de la CLI M9 ejecutándola como subproceso."""
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]  # pipeline_completa
RAIZ = AQUI.parent
CLI = AQUI / "m9_cli.py"

SMA = RAIZ / "Dataset/casos/sma/MR t1_tse_ax 2 blocs"
DMD = RAIZ / "Dataset/casos/dmd/MR AXIAL T1 TIRM CAMES"
DSEG_SMA = RAIZ / "work/comparacion/musclemap/sma_blocs/sma_blocs_dseg.nii.gz"
DSEG_DMD = RAIZ / "work/comparacion/musclemap/dmd__MR_AXIAL_T1_TIRM_CAMES/dmd__MR_AXIAL_T1_TIRM_CAMES_dseg.nii.gz"


def _cli(*args):
    return subprocess.run(
        [sys.executable, "-I", str(CLI), *args],
        cwd=RAIZ, capture_output=True, text=True, timeout=1800,
    )


def test_sma_blocs_ok_o_dudoso(tmp_path):
    salida = tmp_path / "sma_blocs"
    r = _cli(str(SMA), "--alias", "sma_blocs", "--salida", str(salida), "--dseg", str(DSEG_SMA))
    print(r.stdout)
    print(f"codigo_sma_blocs={r.returncode}")
    assert r.returncode in (0, 10), r.stderr
    for nombre in ("informe.md", "informe.json", "porcentajes.csv"):
        assert (salida / nombre).exists(), nombre


def test_dmd_tirm_dudoso(tmp_path):
    salida = tmp_path / "dmd_tirm_cames"
    r = _cli(str(DMD), "--alias", "dmd_tirm_cames", "--salida", str(salida), "--dseg", str(DSEG_DMD))
    print(r.stdout)
    print(f"codigo_dmd_tirm_cames={r.returncode}")
    assert r.returncode in (10, 20), r.stderr
    informe = salida / "informe.md"
    assert informe.exists()
    assert "dudoso" in informe.read_text(encoding="utf-8")


def test_alias_invalido_codigo_2(tmp_path):
    r = _cli(str(SMA), "--alias", "a b", "--salida", str(tmp_path / "x"))
    assert r.returncode == 2, r.stderr


def test_dos_series_codigo_2_y_informe(tmp_path):
    carpeta = tmp_path / "dos_series"
    carpeta.mkdir()
    for origen, prefijo in ((SMA, "a"), (DMD, "b")):
        for dcm in sorted(origen.glob("*.dcm")):
            os.symlink(dcm, carpeta / f"{prefijo}_{dcm.name}")
    salida = tmp_path / "salida"
    r = _cli(str(carpeta), "--alias", "dos", "--salida", str(salida))
    assert r.returncode == 2, r.stderr
    assert (salida / "informe.md").exists()
