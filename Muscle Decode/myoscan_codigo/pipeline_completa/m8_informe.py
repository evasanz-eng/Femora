"""M8: informe.md e informe.json a partir de los ficheros de la carpeta de trabajo.

Solo lee ficheros (meta, triaje, musculos_validos, porcentajes.csv, serie_qc, grados, ranking)
y escribe informe.json e informe.md. No importa otros módulos mN. Si falta algún fichero,
rellena lo que hay y lo anota en motivos_global.
"""
import copy
import csv
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))

AVISO = ("Herramienta de apoyo en investigación. No es un diagnóstico. Los porcentajes son semicuantitativos (T1), "
         "no una fracción grasa Dixon. El tercer grupo es una mezcla músculo–grasa, no agua. Los grados siguen el "
         "estándar {cita} y no están calibrados con datos propios. La segmentación no está validada en niños.")

LIMITACIONES = [
    "Sin referencia manual: los músculos no se han comparado con una segmentación hecha a mano.",
    "9 pacientes, uno por enfermedad: el ranking no está validado.",
    "MuscleMap no está validado en niños.",
    "Los umbrales se toman de un estándar externo y no están calibrados con datos propios.",
    "El lado L/R no está verificado: el informe no afirma lateralidad.",
    "Los 5 signos no se miden (siempre null): las reglas que dependen de ellos no se evalúan.",
    "MuscleMap puede poner etiquetas de pierna en series de muslo y viceversa.",
]

FIGURA = "informe_visual.png"
AVISO_CONFIANZA = "Índice de fiabilidad de la medición o de la conclusión, no probabilidad de enfermedad. No calibrado."
NOMBRE_FACTOR = {"estado_serie": "estado de la serie", "separacion": "separación grasa–músculo", "cobertura": "cobertura",
                 "musculos": "fiabilidad de los músculos", "tamano": "tamaño (vóxeles y cortes)",
                 "margen": "margen al umbral de grado", "estabilidad": "estabilidad ±10 %", "rejilla": "rejilla",
                 "signos": "signos no medidos", "unicidad": "unicidad del nivel 1", "margen_clave": "margen frente al siguiente nivel",
                 "fragilidad": "fragilidad ±10 %", "reglas_compartidas": "reglas no compartidas"}
FICHEROS = ["meta.json", "triaje.json", "musculos_validos.json", "porcentajes.csv",
            "serie_qc.json", "grados.json", "ranking.json"]


# ---------------------------------------------------------------- lectura
def _leer(trabajo):
    """Devuelve (datos, faltan). datos[nombre] solo existe si el fichero se leyó bien."""
    datos, faltan = {}, []
    for nombre in FICHEROS:
        ruta = os.path.join(trabajo, nombre)
        try:
            if nombre.endswith(".csv"):
                with open(ruta, encoding="utf-8", newline="") as f:
                    datos[nombre] = list(csv.DictReader(f))
            else:
                with open(ruta, encoding="utf-8") as f:
                    datos[nombre] = json.load(f)
        except (OSError, ValueError, csv.Error):
            faltan.append(nombre)
    try:  # opcional: no cuenta como fichero que falta (no cambia el estado del informe)
        with open(os.path.join(trabajo, "confianza.json"), encoding="utf-8") as f:
            datos["confianza.json"] = json.load(f)
    except (OSError, ValueError):
        pass
    return datos, faltan


def _cita(g):
    cita = (g.get("estandar") or {}).get("cita")
    if not cita:
        with open(os.path.join(AQUI, "umbrales.json"), encoding="utf-8") as f:
            cita = json.load(f)["cita"]
    return cita


# ---------------------------------------------------------------- formato
def _t(v):
    return "—" if v is None or v == "" else str(v)


def _si(v):
    return "—" if v is None else ("sí" if v else "no")


def _lista(v):
    if v is None:
        return "—"
    return ", ".join(str(x) for x in v) if v else "ninguno"


def _rechazadas(v):
    if v is None:
        return "—"
    return "; ".join(f"{x.get('region')} ({x.get('motivo')})" for x in v) if v else "ninguna"


