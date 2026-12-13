"""M6: grados.json + musculos_validos.json + triaje.json + meta.json -> entrada_arbol.json (ver ARQUITECTURA.md)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "arbol_decision"))
import arbol  # noqa: E402

ENTRAN = ("evaluable", "dudoso")


def _leer(trabajo, nombre):
    with open(Path(trabajo) / nombre, encoding="utf-8") as f:
        return json.load(f)


def _tabla(filas, campo):
    """{sigla: {derecha: g|None, izquierda: g|None}} con los dos lados siempre presentes."""
    t = {}
    for m in filas:
        t.setdefault(m["sigla"], dict.fromkeys(arbol.LADOS))[m["lado"]] = m[campo]
    return t


def _validar(entrada, criterios, donde):
    try:
        arbol.validar_entrada(entrada, criterios)
    except arbol.EntradaInvalida as e:
        raise arbol.EntradaInvalida(f"entrada_arbol ({donde}): {e}") from e


def ejecutar(trabajo):
    g = _leer(trabajo, "grados.json")
    validos = _leer(trabajo, "musculos_validos.json")
    triaje = _leer(trabajo, "triaje.json")
    criterios = arbol.cargar_criterios()

    entran, dudosos, excluidos = [], [], []
    for m in g["musculos"]:
        if not m.get("sigla"):
            continue  # músculo sin sigla del árbol: no se lista
        nombre = f"{m['sigla']}.{m['lado']}" if m.get("lado") else m["sigla"]
        if m.get("lado") is None:
            excluidos.append({"musculo": nombre, "motivo": "lado_desconocido"})
        elif m["estado"] in ENTRAN and m.get("grado_provisional") is not None:
            entran.append(m)
            if m["estado"] == "dudoso":
                dudosos.append(nombre)
        else:
            excluidos.append({"musculo": nombre, "motivo": m.get("motivo") or m["estado"]})

    entrada = {
        "id": _leer(trabajo, "meta.json")["alias"],
        "meta": {"origen_grados": "segmentacion", "secuencia": triaje["secuencia"]},
        "musculos": _tabla(entran, "grado_provisional"),
        "signos": dict.fromkeys(criterios["signos_validos"]),  # P5: no medibles, siempre null
        "regiones_cubiertas": [r for r in validos["regiones_aceptadas"] if r in arbol.REGIONES],
        # regiones_grado no se rellena: no hay regla para derivarlo de los grados por músculo.
        "dudosos": sorted(dudosos),
        "excluidos": sorted(excluidos, key=lambda e: e["musculo"]),
        "variantes": {"menos10": _tabla(entran, "grado_menos10"), "mas10": _tabla(entran, "grado_mas10")},
    }

    _validar(entrada, criterios, "base")
    for v, tabla in entrada["variantes"].items():
        _validar({"meta": entrada["meta"], "musculos": tabla}, criterios, f"variante {v}")

    with open(Path(trabajo) / "entrada_arbol.json", "w", encoding="utf-8") as f:
        json.dump(entrada, f, ensure_ascii=False, indent=2, sort_keys=True)
    return entrada
