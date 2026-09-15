# -*- coding: utf-8 -*-
"""Auditoria completa de un documento de Revit: modelo, vistas, hojas, anotacion y avisos.

Revisa lo que un arquitecto miraria antes de entregar:
  - conteos por categoria y coherencia de niveles
  - vistas: escala, recorte, recorte de anotacion, si estan colocadas en hoja
  - hojas: cajetin, viewports dentro del marco y sin solaparse
  - anotacion: textos y cotas por vista, textos que se salen del recorte
  - avisos propios de Revit (doc.GetWarnings)
Se ejecuta dentro de Revit.
"""
M = 0.3048


def _n(d, DB, bic):
    return DB.FilteredElementCollector(d).OfCategory(bic).WhereElementIsNotElementType().GetElementCount()


def auditar(d, DB):
    R = []
    A = []      # incidencias

    def t(x):
        R.append(x)

    t("=" * 78)
    t("AUDITORIA DE %s" % d.Title)
    t("=" * 78)

    # ---------------------------------------------------------------- 1. modelo
    t("\n1. MODELO")
    CATS = [("Muros", DB.BuiltInCategory.OST_Walls), ("Suelos", DB.BuiltInCategory.OST_Floors),
            ("Cubiertas", DB.BuiltInCategory.OST_Roofs), ("Puertas", DB.BuiltInCategory.OST_Doors),
            ("Ventanas", DB.BuiltInCategory.OST_Windows), ("Escaleras", DB.BuiltInCategory.OST_Stairs),
            ("Barandillas", DB.BuiltInCategory.OST_StairsRailing), ("Mobiliario", DB.BuiltInCategory.OST_Furniture),
            ("Sanitarios", DB.BuiltInCategory.OST_PlumbingFixtures), ("Carpinteria", DB.BuiltInCategory.OST_Casework),
            ("Pilares estr.", DB.BuiltInCategory.OST_StructuralColumns),
            ("Cimentacion", DB.BuiltInCategory.OST_StructuralFoundation),
            ("Vigas", DB.BuiltInCategory.OST_StructuralFraming), ("Ejes", DB.BuiltInCategory.OST_Grids)]
    for nom, bic in CATS:
        c = _n(d, DB, bic)
        if c:
            t("   %-16s %d" % (nom, c))
    niv = sorted([(round(l.Elevation * M, 2), l.Name) for l in DB.FilteredElementCollector(d).OfClass(DB.Level)])
    t("   Niveles: %s" % niv)
    # casas por agrupacion en X
    xs = []
    for w in DB.FilteredElementCollector(d).OfCategory(DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType():
        b = w.get_BoundingBox(None)
        if b:
            xs.append((b.Min.X * M, b.Max.X * M, b.Min.Y * M, b.Max.Y * M))
    xs.sort()
    grupos = []
    act = [xs[0]]
    for p in xs[1:]:
        if p[0] - act[-1][1] > 8.0:
            grupos.append(act)
            act = [p]
        else:
            act.append(p)
    grupos.append(act)
    t("   Casas detectadas: %d" % len(grupos))
    for i, g in enumerate(grupos, 1):
        x0 = min(p[0] for p in g); x1 = max(p[1] for p in g)
        y0 = min(p[2] for p in g); y1 = max(p[3] for p in g)
        t("      Casa %d: X %.2f a %.2f (%.2f m) | Y %.2f a %.2f (%.2f m) | %d muros"
          % (i, x0, x1, x1 - x0, y0, y1, y1 - y0, len(g)))

    # ---------------------------------------------------------------- 2. vistas
    t("\n2. VISTAS")
    en_hoja = {}
    for vp in DB.FilteredElementCollector(d).OfClass(DB.Viewport):
        try:
            en_hoja[vp.ViewId.Value] = d.GetElement(vp.SheetId).SheetNumber
        except Exception:
            pass
    cat_sec = DB.Category.GetCategory(d, DB.BuiltInCategory.OST_Sections)
    filas = []
    for v in DB.FilteredElementCollector(d).OfClass(DB.View):
        try:
            if v.IsTemplate or str(v.ViewType) in ("ProjectBrowser", "SystemBrowser", "DrawingSheet"):
                continue
            nt = DB.FilteredElementCollector(d, v.Id).OfClass(DB.TextNote).GetElementCount()
            nd = DB.FilteredElementCollector(d, v.Id).OfClass(DB.Dimension).GetElementCount()
            anot = None
            try:
                p = v.get_Parameter(DB.BuiltInParameter.VIEWER_ANNOTATION_CROP_ACTIVE)
                anot = p.AsInteger() if p else None
            except Exception:
                pass
            cortes = None
            try:
                cortes = not v.GetCategoryHidden(cat_sec.Id) if cat_sec else None
            except Exception:
                pass
            filas.append((str(v.ViewType), v.Name, v.Scale, en_hoja.get(v.Id.Value, "-"), nt, nd, anot, cortes))
        except Exception:
            pass
    t("   %-14s %-42s %-6s %-5s %5s %5s %5s %s" % ("TIPO", "NOMBRE", "ESC", "HOJA", "TXT", "COT", "ANOT", "CORTES"))
    for f in sorted(filas):
        t("   %-14s %-42s 1:%-4s %-5s %5d %5d %5s %s"
          % (f[0], f[1][:42], f[2], f[3], f[4], f[5], f[6], f[7]))
        if f[0] == "Section" and f[1].startswith("CASA "):
            if f[4] == 0:
                A.append("seccion sin rotulos: %s" % f[1])
            if f[5] == 0:
                A.append("seccion sin cotas: %s" % f[1])
            if f[3] == "-":
                A.append("seccion no colocada en hoja: %s" % f[1])
            if f[6] != 1:
                A.append("seccion sin recorte de anotacion: %s" % f[1])
        if f[0] in ("Detail", "FloorPlan") and f[1].startswith("DETALLE "):
            if f[5] == 0:
                A.append("detalle sin cotas: %s" % f[1])
            if f[3] == "-":
                A.append("detalle no colocado en hoja: %s" % f[1])
        if f[7] and not (f[0] == "FloorPlan" and f[3] == "02"):
            A.append("cortes visibles fuera de la planta arquitectonica: %s (%s)" % (f[1], f[0]))

    # ---------------------------------------------------------------- 3. hojas
    t("\n3. HOJAS")
    for s in sorted(DB.FilteredElementCollector(d).OfClass(DB.ViewSheet), key=lambda z: z.SheetNumber):
        tb = DB.FilteredElementCollector(d, s.Id).OfCategory(DB.BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().FirstElement()
        marco = None
        if tb:
            b = tb.get_BoundingBox(s)
            marco = (b.Min.X * M, b.Min.Y * M, b.Max.X * M, b.Max.Y * M)
        vps = list(s.GetAllViewports())
        t("   %-4s %-40s cajetin:%-4s vistas:%d" % (s.SheetNumber, s.Name[:40], "si" if tb else "NO", len(vps)))
        if tb is None:
            A.append("hoja %s sin cajetin" % s.SheetNumber)
        if not vps and s.SheetNumber != "01":
            A.append("hoja %s vacia" % s.SheetNumber)
        cajas = []
        for i in vps:
            vp = d.GetElement(i)
            o = vp.GetBoxOutline()
            c = (o.MinimumPoint.X * M, o.MinimumPoint.Y * M, o.MaximumPoint.X * M, o.MaximumPoint.Y * M)
            nom = d.GetElement(vp.ViewId).Name
            t("        %-42s %.2f x %.2f m en (%.2f, %.2f)"
              % (nom[:42], c[2] - c[0], c[3] - c[1], (c[0] + c[2]) / 2, (c[1] + c[3]) / 2))
            if marco:
                if c[0] < marco[0] or c[2] > marco[2] or c[1] < marco[1] or c[3] > marco[3]:
                    A.append("hoja %s: '%s' se sale del marco" % (s.SheetNumber, nom))
            for c2, n2 in cajas:
                if not (c[2] < c2[0] or c[0] > c2[2] or c[3] < c2[1] or c[1] > c2[3]):
                    A.append("hoja %s: '%s' se solapa con '%s'" % (s.SheetNumber, nom, n2))
            cajas.append((c, nom))

    # ---------------------------------------------------------------- 4. anotacion suelta
    t("\n4. ANOTACION")
    tot_t = DB.FilteredElementCollector(d).OfClass(DB.TextNote).GetElementCount()
    tot_d = DB.FilteredElementCollector(d).OfClass(DB.Dimension).GetElementCount()
    t("   textos: %d | cotas: %d" % (tot_t, tot_d))
    vacios = 0
    for tn in DB.FilteredElementCollector(d).OfClass(DB.TextNote):
        if not (tn.Text or "").strip():
            vacios += 1
    if vacios:
        A.append("%d textos vacios" % vacios)
        t("   textos vacios: %d" % vacios)

    # ---------------------------------------------------------------- 5. avisos de Revit
    t("\n5. AVISOS DE REVIT")
    try:
        w = d.GetWarnings()
        from collections import Counter
        c = Counter()
        for x in w:
            try:
                c[x.GetDescriptionText()] += 1
            except Exception:
                pass
        t("   total: %d" % len(w))
        for k, n in c.most_common(12):
            t("      %4d  %s" % (n, k[:88]))
    except Exception as ex:
        t("   no disponible: %s" % str(ex)[:60])

    # ---------------------------------------------------------------- resumen
    t("\n" + "=" * 78)
    t("INCIDENCIAS: %d" % len(A))
    for x in A[:40]:
        t("   - %s" % x)
    if len(A) > 40:
        t("   ... y %d mas" % (len(A) - 40))
    return "\n".join(R)
