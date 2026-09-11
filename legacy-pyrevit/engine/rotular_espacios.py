# -*- coding: utf-8 -*-
"""Rotula espacios en planta: NOMBRE + AREA + N.P.T. en un solo bloque centrado y legible.

Reglas que aplica (son las del estudio, no opcionales):
  - Un unico texto por espacio, tres lineas centradas: nombre, area, N.P.T.
  - El rotulo NO puede caer sobre muros, mobiliario, aparatos, puertas ni su barrido.
    Se busca un hueco libre dentro del espacio con una rejilla de posiciones candidatas.
  - El tamano de letra es proporcional al espacio: se prueba de mayor a menor hasta que
    el bloque cabe en un hueco libre. Si ni el menor cabe, se coloca en el mejor sitio
    posible y se reporta como incidencia.
  - Todo se mide en metros de modelo; el tamano en papel se convierte con la escala de la vista.

Uso dentro de Revit:
    import rotular_espacios as R; reload(R)
    print(R.rotular(doc, DB, vista, npt=u"±0.00"))
    print(R.validar(doc, DB, vista))
"""
M = 0.3048
FT = 1.0 / M

# tamanos de letra en mm de papel, de mayor a menor
# minimo 1.8 mm: por debajo no es legible en impresion. Si no cabe, se coloca igual
# a 1.8 y se reporta como incidencia, en vez de encoger hasta lo ilegible.
TAMANOS = [2.5, 2.2, 2.0, 1.8]
ANCHO_CAR = 0.62      # ancho medio de caracter respecto a la altura de letra
ALTO_LINEA = 1.25     # interlineado
HOLGURA = 0.12        # margen libre alrededor del bloque, en metros

# OJO: no incluir OST_Site ni OST_Parking. La losa del solar abarca toda la parcela y su
# caja marcaria como ocupada cualquier posicion, forzando el tamano de letra al minimo.
CATS_OBST = ("OST_Walls", "OST_Furniture", "OST_Casework", "OST_PlumbingFixtures",
             "OST_SpecialityEquipment", "OST_ElectricalEquipment", "OST_GenericModel",
             "OST_Stairs", "OST_StairsRailing", "OST_Columns", "OST_StructuralColumns")


def _bb(e, vista):
    try:
        b = e.get_BoundingBox(vista)
        if b is None:
            b = e.get_BoundingBox(None)
        if b is None:
            return None
        return (b.Min.X * M, b.Min.Y * M, b.Max.X * M, b.Max.Y * M)
    except Exception:
        return None


def obstaculos(d, DB, vista):
    """Cajas en planta de todo lo que no se puede tapar."""
    out = []
    for nom in CATS_OBST:
        bic = getattr(DB.BuiltInCategory, nom, None)
        if bic is None:
            continue
        try:
            for e in DB.FilteredElementCollector(d, vista.Id).OfCategory(bic).WhereElementIsNotElementType():
                c = _bb(e, vista)
                if c:
                    out.append(c)
        except Exception:
            pass
    # puertas y ventanas: se amplia la caja para cubrir el barrido de la hoja
    for nom, extra in (("OST_Doors", 0.80), ("OST_Windows", 0.10)):
        bic = getattr(DB.BuiltInCategory, nom, None)
        if bic is None:
            continue
        try:
            for e in DB.FilteredElementCollector(d, vista.Id).OfCategory(bic).WhereElementIsNotElementType():
                c = _bb(e, vista)
                if c:
                    out.append((c[0] - extra, c[1] - extra, c[2] + extra, c[3] + extra))
        except Exception:
            pass
    return out


def poligono(r, DB):
    """Contorno de la habitacion como lista de puntos (x, y) en metros."""
    try:
        op = DB.SpatialElementBoundaryOptions()
        bl = r.GetBoundarySegments(op)
        if not bl:
            return None
        mejor = None
        for lazo in bl:
            pts = []
            for s in lazo:
                c = s.GetCurve()
                pts.append((c.GetEndPoint(0).X * M, c.GetEndPoint(0).Y * M))
            if pts and (mejor is None or len(pts) > len(mejor)):
                mejor = pts
        return mejor
    except Exception:
        return None


def dentro(poly, x, y):
    if not poly:
        return True
    n = len(poly)
    d = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            d = not d
        j = i
    return d


def _libre(caja, obst):
    x0, y0, x1, y1 = caja
    for o in obst:
        if not (x1 < o[0] or x0 > o[2] or y1 < o[1] or y0 > o[3]):
            return False
    return True


