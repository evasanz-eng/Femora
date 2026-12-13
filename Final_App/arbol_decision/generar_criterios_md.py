#!/usr/bin/env python3
"""Genera CRITERIOS.md a partir de criterios.json (tabla legible de criterios, fuentes y citas).

Uso: python3 generar_criterios_md.py
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ENTRADA = AQUI / "criterios.json"
SALIDA = AQUI / "CRITERIOS.md"

FUENTES_NOMBRE = {
    "T2": "Quijano-Roy et al., Neuromuscular Disorders 22 (2012) S68-S84, Tabla 2 (T2, `Tabla2_WB-MRI.md`)",
    "TC": "resumen secundario del equipo (TC, `experimentos/EXP02_matriz_patrones/fuentes/tabla_comparativa_RM.txt`)",
}
TIPOS = {
    "P": "P: patognomónico o de alta especificidad",
    "D": "D: discriminante",
    "S": "S: soporte",
    "X": "X: exclusión (se cumple cuando se observa lo que la fuente niega)",
}


def celda(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


def condicion_compacta(cond):
    return json.dumps(cond, ensure_ascii=False, separators=(",", ":"))


def lista(ids):
    return ", ".join(ids) if ids else "-"


def citas_de(crit):
    partes = []
    for c in crit.get("citas", []):
        partes.append(f"{c['fuente']}: «{c['texto']}»")
    return "<br>".join(partes) if partes else "-"


def main():
    datos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    L = []
    L.append("# Criterios del árbol de decisión (CRITERIOS.md)")
    L.append("")
    L.append("Generado por `generar_criterios_md.py` desde `criterios.json`. No editar a mano.")
    L.append("")
    L.append("## Advertencias")
    L.append("")
    L.append("- Las fuentes son **T2** (Quijano-Roy et al. 2012, Tabla 2, revisada por pares) y "
             "**TC** (resumen secundario hecho por el equipo, no una fuente primaria).")
    L.append("- **Ninguna regla está validada clínicamente.** Son reglas de concordancia con la "
             "literatura citada, sin validación en pacientes.")
    L.append("- **TPM3 no tiene criterios** en ninguna fuente. Siempre aparece en "
             "«sin criterios suficientes en las fuentes».")
    L.append("- Las citas son literales y las comprueba `verificar_citas.py`. Cuando una cita está "
             "partida en varias líneas del `.txt`, se cita el fragmento de una línea.")
    L.append("")
    L.append("## Fuentes")
    L.append("")
    for clave, ruta in datos["fuentes"].items():
        L.append(f"- **{clave}**: {FUENTES_NOMBRE.get(clave, clave)}. Ruta: `{ruta}`.")
    L.append("")
    L.append("Tipos de criterio: " + "; ".join(TIPOS.values()) + ".")
    L.append("")
    L.append("## Candidatas")
    L.append("")
    L.append("| Id | Gen | Nombre | Origen |")
    L.append("|---|---|---|---|")
    for c in datos["candidatas"]:
        L.append(f"| {c['id']} | {c['gen']} | {celda(c['nombre'])} | {c['origen']} |")
    L.append("")
    L.append("`distractor_tabla2`: candidata de Tabla 2 que no está entre los 9 pacientes; se evalúa "
             "para no forzar un conjunto cerrado.")
    L.append("")
    L.append("## Criterios")
    L.append("")
    L.append("| Id | Nodo | Tipo | Descripción | Condición (JSON compacto) | A favor | En contra | "
             "Fuente(s) y cita(s) literal(es) | Confianza |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for crit in sorted(datos["criterios"], key=lambda c: c["id"]):
        L.append("| " + " | ".join([
            celda(crit["id"]),
            celda(crit["nodo"]),
            celda(crit["tipo"]),
            celda(crit.get("descripcion", "")),
            "`" + celda(condicion_compacta(crit["condicion"])) + "`",
            celda(lista(crit.get("a_favor", []))),
            celda(lista(crit.get("en_contra", []))),
            citas_de(crit),
            celda(crit.get("confianza", "")),
        ]) + " |")
    L.append("")
    L.append("## Notas de revisión")
    L.append("")
    for crit in sorted(datos["criterios"], key=lambda c: c["id"]):
        if crit.get("nota"):
            L.append(f"- **{crit['id']}**: {crit['nota']}")
    L.append("")
    return_text = "\n".join(L).rstrip() + "\n"
    SALIDA.write_text(return_text, encoding="utf-8")
    print(f"Escrito {SALIDA.name} ({len(datos['criterios'])} criterios)")


if __name__ == "__main__":
    main()
