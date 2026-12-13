"""Pruebas de sistema de la pipeline (PROMPT §7, pruebas 3, 4, 5, 6, 8 y 9).

La prueba 7 (árbol) está en test_m7.py y no se repite aquí.

Las pruebas ejecutan la CLI m9_cli.py por subproceso. Las salidas van a directorios temporales.
Salvo la prueba 5, usan --dseg con la segmentación de MuscleMap ya existente en work/comparacion/musclemap.
MuscleMap es determinista en CPU (fracción 1,0, AUDITORIA_fase0_M1-M4), así que reutilizarla no cambia el resultado.
La prueba 5 ejecuta MuscleMap real sobre una imagen volteada y se marca `lento`.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest
from matplotlib import image as mpimg

AQUI = Path(__file__).resolve().parents[1]  # pipeline_completa
RAIZ = AQUI.parent
CLI = AQUI / "m9_cli.py"
DATASET = RAIZ / "Dataset/casos"
MUSCLEMAP = RAIZ / "work/comparacion/musclemap"

# alias -> carpeta DICOM relativa a Dataset/casos (una serie por carpeta)
DICOM = {
    "sma_blocs": "sma/MR t1_tse_ax 2 blocs",
    "dmd__MR_AXIAL_T1_TIRM_CAMES": "dmd/MR AXIAL T1 TIRM CAMES",
    "dmd__MR_AXIAL_T1_TIRM_PEUS": "dmd/MR AXIAL T1 TIRM PEUS",
    "col6__MR_t1_tse_ax_2_blocs-4": "col6/MR t1_tse_ax 2 blocs-4",
    "lama2__MR_TRAT1_TSE": "lama2/MR TRAT1 TSE",
    "ryr1__MR_t1_tse_TRA_448-2": "ryr1/MR t1_tse_TRA_448-2",
    "ryr1__MR_t1_tse_TRA_448": "ryr1/MR t1_tse_TRA_448",
    "ttn__MR_t1_tse_ax_2_blocs": "ttn/MR t1_tse_ax 2 blocs",
    "lmna__MR_t1_tse_TRA_448-4": "lmna/MR t1_tse_TRA_448-4",
}

# Series poco fiables conocidas (P2): salen con código 10 o 20 y motivo, nunca error.
POCO_FIABLES = [
    "col6__MR_t1_tse_ax_2_blocs-4",
    "dmd__MR_AXIAL_T1_TIRM_CAMES",
    "dmd__MR_AXIAL_T1_TIRM_PEUS",
    "lama2__MR_TRAT1_TSE",
    "ryr1__MR_t1_tse_TRA_448-2",
    "ttn__MR_t1_tse_ax_2_blocs",
]

PATRONES_PRIVACIDAD = {
    "fecha AAAAMMDD": r"\b(19|20)\d{6}\b",
    "fecha AAAA-MM-DD": r"\d{4}-\d{2}-\d{2}",
    "UID DICOM": r"1\.2\.840\.",
    "PatientName": r"PatientName",
    "PatientID": r"PatientID",
    "StudyDate": r"StudyDate",
    "etiqueta 0010": r"0010[|,]",
}


def dseg_de(alias):
    return MUSCLEMAP / alias / f"{alias}_dseg.nii.gz"


def _cli(*args):
    return subprocess.run(
        [sys.executable, "-I", str(CLI), *args],
        cwd=RAIZ, capture_output=True, text=True, timeout=1800,
    )


def _ejecutar(alias, salida, con_dseg=True):
    args = [str(DATASET / DICOM[alias]), "--alias", alias, "--salida", str(salida)]
    if con_dseg:
        args += ["--dseg", str(dseg_de(alias))]
    return _cli(*args)


def _leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


class Corridas:
    """Ejecuta cada serie una sola vez por sesión (con --dseg) y guarda el resultado."""

    def __init__(self, base):
        self.base = base
        self.cache = {}

    def __call__(self, alias):
        if alias not in self.cache:
            salida = self.base / alias
            self.cache[alias] = (_ejecutar(alias, salida), salida)
        return self.cache[alias]


@pytest.fixture(scope="session")
def corridas(tmp_path_factory):
    return Corridas(tmp_path_factory.mktemp("corridas"))


# ----------------------------------------------------------------- prueba 3
def test_p3_geometria_sma_blocs(corridas):
    r, salida = corridas("sma_blocs")
    assert r.returncode in (0, 10), r.stderr
    t1 = nib.load(salida / "t1.nii.gz")
    dseg = nib.load(salida / "dseg.nii.gz")
    print(f"forma t1={t1.shape} dseg={dseg.shape}")
    assert t1.shape == dseg.shape
    assert np.allclose(t1.affine, dseg.affine, atol=1e-3)
    assert (salida / "overlay.png").exists()


# ----------------------------------------------------------------- prueba 4
@pytest.mark.parametrize("alias", POCO_FIABLES)
def test_p4_poco_fiable_informe_con_motivo(corridas, alias):
    r, salida = corridas(alias)
    print(f"{alias}: codigo={r.returncode}")
    assert r.returncode in (10, 20), r.stderr
    informe = (salida / "informe.md").read_text(encoding="utf-8")
    assert "> **Estado:" in informe, "falta el recuadro de estado"
    assert re.search(r"^> - .+", informe, re.M), "el recuadro no tiene motivo"


def test_p4_ryr1_448_sin_datos_lista_lo_que_falta(corridas):
    r, salida = corridas("ryr1__MR_t1_tse_TRA_448")
    print(f"ryr1__MR_t1_tse_TRA_448: codigo={r.returncode}")
    assert r.returncode == 20, r.stderr
    informe = (salida / "informe.md").read_text(encoding="utf-8")
    recuadro = [l for l in informe.splitlines() if l.startswith("> ")]
    print("\n".join(recuadro))
    assert "> **Estado:" in informe
    assert any("músculo" in l or "etiquet" in l for l in recuadro), "el recuadro no dice qué falta"


# ----------------------------------------------------------------- prueba 5
def _lado_izquierda(musculos_validos):
    return [m["codigo"] for m in musculos_validos["musculos"] if m["lado"] == "izquierda"]


def _codigos(carpeta):
    return [m["codigo"] for m in _leer_json(carpeta / "musculos_validos.json")["musculos"]]


def _centroide_x(dseg_ruta, codigos):
    d = np.asarray(nib.load(dseg_ruta).dataobj)
    xs = np.nonzero(np.isin(d, codigos))[0]
    return (float(xs.mean()) if xs.size else None), int(xs.size), d.shape[0]


@pytest.mark.lento
def test_p5_lado_depende_de_la_imagen_o_del_codigo(corridas, tmp_path):
    # Original: resultado de la CLI con la segmentación existente.
    r, original = corridas("sma_blocs")
    assert r.returncode in (0, 10), r.stderr

    # Versión volteada: solo t1 se voltea (eje x, mismo afín). El dseg no se toca.
    # MuscleMap real vuelve a segmentar y M2..M8 se ejecutan a mano con ejecutar().
    if str(AQUI) not in sys.path:
        sys.path.insert(0, str(AQUI))
    import m2_triaje, m3_segmentacion, m4_porcentajes, m5_grados
    import m6_entrada_arbol, m7_ranking, m8_informe

    volteada = tmp_path / "sma_blocs_volteada"
    volteada.mkdir()
    shutil.copy(original / "meta.json", volteada / "meta.json")
    img = nib.load(original / "t1.nii.gz")
    datos = np.ascontiguousarray(np.asarray(img.dataobj)[::-1, :, :])
    nib.save(nib.Nifti1Image(datos, img.affine), volteada / "t1.nii.gz")

    m2_triaje.ejecutar(str(volteada))
    m3_segmentacion.ejecutar(str(volteada))  # sin dseg_existente: MuscleMap real
    m4_porcentajes.ejecutar(str(volteada))
    m5_grados.ejecutar(str(volteada))
    m6_entrada_arbol.ejecutar(str(volteada))
    m7_ranking.ejecutar(str(volteada))
    m8_informe.ejecutar(str(volteada), dseg_reutilizado=False)

    cod_izq = _lado_izquierda(_leer_json(original / "musculos_validos.json"))
    cod_der = [c for c in _codigos(original) if c not in cod_izq]
    cod_todos = cod_izq + cod_der
    n_x = nib.load(original / "t1.nii.gz").shape[0]

    def fila(etiqueta, codigos):
        cx_o = _centroide_x(original / "dseg.nii.gz", codigos)
        cx_v = _centroide_x(volteada / "dseg.nii.gz", codigos)
        print(f"{etiqueta:<28} original x={cx_o[0]:.1f} ({cx_o[1]} vox)   "
              f"volteada x={cx_v[0]:.1f} ({cx_v[1]} vox)   "
              f"espejo esperado={n_x - 1 - cx_o[0]:.1f}")
        return cx_o, cx_v

    print(f"\nN (eje x) = {n_x}; N/2 = {n_x / 2:.1f}")
    cx_izq_o, cx_izq_v = fila("codigos ..1 (izquierda)", cod_izq)
    fila("codigos ..2 (derecha)", cod_der)
    fila("todos los musculos", cod_todos)
    fila("VL 7101", [7101])

    # pct_grasa_erosion de VL izquierda en ambos CSV (solo informativo)
    def pct(ruta):
        import csv
        with open(ruta, encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                if fila["codigo_musclemap"] == "7101":
                    return fila["lado"], fila["pct_grasa_erosion"]
        return None
    print(f"VL 7101 en porcentajes.csv: original={pct(original / 'porcentajes.csv')} "
          f"volteada={pct(volteada / 'porcentajes.csv')}")

    assert cod_izq, "no hay musculos con lado izquierda en la serie original"
    assert cx_izq_o[0] is not None and cx_izq_v[0] is not None
    for informe in (original / "informe.md", volteada / "informe.md"):
        texto = informe.read_text(encoding="utf-8")
        assert "no afirma lateralidad" in texto, f"{informe} no dice que no se afirma lateralidad"


# ----------------------------------------------------------------- prueba 6
@pytest.mark.parametrize("alias", ["sma_blocs", "lmna__MR_t1_tse_TRA_448-4"])
def test_p6_sensibilidad_campos(corridas, alias):
    r, salida = corridas(alias)
    assert r.returncode in (0, 10, 20), r.stderr
    grados = _leer_json(salida / "grados.json")
    ranking = _leer_json(salida / "ranking.json")
    for k in ("menos10", "mas10"):
        n = grados["sensibilidad"][k]["n_cambian"]
        cods = grados["sensibilidad"][k]["codigos"]
        print(f"{alias} {k}: n_cambian={n} codigos={cods}")
        assert "n_cambian" in grados["sensibilidad"][k] and "codigos" in grados["sensibilidad"][k]
    for m in grados["musculos"]:
        assert "grado_menos10" in m and "grado_mas10" in m
    sr = ranking["sensibilidad_ranking"]
    for k in ("menos10", "mas10"):
        print(f"{alias} ranking {k}: nivel1={sr[k]['nivel1']} igual_que_base={sr[k]['igual_que_base']}")
        assert isinstance(sr[k]["nivel1"], list)
        assert isinstance(sr[k]["igual_que_base"], bool)


# ----------------------------------------------------------------- prueba 8
def _comparar_salidas(a, b):
    ficheros_a = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
    ficheros_b = sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file())
    assert ficheros_a == ficheros_b
    for rel in ficheros_a:
        pa, pb = a / rel, b / rel
        if rel.name.endswith(".nii.gz"):
            ia, ib = nib.load(pa), nib.load(pb)
            assert np.array_equal(np.asarray(ia.dataobj), np.asarray(ib.dataobj)), f"{rel}: array distinto"
            assert np.allclose(ia.affine, ib.affine), f"{rel}: afin distinto"
        elif rel.suffix == ".png":
            assert np.array_equal(mpimg.imread(pa), mpimg.imread(pb)), f"{rel}: pixeles distintos"
        else:
            assert pa.read_bytes() == pb.read_bytes(), f"{rel}: bytes distintos"
    return ficheros_a


def test_p8_reproducibilidad_sma_blocs(tmp_path):
    a, b = tmp_path / "ejecucion_a", tmp_path / "ejecucion_b"
    ra = _ejecutar("sma_blocs", a)
    rb = _ejecutar("sma_blocs", b)
    assert ra.returncode in (0, 10), ra.stderr
    assert rb.returncode == ra.returncode, (ra.returncode, rb.returncode)
    ficheros = _comparar_salidas(a, b)
    print("ficheros comparados:", [str(f) for f in ficheros])


# ----------------------------------------------------------------- prueba 9
def _textos(carpeta):
    for p in sorted(carpeta.rglob("*")):
        if p.is_file() and p.suffix in (".json", ".csv", ".md", ".txt"):
            yield p


def test_p9_privacidad_y_lenguaje(corridas):
    series = list(POCO_FIABLES) + ["sma_blocs", "lmna__MR_t1_tse_TRA_448-4", "ryr1__MR_t1_tse_TRA_448"]
    salidas = []
    for alias in series:
        r, salida = corridas(alias)
        assert r.returncode in (0, 10, 20), f"{alias}: {r.stderr}"
        salidas.append(salida)
    ejemplos = AQUI / "ejemplos"
    if ejemplos.exists():
        salidas.append(ejemplos)

    hallazgos = []
    for carpeta in salidas:
        for p in _textos(carpeta):
            texto = p.read_text(encoding="utf-8", errors="replace")
            for nombre, patron in PATRONES_PRIVACIDAD.items():
                for m in re.finditer(patron, texto):
                    hallazgos.append(f"{p}: {nombre}: {m.group(0)!r}")
    print(f"{len(salidas)} carpetas, hallazgos: {hallazgos[:20]}")
    assert not hallazgos, "\n".join(hallazgos[:50])

    for alias in series:
        informe = (corridas.cache[alias][1] / "informe.md").read_text(encoding="utf-8")
        assert "probable" not in informe.lower(), f"{alias}: aparece 'probable'"
        resto = informe.replace("No es un diagnóstico", "")
        assert "diagnóstico" not in resto.lower(), f"{alias}: aparece 'diagnóstico' fuera de la frase permitida"
