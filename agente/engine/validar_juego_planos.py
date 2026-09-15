# -*- coding: utf-8 -*-
"""Validador de un juego de planos arquitectonicos. Se ejecuta dentro de Revit.

Comprueba lo que exige la practica profesional y la tramitacion dominicana, para no tener
que revisarlo a mano cada dia. Referencias:
  - US National CAD Standard / Uniform Drawing System: organizacion del juego por tipo de
    lamina (1 plantas, 2 elevaciones, 3 secciones, 4 vistas ampliadas, 5 detalles,
    6 tablas y diagramas). Cada dibujo lleva titulo, identificador unico y escala.
  - Practica de documentos de construccion: las plantas van totalmente acotadas y referencian
    las secciones y detalles; las elevaciones muestran terreno natural, niveles de piso
    terminado, materiales y cotas verticales; las secciones muestran materiales y detalles.
  - MOPC R-021 (Decreto 576-06) art. 2.2.3 y R-005: laminas 24" x 36", blanco y negro,
    escalas oficializadas, selladas y firmadas por los proyectistas con su CODIA.
  - Sistema de medida: SI (metrico decimal).

Uso:
    import validar_juego_planos as V; reload(V)
    print(V.validar(doc, DB))
"""
M = 0.3048

try:
    import normas_rd as N
except Exception:
    N = None
# R-005 tabla 4.1: en dibujo arquitectonico solo se admiten estas escalas
ESCALAS_OK = (1, 5, 10, 20, 50, 100, 200)
ESCALA_MAX_PLANTA = 100
ESCALA_MAX_DETALLE = 20


def _cat_oculta(d, DB, v, bic):
    b = getattr(DB.BuiltInCategory, bic, None)
    if b is None:
        return False
    c = DB.Category.GetCategory(d, b)
    if c is None:
        return False
    try:
        return v.GetCategoryHidden(c.Id)
    except Exception:
        return False


def _texto(d, DB, v):
    ts = list(DB.FilteredElementCollector(d, v.Id).OfClass(DB.TextNote))
    if not ts:
        ts = [e for e in DB.FilteredElementCollector(d).OfClass(DB.TextNote)
              if e.OwnerViewId == v.Id]
    return [(" ".join((t.Text or "").replace("\r", " ").split())) for t in ts]


def _n(d, DB, v, cls):
    """Cuenta elementos de anotacion de una vista.

    OJO: FilteredElementCollector(d, v.Id) devuelve 0 si la vista no se ha llegado a
    dibujar en la sesion, aunque la anotacion exista. Se cuenta por OwnerViewId, que es
    fiable siempre.
    """
    n = DB.FilteredElementCollector(d, v.Id).OfClass(cls).GetElementCount()
    if n:
        return n
    return sum(1 for e in DB.FilteredElementCollector(d).OfClass(cls)
               if e.OwnerViewId == v.Id)


