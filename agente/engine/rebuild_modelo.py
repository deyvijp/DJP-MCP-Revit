# -*- coding: utf-8 -*-
"""Reconstruye en OTRA VERSION de Revit el modelo volcado por dump_modelo.py.

Un .rvt nunca baja de version. Este script crea un proyecto NUEVO en la version destino y
rehace los elementos como nativos: niveles, rejillas, materiales, tipos de sistema con sus
capas, muros, suelos y cubiertas. Las fases siguientes (carpinteria, estructura, escaleras,
vistas y hojas) van en funciones aparte para poder ejecutarlas y revisarlas por separado.

Uso (dentro de la version destino, via pyRevit Routes / execute_code):
    import sys; sys.path.append(r"C:\\Users\\deyvi\\Documents\\RevitMCP\\engine")
    import rebuild_modelo; reload(rebuild_modelo)
    print(rebuild_modelo.crear(uidoc.Application.Application, DB,
          "casa_sobrina",
          r"C:\\ProgramData\\Autodesk\\RVT 2024\\Templates\\Spanish\\DefaultESPESP.rte",
          r"C:\\Users\\deyvi\\Downloads\\...\\casa_sobrina_2024.rvt"))

Notas de IronPython aprendidas:
  - `str` ya ES unicode: no decodificar cadenas de Revit.
  - El JSON se lee con codecs en UTF-8.
  - ElementId.Value es Int64: usar DB.ElementId(System.Int64(i)) al construir ids.
"""
import json, os, math, codecs

FT = 1.0 / 0.3048          # metros -> pies
HERE = os.path.dirname(os.path.abspath(__file__))
_LOG = []


def _prog_stub():
    pass


def log(*a):
    m = " ".join(str(x) for x in a)
    _LOG.append(m)
    _prog(m)
    return m


def cargar(slug):
    p = os.path.join(HERE, "built", "modelo_%s.json" % slug)
    f = codecs.open(p, "r", "utf-8")
    try:
        return json.loads(f.read())
    finally:
        f.close()


def P(DB, p):
    return DB.XYZ(p[0] * FT, p[1] * FT, p[2] * FT)


def curva(DB, c, a_prev=None):
    """Reconstruye una curva. a_prev encadena el arranque al final de la curva anterior
    para que CurveLoop.Create no falle por milesimas."""
    if not c:
        return None
    try:
        a = P(DB, c["a"]) if "a" in c else None
        if a_prev is not None and a is not None:
            a = a_prev
        if c["t"] == "line":
            return DB.Line.CreateBound(a, P(DB, c["b"]))
        if c["t"] == "arc":
            return DB.Arc.Create(a, P(DB, c["b"]), P(DB, c["m"]))
        if c["t"] == "poly":
            pts = c["pts"]
            return DB.Line.CreateBound(P(DB, pts[0]), P(DB, pts[-1]))
    except Exception:
        return None
    return None


def bucle(DB, loop):
    """CurveLoop a partir de una lista de curvas serializadas, encadenando extremos."""
    from System.Collections.Generic import List
    cs = []
    prev_end = None
    for c in loop:
        cc = curva(DB, c, prev_end)
        if cc is None:
            return None
        cs.append(cc)
        prev_end = cc.GetEndPoint(1)
    # 2 curvas es valido: un circulo se guarda como dos arcos
    if len(cs) < 2:
        return None
    # cerrar el bucle contra el primer punto (solo si el ultimo tramo es recto:
    # sustituir un arco por una linea deformaria el contorno)
    try:
        p0 = cs[0].GetEndPoint(0)
        pn = cs[-1].GetEndPoint(1)
        if p0.DistanceTo(pn) > 1e-7 and isinstance(cs[-1], DB.Line):
            cs[-1] = DB.Line.CreateBound(cs[-1].GetEndPoint(0), p0)
    except Exception:
        pass
    try:
        return DB.CurveLoop.Create(List[DB.Curve](cs))
    except Exception:
        return None


def _tipo_por_nombre(d, DB, cls, nombre):
    for t in DB.FilteredElementCollector(d).OfClass(cls):
        try:
            # Nunca Element.Name de un tipo: en IronPython falla y, repetido en un
            # bucle, cerro Revit 2025 (0xc00000fd). Solo parametros.
            p = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
            n = p.AsString() if p else None
            if n is None:
                p = t.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME)
                n = p.AsString() if p else None
            if n == nombre:
                return t
        except Exception:
            pass
    return None


def _material(d, DB, nombre, cache):
    if not nombre:
        return DB.ElementId.InvalidElementId
    if nombre in cache:
        return cache[nombre]
    for m in DB.FilteredElementCollector(d).OfClass(DB.Material):
        try:
            # Antes Element.Name.GetValue(m): en IronPython fallaba en cada
            # material (nunca encontraba ninguno) y ese error repetido en un
            # bucle es lo que cerro Revit 2025. El material no es un tipo: .Name.
            if m.Name == nombre:
                cache[nombre] = m.Id
                return m.Id
        except Exception:
            pass
    try:
        mid = DB.Material.Create(d, nombre)
        cache[nombre] = mid
        return mid
    except Exception:
        cache[nombre] = DB.ElementId.InvalidElementId
        return DB.ElementId.InvalidElementId


