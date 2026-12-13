import os, sys, json, csv, shutil
import numpy as np, nibabel as nib, pytest
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import m4_porcentajes as m4
from porcentajes_tejido import COLUMNAS

W = f"{RAIZ}/work"
PREVIO = {"sma__MR_t1_tse_ax_2_blocs": "sma_blocs", "tk2__MR_TRAT1_TSE_muslo": "tk2_muslo",
          "lmna__MR_t1_tse_TRA_448-2": "lmna_448-2", "tk2__MR_TRAT1_TSE_tibia": "tk2_tibia"}
TRIAJE_OK = {"estado_previo": "fiable", "secuencia": "T1_TSE", "grasa_suprimida": False, "grasa_suprimida_por": [],
             "anillo_menos_interior": 0.31, "motivos": []}
MV = {"forma_igual": True, "afin_igual": True, "rejilla": "igual", "regiones_aceptadas": [], "regiones_rechazadas": [], "musculos": []}
CLAVES_QC = set(json.load(open(f"{RAIZ}/pipeline_completa/contratos/serie_qc.json")))


def prepara(tmp, t1, dseg, alias, triaje=TRIAJE_OK, mv=MV):
    tmp.mkdir(parents=True, exist_ok=True)
    for n, o in (("t1.nii.gz", t1), ("dseg.nii.gz", dseg)):
        if isinstance(o, str): shutil.copy(o, tmp / n)
        else: nib.save(o, str(tmp / n))
    for n, o in (("triaje.json", triaje), ("musculos_validos.json", mv), ("meta.json", {"alias": alias})):
        json.dump(o, open(tmp / n, "w"))
    return str(tmp)


def serie_real(tmp, carpeta, **kw):
    alias = PREVIO.get(carpeta, carpeta)
    return prepara(tmp, f"{W}/nifti/{carpeta}/t1.nii.gz", f"{W}/comparacion/musclemap/{alias}/{alias}_dseg.nii.gz", alias, **kw)


def filas(t):
    return list(csv.DictReader(open(os.path.join(t, "porcentajes.csv"), encoding="utf-8")))


def test_sintetico(tmp_path):
    v = np.zeros((64, 64, 6), np.float32)          # fondo
    yy, xx = np.mgrid[:64, :64]
    cuerpo = (xx - 32) ** 2 + (yy - 32) ** 2 < 28 ** 2
    v[cuerpo] = 900                                     # grasa subcutánea brillante
    mus = np.zeros(v.shape, bool); mus[20:44, 20:44, :] = True
    v[mus] = 300                                        # músculo oscuro
    rng = np.random.default_rng(0)
    idx = np.flatnonzero(mus.ravel()); gr = rng.choice(idx, int(0.1 * idx.size), replace=False)
    v.ravel()[gr] = 900                                 # 10 % grasa conocida
    d = np.zeros(v.shape, np.int16); d[mus] = 7101
    aff = np.diag([1.0, 1.0, 5.0, 1])
    t = prepara(tmp_path, nib.Nifti1Image(v, aff), nib.Nifti1Image(d, aff), "sint")
    m4.ejecutar(t)
    r = filas(t)[0]
    assert abs(float(r["pct_grasa"]) - 10) <= 0.5
    assert abs(sum(float(r[k]) for k in ("pct_musculo", "pct_intermedio", "pct_grasa")) - 100) <= 0.05


@pytest.mark.parametrize("carpeta", ["sma__MR_t1_tse_ax_2_blocs", "tk2__MR_TRAT1_TSE_muslo"])
def test_regresion(tmp_path, carpeta):
    t = serie_real(tmp_path, carpeta)
    m4.ejecutar(t)
    alias = PREVIO[carpeta]
    ref = {r["codigo_musclemap"]: r for r in csv.DictReader(open(f"{W}/tejidos/porcentajes_tejido_por_musculo.csv"))
           if r["serie"] == alias}
    mias = {r["codigo_musclemap"]: r for r in filas(t)}
    assert mias.keys() == ref.keys() and len(ref) > 0
    for c, r in ref.items():
        for k in COLUMNAS:
            if k.startswith(("pct_", "ref_")):
                assert mias[c][k] == r[k], (alias, c, k, mias[c][k], r[k])


def test_estado_serie():
    f_, e = m4.estado_serie, TRIAJE_OK
    assert f_(0.27, 0.67, 41, 41, e)[0] == "fiable"
    est, mot, sep = f_(0.5, 0.64, 20, 20, e)
    assert est == "dudosa" and sep == 0.14 and "separación grasa−músculo 0.14 < 0.15" in mot
    est, mot, _ = f_(0.27, 0.67, 4, 4, e)
    assert est == "dudosa" and "solo 4 músculos evaluables (< 6)" in mot
    tr = {**e, "estado_previo": "dudosa", "grasa_suprimida": True, "grasa_suprimida_por": ["cabecera"], "motivos": ["IR"]}
    est, mot, _ = f_(0.27, 0.67, 41, 41, tr)
    assert est == "dudosa" and "triaje: grasa suprimida (cabecera)" in mot and "triaje: IR" in mot
    assert f_(0.3, 0.32, 10, 0, e)[0] == "sin_datos"
    assert f_(None, None, 0, 0, e)[0] == "sin_datos"


def test_ryr1_sin_datos(tmp_path):
    t = serie_real(tmp_path, "ryr1__MR_t1_tse_TRA_448")
    qc = m4.ejecutar(t)
    print("ryr1", qc, len(filas(t)))
    assert qc["estado"] == "sin_datos"
    assert all(r["pct_grasa"] == "" for r in filas(t))


def test_dmd_dudosa(tmp_path):
    tr = {**TRIAJE_OK, "estado_previo": "dudosa", "secuencia": "T1_TIRM", "grasa_suprimida": True,
          "grasa_suprimida_por": ["cabecera"], "motivos": ["TIRM en la descripción"]}
    t = serie_real(tmp_path, "dmd__MR_AXIAL_T1_TIRM_CAMES", triaje=tr)
    qc = m4.ejecutar(t)
    print("dmd", qc, len(filas(t)))
    assert qc["estado"] != "fiable"
    for r in filas(t):
        if "referencias_no_separables" in r["qc"]:
            assert r["pct_grasa"] == ""


def test_contrato_y_region_rechazada(tmp_path):
    mv = {**MV, "regiones_rechazadas": [{"region": "pierna", "motivo": "x"}]}
    t = serie_real(tmp_path, "tk2__MR_TRAT1_TSE_muslo", mv=mv)
    qc = m4.ejecutar(t)
    assert set(qc) == CLAVES_QC
    assert set(json.load(open(f"{t}/serie_qc.json"))) == CLAVES_QC
    assert open(f"{t}/porcentajes.csv", encoding="utf-8").readline().strip().split(",") == COLUMNAS
    rs = filas(t)
    assert [int(r["codigo_musclemap"]) for r in rs] == sorted(int(r["codigo_musclemap"]) for r in rs)
    pierna = [r for r in rs if r["region"] == "pierna"]
    assert all("region_rechazada" in r["qc"] for r in pierna)
    print("tk2_muslo", qc, len(rs), "pierna:", len(pierna))