def _dist_min(caja, obst):
    x0, y0, x1, y1 = caja
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    m = 1e9
    for o in obst:
        dx = max(o[0] - cx, 0, cx - o[2])
        dy = max(o[1] - cy, 0, cy - o[3])
        m = min(m, (dx * dx + dy * dy) ** 0.5)
    return m


def sitio(texto_lineas, escala, obst, poly, cx, cy, radio=3.2, paso=0.16):
    """Devuelve (x, y, tam_mm) del mejor hueco libre, o None si no cabe en ningun sitio."""
    ncar = max(len(s) for s in texto_lineas)
    nlin = len(texto_lineas)
    for tam in TAMANOS:
        w = ncar * ANCHO_CAR * tam * escala / 1000.0 + 2 * HOLGURA
        h = nlin * ALTO_LINEA * tam * escala / 1000.0 + 2 * HOLGURA
        mejor = None
        mejor_d = -1
        k = int(radio / paso)
        for i in range(-k, k + 1):
            for j in range(-k, k + 1):
                x = cx + i * paso
                y = cy + j * paso
                if not dentro(poly, x, y):
                    continue
                caja = (x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)
                if poly:
                    esquinas = sum(1 for ex, ey in ((caja[0], caja[1]), (caja[2], caja[3]),
                                                    (caja[0], caja[3]), (caja[2], caja[1]))
                                   if dentro(poly, ex, ey))
                    if esquinas < 3:      # se admite que asome una esquina, no medio rotulo
                        continue
                if not _libre(caja, obst):
                    continue
                # se prefiere cerca del centro del espacio y lejos de los obstaculos
                dd = _dist_min(caja, obst) - 0.18 * ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if dd > mejor_d:
                    mejor_d = dd
                    mejor = (x, y, tam)
        if mejor:
            return mejor
    return None


def _tipo(d, DB, mm, cache):
    if mm in cache:
        return cache[mm]
    mejor = None
    dif = 1e9
    for tt in DB.FilteredElementCollector(d).OfClass(DB.TextNoteType):
        try:
            v = tt.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * 1000
            if abs(v - mm) < dif:
                dif = abs(v - mm)
                mejor = tt
        except Exception:
            pass
    cache[mm] = mejor
    return mejor


def validar(d, DB, vista):
    """Comprueba que ningun rotulo de espacio pise geometria. Devuelve lista de incidencias."""
    obst = obstaculos(d, DB, vista)
    esc = vista.Scale
    inc = []
    cache = {}
    for tn in DB.FilteredElementCollector(d, vista.Id).OfClass(DB.TextNote):
        s = (tn.Text or "")
        if "N.P.T" not in s:
            continue
        lineas = [x for x in s.replace("\r", "\n").split("\n") if x.strip()]
        # El estudio pone el N.P.T. como una nota SUELTA de 1.4 mm pegada al nombre, y va
        # deliberadamente sobre el dibujo con su flecha al piso. No es un rotulo mal puesto.
        if len(lineas) == 1 and lineas[0].strip().upper().startswith("N.P.T"):
            continue
        tt = d.GetElement(tn.GetTypeId())
        tam = tt.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * 1000
        ncar = max(len(x) for x in lineas)
        w = ncar * ANCHO_CAR * tam * esc / 1000.0
        h = len(lineas) * ALTO_LINEA * tam * esc / 1000.0
        x, y = tn.Coord.X * M, tn.Coord.Y * M
        caja = (x - w / 2.0, y - h, x + w / 2.0, y)
        if not _libre(caja, obst):
            inc.append((lineas[0], round(x, 2), round(y, 2), round(tam, 1)))
    return inc

def ocultar_habitaciones(d, DB, vista):
    """Oculta la categoria Habitaciones y sus subcategorias (Relleno interior y Referencia).

    Ocultar solo la categoria padre no basta: el relleno interior sigue pintando el
    interior de cada habitacion y tapa el dibujo.
    """
    cat = DB.Category.GetCategory(d, DB.BuiltInCategory.OST_Rooms)
    if cat is None:
        return 0
    n = 0
    try:
        if vista.CanCategoryBeHidden(cat.Id):
            vista.SetCategoryHidden(cat.Id, True); n += 1
    except Exception:
        pass
    try:
        for sc in cat.SubCategories:
            try:
                if vista.CanCategoryBeHidden(sc.Id):
                    vista.SetCategoryHidden(sc.Id, True); n += 1
            except Exception:
                pass
    except Exception:
        pass
    return n