FUN = {"Structure": "Structure", "Substrate": "Substrate", "Insulation": "Insulation",
       "Finish1": "Finish1", "Finish2": "Finish2", "Membrane": "Membrane", "StructuralDeck": "StructuralDeck"}



def sin_avisos(DB, t):
    """NO USAR. Se conserva como advertencia.

    SetForcedModalHandling(False) + SetDelayedMiniWarnings(True) hacen que Revit aplace la
    resolucion de avisos; al guardar despues falla con "An internal error has occurred" y
    abre un cuadro modal que cuelga la cola de pyRevit Routes. Y un IFailuresPreprocessor
    propio en IronPython bloquea la cola al llamar Revit de vuelta a Python.
    Conclusion: dejar que Revit gestione los avisos por defecto.

    Original:

    IMPORTANTE: no usar un IFailuresPreprocessor propio. Al llamar Revit de vuelta a
    IronPython desde el hilo de la transaccion, la cola de pyRevit Routes se bloquea y hay
    que matar Revit. Basta con desactivar el tratamiento modal y retrasar los mini-avisos.
    """
    try:
        o = t.GetFailureHandlingOptions()
        o.SetForcedModalHandling(False)
        o.SetDelayedMiniWarnings(True)
        o.SetClearAfterRollback(True)
        t.SetFailureHandlingOptions(o)
    except Exception:
        pass
    return t


def _prog(msg):
    """Registro en disco para poder seguir el avance aunque la peticion HTTP expire."""
    try:
        f = codecs.open(os.path.join(HERE, "built", "rebuild_progreso.log"), "a", "utf-8")
        try:
            import datetime
            f.write("%s  %s\n" % (datetime.datetime.now().strftime("%H:%M:%S"), msg))
        finally:
            f.close()
    except Exception:
        pass



