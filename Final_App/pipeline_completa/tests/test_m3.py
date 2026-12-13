import json, os, sys
import numpy as np, nibabel as nib, pytest

RAIZ = "/home/pepe/Escritorio/01_Universidad/Hackthon"
sys.path.insert(0, os.path.join(RAIZ, "pipeline_completa"))
import m3_segmentacion as m3

COMP = os.path.join(RAIZ, "work", "comparacion", "musclemap")


def _stats(**por_codigo):
    return {int(k[1:]): v for k, v in por_codigo.items()}


def test_p3_region_un_solo_musculo_rechazada():
    ok, mal = m3.evaluar_regiones({7101: (5000, [1, 2, 3])})
    assert ok == [] and mal[0]["region"] == "muslo"


def test_p3_cortes_no_contiguos_no_cuenta():
    ok, mal = m3.evaluar_regiones({7101: (5000, [1, 2, 3]), 7102: (5000, [1, 3, 5])})
    assert ok == [] and [d["region"] for d in mal] == ["muslo"]


def test_p3_dos_musculos_contiguos_aceptada():
    ok, mal = m3.evaluar_regiones({7101: (5000, [1, 2, 3]), 7102: (300, [4, 5]), 8101: (50, [1, 2])})
    assert ok == ["muslo"] and [d["region"] for d in mal] == ["pierna"]


def test_p3_sobre_array_y_motivos():
    d = np.zeros((20, 20, 6), np.uint16)
    d[:, :, 1:4] = 7101           # 200 vox/corte cada uno tras 7102
    d[0:10, :, 1:4] = 7102
    d[:, :, 0] = 0
    d[19, 19, 5] = 8101             # un solo vóxel, un corte
    d[0, 0, 0] = 8161             # hueso: excluido
    st = m3.estadisticas(d)
    assert 8161 not in st and st[8101] == (1, [5])
    ok, mal = m3.evaluar_regiones(st)
    mus = {x["codigo"]: x for x in m3.construir_musculos(st, {}, mal)}
    assert ok == ["muslo"] and mus[7101]["valido"]
    assert mus[8101]["motivo"] == "region_rechazada"


def test_mapeo():
    nombres = m3.tabla_etiquetas()
    st = {7101: (500, [1, 2]), 8132: (500, [1, 2]), 8161: (500, [1, 2]), 7191: (500, [1, 2])}
    st = {c: v for c, v in st.items() if m3.es_musculo(c)}  # 8161 (tibia) es hueso: estadisticas() ya lo excluye
    m = {x["codigo"]: x for x in m3.construir_musculos(st, nombres, [])}
    assert (m[7101]["sigla"], m[7101]["lado"], m[7101]["region"], m[7101]["nombre"]) == ("VL", "izquierda", "muslo", "Vastus Lateralis")
    assert (m[8132]["sigla"], m[8132]["lado"], m[8132]["region"]) == ("SOL", "derecha", "pierna")
    assert 8161 not in m and m[7191]["sigla"] is None


def _preparar(tmp_path, serie, alias):
    t = tmp_path / "trabajo"; t.mkdir()
    os.symlink(os.path.join(RAIZ, "work", "nifti", serie, "t1.nii.gz"), t / "t1.nii.gz")
    (t / "meta.json").write_text(json.dumps({"alias": alias}))
    return str(t)


def test_tk2_muslo_dseg_existente(tmp_path):
    t = _preparar(tmp_path, "tk2__MR_TRAT1_TSE_muslo", "tk2_muslo")
    r = m3.ejecutar(t, os.path.join(COMP, "tk2_muslo", "tk2_muslo_dseg.nii.gz"))
    print("tk2_muslo aceptadas:", r["regiones_aceptadas"], "rechazadas:", r["regiones_rechazadas"])
    assert r["forma_igual"] and r["afin_igual"] and r["rejilla"] == "igual" and r["tiempo_segmentacion_s"] == 0.0
    d = nib.load(os.path.join(t, "dseg.nii.gz"))
    assert d.get_data_dtype() == np.uint16 and d.shape == nib.load(os.path.join(t, "t1.nii.gz")).shape
    assert os.path.exists(os.path.join(t, "overlay.png"))


@pytest.mark.lento
def test_sma_blocs_real(tmp_path):
    t = _preparar(tmp_path, "sma__MR_t1_tse_ax_2_blocs", "sma_blocs")
    r = m3.ejecutar(t)
    ref = np.asarray(nib.load(os.path.join(COMP, "sma_blocs", "sma_blocs_dseg.nii.gz")).dataobj).astype(np.uint16)
    nuevo = np.asarray(nib.load(os.path.join(t, "dseg.nii.gz")).dataobj)
    assert nuevo.shape == ref.shape
    print("sma_blocs tiempo_s:", r["tiempo_segmentacion_s"], "aceptadas:", r["regiones_aceptadas"],
          "rechazadas:", r["regiones_rechazadas"], "fraccion_igual:", float((nuevo == ref).mean()))
