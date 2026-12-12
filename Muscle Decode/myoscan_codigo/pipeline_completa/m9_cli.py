"""M9: CLI que encadena M1…M8 sobre una carpeta DICOM y deja el informe en --salida.

Uso:
    ~/miniconda3/envs/muscledecode/bin/python -I pipeline_completa/m9_cli.py <carpeta_dicom> \
        --alias <alias> --salida <carpeta> [--dseg <dseg existente>]

Códigos de salida: 0 ok, 10 dudoso, 20 dudoso (sin datos suficientes), 2 entrada no válida,
1 fallo inesperado (en ese caso también queda informe.md con estado "dudoso (error)").
"""
import argparse
import json
import os
import re
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import m1_dicom  # noqa: E402
import m2_triaje  # noqa: E402
import confianza  # noqa: E402
import m3_segmentacion  # noqa: E402
import m4_porcentajes  # noqa: E402
import m5_grados  # noqa: E402
import m6_entrada_arbol  # noqa: E402
import m7_ranking  # noqa: E402
import m8_informe  # noqa: E402

ALIAS = re.compile(r"[A-Za-z0-9_-]+")


def _fallo(salida, alias, texto, codigo):
    try:
        m8_informe.informe_de_error(salida, alias, texto)
    except Exception as e:  # último recurso: no hay más sitio donde registrarlo
        print(f"no se pudo escribir el informe: {type(e).__name__}: {e}", file=sys.stderr)
    print(texto, file=sys.stderr)
    return codigo


def _informe(salida, dseg):
    """Confianza y figura para el médico (si fallan, el informe sale sin ellas) y luego informe.md/json."""
    try:
        confianza.ejecutar(salida)
    except Exception as e:
        print(f"aviso: no se pudo calcular confianza.json: {type(e).__name__}: {e}", file=sys.stderr)
    try:
        m3_segmentacion.figura_medica(salida)
    except Exception as e:
        print(f"aviso: no se pudo generar informe_visual.png: {type(e).__name__}: {e}", file=sys.stderr)
    return m8_informe.ejecutar(salida, dseg_reutilizado=dseg is not None)


def main(argv=None):
    p = argparse.ArgumentParser(description="Encadena M1…M8 sobre una serie DICOM.")
    p.add_argument("carpeta_dicom")
    p.add_argument("--alias", required=True)
    p.add_argument("--salida", required=True)
    p.add_argument("--dseg")
    args = p.parse_args(argv)

    if not ALIAS.fullmatch(args.alias):
        p.error("el alias solo puede tener letras, números, '_' y '-'")
    if not os.path.isdir(args.carpeta_dicom):
        p.error(f"no existe la carpeta DICOM: {args.carpeta_dicom}")

    carpeta = os.path.abspath(args.carpeta_dicom)
    salida = os.path.abspath(args.salida)
    dseg = os.path.abspath(args.dseg) if args.dseg else None
    os.makedirs(salida, exist_ok=True)

    pasos = [
        ("m1_dicom", lambda: m1_dicom.ejecutar(salida, carpeta, args.alias)),
        ("m2_triaje", lambda: m2_triaje.ejecutar(salida)),
        ("m3_segmentacion", lambda: m3_segmentacion.ejecutar(salida, dseg_existente=dseg)),
        ("m4_porcentajes", lambda: m4_porcentajes.ejecutar(salida)),
        ("m5_grados", lambda: m5_grados.ejecutar(salida)),
        ("m6_entrada_arbol", lambda: m6_entrada_arbol.ejecutar(salida)),
        ("m7_ranking", lambda: m7_ranking.ejecutar(salida)),
        ("m8_informe", lambda: _informe(salida, dseg)),
    ]

    paso = None
    try:
        for paso, fn in pasos:
            inicio = time.time()
            fn()
            print(f"{paso}: {time.time() - inicio:.1f} s", flush=True)
    except m1_dicom.EntradaInvalida as e:
        return _fallo(salida, args.alias, f"{paso}: EntradaInvalida: {e}", 2)
    except Exception as e:
        return _fallo(salida, args.alias, f"{paso}: {type(e).__name__}: {e}", 1)

    with open(os.path.join(salida, "informe.json"), encoding="utf-8") as f:
        estado = json.load(f)["estado_global"]
    print(f"estado_global: {estado}")
    print(f"informe: {os.path.join(salida, 'informe.md')}")
    if estado == "ok":
        return 0
    if estado.startswith("dudoso (sin datos suficientes)"):
        return 20
    return 10


if __name__ == "__main__":
    sys.exit(main())
