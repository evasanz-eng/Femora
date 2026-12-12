"""M7: entrada_arbol.json + grados.json -> ranking.json (arbol.clasificar como biblioteca)."""
import json, os, re, sys

from rutas import RAIZ
sys.path.insert(0, os.path.join(RAIZ, "arbol_decision"))
import arbol  # noqa: E402


def _leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _tiene_signo(cond):
    if cond.get("op") == "signo":
        return True
    return any(_tiene_signo(a) for a in cond.get("args", []) + ([cond["arg"]] if "arg" in cond else []))


def reglas_inaplicables_por_signos(datos):
    return sorted(c["id"] for c in datos["criterios"] if _tiene_signo(c["condicion"]))


def fuentes_por_regla(datos):
    return {c["id"]: sorted({x["fuente"] for x in c["citas"]}) for c in datos["criterios"]}


def fuente_por_candidata(datos):
    """'sin criterios' si ningun criterio la tiene en a_favor; 'T2' si la Tabla 2 tiene una fila en negrita con el gen; si no 'TC'."""
    with open(os.path.join(RAIZ, datos["fuentes"]["T2"]), encoding="utf-8") as f:
        t2 = f.read()
    con_regla = set()
    for c in datos["criterios"]:
        con_regla.update(arbol._expandir(c.get("a_favor", []), datos))
    por_gen = {}
    for c in datos["candidatas"]:
        por_gen.setdefault(c["gen"], []).append(c["id"])
    fila = {"SMA": "SMN1"}  # la Tabla 2 nombra la fila de SMA por su gen
    return {g: ("sin criterios" if not con_regla & set(ids) else "T2" if re.search(r"\*\*" + re.escape(fila.get(g, g)) + r"\*\*", t2) else "TC")
            for g, ids in sorted(por_gen.items())}


def factores_conclusion(res, datos):
    """Datos del árbol que necesita la confianza en la conclusión (no cambia la clasificación).

    Por enfermedad del ranking: criterios que la mencionan, evaluados (E), bloqueados por signos nulos y
    cuántas enfermedades comparten cada regla a favor (una regla compartida vale menos).
    """
    gen_de = {c["id"]: c["gen"] for c in datos["candidatas"]}
    con_signo = set(reglas_inaplicables_por_signos(datos))
    genes_por_regla = {c["id"]: len({gen_de[x] for x in arbol._expandir(c.get("a_favor", []), datos)})
                       for c in datos["criterios"]}
    out = {}
    for n in res["ranking"]:
        for g in n["candidatos"]:
            e, nev = g["clave"]["E"], g["no_evaluables"]
            out[g["enfermedad"]] = {
                "criterios_que_la_mencionan": e + len(nev),
                "criterios_evaluados": e,
                "bloqueados_por_signos": len(set(nev) & con_signo),
                "genes_por_regla_a_favor": {r: genes_por_regla[r] for r in g["a_favor"]}}
    return {"n_criterios": len(datos["criterios"]), "signos_nulos": list(datos["signos_validos"]), "por_enfermedad": out}


def nivel1(resultado):
    return sorted(g["enfermedad"] for g in resultado["ranking"][0]["candidatos"]) if resultado["ranking"] else []


def explicar(entrada, resultado, datos):
    ctx = arbol._Contexto(entrada)
    con_grado = [m for m in arbol.MUSCULOS if ctx.grado(m) is not None]
    faltan = [m for m in arbol.MUSCULOS if m not in con_grado]
    if resultado["conclusion"] == "no concluyente":
        sin_eval = sum(arbol.evaluar(c["condicion"], ctx) is None for c in datos["criterios"])
        sin_reg = [r for r in arbol.REGIONES if r not in (entrada.get("regiones_cubiertas") or [])]
        return [
            f"No concluyente: {len(con_grado)} de {len(arbol.MUSCULOS)} músculos del árbol tienen grado"
            f" ({sum(ctx.grado(m) >= arbol.UMBRAL_AFECTADO for m in con_grado)} afectados, grado ≥ {arbol.UMBRAL_AFECTADO}).",
            "Faltan: " + (", ".join(faltan) or "ninguno") + ".",
            "Los 5 signos (" + ", ".join(datos["signos_validos"]) + ") son null por diseño (P5): no se miden en esta versión.",
            "Regiones no cubiertas: " + (", ".join(sin_reg) or "ninguna") + ".",
            f"Criterios sin evaluar: {sin_eval} de {len(datos['criterios'])}.",
        ]
    desc = {c["id"]: c["descripcion"] for c in datos["criterios"]}
    out = []
    for g in resultado["ranking"][0]["candidatos"]:
        f = lambda ids: "; ".join(f"{i} ({desc[i]})" for i in ids) or "ninguno"
        out.append(f"{g['enfermedad']}: concordancia con el patrón publicado. A favor: {f(g['a_favor'])}. En contra: {f(g['en_contra'])}.")
    return out


def ejecutar(trabajo):
    entrada = _leer(os.path.join(trabajo, "entrada_arbol.json"))
    grados = _leer(os.path.join(trabajo, "grados.json"))
    datos = arbol.cargar_criterios()
    res = arbol.clasificar(entrada, datos)
    base = nivel1(res)
    sens = {}
    for k in ("menos10", "mas10"):
        v = dict(entrada, musculos=(entrada.get("variantes") or {}).get(k, entrada.get("musculos")))
        n = nivel1(arbol.clasificar(v, datos))
        sens[k] = {"nivel1": n, "igual_que_base": n == base}
    motivos = list(grados.get("motivos_global", []))
    if res["conclusion"] == "no concluyente":
        motivos.append("Resultado del árbol no concluyente con los datos disponibles.")
    out = {"resultado": res, "estado_global": grados["estado_global"], "motivos_global": motivos,
           "explicacion": explicar(entrada, res, datos),
           "reglas_inaplicables_por_signos": reglas_inaplicables_por_signos(datos),
           "fuentes_por_regla": fuentes_por_regla(datos),
           "fuente_por_candidata": fuente_por_candidata(datos),
           "sensibilidad_ranking": sens,
           "factores_conclusion": factores_conclusion(res, datos)}
    with open(os.path.join(trabajo, "ranking.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    return out


if __name__ == "__main__":
    ejecutar(sys.argv[1])