def crear(app, DB, slug, plantilla, salida):
    """Fase 1: documento nuevo con niveles, rejillas, materiales, tipos, muros y suelos."""
    import System
    from System.Collections.Generic import List
    del _LOG[:]
    J = cargar(slug)
    # cerrar una reconstruccion anterior del mismo archivo para no acumular documentos
    for dd in list(app.Documents):
        try:
            if dd.PathName and os.path.normcase(dd.PathName) == os.path.normcase(salida):
                dd.Close(False)
        except Exception:
            pass
    d = app.NewProjectDocument(plantilla)
    t = DB.Transaction(d, "Reconstruir modelo")
    t.Start()
    try:
        # ------------------------------------------------------------ niveles
        niveles = {}
        exist = {}
        for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
            exist[round(l.Elevation, 6)] = l
        usados = []
        for n in J["niveles"]:
            z = n["z"] * FT
            lv = exist.get(round(z, 6))
            if lv is None:
                lv = DB.Level.Create(d, z)
            try:
                lv.Name = n["nombre"]
            except Exception:
                pass
            niveles[n["nombre"]] = lv
            usados.append(lv.Id.Value)
        # borrar niveles sobrantes de la plantilla
        for l in list(DB.FilteredElementCollector(d).OfClass(DB.Level)):
            if l.Id.Value not in usados:
                try:
                    d.Delete(l.Id)
                except Exception:
                    pass
        log("niveles:", len(niveles))

        # ------------------------------------------------------------ rejillas
        ng = 0
        for g in J.get("rejillas", []):
            try:
                c = curva(DB, g["curva"])
                if c is None:
                    continue
                gr = DB.Grid.Create(d, c)
                try:
                    gr.Name = g["nombre"]
                except Exception:
                    pass
                ng += 1
            except Exception:
                pass
        log("rejillas:", ng)

        # ------------------------------------------------------------ materiales usados
        cache = {}
        usados_mat = set()
        for clave in ("muro", "suelo", "cubierta"):
            for tt in J["tipos"].get(clave, []):
                for c in (tt.get("capas") or []):
                    if c.get("mat"):
                        usados_mat.add(c["mat"])
        for nm in usados_mat:
            _material(d, DB, nm, cache)
        log("materiales:", len(cache))

        # ------------------------------------------------------------ tipos de muro y suelo
        def capas_cs(capas, horizontal=False):
            lst = List[DB.CompoundStructureLayer]()
            for c in capas:
                fn = getattr(DB.MaterialFunctionAssignment, FUN.get(c.get("fun"), "Structure"))
                lst.Add(DB.CompoundStructureLayer(c["e"] * FT, fn, _material(d, DB, c.get("mat"), cache)))
            # el metodo estatico se llama CreateSimpleCompoundStructure (no CreateCompoundStructure)
            cs = DB.CompoundStructure.CreateSimpleCompoundStructure(lst)
            if horizontal:
                # suelos y cubiertas exigen EndCap = NoEndCap; con el de muro Revit rechaza la capa
                try:
                    cs.EndCap = DB.EndCapCondition.NoEndCap
                except Exception:
                    pass
            return cs

        def base_tipo(cls, curtain=False):
            """Tipo base del que duplicar. Para suelos hay que evitar los tipos de losa de
            cimentacion: si se duplica uno, los suelos nacen en la categoria
            'Cimentacion estructural' en vez de 'Suelos' y descuadran las mediciones."""
            alt = None
            for x in DB.FilteredElementCollector(d).OfClass(cls):
                try:
                    if cls is DB.WallType:
                        if (str(x.Kind) == "Curtain") == curtain:
                            return x
                    elif cls is DB.FloorType:
                        if not getattr(x, "IsFoundationSlab", False):
                            return x
                        alt = alt or x
                    else:
                        return x
                except Exception:
                    pass
            return alt

        tipos_muro = {}
        need_m = set(w["tipo"] for w in J["muros"] if w.get("tipo"))
        for tt in J["tipos"]["muro"]:
            if tt["nombre"] not in need_m:
                continue
            cur = (tt.get("clase") == "Curtain")
            ex = _tipo_por_nombre(d, DB, DB.WallType, tt["nombre"])
            if ex is None:
                b = base_tipo(DB.WallType, cur)
                if b is None:
                    continue
                try:
                    ex = b.Duplicate(tt["nombre"])
                except Exception:
                    ex = b
            if not cur and tt.get("capas"):
                try:
                    ex.SetCompoundStructure(capas_cs(tt["capas"]))
                except Exception as e2:
                    log("  capas muro", tt["nombre"], str(e2)[:60])
            tipos_muro[tt["nombre"]] = ex
        log("tipos de muro:", len(tipos_muro))

        tipos_suelo = {}
        need_s = set(f["tipo"] for f in J["suelos"] if f.get("tipo"))
        for tt in J["tipos"]["suelo"]:
            if tt["nombre"] not in need_s:
                continue
            ex = _tipo_por_nombre(d, DB, DB.FloorType, tt["nombre"])
            if ex is None:
                b = base_tipo(DB.FloorType)
                if b is None:
                    continue
                try:
                    ex = b.Duplicate(tt["nombre"])
                except Exception:
                    ex = b
            if tt.get("capas"):
                try:
                    ex.SetCompoundStructure(capas_cs(tt["capas"], True))
                except Exception as e2:
                    log("  capas suelo", tt["nombre"], str(e2)[:60])
            tipos_suelo[tt["nombre"]] = ex
        log("tipos de suelo:", len(tipos_suelo))

        # ------------------------------------------------------------ muros
        mapa_muros = {}
        nw = err = 0
        for w in J["muros"]:
            try:
                c = curva(DB, w["curva"])
                lv = niveles.get(w.get("nivel"))
                tp = tipos_muro.get(w.get("tipo"))
                if c is None or lv is None or tp is None:
                    err += 1
                    continue
                alto = w.get("alto") or 3.0
                nw_ = DB.Wall.Create(d, c, tp.Id, lv.Id, alto * FT,
                                     (w.get("base_off") or 0.0) * FT, bool(w.get("flip")),
                                     bool(w.get("estructural")))
                sup = niveles.get(w.get("nivel_sup"))
                if sup is not None:
                    try:
                        nw_.get_Parameter(DB.BuiltInParameter.WALL_HEIGHT_TYPE).Set(sup.Id)
                        if w.get("top_off"):
                            nw_.get_Parameter(DB.BuiltInParameter.WALL_TOP_OFFSET).Set(w["top_off"] * FT)
                    except Exception:
                        pass
                if w.get("delimita") is not None:
                    try:
                        nw_.get_Parameter(DB.BuiltInParameter.WALL_ATTR_ROOM_BOUNDING).Set(int(w["delimita"]))
                    except Exception:
                        pass
                mapa_muros[w["id"]] = nw_.Id.Value
                nw += 1
            except Exception as e2:
                err += 1
                if err < 4:
                    log("  muro ERR", str(e2)[:80])
        log("muros:", nw, "fallos:", err)

        # ------------------------------------------------------------ suelos
        nf = errf = 0
        for f in J["suelos"]:
            try:
                lv = niveles.get(f.get("nivel"))
                tp = tipos_suelo.get(f.get("tipo"))
                if lv is None or tp is None or not f.get("perfil"):
                    errf += 1
                    continue
                loops = List[DB.CurveLoop]()
                ok = True
                for lp in f["perfil"]:
                    cl = bucle(DB, lp)
                    if cl is None:
                        ok = False
                        break
                    loops.Add(cl)
                if not ok or loops.Count == 0:
                    errf += 1
                    log("  suelo sin contorno valido: id", f.get("id"), f.get("tipo"), "bucles", len(f["perfil"]))
                    continue
                fl = DB.Floor.Create(d, loops, tp.Id, lv.Id)
                if f.get("offset"):
                    try:
                        fl.get_Parameter(DB.BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).Set(f["offset"] * FT)
                    except Exception:
                        pass
                nf += 1
            except Exception as e2:
                errf += 1
                if errf < 4:
                    log("  suelo ERR", str(e2)[:80])
        log("suelos:", nf, "fallos:", errf)
        t.Commit()
        # el mapa id_2025 -> id_2024 de muros hace falta para alojar puertas y ventanas
        mp = os.path.join(HERE, "built", "mapa_%s_2024.json" % slug)
        fm = codecs.open(mp, "w", "utf-8")
        try:
            fm.write(json.dumps({"muros": dict((str(k), int(v)) for k, v in mapa_muros.items())}))
        finally:
            fm.close()
        log("mapa de muros:", len(mapa_muros))
    except Exception as ex:
        import traceback
        log("FALLO:", traceback.format_exc()[-400:])
        try:
            t.RollBack()
        except Exception:
            pass
        try:
            d.Close(False)
        except Exception:
            pass
        return "\n".join(_LOG)

    try:
        # borrar el destino antes de guardar: SaveAs con OverwriteExistingFile sobre un .rvt
        # de otra "estirpe" (creado por otro documento) lanza "An internal error has occurred"
        if os.path.isfile(salida):
            try:
                os.remove(salida)
            except Exception as e4:
                log("no se pudo borrar el destino:", str(e4)[:70])
        so = DB.SaveAsOptions()
        so.OverwriteExistingFile = True
        d.SaveAs(salida, so)
        log("GUARDADO:", salida)
        # cerrar siempre: un documento creado con NewProjectDocument que queda abierto sin
        # ventana bloquea la cola de peticiones de pyRevit en la siguiente ejecucion
        try:
            d.Close(False)
        except Exception as e3:
            log("cerrar ERR", str(e3)[:80])
    except Exception as ex:
        log("guardar ERR", str(ex)[:120])
        try:
            d.Close(False)   # no dejar documentos huerfanos: bloquean guardados posteriores
        except Exception:
            pass
    return "\n".join(_LOG)


