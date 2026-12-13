#!/usr/bin/env python3
"""Tests del árbol de decisión (arbol.py). Ejecutar:
    python3 -m unittest test_arbol -v
    python3 test_arbol.py

Los tests 1-15 son los obligatorios de AUDITORIA_OPUS.md, sección 8. Los extra van marcados.
El test de prototipos es una prueba CIRCULAR de consistencia interna (ver prototipos.py).
"""
import contextlib
import copy
import io
import json
import random
import re
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import arbol  # noqa: E402
import prototipos  # noqa: E402
import verificar_citas  # noqa: E402

DATOS = arbol.cargar_criterios()
MUSC = arbol.MUSCULOS
SIGNOS = DATOS["signos_validos"]
INF = float("inf")

PATRON_PROB = re.compile(r"%|probab|confianza|\d+\.\d+", re.IGNORECASE)


# ----------------------------------------------------------------- utilidades
def entrada_vacia(id_="vacia"):
    return {
        "id": id_,
        "meta": {},
        "musculos": {m: {"derecha": None, "izquierda": None} for m in MUSC},
        "signos": {s: None for s in SIGNOS},
        "regiones_grado": {r: None for r in arbol.REGIONES},
    }


def entrada_aleatoria(rng):
    musc = {}
    for m in MUSC:
        if rng.random() < 0.7:
            musc[m] = {"derecha": rng.choice([None, 0, 1, 2, 3, 4]),
                       "izquierda": rng.choice([None, 0, 1, 2, 3, 4])}
    signos = {s: rng.choice([None, True, False]) for s in SIGNOS if rng.random() < 0.8}
    reg = {r: rng.choice([None, 0, 1, 2, 3, 4]) for r in arbol.REGIONES}
    meta = {"edad_anos": rng.randint(1, 15),
            "secuencia": rng.choice(["T1_TSE", "T1_TIRM", "otra"]),
            "origen_grados": "lectura_visual", "lector_ciego": True}
    return {"id": "rnd", "meta": meta, "musculos": musc, "signos": signos,
            "regiones_grado": reg}


def ranking_de(res):
    """Mapa gen -> dict del candidato dentro de res['ranking'] (todos los niveles)."""
    out = {}
    for n in res["ranking"]:
        for c in n["candidatos"]:
            out[c["enfermedad"]] = c
    return out


def nivel_de(res, gen):
    for n in res["ranking"]:
        for c in n["candidatos"]:
            if c["enfermedad"] == gen:
                return n["nivel"]
    return INF


def todos_los_genes_listados(res):
    nombres = [c["enfermedad"] for n in res["ranking"] for c in n["candidatos"]]
    nombres += res["incompatibles_con_los_datos"] + res["no_evaluables_con_estos_datos"]
    nombres += res["sin_criterios_suficientes"]
    return nombres


def salida_completa(res):
    return json.dumps(res, ensure_ascii=False, sort_keys=True) + "\n" + arbol.formatear_texto(res)


def _musculos_de_condicion(cond, acc=None):
    acc = set() if acc is None else acc
    if not isinstance(cond, dict):
        return acc
    for clave in ("m", "a", "b"):
        if isinstance(cond.get(clave), str):
            acc.add(cond[clave])
    for b in cond.get("bs", []) or []:
        acc.add(b)
    for a in cond.get("args", []) or []:
        _musculos_de_condicion(a, acc)
    if "arg" in cond:
        _musculos_de_condicion(cond["arg"], acc)
    return acc