def _reglas(ids, fuentes):
    return ", ".join(f"{i} (fuente: {'/'.join(fuentes.get(i) or ['—'])})" for i in ids or []) or "ninguno"


def _c(s):
    return str(s).replace("|", "/").replace("\n", " ")


# ---------------------------------------------------------------- construcción
def _construir(datos, faltan, alias, dseg_reutilizado, error=None, figura=False):
    g = datos.get("grados.json") or {}
    r = datos.get("ranking.json") or {}
    tr = datos.get("triaje.json") or {}
    sq = dict(datos.get("serie_qc.json") or {})
    if "musculos_validos.json" in datos:  # las regiones van en serie_qc (el contrato no tiene más claves)
        sq["regiones_aceptadas"] = datos["musculos_validos.json"].get("regiones_aceptadas", [])
        sq["regiones_rechazadas"] = datos["musculos_validos.json"].get("regiones_rechazadas", [])
    filas = datos.get("porcentajes.csv") or []

    motivos = [f"Error: {error}"] if error else []
    motivos += g.get("motivos_global", []) + r.get("motivos_global", []) + tr.get("motivos", []) + sq.get("motivos", [])
    motivos += [f"Falta {n} (no generado o ilegible): el informe solo recoge lo disponible." for n in faltan]
    if error:
        estado = "dudoso (error)"
    elif "grados.json" not in datos:
        estado = "dudoso (sin datos suficientes)" if sq.get("estado") == "sin_datos" else "dudoso"
    else:
        estado = g.get("estado_global") or "dudoso"
        if estado == "ok" and (faltan or sq.get("estado") == "dudosa"):
            estado = "dudoso"
            motivos.append("El informe no puede darse como ok: faltan ficheros o la serie es dudosa.")
    motivos = list(dict.fromkeys(str(m) for m in motivos))

    inf = {"alias": alias, "estado_global": estado, "motivos_global": motivos,
           "avisos_obligatorios": [AVISO.format(cita=_cita(g))],
           "triaje": tr, "serie_qc": sq, "porcentajes": filas, "grados": g.get("musculos", []),
           "ranking": r, "limitaciones": LIMITACIONES, "dseg_reutilizado": bool(dseg_reutilizado),
           "figura": FIGURA if figura else None, "confianza": None}
    conf = datos.get("confianza.json")
    if conf:
        inf["confianza"] = conf
        r = inf["ranking"] = copy.deepcopy(r)
        por = {c["enfermedad"]: c for c in (conf.get("conclusion") or {}).get("candidatos", [])}
        for n in (r.get("resultado") or {}).get("ranking", []):
            for c in n.get("candidatos", []):
                x = por.get(c.get("enfermedad"))
                if x:
                    c["confianza"] = {"valor": x["valor"], "nivel": x["nivel"]}
    return inf, _md(inf, g, r)