# ==================================================================== fase 2: familias
def _mapa(slug):
    p = os.path.join(HERE, "built", "mapa_%s_2024.json" % slug)
    f = codecs.open(p, "r", "utf-8")
    try:
        return json.loads(f.read())
    finally:
        f.close()


def _simbolo(d, DB, nombre_fam, nombre_tipo=None):
    for s in DB.FilteredElementCollector(d).OfClass(DB.FamilySymbol):
        try:
            if s.Family.Name != nombre_fam:
                continue
            if nombre_tipo is None:
                return s
            n = s.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()
            if n == nombre_tipo:
                return s
        except Exception:
            pass
    return None


def completar(app, DB, slug, archivo, carpeta_fam):
    """Fase 2: genera y carga las familias que faltan en la version destino y coloca
    puertas, ventanas, pilares, vigas y zapatas.

    Cada elemento va en SU PROPIA transaccion. Motivo: si un solo hueco provoca el error
    "No es posible cortar del muro el ejemplar de ..." (por ejemplo una ventana de 5 m en un
    muro mas bajo), Revit muestra un cuadro que no se puede ignorar y anula la transaccion
    entera: con una sola transaccion se perderian los 85 huecos por culpa de uno.
    """
    import System
    import familias_2024
    reload(familias_2024)
    del _LOG[:]
    J = cargar(slug)
    MP = _mapa(slug)["muros"]

    # ---- 1) generar los .rfa necesarios
    hechos = {}

    def rfa(clave, fn, *a):
        if clave in hechos:
            return hechos[clave]
        ruta = os.path.join(carpeta_fam, clave + ".rfa")
        if not os.path.isfile(ruta):
            try:
                fn(app, DB, ruta, *a)
            except Exception as ex:
                log("  familia ERR", clave, str(ex)[:90])
                hechos[clave] = None
                return None
        hechos[clave] = ruta
        return ruta

    huecos = J["huecos"]
    for h in huecos:
        if not h.get("ancho") or not h.get("alto"):
            continue
        nm = "%s %gx%g" % (h["familia"], round(h["ancho"] * 100), round(h["alto"] * 100))
        if h["clase"] == "puerta":
            rfa(nm, familias_2024.puerta, h["ancho"], h["alto"], True,
                "esliz" in h["familia"] or "oulis" in h["familia"])
        else:
            rfa(nm, familias_2024.ventana, h["ancho"], h["alto"])
    est = [f for f in J["familias"] if f["clase"] in ("pilar", "viga", "zapata")]
    for f in est:
        if f["clase"] == "pilar":
            rfa("Pilar 30x30", familias_2024.pilar, 0.30, 0.30, 3.0)
        elif f["clase"] == "viga":
            rfa("Viga 25x40", familias_2024.viga, 0.25, 0.40, 5.0)
        elif "combinada" in f["familia"].lower():
            rfa("Zapata combinada 120x250x30", familias_2024.zapata, 1.20, 2.50, 0.30)
        else:
            rfa("Zapata aislada 120x120x30", familias_2024.zapata, 1.20, 1.20, 0.30)
    log("familias generadas:", len([v for v in hechos.values() if v]), "de", len(hechos))
    _prog("-> abriendo proyecto")

    # ---- 2) documento
    d = None
    for dd in list(app.Documents):
        try:
            if dd.PathName and os.path.normcase(dd.PathName) == os.path.normcase(archivo):
                d = dd
        except Exception:
            pass
    activo = d is not None
    if d is None:
        d = app.OpenDocumentFile(archivo)

    def tx(nombre, fn):
        """Ejecuta fn dentro de su propia transaccion. Devuelve True solo si se confirmo."""
        t = DB.Transaction(d, nombre)
        try:
            t.Start()
            fn()
            st = t.Commit()
            return str(st) == "Committed"
        except Exception:
            try:
                t.RollBack()
            except Exception:
                pass
            return False

    # ---- 3) cargar familias
    cargadas = [0]

    def _load():
        for clave, ruta in hechos.items():
            if not ruta:
                continue
            try:
                if _simbolo(d, DB, clave) is None and d.LoadFamily(ruta):
                    cargadas[0] += 1
            except Exception as ex:
                log("  cargar ERR", clave, str(ex)[:70])
    tx("Cargar familias", _load)
    log("familias cargadas:", cargadas[0])
    _prog("-> colocando huecos")

    niveles = {}
    for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
        try:
            niveles[l.Name] = l
        except Exception:
            pass

    def sym(clave):
        s = _simbolo(d, DB, clave)
        if s is not None and not s.IsActive:
            def _act():
                s.Activate()
                d.Regenerate()   # dentro de la transaccion: fuera lanza "Modification forbidden"
            tx("Activar tipo", _act)
        return s

    # ---- 4) puertas y ventanas, una transaccion cada una
    nh = errh = 0
    fallidos = []
    for h in huecos:
        if not h.get("ancho") or not h.get("alto") or not h.get("pt"):
            errh += 1
            continue
        clave = "%s %gx%g" % (h["familia"], round(h["ancho"] * 100), round(h["alto"] * 100))
        s = sym(clave)
        nid = MP.get(str(h.get("host")))
        lv = niveles.get(h.get("nivel"))
        if s is None or nid is None or lv is None:
            errh += 1
            continue
        caja = {}

        def _poner():
            muro = d.GetElement(DB.ElementId(System.Int64(int(nid))))
            fi = d.Create.NewFamilyInstance(P(DB, h["pt"]), s, muro, lv,
                                            DB.Structure.StructuralType.NonStructural)
            if h.get("alfeizar"):
                try:
                    fi.get_Parameter(DB.BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM).Set(h["alfeizar"] * FT)
                except Exception:
                    pass
            caja["id"] = fi.Id
        if tx("Colocar hueco", _poner):
            nh += 1
            # los giros de hoja van aparte: si fallan no arrastran el hueco
            def _girar():
                fi = d.GetElement(caja["id"])
                if bool(h.get("flip_cara")) != bool(fi.FacingFlipped):
                    fi.flipFacing()
                if bool(h.get("flip_mano")) != bool(fi.HandFlipped):
                    fi.flipHand()
            tx("Girar hoja", _girar)
        else:
            errh += 1
            fallidos.append(clave)
    log("puertas y ventanas:", nh, "fallos:", errh)
    if fallidos:
        import collections
        log("  no encajaron:", dict(collections.Counter(fallidos)))
    _prog("-> colocando estructura")

    # ---- 5) estructura
    ST = DB.Structure.StructuralType
    cnt = {"pilar": 0, "viga": 0, "zapata": 0}
    erre = 0
    for f in est:
        clave = ("Pilar 30x30" if f["clase"] == "pilar" else
                 "Viga 25x40" if f["clase"] == "viga" else
                 ("Zapata combinada 120x250x30" if "combinada" in f["familia"].lower()
                  else "Zapata aislada 120x120x30"))
        s = sym(clave)
        if s is None:
            erre += 1
            continue

        def _poner_est():
            if f["clase"] == "pilar":
                lb = niveles.get(f.get("nivel_base") or f.get("nivel"))
                lt = niveles.get(f.get("nivel_top"))
                pt = f["pt"]
                fi = d.Create.NewFamilyInstance(P(DB, [pt[0], pt[1], 0.0]), s, lb, ST.Column)
                zb = f.get("z_base") or 0.0
                ztop = f.get("z_top") or 0.0
                base = lb.Elevation / FT + zb
                top = (lt.Elevation / FT + ztop) if lt is not None else base + 3.0
                try:
                    fi.get_Parameter(DB.BuiltInParameter.FAMILY_BASE_LEVEL_OFFSET_PARAM).Set(zb * FT)
                except Exception:
                    pass
                ph = fi.LookupParameter("h")
                if ph is not None:
                    ph.Set(max(0.3, top - base) * FT)
                if f.get("rot"):
                    ax = DB.Line.CreateBound(P(DB, [pt[0], pt[1], 0.0]), P(DB, [pt[0], pt[1], 1.0]))
                    DB.ElementTransformUtils.RotateElement(d, fi.Id, ax, math.radians(f["rot"]))
            elif f["clase"] == "viga":
                c = curva(DB, f.get("curva"))
                lv = niveles.get(u"Cimentaci\u00f3n") or list(niveles.values())[0]
                fi = d.Create.NewFamilyInstance(c, s, lv, ST.Beam)
                pl = fi.LookupParameter("L")
                if pl is not None:
                    pl.Set(c.Length)
            else:
                lv = niveles.get(f.get("nivel")) or list(niveles.values())[0]
                pt = f["pt"]
                fi = d.Create.NewFamilyInstance(P(DB, [pt[0], pt[1], 0.0]), s, lv, ST.Footing)
                try:
                    fi.get_Parameter(DB.BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM).Set(
                        (pt[2] - lv.Elevation / FT) * FT)
                except Exception:
                    pass
                if f.get("rot"):
                    ax = DB.Line.CreateBound(P(DB, [pt[0], pt[1], 0.0]), P(DB, [pt[0], pt[1], 1.0]))
                    DB.ElementTransformUtils.RotateElement(d, fi.Id, ax, math.radians(f["rot"]))
        if tx("Colocar estructura", _poner_est):
            cnt[f["clase"]] += 1
        else:
            erre += 1
    log("pilares:", cnt["pilar"], "vigas:", cnt["viga"], "zapatas:", cnt["zapata"], "fallos:", erre)

    # ---- 6) guardar
    try:
        d.Save()
        log("GUARDADO:", archivo)
        if not activo:
            try:
                d.Close(False)
            except Exception:
                pass
    except Exception as ex:
        log("guardar ERR", str(ex)[:110])
    return "\n".join(_LOG)


