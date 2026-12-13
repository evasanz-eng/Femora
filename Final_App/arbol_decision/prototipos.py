#!/usr/bin/env python3
"""Perfiles prototipo construidos desde la fila de Tabla2_WB-MRI.md (Quijano-Roy 2012, Tabla 2).

ETIQUETA: PROTOTIPO CIRCULAR.
Estos perfiles salen de la misma tabla de la que salen las reglas de criterios.json.
Solo comprueban la consistencia interna del motor con sus propias reglas. No son una
validación clínica, no son casos reales y no miden acierto.

Convención de traducción de la fila T2 a la entrada:
  - "afectado" en la celda  -> grado 3.
  - "SPARED" (conservado)   -> grado 0.
  - "X > Y"                 -> X mayor que Y en la escala (p. ej. 3 y 2, o 1 y 0).
  - Rango "a/b" de la región -> se toma b (p. ej. "2/3" -> 3, "3/4" -> 3, "1/2" -> 2).
  - Músculo no mencionado   -> null (se omite en el dict).
  - La tabla no distingue lado: derecha = izquierda.
  - Signos: solo cuando la celda o la fuente lo describen (true); el resto, null.
"""

PREFIJO = "PROTOTIPO_CIRCULAR_"


def _perfil(id_, grados, signos=None, regiones=None):
    musculos = {}
    for m, g in grados.items():
        musculos[m] = {"derecha": g, "izquierda": g}
    return {
        "id": PREFIJO + id_,
        "meta": {"edad_anos": None, "sexo": None, "secuencia": "T1_TSE",
                 "origen_grados": "lectura_visual", "lector_ciego": True},
        "musculos": musculos,
        "signos": dict(signos or {}),
        "regiones_grado": dict(regiones or {}),
    }


def COL6_clasico():
    """Fila T2 'COL6' (Ulrich-Bethlem): muslo 3 (RF, VL), pierna 3 (borde sol-gemelos, TA SPARED),
    pelvis 1 (Glu M > Glu med)."""
    return _perfil(
        "COL6_clasico",
        {"RF": 3, "VL": 3, "SOL": 3, "MG": 3, "LG": 3, "TA": 0, "GMAX": 1, "GMED": 0},
        {"borde_sol_gemelos": True, "target_RF": True, "VL_periferico_centro_respetado": True},
        {"muslo": 3, "pierna": 3, "pelvis": 1},
    )


def RYR1_tipico():
    """Fila T2 'RYR1' típica: muslo 3 (VL, VM, GA, SM; SPARED RF, AL, gracilis),
    pierna 3 (sóleo, TP, flexor digitorum; SPARED TA, peroneo, MG, LG), pelvis 3."""
    return _perfil(
        "RYR1_tipico",
        {"VL": 3, "VM": 3, "AM": 3, "SM": 3, "RF": 0, "AL": 0, "GRAC": 0,
         "SOL": 3, "TP": 3, "FDL": 3, "TA": 0, "PL": 0, "MG": 0, "LG": 0,
         "GMAX": 3, "GMED": 3},
        None,
        {"muslo": 3, "pierna": 3, "pelvis": 3},
    )


def LMNA_EDMD():
    """Fila T2 'LMNA' (EDMD): muslo 3 (vastos, GA > RF, isquiotibiales; SPARED gracilis, sartorius),
    pierna 2 (MG > LG, sóleo; SPARED TA, TP), pelvis 1 (glúteos; SPARED pélvica)."""
    return _perfil(
        "LMNA_EDMD",
        {"VL": 3, "VM": 3, "VI": 3, "AM": 3, "RF": 2, "BF": 3, "SM": 3, "ST": 3,
         "GRAC": 0, "SART": 0,
         "SOL": 2, "MG": 2, "LG": 1, "TA": 0, "TP": 0,
         "GMAX": 1, "GMED": 1},
        None,
        {"muslo": 3, "pierna": 2, "pelvis": 1},
    )


def SMA():
    """Fila T2 'SMN1' (SMA tipo 3): muslo 3 (GA, cuádriceps; SPARED gracilis, ST, sartorius;
    AL hipertrofia), pierna 3 (sóleo, flexor digitorum; SPARED MG, LG, TA; el gracilis
    de la celda de pierna NO se usa: duda de transcripción), pelvis 1 (glúteo medio y menor > mayor)."""
    return _perfil(
        "SMA",
        {"AM": 3, "RF": 3, "VL": 3, "VM": 3, "VI": 3, "GRAC": 0, "ST": 0, "SART": 0, "AL": 0,
         "SOL": 3, "FDL": 3, "MG": 0, "LG": 0, "TA": 0,
         "GMED": 1, "GMAX": 0},
        {"AL_hipertrofia": True},
        {"muslo": 3, "pierna": 3, "pelvis": 1},
    )


def SEPN1():
    """Fila T2 'SEPN1': muslo 3 (sartorius > GA, SM, BF; SPARED RF, AL, gracilis),
    pierna 2 (sin músculos nombrados), pelvis 3 (glúteo mayor)."""
    return _perfil(
        "SEPN1",
        {"SART": 3, "AM": 2, "SM": 2, "BF": 2, "RF": 0, "AL": 0, "GRAC": 0, "GMAX": 3},
        None,
        {"muslo": 3, "pierna": 2, "pelvis": 3},
    )


def DNM2():
    """Fila T2 'DNM2': muslo 3 (SM > ST > VI > VL; SPARED sartorius, gracilis),
    pierna 4 (sóleo, TA, peroneo afectados; MG > LG; SPARED TP), pelvis 3 (glúteo > glúteo mayor)."""
    return _perfil(
        "DNM2",
        {"SM": 3, "ST": 2, "VI": 2, "VL": 1, "SART": 0, "GRAC": 0,
         "SOL": 3, "TA": 3, "PL": 3, "MG": 3, "LG": 2, "TP": 0,
         "GMED": 3, "GMAX": 2},
        None,
        {"muslo": 3, "pierna": 4, "pelvis": 3},
    )


# Candidata -> función de perfil, y gen esperado en el ranking.
PROTOTIPOS = {
    "COL6_clasico": COL6_clasico,
    "RYR1_tipico": RYR1_tipico,
    "LMNA_EDMD": LMNA_EDMD,
    "SMA": SMA,
    "SEPN1": SEPN1,
    "DNM2": DNM2,
}

GEN = {
    "COL6_clasico": "COL6",
    "RYR1_tipico": "RYR1",
    "LMNA_EDMD": "LMNA",
    "SMA": "SMA",
    "SEPN1": "SEPN1",
    "DNM2": "DNM2",
}