def _md(inf, g, r):
    est = inf["estado_global"]
    L = [f"# Informe MuscleDecode — {inf['alias']}", ""]
    if est != "ok":
        L += [f"> **Estado: {est}**", ">"]
        L += [f"> - {m}" for m in inf["motivos_global"]] or ["> - Sin motivos registrados."]
        L.append("")
    L += ["## Aviso obligatorio", "", inf["avisos_obligatorios"][0], ""]
    if inf.get("figura"):
        L += ["## Figura para el médico", "", f"![Figura de informe: músculos resaltados por grado provisional]({inf['figura']})", ""]

    tr, sq = inf["triaje"], inf["serie_qc"]
    L += ["## Calidad de la serie", "",
          f"- Secuencia: {_t(tr.get('secuencia'))}. Estado previo: {_t(tr.get('estado_previo'))}.",
          f"- Grasa suprimida: {_si(tr.get('grasa_suprimida'))}. Indicios: {_lista(tr.get('grasa_suprimida_por'))}. "
          f"Anillo subcutáneo menos interior: {_t(tr.get('anillo_menos_interior'))}.",
          f"- Referencias: músculo {_t(sq.get('ref_musculo'))}, grasa {_t(sq.get('ref_grasa'))}, "
          f"separación {_t(sq.get('separacion'))}. Estado de la serie: {_t(sq.get('estado'))}.",
          f"- Músculos evaluables: {_t(sq.get('n_musculos_evaluables'))}.",
          f"- Regiones cubiertas: {_lista(sq.get('regiones_aceptadas'))}.",
          f"- Regiones rechazadas: {_rechazadas(sq.get('regiones_rechazadas'))}.", ""]

    por_codigo = {str(e.get("codigo")): e for e in inf["grados"]}
    L += _md_confianza(inf.get("confianza"))

    L += ["## Porcentajes por músculo", "",
          "El lado sigue la convención de MuscleMap (L = izquierda, R = derecha) y **no está verificado** (P4): "
          "este informe no afirma lateralidad.", "",
          "Se muestran los porcentajes con erosión del borde cuando existen (es la métrica de los grados); "
          "si no, los de la máscara completa.", ""]
    if not inf["porcentajes"]:
        L.append("No hay porcentajes: falta porcentajes.csv o no tiene filas.")
    else:
        L += ["| músculo | lado | región | n_vox | % músculo | % intermedio | % grasa | grado | estado |",
              "|---|---|---|---|---|---|---|---|---|"]
        notas, hay_dudoso = [], False
        for fila in inf["porcentajes"]:
            def cel(k):
                return fila.get(k) or ""
            e = por_codigo.get(cel("codigo_musclemap"), {})
            ek = e.get("estado")
            if cel("pct_grasa_erosion"):
                trio = [cel("pct_musculo_erosion"), cel("pct_intermedio_erosion"), cel("pct_grasa_erosion")]
            else:
                trio = [cel("pct_musculo"), cel("pct_intermedio"), cel("pct_grasa")]
            grado = _t(e.get("grado_provisional")) if ek in ("evaluable", "dudoso") else "—"
            nombre, estado = cel("musculo"), _t(ek)
            if ek == "dudoso":
                hay_dudoso = True
                nombre, estado = f"**{nombre}**", "dudoso †"
                notas.append(f"- † **{cel('musculo')}** ({cel('lado')}): {_t(e.get('motivo'))}")
            elif ek == "no_evaluable":
                notas.append(f"- {cel('musculo')} ({cel('lado')}), no evaluable: {_t(e.get('motivo'))}")
            celdas = [nombre, cel("lado"), cel("region"), cel("n_vox")] + [_t(x) for x in trio] + [grado, estado]
            L.append("| " + " | ".join(_c(x) for x in celdas) + " |")
        L.append("")
        if hay_dudoso:
            L.append("† dudoso: el valor está a menos de un 10 % relativo de un umbral, o la serie es dudosa. "
                     "Entra al árbol con el grado más cercano (P1).")
        L += notas + [""]

    L += ["## Sensibilidad", ""]
    s = g.get("sensibilidad")
    if s:
        siglas = {str(e.get("codigo")): e.get("sigla") for e in inf["grados"]}
        for clave, txt in (("menos10", "-10 %"), ("mas10", "+10 %")):
            c = s.get(clave) or {}
            n = c.get("n_cambian", 0)
            cod = ", ".join(str(siglas.get(str(x), x)) for x in c.get("codigos") or [])
            L.append(f"- Umbrales {txt}: {n} músculo(s) cambian de grado" + (f" ({cod})." if n else "."))
    else:
        L.append("No disponible: falta grados.json.")
    sr = r.get("sensibilidad_ranking")
    if sr:
        for clave, txt in (("menos10", "-10 %"), ("mas10", "+10 %")):
            v = sr.get(clave) or {}
            L.append(f"- Ranking con umbrales {txt}: nivel 1 = {_lista(v.get('nivel1'))}; "
                     + ("igual que el base." if v.get("igual_que_base") else "cambia respecto al base."))
    L.append("")

    L += ["## Ranking", ""]
    if est.startswith("dudoso (sin datos suficientes)"):
        L += ["No hay músculos evaluables con estos datos, así que no se muestra ranking. Lo que falta:", ""]
        L += [f"- {m}" for m in inf["motivos_global"]]
    elif est == "dudoso (error)":
        L.append("No se genera ranking: la ejecución terminó con error (ver recuadro).")
    elif not r:
        L.append("No hay ranking: falta ranking.json.")
    else:
        res = r.get("resultado") or {}
        fuentes = r.get("fuentes_por_regla") or {}
        fc = r.get("fuente_por_candidata") or {}
        L += [f"Ordenación por concordancia con el patrón publicado. Conclusión: {_t(res.get('conclusion'))}.",
              "Fuentes: T2 = Tabla 2 de Quijano-Roy 2012 (revisada por pares); TC = resumen secundario del equipo.",
              ""]
        for n in res.get("ranking") or []:
            L += [f"### Nivel {n.get('nivel')}" + (" (empate)" if n.get("empate") else ""), ""]
            for c in n.get("candidatos") or []:
                sub = f" [{c['subtipo']}]" if c.get("subtipo") else ""
                cf = c.get("confianza")
                cf_txt = f" Índice de fiabilidad {_fmt(cf['valor'])} ({cf['nivel']})." if cf else ""
                L.append(f"- **{c.get('enfermedad')}**{sub} (fuente: {fc.get(c.get('enfermedad'), '—')}): "
                         f"{_t(c.get('valoracion'))}.{cf_txt}")
                L.append(f"  - A favor: {_reglas(c.get('a_favor'), fuentes)}.")
                L.append(f"  - En contra: {_reglas(c.get('en_contra'), fuentes)}.")
                if c.get("no_evaluables"):
                    L.append(f"  - No evaluables: {_reglas(c['no_evaluables'], fuentes)}.")
            L.append("")
        sin = [f"{x} ({fc.get(x, 'sin criterios')})" for x in res.get("sin_criterios_suficientes") or []]
        L += [f"- Incompatibles con los datos: {_lista(res.get('incompatibles_con_los_datos'))}.",
              f"- No evaluables con estos datos: {_lista(res.get('no_evaluables_con_estos_datos'))}.",
              f"- Sin criterios suficientes en las fuentes: {_lista(sin)}."]
        if res.get("conclusion") == "no concluyente" or not res.get("ranking"):
            L.append("- Explicación (no concluyente):")
            L += [f"  - {t}" for t in r.get("explicacion") or []]
        L += [f"- Aviso: {a}" for a in res.get("avisos") or []]
        L += ["", _t(res.get("descargo"))]
    L.append("")

    L += ["## Reglas no aplicables por signos no medibles (P5)", ""]
    if r:
        rs = r.get("reglas_inaplicables_por_signos") or []
        L.append("Los 5 signos no se miden (siempre null), así que estas reglas no se evalúan: "
                 + (", ".join(rs) if rs else "ninguna") + ".")
    else:
        L.append("No disponible: falta ranking.json.")

    L += ["", "## Limitaciones", ""] + [f"{i}. {t}" for i, t in enumerate(LIMITACIONES, 1)]

    L += ["", "## Segmentación", "",
          "Se reutilizó una segmentación ya hecha (dseg existente): MuscleMap no se ejecutó en esta ejecución."
          if inf["dseg_reutilizado"] else "La segmentación se calculó en esta ejecución."]
    return "\n".join(L) + "\n"


