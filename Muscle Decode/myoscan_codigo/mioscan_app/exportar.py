"""Exporta un informe ya generado a PDF y a ZIP (Markdown + JSON + imágenes).

Parte de informe.md, así que ambos dicen lo mismo que el pipeline. Todo se monta en memoria y solo
se escribe en la carpeta que elige el usuario.
"""
import io
import json
import os
import re
import zipfile

from fpdf import FPDF, FontFace

IMAGENES = ("informe_visual.png", "overlay.png")
# shortcut: fuentes del sistema (Debian/Ubuntu); empaquetarlas si el equipo de destino no las trae.
FUENTES = "/usr/share/fonts/truetype/dejavu"
IMAGEN_MD = re.compile(r"!\[[^\]]*\]\(([^)]+)\)$")
AZUL, GRIS = (22, 62, 110), (242, 244, 247)


def _markdown(salida):
    with open(os.path.join(salida, "informe.md"), encoding="utf-8") as f:
        md = f.read()
    # La app enseña el control de la segmentación y el informe.md no lo lleva.
    if os.path.isfile(os.path.join(salida, "overlay.png")):
        md += ("\n## Control de la segmentación\n\nTres cortes con la máscara superpuesta.\n\n"
               "![Control de la segmentación](overlay.png)\n")
    return md


def _zip(salida, md):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in IMAGENES:
            ruta = os.path.join(salida, nombre)
            if os.path.isfile(ruta):
                z.write(ruta, "imagenes/" + nombre)
                md = md.replace(f"]({nombre})", f"](imagenes/{nombre})")
        z.writestr("informe.md", md)
        z.write(os.path.join(salida, "informe.json"), "informe.json")
    return buf.getvalue()


class _Pdf(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("dejavu", "", 7)
        self.set_text_color(110)
        self.cell(0, 5, "MuscleDecode · Apoyo en investigación, no es un diagnóstico.")
        self.set_x(self.l_margin)
        self.cell(0, 5, f"Página {self.page_no()} de {{nb}}", align="R")


def _texto(pdf, texto, tam=9.5, estilo="", sangria=0, **kw):
    pdf.set_font("dejavu", estilo, tam)
    pdf.set_x(pdf.l_margin + sangria)
    pdf.multi_cell(pdf.epw - sangria, tam * 0.52, texto, align="L", new_x="LMARGIN", new_y="NEXT", **kw)


def _tabla(pdf, lineas):
    filas = [[c.strip() for c in ln.strip("|").split("|")] for ln in lineas
             if not re.fullmatch(r"[|\-: ]+", ln)]
    # Ancho de columna según su texto más largo, con topes para que ninguna se coma la tabla.
    anchos = [min(max(len(f[i].strip("*")) for f in filas), 34) + 4 for i in range(len(filas[0]))]
    pdf.set_font("dejavu", "", 7.5)
    with pdf.table(col_widths=anchos, markdown=True, line_height=4, text_align="LEFT",
                   borders_layout="HORIZONTAL_LINES", cell_fill_color=GRIS, cell_fill_mode="ROWS",
                   headings_style=FontFace(emphasis="BOLD", color=255, fill_color=AZUL)) as tabla:
        for fila in filas:
            tabla.row(fila)
    pdf.ln(3)


def _pdf(salida, md):
    pdf = _Pdf(format="A4")
    for estilo, fichero in (("", "DejaVuSans.ttf"), ("B", "DejaVuSans-Bold.ttf")):
        pdf.add_font("dejavu", estilo, os.path.join(FUENTES, fichero))
    pdf.set_margins(15, 15)
    pdf.set_auto_page_break(True, margin=18)
    pdf.add_page()

    lineas = md.split("\n")
    i = 0
    while i < len(lineas):
        ln = lineas[i]
        imagen = IMAGEN_MD.match(ln)
        if ln.startswith("|"):
            fin = i
            while fin < len(lineas) and lineas[fin].startswith("|"):
                fin += 1
            _tabla(pdf, lineas[i:fin])
            i = fin
            continue
        pdf.set_text_color(30)
        if imagen:
            ruta = os.path.join(salida, imagen.group(1))
            if os.path.isfile(ruta):
                pdf.image(ruta, w=pdf.epw)
                pdf.ln(3)
        elif ln.startswith("#"):
            nivel = len(ln) - len(ln.lstrip("#"))
            # El título no puede quedarse solo al pie, y la figura va junto a su título.
            resto = next((x for x in lineas[i + 1:] if x), "")
            if nivel > 1 and pdf.will_page_break(150 if IMAGEN_MD.match(resto) else 35):
                pdf.add_page()
            pdf.ln({1: 0, 2: 3, 3: 1}[nivel])
            pdf.set_text_color(*AZUL)
            _texto(pdf, ln.lstrip("# "), {1: 17, 2: 12.5, 3: 10.5}[nivel], "B")
            if nivel == 2:
                pdf.set_draw_color(*AZUL)
                pdf.line(pdf.l_margin, pdf.y + 0.5, pdf.w - pdf.r_margin, pdf.y + 0.5)
            pdf.set_draw_color(200)
            pdf.ln(2)
        elif ln.startswith(">"):
            cita = ln[1:].strip()
            if cita:
                pdf.set_fill_color(*GRIS)
                _texto(pdf, cita, fill=True, markdown=True)
        elif ln.lstrip().startswith("- "):
            sangria = 3 + (len(ln) - len(ln.lstrip())) * 2.5
            _texto(pdf, "•  " + ln.lstrip()[2:], sangria=sangria, markdown=True)
        elif ln:
            _texto(pdf, ln, markdown=True)
        else:
            pdf.ln(1.5)
        i += 1
    return bytes(pdf.output())


def _guardar(carpeta, nombre, ext, datos):
    n = 1
    while True:
        ruta = os.path.join(carpeta, f"{nombre}{'' if n == 1 else f'_{n}'}.{ext}")
        try:
            with open(ruta, "xb") as f:  # "x": nunca pisa una exportación anterior
                f.write(datos)
            return ruta
        except FileExistsError:
            n += 1


def exportar(salida, carpeta):
    """Escribe <alias>_informe.pdf y .zip en `carpeta` y devuelve sus rutas."""
    with open(os.path.join(salida, "informe.json"), encoding="utf-8") as f:
        alias = json.load(f).get("alias") or "sin_alias"
    nombre = re.sub(r"[^A-Za-z0-9_-]", "_", alias) + "_informe"
    md = _markdown(salida)
    # Primero se generan los dos: si uno falla no queda una exportación a medias.
    pdf, paquete = _pdf(salida, md), _zip(salida, md)
    return [_guardar(carpeta, nombre, "pdf", pdf), _guardar(carpeta, nombre, "zip", paquete)]