def sitio_fuera(texto_lineas, escala, obst, cx, cy, radio_max=7.0, paso=0.25):
    """Hueco libre FUERA del espacio, para rotulos que no caben dentro.

    Se usa con directriz: es lo que hace un delineante cuando el bano es demasiado
    pequeno para meter el rotulo sin taparlo todo.
    """
    ncar = max(len(s) for s in texto_lineas)
    nlin = len(texto_lineas)
    tam = TAMANOS[-1]
    w = ncar * ANCHO_CAR * tam * escala / 1000.0 + 2 * HOLGURA
    h = nlin * ALTO_LINEA * tam * escala / 1000.0 + 2 * HOLGURA
    r = 1.2
    while r <= radio_max:
        n = max(8, int(2 * 3.1416 * r / paso))
        for i in range(n):
            a = 2 * 3.1416 * i / n
            x = cx + r * (a and __import__("math").cos(a) or 1.0)
            y = cy + r * __import__("math").sin(a)
            caja = (x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)
            if _libre(caja, obst):
                return (x, y, tam)
        r += 0.3
    return None


# ---------------------------------------------------------------------------
# Recolocacion de rotulos ya existentes
#
# Se usa cuando cambia la escala de una vista: el tamano del texto en el modelo
# es proporcional a la escala, asi que lo que cabia a 1:50 deja de caber a 1:100.
# No recalcula el area ni el N.P.T.: los conserva del rotulo existente y solo
# vuelve a buscar sitio. La habitacion se crea al vuelo para tener el contorno y
# se borra despues, porque su relleno interior taparia el dibujo.
# ---------------------------------------------------------------------------

def _lineas(tn):
    return [x for x in (tn.Text or "").replace("\r", "\n").split("\n") if x.strip()]


def recolocar(d, DB, vista, altura_calculo=1.20):
    """Vuelve a situar los rotulos NOMBRE/AREA/N.P.T. de una vista. Devuelve un informe."""
    # OJO: ViewPlan no expone GenLevelId en IronPython; se lee por parametro.
    nivel = None
    try:
        nivel = vista.GenLevel
    except Exception:
        nivel = None
    if nivel is None:
        try:
            pl = vista.get_Parameter(DB.BuiltInParameter.PLAN_VIEW_LEVEL)
            if pl:
                for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
                    if l.Name == pl.AsString():
                        nivel = l; break
        except Exception:
            pass
    esc = vista.Scale
    rot = [tn for tn in DB.FilteredElementCollector(d, vista.Id).OfClass(DB.TextNote)
           if "N.P.T" in (tn.Text or "")]
    if not rot:
        return u"%s: no hay rotulos" % vista.Name

    # 1. altura de calculo para que las habitaciones cierren
    if nivel is not None:
        t = DB.Transaction(d, "altura de calculo"); t.Start()
        try:
            pr = nivel.get_Parameter(DB.BuiltInParameter.LEVEL_ROOM_COMPUTATION_HEIGHT)
            if pr and not pr.IsReadOnly:
                pr.Set(altura_calculo / M)
            t.Commit()
        except Exception:
            t.RollBack()

    # 2. una habitacion por rotulo, sembrada en su posicion actual
    datos = []
    t = DB.Transaction(d, "habitaciones temporales"); t.Start()
    creadas = []
    try:
        for tn in rot:
            x, y = tn.Coord.X, tn.Coord.Y
            r = None
            if nivel is not None:
                try:
                    r = d.Create.NewRoom(nivel, DB.UV(x, y))
                except Exception:
                    r = None
            if r is not None:
                creadas.append(r.Id)
            datos.append((tn, r))
        d.Regenerate()
        info = []
        for tn, r in datos:
            poly = poligono(r, DB) if r is not None else None
            area = 0.0
            try:
                area = r.Area * M * M if r is not None else 0.0
            except Exception:
                pass
            info.append((tn, poly, area, tn.Coord.X * M, tn.Coord.Y * M))
        t.Commit()
    except Exception as ex:
        t.RollBack()
        return u"%s: fallo creando habitaciones: %s" % (vista.Name, str(ex)[:80])

    # 3. recolocar de mayor a menor: las estancias grandes eligen primero
    info.sort(key=lambda z: -z[2])
    obst = obstaculos(d, DB, vista)
    cache = {}
    dentro_n = fuera_n = forzado_n = 0
    t = DB.Transaction(d, "recolocar rotulos"); t.Start()
    try:
        for tn, poly, area, x0, y0 in info:
            lin = _lineas(tn)
            if not lin:
                continue
            cx, cy = (x0, y0)
            if poly:
                cx = sum(p[0] for p in poly) / float(len(poly))
                cy = sum(p[1] for p in poly) / float(len(poly))
            if not poly:
                # El espacio no cierra como habitacion (planta abierta, terraza, balcon).
                # NO se mueve: sin contorno, el buscador de hueco libre lo mandaria FUERA
                # de la casa, que es donde no hay obstaculos. Se deja donde lo puso el autor.
                obst.append((x0 - 1.0, y0 - 0.6, x0 + 1.0, y0 + 0.6))
                continue
            r = sitio(lin, esc, obst, poly, cx, cy)
            directriz = False
            if r is None:
                r = sitio_fuera(lin, esc, obst, cx, cy)
                directriz = r is not None
            if r is None:
                r = (cx, cy, TAMANOS[-1])
                forzado_n += 1
            elif directriz:
                fuera_n += 1
            else:
                dentro_n += 1
            x, y, tam = r
            tt = _tipo(d, DB, tam, cache)
            if tt is not None:
                try:
                    tn.ChangeTypeId(tt.Id)
                except Exception:
                    pass
            w = max(len(z) for z in lin) * ANCHO_CAR * tam * esc / 1000.0
            h = len(lin) * ALTO_LINEA * tam * esc / 1000.0
            tn.Coord = DB.XYZ((x) / M, (y + h / 2.0) / M, 0)
            if directriz:
                try:
                    ldr = tn.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_R
                                       if cx < x else DB.TextNoteLeaderTypes.TNLT_STRAIGHT_L)
                    ldr.End = DB.XYZ(cx / M, cy / M, 0)
                except Exception:
                    pass
            obst.append((x - w / 2.0 - HOLGURA, y - h / 2.0 - HOLGURA,
                         x + w / 2.0 + HOLGURA, y + h / 2.0 + HOLGURA))
        t.Commit()
    except Exception as ex:
        t.RollBack()
        return u"%s: fallo recolocando: %s" % (vista.Name, str(ex)[:80])

    # 4. fuera las habitaciones: solo servian para medir
    if creadas:
        t = DB.Transaction(d, "borrar habitaciones"); t.Start()
        try:
            for i in creadas:
                try:
                    d.Delete(i)
                except Exception:
                    pass
            t.Commit()
        except Exception:
            t.RollBack()

    return u"%s 1:%d  rotulos %d | dentro %d | con directriz %d | forzados %d" % (
        vista.Name, esc, len(rot), dentro_n, fuera_n, forzado_n)