# ==================================================================== fase 3: vistas, hojas y anotacion
def _vft(d, DB, familia):
    for x in DB.FilteredElementCollector(d).OfClass(DB.ViewFamilyType):
        try:
            if x.ViewFamily == familia:
                return x
        except Exception:
            pass
    return None


def documentar(app, DB, slug, archivo, carpeta_fam):
    """Fase 3: plantas, secciones, hojas con cajetin, textos y regiones rellenadas.

    Las COTAS no se traspasan: dependen de referencias de geometria concretas de cada
    elemento y no hay forma fiable de reconstruirlas; se rehacen en destino.
    """
    import System
    from System.Collections.Generic import List
    del _LOG[:]
    J = cargar(slug)
    d = None
    for dd in list(app.Documents):
        try:
            if dd.PathName and os.path.normcase(dd.PathName) == os.path.normcase(archivo):
                d = dd
        except Exception:
            pass
    activo = d is not None
    if d is None:
        d = app.OpenDocumentFile(archivo)

    def tx(nombre, fn):
        t = DB.Transaction(d, nombre)
        try:
            t.Start()
            r = fn()
            st = t.Commit()
            return r if str(st) == "Committed" else None
        except Exception as ex:
            try:
                t.RollBack()
            except Exception:
                pass
            return None

    niveles = {}
    for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
        try:
            niveles[l.Name] = l
        except Exception:
            pass
    existentes = {}
    for v in DB.FilteredElementCollector(d).OfClass(DB.View):
        try:
            if not v.IsTemplate:
                existentes[v.Name] = v
        except Exception:
            pass

    FAM = {"FloorPlan": DB.ViewFamily.FloorPlan, "CeilingPlan": DB.ViewFamily.CeilingPlan,
           "EngineeringPlan": DB.ViewFamily.StructuralPlan, "Section": DB.ViewFamily.Section,
           "Elevation": DB.ViewFamily.Elevation, "ThreeD": DB.ViewFamily.ThreeDimensional}
    creadas = {}
    nplan = nsec = 0
    for v in J["vistas"]:
        nom = v["nombre"]
        if nom in existentes:
            creadas[nom] = existentes[nom]
            continue
        tipo = v["tipo"]
        vft = _vft(d, DB, FAM.get(tipo, DB.ViewFamily.FloorPlan))
        if vft is None:
            continue

        def _crear():
            if tipo in ("FloorPlan", "CeilingPlan", "EngineeringPlan"):
                lv = niveles.get(v.get("nivel"))
                if lv is None:
                    return None
                nv = DB.ViewPlan.Create(d, vft.Id, lv.Id)
            elif tipo == "Section":
                c = v.get("crop")
                if not c:
                    return None
                bb = DB.BoundingBoxXYZ()
                tr = DB.Transform.Identity
                tr.Origin = P(DB, c["origen"])
                tr.BasisX = DB.XYZ(c["bx"][0], c["bx"][1], c["bx"][2])
                tr.BasisY = DB.XYZ(c["by"][0], c["by"][1], c["by"][2])
                tr.BasisZ = DB.XYZ(c["bz"][0], c["bz"][1], c["bz"][2])
                bb.Transform = tr
                bb.Min = P(DB, c["min"])
                bb.Max = P(DB, c["max"])
                nv = DB.ViewSection.CreateSection(d, vft.Id, bb)
            elif tipo == "ThreeD":
                nv = DB.View3D.CreateIsometric(d, vft.Id)
            else:
                return None
            try:
                nv.Name = nom
            except Exception:
                pass
            try:
                nv.Scale = v.get("escala") or 100
            except Exception:
                pass
            return nv
        nv = tx("Crear vista", _crear)
        if nv is not None:
            creadas[nom] = nv
            if tipo == "Section":
                nsec += 1
            else:
                nplan += 1
    log("vistas creadas:", nplan, "plantas/3D +", nsec, "secciones (de", len(J["vistas"]), ")")

    # ---- cajetin y hojas
    import familias_2024
    reload(familias_2024)
    caj = None
    for s in DB.FilteredElementCollector(d).OfClass(DB.FamilySymbol):
        try:
            if s.Category and s.Category.Id.Value == int(DB.BuiltInCategory.OST_TitleBlocks):
                caj = s
                break
        except Exception:
            pass
    if caj is None:
        try:
            ruta = os.path.join(carpeta_fam, "Cajetin 24x36.rfa")
            if not os.path.isfile(ruta):
                familias_2024.cajetin(app, DB, ruta, 0.9144, 0.6096)
            tx("Cargar cajetin", lambda: d.LoadFamily(ruta))
            for s in DB.FilteredElementCollector(d).OfClass(DB.FamilySymbol):
                try:
                    if s.Category and s.Category.Id.Value == int(DB.BuiltInCategory.OST_TitleBlocks):
                        caj = s
                        break
                except Exception:
                    pass
        except Exception as ex:
            log("  cajetin ERR", str(ex)[:80])
    nh = nvp = 0
    hojas_exist = {}
    for sh in DB.FilteredElementCollector(d).OfClass(DB.ViewSheet):
        try:
            hojas_exist[sh.SheetNumber] = sh
        except Exception:
            pass
    for h in J["hojas"]:
        sh = hojas_exist.get(h["numero"])
        if sh is None:
            def _hoja():
                s2 = DB.ViewSheet.Create(d, caj.Id if caj else DB.ElementId.InvalidElementId)
                s2.SheetNumber = h["numero"]
                s2.Name = h["nombre"]
                return s2
            sh = tx("Crear hoja", _hoja)
            if sh is None:
                continue
            nh += 1
        for vp in h.get("vistas", []):
            v = creadas.get(vp.get("vista"))
            if v is None:
                continue
            def _vp():
                if DB.Viewport.CanAddViewToSheet(d, sh.Id, v.Id):
                    DB.Viewport.Create(d, sh.Id, v.Id, P(DB, vp["centro"]))
                    return True
                return None
            if tx("Colocar vista en hoja", _vp):
                nvp += 1
    log("hojas:", nh, "| vistas colocadas:", nvp)

    # ---- textos y regiones
    tid = d.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)
    nt = 0
    for t_ in J["textos"]:
        v = creadas.get(t_.get("vista"))
        if v is None or not t_.get("txt"):
            continue
        def _txt():
            DB.TextNote.Create(d, v.Id, P(DB, t_["pt"]), t_["txt"].replace("\r", "\n"), tid)
            return True
        if tx("Texto", _txt):
            nt += 1
    log("textos:", nt, "de", len(J["textos"]))

    frt = None
    for x in DB.FilteredElementCollector(d).OfClass(DB.FilledRegionType):
        frt = x
        break
    nr = 0
    if frt is not None:
        for r in J["regiones"]:
            v = creadas.get(r.get("vista"))
            if v is None:
                continue
            def _reg():
                loops = List[DB.CurveLoop]()
                for lp in r["bucles"]:
                    cl = bucle(DB, lp)
                    if cl is None:
                        return None
                    loops.Add(cl)
                if loops.Count == 0:
                    return None
                DB.FilledRegion.Create(d, frt.Id, v.Id, loops)
                return True
            if tx("Region", _reg):
                nr += 1
    log("regiones:", nr, "de", len(J["regiones"]))
    log("COTAS NO TRASPASADAS:", "las", 773, "cotas dependen de referencias de geometria y se rehacen en destino")

    try:
        d.Save()
        log("GUARDADO:", archivo)
        if not activo:
            try:
                d.Close(False)
            except Exception:
                pass
    except Exception as ex:
        log("guardar ERR", str(ex)[:110])
    return "\n".join(_LOG)