def _fmt(v):
    return "—" if v is None else f"{v:.1f}"


def _causas(c):
    return ", ".join(NOMBRE_FACTOR.get(k, k) for k in c.get("mas_pesan") or []) or "ninguna"


def _md_confianza(conf):
    L = ["## Confianza", "", f"> {AVISO_CONFIANZA}", ""]
    if not conf:
        return L + ["No disponible: no se generó confianza.json.", ""]
    P = conf["parametros"]
    L += [f"Qué mide: cuánto se puede fiar uno de la medición (A) o del orden del ranking (B), según factores que se "
          f"pueden comprobar en este informe. Qué no mide: ni probabilidad de enfermedad, ni acierto clínico; no hay datos "
          f"con verdad clínica con los que calibrarlo. Valor entre 0 y 100, con techo en {P['maximo']} (una sola serie, "
          f"sin calibración). Nivel: baja < {P['umbral_baja']}, alta ≥ {P['umbral_alta']}. Fórmulas y ejemplo a mano: "
          "`pipeline_completa/CONFIANZA.md`.", "", "### A. Confianza en la medición", ""]
    m = conf["medicion"]
    s = m["serie"]
    if s["valor"] is None:
        L += ["Sin datos: no se calcula ningún índice de medición.", ""] + [f"- {x}" for x in s["motivos"]] + [""]
    else:
        f = s["factores"]
        L += [f"- **Serie: {_fmt(s['valor'])} / 100 ({s['nivel']})**. Fórmula: {P['maximo']} × estado × "
              f"({P['pesos_serie']['separacion']}·separación + {P['pesos_serie']['cobertura']}·cobertura + "
              f"{P['pesos_serie']['musculos']}·músculos).",
              "- Factores: " + "; ".join(f"{NOMBRE_FACTOR[k]} {f[k]:.2f}" for k in f) + ".",
              f"- Lo que más baja el índice: {_causas(s)}."] + [f"- Nota: {x}" for x in s["motivos"]] + [""]
        L += [f"Por músculo: {P['maximo']} × estado × Σ(peso·factor). Pesos: " +
              ", ".join(f"{NOMBRE_FACTOR[k]} {v}" for k, v in P["pesos_medicion"].items()) + ".", "",
              "| músculo | lado | índice | nivel | lo que más baja |", "|---|---|---|---|---|"]
        for x in m["musculos"]:
            nom = x.get("sigla") or x.get("nombre") or str(x["codigo"])
            L.append("| " + " | ".join(_c(v) for v in (nom, x.get("lado") or "—", _fmt(x["valor"]), x["nivel"] or "—",
                                                       _causas(x) if x["valor"] is not None else "; ".join(x["motivos"]))) + " |")
        L.append("")
    c = conf["conclusion"]
    L += ["### B. Confianza en la conclusión del ranking", ""]
    if c["valor"] is None:
        L += [f"- {x}" for x in c["motivos"]] + [""]
    else:
        L += [f"- **Nivel 1: {_fmt(c['valor'])} / 100 ({c['nivel']})**. Fórmula: {P['maximo']} × factor de estado "
              f"({c['factor_estado']}) × Σ(peso·factor). Pesos: " +
              ", ".join(f"{NOMBRE_FACTOR[k]} {v}" for k, v in P["pesos_conclusion"].items()) + "."]
        L += [f"- {x}" for x in c["motivos"]]
        if c["nivel"] == "baja":
            L.append("- **El nivel 1 tiene confianza baja: no debe leerse como conclusión.**")
        L += ["", "| candidato | nivel | índice | nivel de confianza | lo que más baja |", "|---|---|---|---|---|"]
        for x in c["candidatos"]:
            L.append("| " + " | ".join(_c(v) for v in (x["enfermedad"], x["nivel_ranking"], _fmt(x["valor"]), x["nivel"], _causas(x))) + " |")
        L.append("")
    return L


def _escribir(trabajo, inf, md):
    os.makedirs(trabajo, exist_ok=True)
    with open(os.path.join(trabajo, "informe.json"), "w", encoding="utf-8") as f:
        json.dump(inf, f, ensure_ascii=False, indent=2, sort_keys=True)
    with open(os.path.join(trabajo, "informe.md"), "w", encoding="utf-8") as f:
        f.write(md)


# ---------------------------------------------------------------- API
def ejecutar(trabajo, dseg_reutilizado=False):
    datos, faltan = _leer(trabajo)
    alias = (datos.get("meta.json") or {}).get("alias") or "sin_alias"
    inf, md = _construir(datos, faltan, alias, dseg_reutilizado,
                         figura=os.path.isfile(os.path.join(trabajo, FIGURA)))
    _escribir(trabajo, inf, md)
    return {"estado_global": inf["estado_global"], "motivos_global": inf["motivos_global"]}


def informe_de_error(trabajo, alias, error_texto):
    datos, faltan = _leer(trabajo)
    inf, md = _construir(datos, faltan, alias, False, error=error_texto)
    _escribir(trabajo, inf, md)
    return {"estado_global": inf["estado_global"], "motivos_global": inf["motivos_global"]}