def completar_areas(d, DB, vista, altura_calculo=1.20):
    """Anade el area medida a los rotulos que no la llevan.

    Se crea una habitacion temporal en la posicion del rotulo, se lee su superficie y se
    inserta como segunda linea (NOMBRE / AREA / N.P.T.). Si la habitacion no cierra, el
    rotulo se deja como esta y se reporta: es un problema del modelo, no de la anotacion.
    """
    nivel = None
    try:
        nivel = vista.GenLevel
    except Exception:
        nivel = None
    if nivel is None:
        return u"%s: sin nivel asociado" % vista.Name
    t = DB.Transaction(d, "altura de calculo"); t.Start()
    try:
        pr = nivel.get_Parameter(DB.BuiltInParameter.LEVEL_ROOM_COMPUTATION_HEIGHT)
        if pr and not pr.IsReadOnly:
            pr.Set(altura_calculo / M)
        t.Commit()
    except Exception:
        t.RollBack()

    rot = [tn for tn in DB.FilteredElementCollector(d).OfClass(DB.TextNote)
           if tn.OwnerViewId == vista.Id and "N.P.T" in (tn.Text or "")]
    faltan = [tn for tn in rot if u"m²" not in (tn.Text or "")]
    if not faltan:
        return u"%s: los %d rotulos ya llevan area" % (vista.Name, len(rot))

    puestos = []
    sin = []
    t = DB.Transaction(d, "medir y completar areas"); t.Start()
    creadas = []
    try:
        pares = []
        for tn in faltan:
            r = None
            try:
                r = d.Create.NewRoom(nivel, DB.UV(tn.Coord.X, tn.Coord.Y))
            except Exception:
                r = None
            if r is not None:
                creadas.append(r.Id)
            pares.append((tn, r))
        d.Regenerate()
        for tn, r in pares:
            a = 0.0
            try:
                a = r.Area * M * M if r is not None else 0.0
            except Exception:
                a = 0.0
            lin = _lineas(tn)
            if a <= 0.01 or not lin:
                sin.append(lin[0] if lin else "?")
                continue
            resto = [x for x in lin[1:]]
            nuevo = [lin[0], u"%.2f m²" % a] + resto
            tn.Text = u"\r".join(nuevo)
            puestos.append(lin[0])
        t.Commit()
    except Exception as ex:
        t.RollBack()
        return u"%s: fallo midiendo: %s" % (vista.Name, str(ex)[:90])

    if creadas:
        t = DB.Transaction(d, "borrar habitaciones"); t.Start()
        try:
            for i in creadas:
                try:
                    d.Delete(i)
                except Exception:
                    pass
            t.Commit()
        except Exception:
            t.RollBack()
    return u"%s: area anadida a %d rotulos; sin cerrar %d %s" % (
        vista.Name, len(puestos), len(sin), sin[:6])



