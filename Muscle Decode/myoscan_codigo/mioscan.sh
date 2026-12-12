#!/usr/bin/env bash
# Lanza la app de escritorio mioscan (ver COMO_LANZAR.md).
# Uso: ./mioscan.sh   (se puede ejecutar desde cualquier carpeta)
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$RAIZ/mioscan_app"
PY="$APP/.venv/bin/python"

if [ ! -x "$PY" ]; then
    echo "No existe el entorno de mioscan. Creándolo (solo la primera vez)..."
    python3 -m venv --system-site-packages "$APP/.venv"
    "$APP/.venv/bin/pip" install -r "$APP/requirements.txt"
fi

if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then
    echo "Error: no hay pantalla gráfica (DISPLAY/WAYLAND_DISPLAY vacíos). Lanza desde el escritorio." >&2
    exit 1
fi

cd "$RAIZ"
# Binario empaquetado: myoscan/ (copia) o dist/myoscan (desarrollo). Si no hay ninguno, entorno de desarrollo.
for BIN in "$RAIZ/myoscan" "$RAIZ/dist/myoscan"; do
    if [ -x "$BIN" ]; then
        exec "$BIN"
    fi
done
exec "$PY" "$APP/app.py"
