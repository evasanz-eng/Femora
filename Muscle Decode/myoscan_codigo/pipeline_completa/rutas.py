"""Rutas portables de la pipeline.

RAIZ es la carpeta que contiene pipeline_completa/ (en la copia empaquetada, myoscan/).
Los entornos conda se buscan en este orden:
  1. $MIOSCAN_ENTORNOS/<nombre>
  2. <RAIZ>/entornos/<nombre>      (copia empaquetada, ver EMPAQUETAR.md)
  3. ~/miniconda3/envs/<nombre>    (equipo de desarrollo)
"""
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def entorno(nombre):
    """Carpeta del entorno conda `nombre`. Lanza FileNotFoundError si no existe en ningún sitio."""
    bases = [os.environ.get("MIOSCAN_ENTORNOS"),
             os.path.join(RAIZ, "entornos"),
             os.path.expanduser("~/miniconda3/envs")]
    for base in bases:
        if base and os.path.isdir(os.path.join(base, nombre)):
            return os.path.join(base, nombre)
    raise FileNotFoundError(
        f"no encuentro el entorno '{nombre}'. Buscado en: {[b for b in bases if b]}")