def ajustar_suave(d, DB, vista, radio=1.3, paso=0.12):
    """Ajuste conservador: solo mueve el rotulo que PISA algo, y poco.

    Es lo que se usa cuando los espacios no cierran como habitaciones y no hay contorno
    fiable: la posicion del autor manda y solo se corrige el choque, buscando hueco en un
    radio corto y bajando el cuerpo de letra si hace falta.
    """
    esc = vista.Scale
    obst = obstaculos(d, DB, vista)
    rot = [tn for tn in DB.FilteredElementCollector(d).OfClass(DB.TextNote)
           if tn.OwnerViewId == vista.Id and "N.P.T" in (tn.Text or "")]
    cache = {}
    movidos = quietos = tercos = fuera_n = 0
    t = DB.Transaction(d, "ajuste suave de rotulos"); t.Start()
    try:
        for tn in rot:
            lin = _lineas(tn)
            if not lin:
                continue
            tt0 = d.GetElement(tn.GetTypeId())
            tam0 = tt0.get_Parameter(DB.BuiltInParameter.TEXT_SIZE).AsDouble() * M * 1000
            ncar = max(len(x) for x in lin)
            x = tn.Coord.X * M
            y = tn.Coord.Y * M - (len(lin) * ALTO_LINEA * tam0 * esc / 1000.0) / 2.0
            def caja(cx, cy, tam):
                w = ncar * ANCHO_CAR * tam * esc / 1000.0
                h = len(lin) * ALTO_LINEA * tam * esc / 1000.0
                return (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0)
            if _libre(caja(x, y, tam0), obst):
                obst.append(caja(x, y, tam0))
                quietos += 1
                continue
            mejor = None
            for tam in [z for z in TAMANOS if z <= tam0] or [TAMANOS[-1]]:
                k = int(radio / paso)
                for i in range(-k, k + 1):
                    for j in range(-k, k + 1):
                        cx, cy = x + i * paso, y + j * paso
                        if _libre(caja(cx, cy, tam), obst):
                            dd = -((cx - x) ** 2 + (cy - y) ** 2)
                            if mejor is None or dd > mejor[0]:
                                mejor = (dd, cx, cy, tam)
                if mejor:
                    break
            if mejor is None:
                # No cabe dentro: se saca fuera con directriz, que es lo que hace un
                # delineante cuando el espacio es demasiado pequeno para el rotulo.
                r = sitio_fuera(lin, esc, obst, x, y, radio_max=4.0)
                if r is None:
                    tercos += 1
                    obst.append(caja(x, y, tam0))
                    continue
                cx, cy, tam = r
                tt = _tipo(d, DB, tam, cache)
                if tt is not None:
                    try:
                        tn.ChangeTypeId(tt.Id)
                    except Exception:
                        pass
                h = len(lin) * ALTO_LINEA * tam * esc / 1000.0
                tn.Coord = DB.XYZ(cx / M, (cy + h / 2.0) / M, 0)
                try:
                    ldr = tn.AddLeader(DB.TextNoteLeaderTypes.TNLT_STRAIGHT_R
                                       if cx > x else DB.TextNoteLeaderTypes.TNLT_STRAIGHT_L)
                    ldr.End = DB.XYZ(x / M, y / M, 0)
                except Exception:
                    pass
                obst.append(caja(cx, cy, tam))
                fuera_n += 1
                continue
            _, cx, cy, tam = mejor
            if abs(tam - tam0) > 0.01:
                tt = _tipo(d, DB, tam, cache)
                if tt is not None:
                    try:
                        tn.ChangeTypeId(tt.Id)
                    except Exception:
                        pass
            h = len(lin) * ALTO_LINEA * tam * esc / 1000.0
            tn.Coord = DB.XYZ(cx / M, (cy + h / 2.0) / M, 0)
            obst.append(caja(cx, cy, tam))
            movidos += 1
        t.Commit()
    except Exception as ex:
        t.RollBack()
        return u"%s: fallo: %s" % (vista.Name, str(ex)[:90])
    return u"%s 1:%d  rotulos %d | ya libres %d | ajustados %d | con directriz %d | sin hueco %d" % (
        vista.Name, esc, len(rot), quietos, movidos, fuera_n, tercos)
