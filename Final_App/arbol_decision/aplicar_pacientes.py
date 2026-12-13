#!/usr/bin/env python3
"""Aplica el árbol a pacientes/*.json.

Escribe RESULTADOS_PACIENTES.md (texto por paciente con formatear_texto) y
resultados_pacientes.json (resultado por paciente, sin campos de IRG).

Uso: python3 aplicar_pacientes.py

Nota: hoy ningún paciente tiene lectura visual por músculo, así que el resultado
esperado es NO CONCLUYENTE para todos. El IRG se lee como contexto y no entra en las reglas.
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import arbol  # noqa: E402

CARPETA = AQUI / "pacientes"
SALIDA_MD = AQUI / "RESULTADOS_PACIENTES.md"
SALIDA_JSON = AQUI / "resultados_pacientes.json"


def lecturas_registradas(entrada):
    """Cuenta grados y signos no nulos. Solo para el informe; no afecta al resultado."""
    grados = sum(1 for lados in (entrada.get("musculos") or {}).values()
                 for g in (lados or {}).values() if g is not None)
    signos = sum(1 for v in (entrada.get("signos") or {}).values() if v is not None)
    return grados, signos


def cabecera():
    return [
        "# Resultados por paciente (árbol de decisión de patrones de RM muscular)",
        "",
        "**Ninguno de los 9 pacientes tiene lectura visual por músculo.** No existe grado por "
        "músculo para ningún caso (EXP01/01b; AUDITORIA_OPUS §2). Por eso ninguna regla se puede "
        "evaluar y el resultado es **no concluyente** en todos los casos. Es una falta de dato, "
        "no una respuesta del motor.",
        "",
        "El IRG por región y lado de EXP05b se muestra como contexto en la entrada, pero ninguna "
        "regla lo consume. Este informe no lo reproduce.",
        "",
        "Los pacientes se identifican por su gen. Ordenación cualitativa; no es un diagnóstico.",
        "",
    ]


def main():
    datos = arbol.cargar_criterios()
    md = cabecera()
    salida_json = []

    for ruta in sorted(CARPETA.glob("*.json")):
        entrada = json.loads(ruta.read_text(encoding="utf-8"))
        res = arbol.clasificar(entrada, datos)
        grados, signos = lecturas_registradas(entrada)
        meta = entrada.get("meta") or {}
        regs = ", ".join(meta.get("regiones_cubiertas", [])) or "-"

        md.append(f"## {entrada['id']}")
        md.append("")
        md.append(f"- Secuencia: {meta.get('secuencia', '-')}; regiones cubiertas: {regs}.")
        md.append(f"- Grados visuales registrados: {grados}; signos registrados: {signos}.")
        md.append("")
        md.append("```text")
        md.append(arbol.formatear_texto(res))
        md.append("```")
        md.append("")

        salida_json.append({
            "paciente": entrada["id"],
            "grados_registrados": grados,
            "signos_registrados": signos,
            "resultado": res,
        })

    SALIDA_MD.write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")
    SALIDA_JSON.write_text(
        json.dumps(salida_json, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"Escritos: {SALIDA_MD.name}, {SALIDA_JSON.name} ({len(salida_json)} pacientes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
