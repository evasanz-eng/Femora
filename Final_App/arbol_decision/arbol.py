#!/usr/bin/env python3
"""Árbol (lista) de decisión de patrones de RM muscular -> ranking SIN probabilidades.

Diseño según arbol_decision/AUDITORIA_OPUS.md. Las reglas viven en criterios.json
(datos, con fuente y cita literal); este módulo solo las evalúa.

Entrada : dict con meta / musculos / signos (ver validar_entrada).
Salida  : dict con ranking por niveles (empates compartidos), bloques auxiliares,
          avisos y descargo. Nunca produce porcentajes ni puntuaciones decimales.

Lógica de tres valores (Kleene): True / False / None (desconocido).
Un criterio es *evaluable* cuando su valor está determinado (no es None).
Un criterio no cumplido no suma nada; uno no evaluable no cuenta ni a favor ni en contra.

Desviaciones deliberadas respecto a la especificación de Opus (documentadas en README):
  1. Evaluable = valor determinado (Kleene), no "todos los datos presentes".
  2. Bloque extra `incompatibles_con_los_datos` y bloque B ampliado: el ranking (A) solo
     contiene candidatas con al menos un criterio P/D/S cumplido; así un paciente con
     todo normal no produce un "nivel 1" engañoso.
  3. Los `a_favor` de un criterio de tipo X (exclusión) puntúan como soporte (S).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRITERIOS_POR_DEFECTO = AQUI / "criterios.json"

MUSCULOS = ("TA", "PL", "LG", "MG", "SOL", "TP", "RF", "VM", "VI", "VL", "SM", "ST",
            "BF", "AM", "SART", "GRAC", "AL", "GMAX", "GMED", "FDL")
LADOS = ("derecha", "izquierda")
SECUENCIAS = ("T1_TSE", "T1_TIRM", "otra")
ORIGENES_GRADO = ("lectura_visual", "segmentacion")  # "irg" se rechaza
REGIONES = ("muslo", "pierna", "pelvis")

UMBRAL_AFECTADO = 2   # grado >= 2 -> afectado (mismo corte que EXP06)
UMBRAL_CONSERVADO = 1  # grado <= 1 -> conservado

DESCARGO = ("Ordenación cualitativa por concordancia con patrones publicados de RM muscular. "
            "Herramienta de apoyo; no sustituye la valoración clínica.")


class EntradaInvalida(ValueError):
    pass


# ---------------------------------------------------------------- carga de reglas
def cargar_criterios(ruta=CRITERIOS_POR_DEFECTO) -> dict:
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    ids = [c["id"] for c in datos["criterios"]]
    if len(ids) != len(set(ids)):
        raise ValueError("ids de criterio duplicados")
    return datos


def _expandir(nombres, datos):
    """Acepta ids de candidata o nombres de gen (expande a todos sus subtipos)."""
    por_gen = {}
    ids = set()
    for c in datos["candidatas"]:
        ids.add(c["id"])
        por_gen.setdefault(c["gen"], []).append(c["id"])
    out = []
    for n in nombres:
        if n in ids:
            out.append(n)
        elif n in por_gen:
            out.extend(por_gen[n])
        else:
            raise ValueError(f"candidata desconocida en criterio: {n}")
    return sorted(set(out))


# ---------------------------------------------------------------- validación
def _es_entero_0_4(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 4


def validar_entrada(entrada: dict, datos: dict) -> None:
    if not isinstance(entrada, dict):
        raise EntradaInvalida("la entrada debe ser un objeto JSON")
    meta = entrada.get("meta", {}) or {}
    if meta.get("origen_grados") == "irg":
        raise EntradaInvalida("origen_grados='irg' no admitido: no hay conversión IRG->grado 0-4 definida")
    if "origen_grados" in meta and meta["origen_grados"] not in ORIGENES_GRADO:
        raise EntradaInvalida(f"origen_grados desconocido: {meta['origen_grados']!r}")
    if "secuencia" in meta and meta["secuencia"] not in SECUENCIAS:
        raise EntradaInvalida(f"secuencia desconocida: {meta['secuencia']!r}")
    edad = meta.get("edad_anos")
    if edad is not None and (isinstance(edad, bool) or not isinstance(edad, (int, float)) or edad < 0):
        raise EntradaInvalida("edad_anos inválida")

    for sigla, lados in (entrada.get("musculos") or {}).items():
        if sigla not in MUSCULOS:
            raise EntradaInvalida(f"sigla de músculo desconocida: {sigla!r}")
        if not isinstance(lados, dict):
            raise EntradaInvalida(f"{sigla}: debe ser {{derecha, izquierda}}")
        for lado, g in lados.items():
            if lado not in LADOS:
                raise EntradaInvalida(f"{sigla}: lado desconocido {lado!r}")
            if g is not None and not _es_entero_0_4(g):
                raise EntradaInvalida(f"{sigla}.{lado}: grado inválido {g!r} (entero 0-4 o null)")

    validos = set(datos.get("signos_validos", []))
    for s, v in (entrada.get("signos") or {}).items():
        if s not in validos:
            raise EntradaInvalida(f"signo desconocido: {s!r}")
        if v is not None and not isinstance(v, bool):
            raise EntradaInvalida(f"signo {s}: debe ser true/false/null, no {v!r}")

    for reg, g in (entrada.get("regiones_grado") or {}).items():
        if reg not in REGIONES:
            raise EntradaInvalida(f"región desconocida: {reg!r}")
        if g is not None and not _es_entero_0_4(g):
            raise EntradaInvalida(f"región {reg}: grado inválido {g!r}")


# ---------------------------------------------------------------- evaluación
class _Contexto:
    def __init__(self, entrada):
        self.musc = entrada.get("musculos") or {}
        self.signos = entrada.get("signos") or {}
        self.reg = entrada.get("regiones_grado") or {}

    def grado(self, sigla):
        """Máximo de ambos lados; si uno es null se usa el otro; ambos null -> None."""
        lados = self.musc.get(sigla) or {}
        vals = [lados.get(l) for l in LADOS if lados.get(l) is not None]
        return max(vals) if vals else None


def _and(vals):
    if any(v is False for v in vals):
        return False
    if any(v is None for v in vals):
        return None
    return True


def _or(vals):
    if any(v is True for v in vals):
        return True
    if any(v is None for v in vals):
        return None
    return False


def evaluar(cond: dict, ctx: _Contexto):
    op = cond["op"]
    if op == "all":
        return _and([evaluar(a, ctx) for a in cond["args"]])
    if op == "any":
        return _or([evaluar(a, ctx) for a in cond["args"]])
    if op == "not":
        v = evaluar(cond["arg"], ctx)
        return None if v is None else (not v)
    if op == "afectado":
        g = ctx.grado(cond["m"])
        return None if g is None else g >= cond.get("min", UMBRAL_AFECTADO)
    if op == "conservado":
        g = ctx.grado(cond["m"])
        return None if g is None else g <= UMBRAL_CONSERVADO
    if op == "mayor":
        a, b = ctx.grado(cond["a"]), ctx.grado(cond["b"])
        return None if a is None or b is None else a >= b + 1
    if op == "mayor_igual_todos":
        a = ctx.grado(cond["a"])
        gs = [ctx.grado(b) for b in cond["bs"]]
        conocidos = [g for g in gs if g is not None]
        if a is None:
            return None
        if any(a < g for g in conocidos):
            return False          # un comparador conocido ya supera a "a"
        if len(conocidos) < len(gs):
            return None           # quedan huecos: no se puede afirmar
        return True
    if op == "signo":
        v = ctx.signos.get(cond["s"])
        return None if v is None else (v is True)
    if op == "region_mayor":
        a, b = ctx.reg.get(cond["mayor"]), ctx.reg.get(cond["menor"])
        return None if a is None or b is None else a > b
    raise ValueError(f"operador desconocido: {op}")


# ---------------------------------------------------------------- ranking
def _clave_vacia():
    return {"P": 0, "X": 0, "D": 0, "S": 0, "E": 0}


def _clave_orden(k):
    # menor = mejor: P desc, X asc, D desc, S desc, E desc
    return (-k["P"], k["X"], -k["D"], -k["S"], -k["E"])


def _valoracion(k):
    pd = k["P"] + k["D"]
    pds = pd + k["S"]
    if pd >= 1 and k["X"] == 0:
        return "compatible"
    if (pds >= 1 and k["X"] >= 1) or (pd == 0 and k["S"] >= 1 and k["X"] == 0):
        return "parcialmente compatible"
    if k["X"] >= 1 and pds == 0:
        return "incompatible"
    return "no evaluable"


def _avisos(entrada):
    meta = entrada.get("meta") or {}
    out = []
    if meta.get("secuencia") == "T1_TIRM":
        out.append("Secuencia T1_TIRM: contraste distinto del de las fuentes; interpretar con cautela.")
    edad = meta.get("edad_anos")
    if edad is not None and edad <= 3:
        out.append("Edad <= 3 años: estadio temprano; la ausencia de afectación no excluye ninguna enfermedad.")
    if meta.get("lector_ciego") is False:
        out.append("Lectura no ciega: riesgo de sesgo de confirmación.")
    return out


def clasificar(entrada: dict, datos: dict | None = None) -> dict:
    datos = datos or cargar_criterios()
    validar_entrada(entrada, datos)
    ctx = _Contexto(entrada)

    candidatas = {c["id"]: c for c in datos["candidatas"]}
    claves = {cid: _clave_vacia() for cid in candidatas}
    a_favor = {cid: [] for cid in candidatas}
    en_contra = {cid: [] for cid in candidatas}
    no_eval = {cid: [] for cid in candidatas}
    mencionada = {cid: False for cid in candidatas}

    for crit in sorted(datos["criterios"], key=lambda c: c["id"]):
        fav = _expandir(crit.get("a_favor", []), datos)
        con = _expandir(crit.get("en_contra", []), datos)
        for cid in fav + con:
            mencionada[cid] = True
        valor = evaluar(crit["condicion"], ctx)
        if valor is None:
            for cid in fav + con:
                no_eval[cid].append(crit["id"])
            continue
        tipo = crit["tipo"]
        for cid in fav + con:
            claves[cid]["E"] += 1
        if valor is True:
            for cid in fav:
                # los a_favor de un criterio de exclusión (X) puntúan como soporte
                claves[cid]["S" if tipo == "X" else tipo] += 1
                a_favor[cid].append(crit["id"])
            for cid in con:
                claves[cid]["X"] += 1
                en_contra[cid].append(crit["id"])

    # cada gen se queda con la mejor clave de sus subtipos
    por_gen = {}
    for cid, c in candidatas.items():
        por_gen.setdefault(c["gen"], []).append(cid)

    genes = []
    for gen in sorted(por_gen):
        sub = sorted(por_gen[gen], key=lambda s: (_clave_orden(claves[s]), s))
        mejor = sub[0]
        multi = len(sub) > 1
        genes.append({
            "enfermedad": gen,
            "subtipo": candidatas[mejor]["nombre"] if multi else None,
            "origen": candidatas[mejor]["origen"],
            "clave": claves[mejor],
            "a_favor": sorted(a_favor[mejor]),
            "en_contra": sorted(en_contra[mejor]),
            "no_evaluables": sorted(no_eval[mejor]),
            "sin_criterios": not any(mencionada[s] for s in sub),
        })

    bloque_c, bloque_a, bloque_b, bloque_inc = [], [], [], []
    for g in genes:
        k = g["clave"]
        g["valoracion"] = _valoracion(k)
        if g["sin_criterios"]:
            bloque_c.append(g)
        elif k["E"] < 2:
            bloque_b.append(g)
        elif k["P"] + k["D"] + k["S"] >= 1:
            bloque_a.append(g)
        elif k["X"] >= 1:
            bloque_inc.append(g)
        else:
            bloque_b.append(g)

    # niveles: claves idénticas comparten nivel
    bloque_a.sort(key=lambda g: (_clave_orden(g["clave"]), g["enfermedad"]))
    niveles = []
    for g in bloque_a:
        if niveles and _clave_orden(niveles[-1]["_k"]) == _clave_orden(g["clave"]):
            niveles[-1]["candidatos"].append(g)
        else:
            niveles.append({"nivel": len(niveles) + 1, "_k": g["clave"], "candidatos": [g]})
    ranking = [{"nivel": n["nivel"], "empate": len(n["candidatos"]) > 1,
                "candidatos": n["candidatos"]} for n in niveles]

    def nombres(lst):
        return sorted(g["enfermedad"] for g in lst)

    return {
        "id": entrada.get("id"),
        "conclusion": "ranking" if ranking else "no concluyente",
        "ranking": ranking,
        "incompatibles_con_los_datos": nombres(bloque_inc),
        "no_evaluables_con_estos_datos": nombres(bloque_b),
        "sin_criterios_suficientes": nombres(bloque_c),
        "avisos": _avisos(entrada),
        "descargo": DESCARGO,
    }


# ---------------------------------------------------------------- texto
def formatear_texto(res: dict) -> str:
    L = [f"Paciente {res.get('id') or '?'}"]
    if res["conclusion"] == "no concluyente":
        L.append("  Resultado: NO CONCLUYENTE con los datos aportados (ninguna enfermedad con rasgos concordantes evaluables).")
    for n in res["ranking"]:
        marca = "=" if n["empate"] else ""
        for g in n["candidatos"]:
            sub = f" [{g['subtipo']}]" if g.get("subtipo") else ""
            extra = " (distractor)" if g["origen"] == "distractor_tabla2" else ""
            L.append(f"  {n['nivel']}{marca}. {g['enfermedad']}{sub}{extra} - {g['valoracion']}; "
                     f"a favor: {', '.join(g['a_favor']) or '-'}; en contra: {', '.join(g['en_contra']) or '-'}")
    if res["incompatibles_con_los_datos"]:
        L.append("  Incompatibles con los datos: " + ", ".join(res["incompatibles_con_los_datos"]))
    if res["no_evaluables_con_estos_datos"]:
        L.append("  No evaluables con estos datos: " + ", ".join(res["no_evaluables_con_estos_datos"]))
    if res["sin_criterios_suficientes"]:
        L.append("  Sin criterios suficientes en las fuentes: " + ", ".join(res["sin_criterios_suficientes"]))
    for a in res["avisos"]:
        L.append("  Aviso: " + a)
    L.append("  " + res["descargo"])
    return "\n".join(L)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("uso: python arbol.py entrada.json [--json]", file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        entrada = json.load(f)
    res = clasificar(entrada)
    print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True) if "--json" in argv
          else formatear_texto(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
