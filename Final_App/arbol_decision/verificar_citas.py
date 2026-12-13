#!/usr/bin/env python3
"""Comprueba criterios.json: citas literales, ids, tipos, siglas y signos.

Imprime OK o la lista de fallos. Sale con codigo 1 si hay algun fallo.
Rutas: criterios.json esta junto a este script; las fuentes son relativas a la
raiz Hackthon (padre de la carpeta arbol_decision).
"""
import json
import sys
from pathlib import Path

ESTE_DIR = Path(__file__).resolve().parent
RAIZ = ESTE_DIR.parent
CRITERIOS = ESTE_DIR / "criterios.json"

SIGLAS = {"TA", "PL", "LG", "MG", "SOL", "TP", "RF", "VM", "VI", "VL", "SM", "ST",
          "BF", "AM", "SART", "GRAC", "AL", "GMAX", "GMED", "FDL"}
TIPOS = {"P", "D", "S", "X"}
CANDIDATAS_ESPERADAS = {
    "COL6_clasico", "COL6_temprano", "DMD", "LAMA2", "LMNA_EDMD", "LMNA_LCMD",
    "RYR1_tipico", "RYR1_atipico", "SMA", "TK2", "TPM3", "TTN",
    "SEPN1", "DNM2", "TPM2", "GAA",
}
ORIGENES = {"nucleo", "distractor_tabla2"}


def check_cond(c, ctx, fallos, signos):
    if not isinstance(c, dict):
        fallos.append(f"{ctx}: condicion no es objeto")
        return
    op = c.get("op")

    def sigla(clave):
        v = c.get(clave)
        if v not in SIGLAS:
            fallos.append(f"{ctx}: sigla invalida {v!r} en '{clave}' (op {op})")

    if op in ("afectado", "conservado"):
        sigla("m")
        if "min" in c and (not isinstance(c["min"], int) or isinstance(c["min"], bool)):
            fallos.append(f"{ctx}: 'min' no entero en op {op}")
    elif op == "mayor":
        sigla("a")
        sigla("b")
    elif op == "mayor_igual_todos":
        sigla("a")
        bs = c.get("bs")
        if not isinstance(bs, list) or not bs:
            fallos.append(f"{ctx}: 'bs' vacio o no lista")
        else:
            for b in bs:
                if b not in SIGLAS:
                    fallos.append(f"{ctx}: sigla invalida {b!r} en 'bs'")
    elif op == "signo":
        s = c.get("s")
        if s not in signos:
            fallos.append(f"{ctx}: signo invalido {s!r}")
    elif op == "region_mayor":
        for k in ("mayor", "menor"):
            if not isinstance(c.get(k), str):
                fallos.append(f"{ctx}: '{k}' no es texto en region_mayor")
    elif op in ("all", "any"):
        args = c.get("args")
        if not isinstance(args, list) or not args:
            fallos.append(f"{ctx}: '{op}' sin args")
        else:
            for a in args:
                check_cond(a, ctx, fallos, signos)
    elif op == "not":
        check_cond(c.get("arg"), ctx, fallos, signos)
    else:
        fallos.append(f"{ctx}: op desconocido {op!r}")


def main():
    fallos = []
    try:
        datos = json.loads(CRITERIOS.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"FALLO: no se puede leer criterios.json: {e}")
        return 1

    # Fuentes: cargar texto completo una vez.
    textos = {}
    for clave, ruta_rel in datos.get("fuentes", {}).items():
        ruta = RAIZ / ruta_rel
        if not ruta.is_file():
            fallos.append(f"fuente {clave}: no existe {ruta}")
            continue
        textos[clave] = ruta.read_text(encoding="utf-8")
    if not datos.get("fuentes"):
        fallos.append("no hay 'fuentes'")

    # Candidatas.
    candidatas = datos.get("candidatas", [])
    ids_cand = []
    for cand in candidatas:
        cid = cand.get("id")
        ids_cand.append(cid)
        if cand.get("origen") not in ORIGENES:
            fallos.append(f"candidata {cid}: origen invalido {cand.get('origen')!r}")
    if len(ids_cand) != len(set(ids_cand)):
        fallos.append("candidatas: ids duplicados")
    if set(ids_cand) != CANDIDATAS_ESPERADAS:
        fallos.append(f"candidatas: conjunto distinto del esperado. "
                      f"Faltan {sorted(CANDIDATAS_ESPERADAS - set(ids_cand))}, "
                      f"sobran {sorted(set(ids_cand) - CANDIDATAS_ESPERADAS)}")
    ids_cand_set = set(ids_cand)

    signos = set(datos.get("signos_validos", []))

    # Criterios.
    criterios = datos.get("criterios", [])
    ids_crit = []
    for crit in criterios:
        cid = crit.get("id", "<sin id>")
        ctx = f"criterio {cid}"
        ids_crit.append(cid)

        if not crit.get("nodo"):
            fallos.append(f"{ctx}: sin nodo")
        if crit.get("tipo") not in TIPOS:
            fallos.append(f"{ctx}: tipo invalido {crit.get('tipo')!r}")

        for lista in ("a_favor", "en_contra"):
            ids = crit.get(lista, [])
            if not isinstance(ids, list):
                fallos.append(f"{ctx}: '{lista}' no es lista")
                continue
            for cand in ids:
                if cand not in ids_cand_set:
                    fallos.append(f"{ctx}: id de candidata inexistente en {lista}: {cand!r}")
        if not (crit.get("a_favor") or crit.get("en_contra")):
            fallos.append(f"{ctx}: ninguna candidata en a_favor ni en en_contra")

        citas = crit.get("citas", [])
        if not citas:
            fallos.append(f"{ctx}: sin citas (no hay fuente)")
        for cita in citas:
            fuente = cita.get("fuente")
            texto = cita.get("texto", "")
            if fuente not in textos:
                fallos.append(f"{ctx}: fuente desconocida {fuente!r}")
                continue
            if not texto:
                fallos.append(f"{ctx}: cita vacia en {fuente}")
            elif texto not in textos[fuente]:
                fallos.append(f"{ctx}: cita NO literal en {fuente}: {texto!r}")

        if "condicion" not in crit:
            fallos.append(f"{ctx}: sin condicion")
        else:
            check_cond(crit["condicion"], ctx, fallos, signos)

    if len(ids_crit) != len(set(ids_crit)):
        fallos.append("criterios: ids duplicados")

    if fallos:
        print("FALLOS:")
        for f in fallos:
            print(f"  - {f}")
        print(f"Total fallos: {len(fallos)}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