def validar(d, DB, rotulador=None):
    R = []
    A = []

    def t(x):
        R.append(x)

    def inc(sev, msg):
        A.append((sev, msg))

    t("=" * 84)
    t("VALIDACION DEL JUEGO DE PLANOS  ·  %s" % d.Title)
    t("=" * 84)

    # ------------------------------------------------------------------ documento
    try:
        u = d.GetUnits().GetFormatOptions(DB.SpecTypeId.Length).GetUnitTypeId()
        t("\nUnidades de longitud: %s" % str(u.TypeId).split(":")[-1])
    except Exception:
        pass
    try:
        w = d.GetWarnings()
        t("Avisos de Revit: %d" % len(w))
        if len(w) > 40:
            inc("MEDIA", "el modelo acumula %d avisos de Revit; conviene depurarlos" % len(w))
    except Exception:
        pass

    vistas = [v for v in DB.FilteredElementCollector(d).OfClass(DB.View)
              if not v.IsTemplate and str(v.ViewType) not in
              ("ProjectBrowser", "SystemBrowser", "DrawingSheet", "Schedule", "Legend")]
    en_hoja = {}
    for vp in DB.FilteredElementCollector(d).OfClass(DB.Viewport):
        try:
            en_hoja[vp.ViewId.Value] = d.GetElement(vp.SheetId).SheetNumber
        except Exception:
            pass

    # Una planta de conjunto, una planimetria o una planta de ubicacion NO son plantas
    # arquitectonicas: no llevan rotulo de espacio, area ni N.P.T., y R-005 les admite
    # 1:200. Confundirlas genera incidencias falsas en cada revision.
    CONJUNTO = ("CONJUNTO", "PLANIMETR", "UBICACI", "LOCALIZACI", "EMPLAZAMIENTO", "SOLAR",
                "TOPOGR", "SITIO")
    ESTRUCTURA = ("CIMENTACI", "FUNDACION", "ZAPATA", "ENTREPISO ESTRUCTURAL", "TECHOS")

    # Un detalle ampliado de cocina o bano es una PLANTA a 1:25 que viene de una llamada:
    # el estudio los nombra "D-COCINA", "D-BANO PRINCIPAL", "Nivel 2 - Llamada 1".
    # Un alzado interior es una ELEVACION a 1:25 dentro de un recinto ("Alzado 1 - a").
    def clasifica(v):
        n = v.Name.upper()
        tp = str(v.ViewType)
        if tp == "FloorPlan" and (n.startswith("D-") or "LLAMADA" in n or v.Scale <= 25):
            return "detalle"
        if tp == "Elevation" and (n.startswith("ALZADO") or v.Scale <= 25):
            return "alzado"
        if tp == "FloorPlan" and any(k in n for k in CONJUNTO):
            return "conjunto"
        if tp in ("EngineeringPlan", "StructuralPlan") or (tp == "FloorPlan" and any(k in n for k in ESTRUCTURA)):
            return "estructura"
        if tp == "FloorPlan" and not n.startswith("DETALLE"):
            return "planta"
        if tp in ("CeilingPlan",):
            return "techo"
        if tp == "Elevation":
            return "elevacion"
        if tp == "Section" and not n.startswith("DETALLE"):
            return "seccion"
        if n.startswith("DETALLE") or tp == "Detail":
            return "detalle"
        if tp == "ThreeD":
            return "3d"
        return "otra"

    grupos = {}
    for v in vistas:
        grupos.setdefault(clasifica(v), []).append(v)

    # ------------------------------------------------------------ planta de conjunto
    conj = [v for v in grupos.get("conjunto", []) if en_hoja.get(v.Id.Value)]
    if conj:
        t("\n0. PLANTA DE CONJUNTO / UBICACION")
        for v in sorted(conj, key=lambda z: z.Name):
            ncot = _n(d, DB, v, DB.Dimension)
            t("   %-38s hoja %-4s 1:%-4d cotas %3d" % (v.Name[:38], en_hoja[v.Id.Value], v.Scale, ncot))
            if v.Scale not in ESCALAS_OK:
                inc("BAJA", "planta de conjunto '%s' a 1:%d: R-005 admite %s; el estudio dibuja "
                            "el conjunto a 1:75" % (v.Name, v.Scale, ", ".join("1:%d" % x for x in ESCALAS_OK)))
            if ncot == 0:
                inc("MEDIA", "planta de conjunto '%s' sin cotas: debe llevar linderos, "
                             "retiros y acceso acotados" % v.Name)
    else:
        inc("MEDIA", "el juego no lleva planta de conjunto ni de ubicacion en hoja")

    # ------------------------------------------------------------------ plantas
    t("\n1. PLANTAS ARQUITECTONICAS")
    plantas_hoja = [v for v in grupos.get("planta", []) if en_hoja.get(v.Id.Value)]
    if not plantas_hoja:
        inc("ALTA", "no hay ninguna planta arquitectonica colocada en hoja")
    for v in sorted(grupos.get("planta", []), key=lambda z: z.Name):
        hoja = en_hoja.get(v.Id.Value, "-")
        txt = _texto(d, DB, v)
        ncot = _n(d, DB, v, DB.Dimension)
        nnpt = sum(1 for s in txt if "N.P.T" in s)
        nare = sum(1 for s in txt if u"m²" in s.lower() or "m2" in s.lower())
        t("   %-38s hoja %-4s 1:%-4d textos %3d  cotas %3d  N.P.T. %2d  areas %2d"
          % (v.Name[:38], hoja, v.Scale, len(txt), ncot, nnpt, nare))
        if hoja == "-":
            continue
        if v.Scale > ESCALA_MAX_PLANTA:
            inc("MEDIA", "planta '%s' a 1:%d; para vivienda no debe pasar de 1:%d"
                % (v.Name, v.Scale, ESCALA_MAX_PLANTA))
        if v.Scale not in ESCALAS_OK:
            inc("BAJA", "planta '%s' a 1:%d: R-005 tabla 4.1 admite %s. El estudio usa 1:25 y "
                        "1:75 igualmente; no cambiarlo sin preguntar"
                % (v.Name, v.Scale, ", ".join("1:%d" % x for x in ESCALAS_OK)))
        if nnpt == 0:
            inc("ALTA", "planta '%s' sin N.P.T. en los espacios" % v.Name)
        if nare == 0:
            inc("MEDIA", "planta '%s' sin areas por espacio" % v.Name)
        if ncot == 0:
            # si el juego trae una planta dimensionada aparte del mismo nivel, es una
            # organizacion valida: se rebaja la gravedad pero se deja constancia
            # una planta dimensionada aparte (aunque este clasificada como conjunto)
            # es una organizacion valida del juego
            aparte = any(("DIMENSION" in x.Name.upper() and _n(d, DB, x, DB.Dimension) > 0)
                         for x in grupos.get("planta", []) + grupos.get("conjunto", []))
            inc("MEDIA" if aparte else "ALTA",
                "planta '%s' sin cotas%s" % (v.Name,
                " (las cotas estan en la planta dimensionada; verificar que se entregan ambas)"
                if aparte else ": una planta se entrega totalmente acotada, a ejes, a panos "
                               "y con los vanos de puertas y ventanas"))
        # referencias a secciones
        try:
            cat = DB.Category.GetCategory(d, DB.BuiltInCategory.OST_Sections)
            if cat and v.GetCategoryHidden(cat.Id):
                inc("MEDIA", "planta '%s' no muestra las marcas de seccion; el juego debe "
                             "poder recorrerse desde la planta" % v.Name)
        except Exception:
            pass
        # rotulos que pisan geometria
        if rotulador is not None:
            try:
                mal = rotulador.validar(d, DB, v)
                if mal:
                    inc("MEDIA", "planta '%s': %d rotulos pisan muros, mobiliario o puertas (%s)"
                        % (v.Name, len(mal), ", ".join(x[0] for x in mal[:4])))
            except Exception:
                pass

    # ------------------------------------------------------------------ elevaciones
    t("\n2. ELEVACIONES")
    if len(grupos.get("elevacion", [])) < 4:
        inc("ALTA", "se documentan %d elevaciones; una vivienda exenta necesita las 4 fachadas"
            % len(grupos.get("elevacion", [])))
    for v in sorted(grupos.get("elevacion", []), key=lambda z: z.Name):
        hoja = en_hoja.get(v.Id.Value, "-")
        txt = _texto(d, DB, v)
        ncot = _n(d, DB, v, DB.Dimension)
        nniv = DB.FilteredElementCollector(d, v.Id).OfClass(DB.Level).GetElementCount()
        nmat = sum(1 for s in txt if any(k in s.upper() for k in
                   ("BLOQUE", "PANETE", u"PAÑETE", "PINTUR", "PORCELAN", "ALUMIN", "VIDRIO",
                    "CRISTAL", "CERAMIC", "HORMIG", "REVESTIM", "BARANDIL", "MADERA", "GRANITO",
                    "CUARZO", "PIEDRA", "ACERO", "PVC", "YESO", "PLAFON")))
        t("   %-38s hoja %-4s 1:%-4d textos %3d  cotas %3d  niveles %2d  notas de material %2d"
          % (v.Name[:38], hoja, v.Scale, len(txt), ncot, nniv, nmat))
        if hoja == "-":
            inc("MEDIA", "elevacion '%s' sin colocar en hoja" % v.Name)
            continue
        # OJO: el colector por vista devuelve 0 si la vista no se ha dibujado en la sesion.
        # Solo se acusa cuando ademas la categoria Niveles esta oculta en la vista.
        if nniv == 0 and _cat_oculta(d, DB, v, "OST_Levels"):
            inc("ALTA", "elevacion '%s' con la categoria Niveles oculta: debe mostrar el nivel "
                        "de piso terminado de cada planta con su cota" % v.Name)
        # En este estudio la altura se comunica con las BANDEROLAS DE NIVEL (nombre + cota),
        # no con cadenas de cotas. Solo es incidencia si no hay ni una cosa ni la otra.
        if ncot == 0 and nniv < 2:
            inc("ALTA", "elevacion '%s' sin informacion de altura: ni cadena de cotas ni "
                        "banderolas de nivel con su cota" % v.Name)
        if nmat == 0:
            frontal = any(k in v.Name.upper() for k in ("NORTE", "SUR", "FRONTAL", "POSTERIOR"))
            inc("MEDIA" if frontal else "BAJA",
                "elevacion '%s' sin indicacion de materiales de fachada%s"
                % (v.Name, "" if frontal else " (en las laterales el estudio pone 1 o 2 notas)"))

    # ------------------------------------------------------------------ secciones
    t("\n3. SECCIONES")
    if not grupos.get("seccion"):
        inc("ALTA", "el juego no tiene secciones")
    for v in sorted(grupos.get("seccion", []), key=lambda z: z.Name):
        hoja = en_hoja.get(v.Id.Value, "-")
        txt = _texto(d, DB, v)
        ncot = _n(d, DB, v, DB.Dimension)
        nniv = DB.FilteredElementCollector(d, v.Id).OfClass(DB.Level).GetElementCount()
        nmat = sum(1 for s in txt if any(k in s.upper() for k in
                   ("LOSA", "MURO", "PISO", "PRETIL", "VIGA", "ZAPATA", "PANETE")))
        nesp = len(txt) - nmat
        t("   %-38s hoja %-4s 1:%-4d espacios %2d  material %2d  cotas %2d  niveles %2d"
          % (v.Name[:38], hoja, v.Scale, max(0, nesp), nmat, ncot, nniv))
        if hoja == "-":
            inc("BAJA", "seccion '%s' sin colocar en hoja" % v.Name)
            continue
        if nniv == 0 and _cat_oculta(d, DB, v, "OST_Levels"):
            inc("ALTA", "seccion '%s' con la categoria Niveles oculta: la seccion se lee por "
                        "las banderolas de nivel" % v.Name)
        if ncot == 0:
            inc("ALTA", "seccion '%s' sin cadena de cotas verticales" % v.Name)
        # El estudio NO anota materiales en la seccion: los explica en los detalles 1:25 y
        # en las elevaciones. Se deja como aviso de baja prioridad, no como incidencia grave.
        if nmat == 0:
            inc("BAJA", "seccion '%s' sin notas de material; el estudio los explica en los "
                        "detalles 1:25, verificar que existan" % v.Name)
        if nesp <= 0:
            inc("MEDIA", "seccion '%s' sin nombres de espacio" % v.Name)

    # ------------------------------------------------------- alzados interiores
    t("\n5b. ALZADOS INTERIORES (cocina, banos, vestidores)")
    for v in sorted(grupos.get("alzado", []), key=lambda z: z.Name):
        hoja = en_hoja.get(v.Id.Value, "-")
        txt = _texto(d, DB, v)
        ncot = _n(d, DB, v, DB.Dimension)
        nlab = sum(1 for x in txt if any(k in x.upper() for k in
                   ("GABINETE", "CUARZO", "TOPE", "MAMPARA", "ESPEJO", "FREGADERO", "ESTUFA",
                    "EXTRACTOR", "VENTANA", "ISLA", "GRANITO", "CERAMIC", "PORCELAN")))
        t("   %-38s hoja %-4s 1:%-4d cotas %2d  etiquetas de acabado %2d"
          % (v.Name[:38], hoja, v.Scale, ncot, nlab))
        if hoja == "-":
            inc("BAJA", "alzado interior '%s' sin colocar en hoja (puede ser un descarte)" % v.Name)
            continue
        if ncot == 0:
            inc("MEDIA", "alzado interior '%s' sin cotas verticales: el estudio acota franja "
                         "por franja (tope 0.90, gabinete 0.60/0.70, mampara 1.50...)" % v.Name)
        if nlab == 0:
            inc("MEDIA", "alzado interior '%s' sin etiquetas de acabado (GABINETE DE PARED, "
                         "CUARZO, MAMPARA DE CRISTAL...)" % v.Name)
    if not grupos.get("alzado"):
        inc("MEDIA", "el juego no tiene alzados interiores de cocina y banos")

    # ------------------------------------------------------- cotas huerfanas
    # Una cota cuyas referencias se perdieron sigue en el modelo pero NO se dibuja.
    # Es trabajo perdido que el cliente cree tener. Se detecta por valor nulo o cero.
    huerf = {}
    for e in DB.FilteredElementCollector(d).OfClass(DB.Dimension):
        try:
            val = e.Value
        except Exception:
            val = None
        if val is not None and abs(val) > 0.001:
            continue
        try:
            if e.NumberOfSegments > 0:
                continue
        except Exception:
            pass
        vv = d.GetElement(e.OwnerViewId)
        if vv is None:
            continue
        huerf[vv.Name] = huerf.get(vv.Name, 0) + 1
    if huerf:
        tot = sum(huerf.values())
        inc("MEDIA", "%d cotas huerfanas (existen pero no se dibujan) en %s"
            % (tot, ", ".join("%s:%d" % (k, n) for k, n in sorted(huerf.items())[:6])))

    # ------------------------------------------------------------------ detalles
    t("\n4. DETALLES AMPLIADOS")
    if not grupos.get("detalle"):
        inc("MEDIA", "el juego no tiene detalles ampliados de cocina y banos")
    for v in sorted(grupos.get("detalle", []), key=lambda z: z.Name):
        hoja = en_hoja.get(v.Id.Value, "-")
        ncot = _n(d, DB, v, DB.Dimension)
        txt = _texto(d, DB, v)
        t("   %-38s hoja %-4s 1:%-4d cotas %2d  notas %2d" % (v.Name[:38], hoja, v.Scale, ncot, len(txt)))
        if v.Scale > ESCALA_MAX_DETALLE:
            inc("BAJA", "detalle '%s' a 1:%d: R-005 pide 1:20; el estudio los dibuja a 1:25"
                % (v.Name, v.Scale))
        if ncot == 0:
            inc("ALTA", "detalle '%s' sin cotas" % v.Name)
        if not txt:
            inc("BAJA", "detalle '%s' sin notas de material; en este estudio los acabados se "
                        "rotulan en los ALZADOS interiores, no en la planta ampliada" % v.Name)

    # ------------------------------------------------------------------ hojas
    t("\n5. HOJAS")
    hojas = sorted(DB.FilteredElementCollector(d).OfClass(DB.ViewSheet), key=lambda z: z.SheetNumber)
    for s in hojas:
        tb = DB.FilteredElementCollector(d, s.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().FirstElement()
        vps = list(s.GetAllViewports())
        t("   %-4s %-44s cajetin:%-3s vistas:%d" % (s.SheetNumber, s.Name[:44], "si" if tb else "NO", len(vps)))
        if tb is None:
            inc("ALTA", "hoja %s sin cajetin" % s.SheetNumber)
            continue
        b = tb.get_BoundingBox(s)
        marco = (b.Min.X * M, b.Min.Y * M, b.Max.X * M, b.Max.Y * M)
        anc, alt = marco[2] - marco[0], marco[3] - marco[1]
        if abs(anc - 0.9144) > 0.02 or abs(alt - 0.6096) > 0.02:
            inc("BAJA", "hoja %s con marco de %.2f x %.2f m; la tramitacion pide 24\" x 36\" "
                        "(0.61 x 0.91 m)" % (s.SheetNumber, anc, alt))
        if not vps:
            inc("MEDIA", "hoja %s vacia" % s.SheetNumber)
        cajas = []
        for i in vps:
            vp = d.GetElement(i)
            o = vp.GetBoxOutline()
            c = (o.MinimumPoint.X * M, o.MinimumPoint.Y * M, o.MaximumPoint.X * M, o.MaximumPoint.Y * M)
            nom = d.GetElement(vp.ViewId).Name
            if c[0] < marco[0] or c[2] > marco[2] or c[1] < marco[1] or c[3] > marco[3]:
                inc("ALTA", "hoja %s: '%s' se sale del marco" % (s.SheetNumber, nom))
            for c2, n2 in cajas:
                if not (c[2] < c2[0] or c[0] > c2[2] or c[3] < c2[1] or c[1] > c2[3]):
                    inc("ALTA", "hoja %s: '%s' se solapa con '%s'" % (s.SheetNumber, nom, n2))
            cajas.append((c, nom))
    nums = [s.SheetNumber for s in hojas]
    if len(set(nums)) != len(nums):
        inc("ALTA", "hay numeros de hoja repetidos")

    # ------------------------------------------------------------------ normativa
    t("\n6. NORMATIVA (reglamentos MOPC en /opt/revit/NORMAS)")
    if N is None:
        t("   modulo normas_rd no disponible")
    else:
        # escaleras contra R-031
        for e in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_Stairs).WhereElementIsNotElementType():
            try:
                h = e.ActualTreadDepth * M
                c = e.ActualRiserHeight * M
                tramos = []
                for rid in e.GetStairsRuns():
                    tramos.append(d.GetElement(rid).ActualRisersNumber)
                fallos = N.revisar_escalera(h, c, tramos)
                t("   escalera %d: huella %.3f  contrahuella %.3f  tramos %s  ->  %s"
                  % (e.Id.Value, h, c, tramos, "cumple R-031" if not fallos else "REVISAR"))
                for f in fallos:
                    inc("ALTA", "escalera %d: %s" % (e.Id.Value, f))
            except Exception:
                pass
        # areas de espacio contra R-016, leidas de los rotulos
        import re
        vistos = set()
        for v in grupos.get("planta", []):
            for s2 in _texto(d, DB, v):
                m = re.search(r"^(.+?)\s+([\d.]+)\s*m", s2)
                if not m:
                    continue
                nom = m.group(1).strip()
                try:
                    a = float(m.group(2))
                except Exception:
                    continue
                if (nom, round(a, 2)) in vistos:
                    continue
                vistos.add((nom, round(a, 2)))
                r = N.revisar_espacio(nom, a)
                if r:
                    inc("MEDIA" if "satisfactorio" in r else "ALTA", "R-016: " + r)
        t("   espacios contrastados con R-016: %d" % len(vistos))
        # cajetin: contenido obligatorio de R-005 3.4
        t("   contenido obligatorio del cajetin (R-005 3.4), a verificar a la vista:")
        for x in N.CAJETIN_CONTENIDO:
            t("      - %s" % x)

    # --------------------------------------------- convenciones del estudio
    # Medidas sobre PROYECTO PLANTATION (Promotora Elian). Ver la skill arquitecto-revit,
    # seccion "Como dibuja este estudio".
    t("\n7. CONVENCIONES DEL ESTUDIO")

    def _cuenta(bic):
        b = getattr(DB.BuiltInCategory, bic, None)
        if b is None:
            return 0
        try:
            return DB.FilteredElementCollector(d).OfCategory(b).WhereElementIsNotElementType().GetElementCount()
        except Exception:
            return 0

    n_pue = _cuenta("OST_Doors")
    n_ven = _cuenta("OST_Windows")
    n_tag_p = n_tag_v = 0
    for e in DB.FilteredElementCollector(d).OfClass(DB.IndependentTag):
        try:
            c = e.Category.Name.upper() if e.Category else ""
        except Exception:
            c = ""
        if "PUERTA" in c or "DOOR" in c:
            n_tag_p += 1
        elif "VENTANA" in c or "WINDOW" in c:
            n_tag_v += 1
    t("   puertas %d (etiquetadas %d) | ventanas %d (etiquetadas %d)" % (n_pue, n_tag_p, n_ven, n_tag_v))
    if n_pue and n_tag_p == 0:
        inc("MEDIA", "ninguna puerta etiquetada: el estudio rotula cada puerta con "
                     "ancho/alto/marca y de ahi sale la tabla de puertas")
    if n_ven and n_tag_v == 0:
        inc("MEDIA", "ninguna ventana etiquetada: sin marcas no hay tabla de ventanas")

    # tablas de puertas y ventanas colocadas en hoja
    en_hoja_sch = set()
    for si in DB.FilteredElementCollector(d).OfClass(DB.ScheduleSheetInstance):
        try:
            en_hoja_sch.add(si.ScheduleId.Value)
        except Exception:
            pass
    hay_p = hay_v = False
    for sc in DB.FilteredElementCollector(d).OfClass(DB.ViewSchedule):
        if sc.IsTemplate:
            continue
        nn = sc.Name.upper()
        if "PUERTA" in nn and sc.Id.Value in en_hoja_sch:
            hay_p = True
        if "VENTANA" in nn and sc.Id.Value in en_hoja_sch:
            hay_v = True
    t("   tabla de puertas en hoja: %s | tabla de ventanas en hoja: %s"
      % ("si" if hay_p else "NO", "si" if hay_v else "NO"))
    if not hay_p or not hay_v:
        inc("MEDIA", "faltan en la lamina de plantas la tabla de puertas y/o la de ventanas")

    # simbolo de norte
    # Por categoria: el norte es una anotacion generica, un componente de
    # detalle o, a veces, un modelo generico; recorrer todo el modelo sobra.
    n_norte = 0
    for bic in (DB.BuiltInCategory.OST_GenericAnnotation, DB.BuiltInCategory.OST_DetailComponents,
                DB.BuiltInCategory.OST_GenericModel):
        for e in DB.FilteredElementCollector(d).OfCategory(bic).WhereElementIsNotElementType():
            try:
                tt2 = d.GetElement(e.GetTypeId())
                if "NORTE" in (tt2.Family.Name or "").upper() or "NORTH" in (tt2.Family.Name or "").upper():
                    n_norte += 1
            except Exception:
                pass
    t("   simbolos de norte: %d" % n_norte)
    if n_norte == 0:
        inc("MEDIA", "el juego no lleva simbolo de norte en ninguna planta")

    # alzados interiores de cocina y banos
    alz = [v for v in vistas if str(v.ViewType) == "Elevation" and
           any(k in v.Name.upper() for k in ("ALZADO", "COCINA", u"BAÑO", "BANO"))]
    alz_hoja = [v for v in alz if en_hoja.get(v.Id.Value)]
    t("   alzados interiores: %d (en hoja %d)" % (len(alz), len(alz_hoja)))
    if len(alz_hoja) < 2:
        inc("MEDIA", "el detalle de cocina y banos no es solo la planta ampliada: el estudio "
                     "entrega ademas 2 a 4 ALZADOS interiores 1:25 con las etiquetas de acabado")

    # planta de conjunto con retiros acotados
    for v in grupos.get("conjunto", []):
        if not en_hoja.get(v.Id.Value):
            continue
        if _n(d, DB, v, DB.Dimension) < 4:
            inc("MEDIA", "planta de conjunto '%s': el estudio acota los RETIROS a las cuatro "
                         "colindancias" % v.Name)

    # ------------------------------------------------------------------ resumen
    t("\n" + "=" * 84)
    orden = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}
    A.sort(key=lambda z: orden.get(z[0], 3))
    t("INCIDENCIAS: %d  (altas %d, medias %d, bajas %d)"
      % (len(A), sum(1 for x in A if x[0] == "ALTA"), sum(1 for x in A if x[0] == "MEDIA"),
         sum(1 for x in A if x[0] == "BAJA")))
    for sev, m in A:
        t("   [%s] %s" % (sev, m))
    t("\nPENDIENTE DE REVISION HUMANA (no se puede comprobar por codigo):")
    for x in ("firma y sello CODIA de cada proyectista en el cajetin",
              "coherencia entre planos arquitectonicos, estructurales, sanitarios y electricos",
              "que cada marca de seccion y detalle apunte a la lamina correcta",
              "cuadro de areas y de puertas y ventanas",
              "norte, escala grafica y notas generales",
              "impresion de prueba a tamano real para comprobar legibilidad"):
        t("   - %s" % x)
    return "\n".join(R)