# ----------------------------------------------------------------- tests obligatorios
class TestObligatorios(unittest.TestCase):

    # 1. Determinismo
    def test_01_determinismo_byte_a_byte(self):
        rng = random.Random(1)
        casos = [prototipos.COL6_clasico(), prototipos.RYR1_tipico(), entrada_vacia()]
        casos += [entrada_aleatoria(rng) for _ in range(40)]
        for e in casos:
            a = json.dumps(arbol.clasificar(copy.deepcopy(e)), sort_keys=True)
            b = json.dumps(arbol.clasificar(copy.deepcopy(e)), sort_keys=True)
            self.assertEqual(a, b)
            self.assertEqual(arbol.formatear_texto(arbol.clasificar(e)),
                             arbol.formatear_texto(arbol.clasificar(e)))

    # 2. Invariancia a permutaciones
    def test_02_invariancia_a_permutaciones(self):
        rng = random.Random(2)
        datos2 = copy.deepcopy(DATOS)
        rng.shuffle(datos2["criterios"])
        rng.shuffle(datos2["candidatas"])
        for c in datos2["criterios"]:
            rng.shuffle(c.get("a_favor", []))
            rng.shuffle(c.get("en_contra", []))
        casos = [prototipos.COL6_clasico(), prototipos.DNM2(), prototipos.SMA()]
        casos += [entrada_aleatoria(rng) for _ in range(40)]
        for e in casos:
            e2 = copy.deepcopy(e)
            e2["musculos"] = dict(reversed(list(e2["musculos"].items())))
            e2["signos"] = dict(reversed(list(e2["signos"].items())))
            e2["regiones_grado"] = dict(reversed(list(e2["regiones_grado"].items())))
            a = json.dumps(arbol.clasificar(e, DATOS), sort_keys=True)
            b = json.dumps(arbol.clasificar(e2, datos2), sort_keys=True)
            self.assertEqual(a, b)

    # 3. Invariancia de lado
    def test_03_invariancia_de_lado(self):
        rng = random.Random(3)
        casos = [prototipos.COL6_clasico(), prototipos.RYR1_tipico(), prototipos.LMNA_EDMD()]
        casos += [entrada_aleatoria(rng) for _ in range(40)]
        for e in casos:
            e2 = copy.deepcopy(e)
            for lados in e2["musculos"].values():
                lados["derecha"], lados["izquierda"] = lados["izquierda"], lados["derecha"]
            self.assertEqual(json.dumps(arbol.clasificar(e), sort_keys=True),
                             json.dumps(arbol.clasificar(e2), sort_keys=True))

    # 4. Sin probabilidades
    def test_04_sin_probabilidades(self):
        rng = random.Random(4)
        casos = [prototipos.COL6_clasico(), prototipos.RYR1_tipico(), prototipos.DNM2(),
                 entrada_vacia()]
        casos += [entrada_aleatoria(rng) for _ in range(60)]
        for e in casos:
            res = arbol.clasificar(e)
            self.assertIsNone(PATRON_PROB.search(salida_completa(res)),
                              f"patrón prohibido en la salida de {e['id']}")
            ranking_json = json.dumps(res["ranking"], ensure_ascii=False)
            self.assertIsNone(re.search(r"\d+\.\d+", ranking_json))

    # 5. Citas literales (reutiliza verificar_citas.py)
    def test_05_citas_literales(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            codigo = verificar_citas.main()
        self.assertEqual(codigo, 0, buf.getvalue())
        # Cada criterio tiene fuente y al menos una candidata.
        for c in DATOS["criterios"]:
            self.assertTrue(c.get("citas"), c["id"])
            self.assertTrue(c.get("a_favor") or c.get("en_contra"), c["id"])

    # 6. Entrada vacía
    def test_06_entrada_vacia_no_concluyente(self):
        res = arbol.clasificar(entrada_vacia())
        self.assertEqual(res["conclusion"], "no concluyente")
        self.assertEqual(res["ranking"], [])
        self.assertNotIn(1, [n["nivel"] for n in res["ranking"]])
        self.assertIn("NO CONCLUYENTE", arbol.formatear_texto(res))

    # 7. TPM3 siempre en sin_criterios_suficientes
    def test_07_tpm3_siempre_sin_criterios(self):
        rng = random.Random(7)
        casos = [entrada_vacia(), prototipos.COL6_clasico(), prototipos.RYR1_tipico()]
        casos += [entrada_aleatoria(rng) for _ in range(300)]
        for e in casos:
            res = arbol.clasificar(e)
            self.assertIn("TPM3", res["sin_criterios_suficientes"])
            self.assertNotIn("TPM3", [c["enfermedad"] for n in res["ranking"] for c in n["candidatos"]])
            self.assertNotIn("TPM3", res["incompatibles_con_los_datos"])
            self.assertNotIn("TPM3", res["no_evaluables_con_estos_datos"])

    # 8. Huecos: un criterio con músculo null va a no_evaluables y no suma P, X, D ni S
    def test_08_huecos_no_suman(self):
        base = prototipos.RYR1_tipico()
        hueco = copy.deepcopy(base)
        hueco["musculos"]["TA"] = {"derecha": None, "izquierda": None}
        rb = ranking_de(arbol.clasificar(base))["RYR1"]
        rh = ranking_de(arbol.clasificar(hueco))["RYR1"]
        # Con TA null, C08, C14 y C24 pasan a no evaluables. Resto de contribuciones intactas.
        self.assertEqual(rh["clave"]["P"], rb["clave"]["P"])
        self.assertEqual(rh["clave"]["X"], rb["clave"]["X"])
        self.assertEqual(rh["clave"]["D"], rb["clave"]["D"] - 1)   # quita C08
        self.assertEqual(rh["clave"]["S"], rb["clave"]["S"] - 1)   # quita C14
        self.assertEqual(rh["clave"]["E"], rb["clave"]["E"] - 3)   # quita C08, C14, C24
        for cid in ("C08", "C14", "C24"):
            self.assertIn(cid, rh["no_evaluables"])
            self.assertNotIn(cid, rh["a_favor"])
            self.assertNotIn(cid, rh["en_contra"])

    # 9. Monotonía
    def test_09_monotonia(self):
        # Paso de null a valor que cumple un a favor de RYR1 (SOL afectado, C08): no baja de nivel.
        antes = prototipos.RYR1_tipico()
        antes["musculos"]["SOL"] = {"derecha": None, "izquierda": None}
        despues = copy.deepcopy(antes)
        despues["musculos"]["SOL"] = {"derecha": 3, "izquierda": 3}
        self.assertLessEqual(nivel_de(arbol.clasificar(despues), "RYR1"),
                             nivel_de(arbol.clasificar(antes), "RYR1"))
        # Paso de null a valor que dispara una exclusión de RYR1 (RF afectado >= 3, C19): no sube.
        antes = prototipos.RYR1_tipico()
        antes["musculos"]["RF"] = {"derecha": None, "izquierda": None}
        despues = copy.deepcopy(antes)
        despues["musculos"]["RF"] = {"derecha": 3, "izquierda": 3}
        self.assertGreaterEqual(nivel_de(arbol.clasificar(despues), "RYR1"),
                                nivel_de(arbol.clasificar(antes), "RYR1"))

    # 10. Empates
    def test_10_empates_y_claves_distintas(self):
        datos = {
            "signos_validos": [],
            "candidatas": [
                {"id": "AAA", "gen": "AAA", "nombre": "AAA", "origen": "nucleo"},
                {"id": "BBB", "gen": "BBB", "nombre": "BBB", "origen": "nucleo"},
                {"id": "CCC", "gen": "CCC", "nombre": "CCC", "origen": "nucleo"},
            ],
            "criterios": [
                {"id": "T1", "nodo": "N1", "tipo": "D",
                 "condicion": {"op": "afectado", "m": "RF"},
                 "a_favor": ["AAA", "BBB"], "en_contra": []},
                {"id": "T2", "nodo": "N1", "tipo": "S",
                 "condicion": {"op": "afectado", "m": "VL"},
                 "a_favor": ["AAA", "BBB"], "en_contra": []},
                {"id": "T3", "nodo": "N1", "tipo": "D",
                 "condicion": {"op": "afectado", "m": "RF"},
                 "a_favor": ["CCC"], "en_contra": []},
                {"id": "T4", "nodo": "N1", "tipo": "D",
                 "condicion": {"op": "conservado", "m": "RF"},
                 "a_favor": ["CCC"], "en_contra": []},
            ],
        }
        e = {"id": "sint", "meta": {}, "musculos": {"RF": {"derecha": 3, "izquierda": 3},
                                                  "VL": {"derecha": 3, "izquierda": 3}},
             "signos": {}, "regiones_grado": {}}
        res = arbol.clasificar(e, datos)
        niveles = {c["enfermedad"]: (n["nivel"], n["empate"])
                   for n in res["ranking"] for c in n["candidatos"]}
        self.assertEqual(niveles["AAA"], niveles["BBB"])
        self.assertTrue(niveles["AAA"][1])
        self.assertNotEqual(niveles["AAA"][0], niveles["CCC"][0])
        self.assertFalse(niveles["CCC"][1])

    # 11. Prototipos (CIRCULAR)
    def test_11_prototipos_circular_consistencia_interna(self):
        print("\n[PROTOTIPOS - PRUEBA CIRCULAR DE CONSISTENCIA INTERNA, NO VALIDACION CLINICA]")
        for cid, fn in prototipos.PROTOTIPOS.items():
            res = arbol.clasificar(fn(), DATOS)
            gen = prototipos.GEN[cid]
            nivel1 = [c for n in res["ranking"] if n["nivel"] == 1 for c in n["candidatos"]]
            nombres = [c["enfermedad"] for c in nivel1]
            print(f"  [CIRCULAR] {cid}: nivel 1 = {nombres}")
            self.assertIn(gen, nombres, f"{cid}: nivel 1 = {nombres}")
            for c in nivel1:
                if c["enfermedad"] == gen and c.get("subtipo"):
                    nombre = next(x["nombre"] for x in DATOS["candidatas"] if x["id"] == cid)
                    self.assertEqual(c["subtipo"], nombre)

    # 12. Validación de entrada
    def test_12_validacion_rechaza_entradas_invalidas(self):
        def con(musc=None, meta=None, signos=None, reg=None):
            e = entrada_vacia()
            if musc is not None:
                e["musculos"] = musc
            if meta is not None:
                e["meta"] = meta
            if signos is not None:
                e["signos"] = signos
            if reg is not None:
                e["regiones_grado"] = reg
            return e
        invalidas = [
            con(musc={"XX": {"derecha": 1, "izquierda": None}}),
            con(musc={"RF": {"derecha": 5, "izquierda": None}}),
            con(musc={"RF": {"derecha": 2.5, "izquierda": None}}),
            con(musc={"RF": {"derecha": -1, "izquierda": None}}),
            con(musc={"RF": {"derecha": "variable", "izquierda": None}}),
            con(musc={"RF": {"derecha": True, "izquierda": None}}),
            con(meta={"origen_grados": "irg"}),
            con(meta={"origen_grados": "variable"}),
            con(reg={"muslo": 7}),
            con(signos={"no_existe": True}),
        ]
        for e in invalidas:
            with self.assertRaises(arbol.EntradaInvalida):
                arbol.clasificar(e)

    # 13. Avisos
    def test_13_avisos_tirm_y_edad(self):
        e = entrada_vacia()
        e["meta"] = {"secuencia": "T1_TIRM", "edad_anos": 3}
        res = arbol.clasificar(e)
        texto = arbol.formatear_texto(res)
        self.assertTrue(any("T1_TIRM" in a for a in res["avisos"]))
        self.assertTrue(any("Edad <= 3" in a for a in res["avisos"]))
        self.assertIn("Aviso:", texto)

    # 14. Subtipos
    def test_14_subtipos_no_duplican_gen(self):
        res = arbol.clasificar(prototipos.COL6_clasico(), DATOS)
        nombres = todos_los_genes_listados(res)
        self.assertEqual(len(nombres), len(set(nombres)))
        self.assertNotIn("COL6_temprano", nombres)
        self.assertEqual(ranking_de(res)["COL6"]["subtipo"], "COL6 clásico")

    # 15. Conflictos
    def test_15_sin_criterios_en_conflictos(self):
        errores = []
        for crit in DATOS["criterios"]:
            cands = set(crit.get("a_favor", [])) | set(crit.get("en_contra", []))
            musc = _musculos_de_condicion(crit["condicion"])
            if any(c.startswith("RYR1") for c in cands) and "MG" in musc:
                errores.append(f"{crit['id']}: usa MG (conflicto RYR1-MG) con candidatas {sorted(cands)}")
            if "ST" in musc and any(c.startswith("SMA") for c in cands):
                errores.append(f"{crit['id']}: usa ST (conflicto SMA-ST) con SMA")
            if "SMA" in cands and "region_mayor" in json.dumps(crit["condicion"]):
                errores.append(f"{crit['id']}: gradiente regional con SMA (conflicto SMA proximal/distal)")
            if "SMA" in cands:
                for cita in crit.get("citas", []):
                    if re.search(r"gracilis,?\s*MG", cita["texto"]):
                        errores.append(f"{crit['id']}: cita gracilis de la pierna de SMN1: {cita['texto']!r}")
        self.assertEqual(errores, [], "\n".join(errores))


# ----------------------------------------------------------------- tests extra
class TestExtra(unittest.TestCase):

    def test_x01_todo_normal_no_concluyente(self):
        e = entrada_vacia("normal")
        e["musculos"] = {m: {"derecha": 0, "izquierda": 0} for m in MUSC}
        e["signos"] = {s: False for s in SIGNOS}
        e["regiones_grado"] = {r: 0 for r in arbol.REGIONES}
        res = arbol.clasificar(e)
        self.assertEqual(res["conclusion"], "no concluyente")
        self.assertEqual(res["ranking"], [])

    def test_x02_rf_afectado_4_no_deja_ryr1_en_nivel_1(self):
        e = prototipos.RYR1_tipico()
        e["musculos"]["RF"] = {"derecha": 4, "izquierda": 4}
        res = arbol.clasificar(e)
        self.assertNotEqual(nivel_de(res, "RYR1"), 1)

    def test_x03_perfil_valido_se_acepta(self):
        arbol.validar_entrada(prototipos.COL6_clasico(), DATOS)
        arbol.validar_entrada(entrada_vacia(), DATOS)

    def test_x04_mayor_igual_todos_con_hueco_no_es_verdadero(self):
        # C13 (DMD): AM afectado y AM >= RF, VL, VM, VI. Con RF = null el resultado debe ser
        # desconocido (None), no True: el motor no puede afirmar que AM >= un valor desconocido.
        crit = next(c for c in DATOS["criterios"] if c["id"] == "C13")
        e = entrada_vacia()
        e["musculos"]["AM"] = {"derecha": 3, "izquierda": 3}
        e["musculos"]["VL"] = {"derecha": 3, "izquierda": 3}
        e["musculos"]["VM"] = {"derecha": 3, "izquierda": 3}
        e["musculos"]["VI"] = {"derecha": 3, "izquierda": 3}
        ctx = arbol._Contexto(e)
        self.assertIsNone(arbol.evaluar(crit["condicion"], ctx))


if __name__ == "__main__":
    unittest.main(verbosity=2)
