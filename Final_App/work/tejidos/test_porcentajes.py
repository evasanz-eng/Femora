"""Pruebas de tejidos.py y porcentajes_tejido.py (sin dependencias nuevas, asserts planos).

Uso:  ~/miniconda3/envs/muscledecode/bin/python -I test_porcentajes.py
Sale con código 0 si todas pasan y 1 si alguna falla.
"""
import sys, os, csv, re, subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, "/home/pepe/Escritorio/01_Universidad/Hackthon/work/comparacion")
import numpy as np, nibabel as nib
import tejidos as tj
from musclemap_utils import mascara_musculo

R = "/home/pepe/Escritorio/01_Universidad/Hackthon/work"
CSV = os.path.join(AQUI, "porcentajes_tejido_por_musculo.csv")
SCRATCH = "/tmp/claude-1000/-home-pepe-Escritorio-01-Universidad-Hackthon/b79bd074-d511-41ed-a16d-037091ae9898/scratchpad"
SERIES = {"tk2_muslo": "tk2__MR_TRAT1_TSE_muslo", "tk2_tibia": "tk2__MR_TRAT1_TSE_tibia",
          "lmna_448-2": "lmna__MR_t1_tse_TRA_448-2", "sma_blocs": "sma__MR_t1_tse_ax_2_blocs"}
COLUMNAS = ["paciente", "serie", "region", "lado", "codigo_musclemap", "musculo", "n_vox", "volumen_mm3", "n_cortes",
            "pct_musculo", "pct_intermedio", "pct_grasa", "n_vox_erosion", "pct_musculo_erosion", "pct_intermedio_erosion",
            "pct_grasa_erosion", "ref_musculo", "ref_grasa", "umbral_a", "umbral_b", "rejilla", "qc"]


def bloque_sintetico():
    """Bloque 'músculo' de intensidad 0,25 con exactamente el 10 % de los vóxeles a 0,9 (grasa)."""
    v = np.full((20, 20, 10), 0.25, dtype=np.float32)
    plano = v.reshape(-1)
    plano[::10] = 0.9  # 4000 vóxeles -> 400 a 0,9 = 10 % exacto
    assert np.isclose((v == np.float32(0.9)).mean(), 0.10)
    return v, np.ones(v.shape, dtype=bool)


def porcentajes_sintetico(fa=1.0, fb=1.0):
    v, mask = bloque_sintetico()
    ua, ub = tj.umbrales(0.25, 0.9)
    clases = tj.clasifica(v, ua * fa, ub * fb)
    return tj.porcentajes(clases, mask)


def test_a_clasifica_y_porcentajes():
    p = porcentajes_sintetico()
    assert abs(p["pct_grasa"] - 10) <= 0.5, p
    assert abs(p["pct_musculo"] + p["pct_intermedio"] + p["pct_grasa"] - 100) <= 0.05, p
    assert p["n_vox"] == 4000, p


def test_b_estabilidad_umbral_10_por_ciento():
    base = porcentajes_sintetico()["pct_grasa"]
    for fa in (0.9, 1.0, 1.1):
        for fb in (0.9, 1.0, 1.1):
            cambio = abs(porcentajes_sintetico(fa, fb)["pct_grasa"] - base)
            assert cambio < 5, (fa, fb, cambio)


def test_c_referencias_separables():
    assert tj.referencias_separables(0.25, 0.25) is False
    assert tj.referencias_separables(0.25, 0.29) is False   # ref_grasa <= ref_musculo + 0,05
    assert tj.referencias_separables(0.25, 0.31) is True
    assert tj.referencias_separables(0.25, 0.9) is True
    assert tj.referencias_separables(float("nan"), 0.9) is False  # sin valor no es separable