def rehacer_estructura(app, DB, slug, archivo, carpeta_fam):
    """Borra la estructura colocada y la vuelve a poner con familias de medida exacta.

    Correcciones respecto al primer intento:
      - pilares: una familia por altura (la parametrica no funciono en 2024)
      - vigas: una familia por longitud, centrada en el origen
      - zapatas: solido hacia abajo desde el punto de insercion
    """
    import System
    import familias_2024
    reload(familias_2024)
    del _LOG[:]
    J = cargar(slug)
    est = [f for f in J["familias"] if f["clase"] in ("pilar", "viga", "zapata")]

    d = None
    for dd in list(app.Documents):
        try:
            if dd.PathName and os.path.normcase(dd.PathName) == os.path.normcase(archivo):
                d = dd
        except Exception:
            pass
    activo = d is not None
    if d is None:
        d = app.OpenDocumentFile(archivo)

    def tx(nombre, fn):
        """Devuelve True si la transaccion se confirmo. OJO: no devolver el valor de fn(),
        porque una funcion sin return da None y se contaria como fallo aunque haya ido bien."""
        t = DB.Transaction(d, nombre)
        try:
            t.Start()
            r = fn()
            st = t.Commit()
            if str(st) != "Committed":
                return None
            return True if r is None else r
        except Exception:
            try:
                t.RollBack()
            except Exception:
                pass
            return None

    # ---- borrar la estructura anterior
    from System.Collections.Generic import List
    ids = List[DB.ElementId]()
    for bic in (DB.BuiltInCategory.OST_StructuralColumns, DB.BuiltInCategory.OST_StructuralFoundation,
                DB.BuiltInCategory.OST_StructuralFraming):
        for e in DB.FilteredElementCollector(d).OfCategory(bic).WhereElementIsNotElementType():
            ids.Add(e.Id)
    n_borr = ids.Count
    tx("Borrar estructura", lambda: d.Delete(ids))
    log("estructura anterior borrada:", n_borr)

    # ---- familias con la medida exacta
    def clave_de(f):
        if f["clase"] == "pilar":
            h = round(f["caja"][5] - f["caja"][2], 2) if f.get("caja") else 3.0
            return ("Pilar 30x30 h%d" % round(h * 100), h)
        if f["clase"] == "viga":
            a, b = f["curva"]["a"], f["curva"]["b"]
            L = round(math.hypot(b[0] - a[0], b[1] - a[1]), 3)
            return ("Viga 25x40 L%d" % round(L * 100), L)
        if "combinada" in f["familia"].lower():
            return ("Zapata combinada 120x250x30", None)
        return ("Zapata aislada 120x120x30", None)

    hechos = {}
    for f in est:
        clave, med = clave_de(f)
        if clave in hechos:
            continue
        ruta = os.path.join(carpeta_fam, clave + ".rfa")
        if not os.path.isfile(ruta):
            try:
                if f["clase"] == "pilar":
                    familias_2024.pilar(app, DB, ruta, 0.30, 0.30, med)
                elif f["clase"] == "viga":
                    familias_2024.viga(app, DB, ruta, 0.25, 0.40, med)
                elif "combinada" in clave:
                    familias_2024.zapata(app, DB, ruta, 1.20, 2.50, 0.30)
                else:
                    familias_2024.zapata(app, DB, ruta, 1.20, 1.20, 0.30)
            except Exception as ex:
                log("  familia ERR", clave, str(ex)[:80])
                hechos[clave] = None
                continue
        hechos[clave] = ruta
    log("familias de estructura:", len([v for v in hechos.values() if v]))

    def _load():
        for clave, ruta in hechos.items():
            if ruta and _simbolo(d, DB, clave) is None:
                d.LoadFamily(ruta)
    tx("Cargar familias de estructura", _load)

    niveles = {}
    for l in DB.FilteredElementCollector(d).OfClass(DB.Level):
        try:
            niveles[l.Name] = l
        except Exception:
            pass

    def sym(clave):
        s = _simbolo(d, DB, clave)
        if s is not None and not s.IsActive:
            def _a():
                s.Activate()
                d.Regenerate()
            tx("Activar", _a)
        return s

    ST = DB.Structure.StructuralType
    cnt = {"pilar": 0, "viga": 0, "zapata": 0}
    erre = 0
    for f in est:
        clave, med = clave_de(f)
        s = sym(clave)
        if s is None:
            erre += 1
            continue
        caja = {}

        def _poner():
            if f["clase"] == "viga":
                c = curva(DB, f["curva"])
                lv = niveles.get(f.get("nivel")) or list(niveles.values())[0]
                fi = d.Create.NewFamilyInstance(c, s, lv, ST.Beam)
                # sin esto Revit justifica la viga por su cara superior y la baja medio canto
                for bip, val in ((DB.BuiltInParameter.Z_JUSTIFICATION, 3),
                                 (DB.BuiltInParameter.Y_JUSTIFICATION, 3)):
                    try:
                        pp = fi.get_Parameter(bip)
                        if pp is not None and not pp.IsReadOnly:
                            pp.Set(val)
                    except Exception:
                        pass
            else:
                pt = f["pt"]
                lv = niveles.get(f.get("nivel_base") or f.get("nivel")) or list(niveles.values())[0]
                tipo = ST.Column if f["clase"] == "pilar" else ST.Footing
                # el pilar se coloca a su cota real: pasar z=0 lo deja apoyado en el nivel 0
                zbase = f["caja"][2] if (f["clase"] == "pilar" and f.get("caja")) else 0.0
                fi = d.Create.NewFamilyInstance(P(DB, [pt[0], pt[1], zbase]), s, lv, tipo)
                caja["id"] = fi.Id
                caja["z"] = pt[2] if f["clase"] == "zapata" else (f["caja"][2] if f.get("caja") else pt[2])
                caja["lv"] = lv
                if f.get("rot"):
                    ax = DB.Line.CreateBound(P(DB, [pt[0], pt[1], 0.0]), P(DB, [pt[0], pt[1], 1.0]))
                    DB.ElementTransformUtils.RotateElement(d, fi.Id, ax, math.radians(f["rot"]))
        if not tx("Colocar", _poner):
            erre += 1
            continue
        # ajustar la cota real midiendo la caja: es la unica forma fiable de dejarla donde iba
        if caja.get("id"):
            def _ajustar():
                fi = d.GetElement(caja["id"])
                b = fi.get_BoundingBox(None)
                if b is None:
                    return True
                actual = b.Min.Z * 0.3048 if f["clase"] == "pilar" else b.Max.Z * 0.3048
                objetivo = caja["z"]
                dz = objetivo - actual
                if abs(dz) > 0.002:
                    DB.ElementTransformUtils.MoveElement(d, fi.Id, DB.XYZ(0, 0, dz * FT))
                return True
            tx("Ajustar cota", _ajustar)
        cnt[f["clase"]] += 1
    log("pilares:", cnt["pilar"], "vigas:", cnt["viga"], "zapatas:", cnt["zapata"], "fallos:", erre)

    try:
        d.Save()
        log("GUARDADO:", archivo)
        if not activo:
            try:
                d.Close(False)
            except Exception:
                pass
    except Exception as ex:
        log("guardar ERR", str(ex)[:110])
    return "\n".join(_LOG)