def test_d_erosion_en_plano():
    m = np.zeros((9, 9, 5), dtype=bool)
    m[2:7, 2:7, 2] = True  # cuadrado 5x5 en un único corte
    e = tj.erosiona_en_plano(m)
    assert e.sum() == 9, e.sum()
    assert e[3:6, 3:6, 2].all(), "debe quedar el núcleo 3x3"
    assert not e[2, :, 2].any() and not e[:, 2, 2].any(), "el borde debe desaparecer"
    assert not e[:, :, [0, 1, 3, 4]].any(), "los cortes vacíos no deben tener nada"
    vacio = tj.erosiona_en_plano(np.zeros((9, 9, 5), dtype=bool))
    assert vacio.sum() == 0


def leer_csv():
    with open(CSV, newline="", encoding="utf-8") as fh:
        rd = list(csv.reader(fh))
    cab, filas = rd[0], rd[1:]
    assert all(len(r) == len(cab) for r in filas), "fila con número de columnas incorrecto"
    return cab, [dict(zip(cab, r)) for r in filas]


def test_e_csv_real_formato_y_coherencia():
    cab, filas = leer_csv()
    assert cab == COLUMNAS, cab
    for r in filas:
        for k, v in r.items():
            assert not re.search(r"\b(nan|none)\b", v, re.I), (k, v)
        assert re.fullmatch(r"[a-z0-9_-]+", r["paciente"]) and r["paciente"] in {"col6", "dmd", "lama2", "lmna", "ryr1", "sma", "tk2", "tpm3", "ttn"}, r["paciente"]
        assert re.fullmatch(r"[A-Za-z0-9_-]+", r["serie"]), r["serie"]
        assert int(r["n_vox"]) >= int(r["n_vox_erosion"]), (r["serie"], r["codigo_musclemap"])
    con_pct = 0
    for r in filas:
        for suf in ("", "_erosion"):
            vals = [r["pct_musculo" + suf], r["pct_intermedio" + suf], r["pct_grasa" + suf]]
            if all(vals):
                con_pct += 1
                assert abs(sum(float(x) for x in vals) - 100) <= 0.05, (r["serie"], r["codigo_musclemap"], suf, vals)
            else:
                assert not any(vals), (r["serie"], r["codigo_musclemap"], suf, vals)
    assert con_pct > 0, "ninguna fila con porcentajes: prueba vacía"


def test_f_geometria_y_conteo_de_vox():
    _, filas = leer_csv()
    for alias, carpeta in SERIES.items():
        im = nib.load(f"{R}/nifti/{carpeta}/t1.nii.gz")
        dm = nib.load(f"{R}/comparacion/musclemap/{alias}/{alias}_dseg.nii.gz")
        assert im.shape == dm.shape, (alias, im.shape, dm.shape)
        assert np.allclose(im.affine, dm.affine), alias
        d = np.asarray(dm.dataobj).astype(np.int32)
        n_musculo = int(mascara_musculo(d).sum())
        suma = sum(int(r["n_vox"]) for r in filas if r["serie"] == alias)
        assert suma == n_musculo, (alias, suma, n_musculo)


def test_g_reproducible_y_igual_al_csv():
    os.makedirs(SCRATCH, exist_ok=True)
    rutas = [os.path.join(SCRATCH, f"prueba_run{i}.csv") for i in (1, 2)]
    for ruta in rutas:
        sal = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "porcentajes_tejido.py"), "--salida", ruta],
                             capture_output=True, text=True)
        assert sal.returncode == 0, sal.stderr[-2000:]
    a, b = (open(r, "rb").read() for r in rutas)
    assert a == b, "dos ejecuciones dan CSV distintos"
    assert a == open(CSV, "rb").read(), "el CSV regenerado no coincide con el de work/tejidos/"


if __name__ == "__main__":
    pruebas = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    fallos = 0
    for p in pruebas:
        try:
            p()
            print(f"PASS {p.__name__}")
        except Exception as e:
            fallos += 1
            print(f"FAIL {p.__name__}: {type(e).__name__}: {e}")
    print(f"{len(pruebas) - fallos}/{len(pruebas)} pruebas aprobadas")
    sys.exit(1 if fallos else 0)
