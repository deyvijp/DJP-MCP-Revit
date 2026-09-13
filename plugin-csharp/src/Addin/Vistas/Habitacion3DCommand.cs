using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Selection;

namespace DJPMCP.Plugin.Addin.Vistas;

/// <summary>
///   3D Habitación: de una habitación seleccionada a su vista 3D recortada,
///   en estilo Realista, con sombras y mirando desde arriba en isométrica.
///
///   Es lo que Revit permite hacer a mano en diez pasos (vista 3D, caja de
///   sección, ajustarla a la habitación, estilo, sombras, ocultar la caja) y
///   aquí es un clic. La vista queda en el proyecto con el nombre de la
///   habitación, lista para exportar o para pasarla a un modelo de imagen.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class Habitacion3DCommand : IExternalCommand
{
    /// <summary>Margen alrededor de la habitación para que entren los muros que la cierran.</summary>
    private const double MargenM = 0.35;

    private const double Pie = 0.3048;

    /// <summary>
    ///   Los dos muros del lado de la cámara se cortan por dentro (vista de casa
    ///   de muñecas). Si no, tapan la habitación y solo se ve su cara exterior.
    /// </summary>
    private const double CorteCercanoM = 0.03;

    /// <summary>
    ///   Plantilla de vista que lleva las sombras proyectadas y ambientales. La API
    ///   no las enciende (ni propiedad, ni parámetro escribible, ni PostCommand:
    ///   ID_IMAGE_SHADOW_ON es interno y Revit lo rechaza); viajan en esta
    ///   plantilla, hecha a mano una vez y distribuida en recursos\.
    /// </summary>
    internal const string PlantillaNombre = "Pascore Presentación 3D";

    /// <summary>Nombre del estilo &lt;Líneas medias&gt; en los idiomas de Revit; la API no tiene categoría fija.</summary>
    private static readonly string[] SiluetaNombres =
        { "medium lines", "neas medias", "lignes moyennes", "mittlere linien", "linee medie", "linhas m" };

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;

        var habitaciones = uidoc.Selection.GetElementIds()
            .Select(doc.GetElement).OfType<Room>().Where(r => r.Area > 0).ToList();
        if (habitaciones.Count == 0)
        {
            var vista = uidoc.ActiveView;
            var nivel = (vista as ViewPlan)?.GenLevel;
            var fase = HabitacionesAuto.FaseDeVista(doc, vista);

            // Proyectos sin habitaciones de Revit (el nombre es un texto suelto):
            // se ofrecen las automáticas del nivel en vez de no poder seguir.
            if (!HabitacionesAuto.TieneHabitaciones(doc, nivel))
            {
                if (nivel is null || fase is null)
                {
                    TaskDialog.Show("Pascore · 3D Habitación",
                        "El proyecto no tiene habitaciones de Revit. Abre la planta del nivel y vuelve a pulsar " +
                        "3D Habitación: Pascore te ofrecerá crearlas.");
                    return Result.Cancelled;
                }
                if (!OfrecerHabitaciones(doc, nivel, fase))
                {
                    return Result.Cancelled;
                }
            }

            try
            {
                if (nivel is not null)
                {
                    // En planta basta con tocar dentro del espacio: sin etiquetas ni
                    // relleno visibles, una habitación no se puede seleccionar.
                    var punto = uidoc.Selection.PickPoint("Toca dentro de la habitación que quieres ver en 3D");
                    var elegida = fase is null
                        ? doc.GetRoomAtPoint(new XYZ(punto.X, punto.Y, nivel.ProjectElevation + 1.0))
                        : doc.GetRoomAtPoint(new XYZ(punto.X, punto.Y, nivel.ProjectElevation + 1.0), fase);
                    if (elegida is null || elegida.Area <= 0)
                    {
                        TaskDialog.Show("Pascore · 3D Habitación",
                            "Ahí no hay ninguna habitación: toca dentro de un espacio cerrado por muros.");
                        return Result.Cancelled;
                    }
                    habitaciones.Add(elegida);
                }
                else
                {
                    var referencia = uidoc.Selection.PickObject(ObjectType.Element, new SoloHabitaciones(),
                        "Toca la habitación que quieres ver en 3D");
                    if (doc.GetElement(referencia) is Room elegida)
                    {
                        habitaciones.Add(elegida);
                    }
                }
            }
            catch (Autodesk.Revit.Exceptions.OperationCanceledException)
            {
                return Result.Cancelled;
            }
        }
        if (habitaciones.Count == 0)
        {
            return Result.Cancelled;
        }

        var tipo3d = new FilteredElementCollector(doc).OfClass(typeof(ViewFamilyType))
            .Cast<ViewFamilyType>().FirstOrDefault(t => t.ViewFamily == ViewFamily.ThreeDimensional);
        if (tipo3d is null)
        {
            message = "El proyecto no tiene ningún tipo de vista 3D.";
            return Result.Failed;
        }

        // Fuera de la transacción: puede abrir el archivo de estándares y copiarla.
        var plantilla = AsegurarPlantilla(commandData.Application.Application, doc);

        View3D? ultima = null;
        using (var tx = new Transaction(doc, "Pascore: 3D habitación"))
        {
            tx.Start();
            foreach (var habitacion in habitaciones)
            {
                ultima = Crear(doc, habitacion, tipo3d.Id, plantilla?.Id) ?? ultima;
            }
            tx.Commit();
        }

        if (ultima is not null)
        {
            uidoc.ActiveView = ultima;
        }
        return Result.Succeeded;
    }

    /// <summary>La vista 3D de una habitación. Devuelve null si la habitación no tiene caja.</summary>
    public static View3D? Crear(Document doc, Room habitacion, ElementId tipo3d, ElementId? plantilla = null)
    {
        var caja = habitacion.get_BoundingBox(null);
        if (habitacion.Area <= 0 || caja is null)
        {
            return null;
        }

        // La habitación puede tener un desfase inferior respecto al nivel.
        var suelo = caja.Min.Z;
        var alto = habitacion.UnboundedHeight > 0.5 / Pie ? habitacion.UnboundedHeight : 3.0 / Pie;
        // Caja de sección como la de las herramientas de producción que el estudio
        // toma de referencia (petición del usuario, 2026-09-13: «hazlo idéntico»):
        // 1 ft de margen en planta, 0.4 ft por debajo del suelo y la tapa 0.8 ft
        // por debajo del techo, sin cortar paredes y con la isométrica por defecto
        // de Revit. La variante que elige la esquina y corta las paredes cercanas
        // (MejorEsquina) sigue disponible desde el chat con vistas3d.habitacion_3d.
        var recorte = new BoundingBoxXYZ
        {
            Transform = Transform.Identity,
            Min = new XYZ(caja.Min.X - 1.0, caja.Min.Y - 1.0, suelo - 0.4),
            Max = new XYZ(caja.Max.X + 1.0, caja.Max.Y + 1.0, suelo + alto - 0.8),
        };

        var vista = View3D.CreateIsometric(doc, tipo3d);
        vista.Name = NombreLibre(doc, "3D · " + NombreHabitacion(habitacion));
        vista.SetSectionBox(recorte);
        vista.IsSectionBoxActive = true;

        // Sin SetOrientation: la isométrica por defecto de Revit (desde el sureste),
        // que el usuario gira con el cubo de vistas si la habitación lo pide.

        // La vista nace con la fase por defecto de su tipo; si la habitación es
        // de una fase posterior, la vista sale vacía (visto: solo la línea del
        // nivel). Hereda la fase de la habitación.
        try
        {
            var fase = habitacion.get_Parameter(BuiltInParameter.ROOM_PHASE)?.AsElementId();
            if (fase is not null && fase != ElementId.InvalidElementId)
            {
                vista.get_Parameter(BuiltInParameter.VIEW_PHASE)?.Set(fase);
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"3D habitación: no se pudo heredar la fase: {ex.Message}");
        }

        // Sombreado con aristas: es donde se ven las sobrescrituras de color de la
        // paleta; en Realista mandan los materiales del modelo (a menudo grises).
        vista.DisplayStyle = DisplayStyle.ShadingWithEdges;
        vista.DetailLevel = ViewDetailLevel.Fine;
        PaletaDeCorte(doc, vista);
        try
        {
            vista.get_Parameter(BuiltInParameter.GRAPHIC_DISPLAY_OPTIONS_SHADOWS)?.Set(1);
            // Sol fijo relativo a la vista, alto y por la izquierda: sombras que
            // dan volumen sin tapar el interior. El sol del proyecto puede caer
            // de frente y aplanarlo todo.
            var sol = vista.SunAndShadowSettings;
            sol.SharesSettings = false;
            sol.SunAndShadowType = SunAndShadowType.StillImage;
            sol.RelativeToView = true;
            sol.Azimuth = 135.0 * Math.PI / 180.0;
            sol.Altitude = 45.0 * Math.PI / 180.0;
            vista.SunlightIntensity = 55;
            vista.ShadowIntensity = 45;
        }
        catch (Exception ex)
        {
            Logger.Warn($"3D habitación: iluminación incompleta: {ex.Message}");
        }
        // Siluetas en línea media y bordes suavizados: cada pieza se lee como en
        // un dibujo de presentación, no como un modelo de trabajo.
        try
        {
            var modelo = vista.GetViewDisplayModel();
            modelo.SmoothEdges = true;
            var silueta = EstiloSilueta(doc);
            if (silueta is not null)
            {
                modelo.EnableSilhouettes = true;
                modelo.SilhouetteEdgesGStyleId = silueta;
            }
            vista.SetViewDisplayModel(modelo);
        }
        catch (Exception ex)
        {
            Logger.Warn($"3D habitación: sin siluetas: {ex.Message}");
        }

        // Ni la caja de sección ni las líneas de nivel, rejillas o separaciones
        // de habitación: la vista es la habitación, no las herramientas.
        foreach (var categoria in new[]
                 {
                     BuiltInCategory.OST_SectionBox, BuiltInCategory.OST_Levels, BuiltInCategory.OST_Grids,
                     BuiltInCategory.OST_RoomSeparationLines, BuiltInCategory.OST_Rooms,
                 })
        {
            try
            {
                var id = new ElementId(categoria);
                if (vista.CanCategoryBeHidden(id))
                {
                    vista.SetCategoryHidden(id, true);
                }
            }
            catch (Exception)
            {
                // Algunas plantillas no exponen la categoría; se deja visible.
            }
        }
        if (plantilla is not null)
        {
            vista.ViewTemplateId = plantilla;
        }
        SoloLaHabitacion(doc, vista, habitacion);
        return vista;
    }

    /// <summary>
    ///   Paleta de presentación de los cortes 3D (petición del usuario, 2026-09-13):
    ///   paredes crema, suelo de madera con veta, corte de muro oscuro y carpintería
    ///   gris: un dibujo limpio del que Codex o Gemini sacan el render. Son
    ///   sobrescrituras de esa vista por categoría, no materiales del modelo.
    /// </summary>
    private sealed class Tono
    {
        public Tono(BuiltInCategory categoria, (byte, byte, byte) superficie, (byte, byte, byte)? corte = null,
            (byte, byte, byte)? linea = null, string[]? patron = null, (byte, byte, byte)? patronColor = null)
        {
            Categoria = categoria;
            Superficie = superficie;
            Corte = corte;
            Linea = linea;
            Patron = patron;
            PatronColor = patronColor;
        }

        public BuiltInCategory Categoria { get; }
        public (byte, byte, byte) Superficie { get; }
        public (byte, byte, byte)? Corte { get; }
        public (byte, byte, byte)? Linea { get; }
        public string[]? Patron { get; }
        public (byte, byte, byte)? PatronColor { get; }
    }

    private static readonly Tono[] Paleta =
    {
        new(BuiltInCategory.OST_Walls, (232, 220, 196), (74, 52, 44), (60, 50, 45)),
        new(BuiltInCategory.OST_Floors, (205, 168, 112), (120, 90, 60), null, new[] { "madera", "wood", "parquet" }, (150, 110, 65)),
        new(BuiltInCategory.OST_Ceilings, (245, 244, 240), (160, 160, 160)),
        new(BuiltInCategory.OST_Roofs, (200, 196, 190), (110, 100, 95)),
        new(BuiltInCategory.OST_Doors, (190, 190, 192), null, (70, 70, 72)),
        new(BuiltInCategory.OST_Windows, (120, 122, 126), null, (40, 40, 42)),
        new(BuiltInCategory.OST_StructuralColumns, (220, 214, 200), (74, 52, 44)),
        new(BuiltInCategory.OST_Columns, (220, 214, 200), (74, 52, 44)),
    };

    internal static void PaletaDeCorte(Document doc, View vista)
    {
        var patrones = new FilteredElementCollector(doc).OfClass(typeof(FillPatternElement)).Cast<FillPatternElement>().ToList();
        var solido = patrones.FirstOrDefault(p => p.GetFillPattern().IsSolidFill)?.Id;
        if (solido is null)
        {
            return;
        }
        foreach (var tono in Paleta)
        {
            try
            {
                var o = new OverrideGraphicSettings();
                var (r, g, b) = tono.Superficie;
                o.SetSurfaceForegroundPatternId(solido);
                o.SetSurfaceForegroundPatternColor(new Color(r, g, b));
                // Las sobrescrituras de superficie solo admiten patrones de dibujo.
                var veta = tono.Patron is null ? null : patrones.FirstOrDefault(p =>
                    p.GetFillPattern().Target == FillPatternTarget.Drafting &&
                    tono.Patron.Any(k => p.Name.IndexOf(k, StringComparison.OrdinalIgnoreCase) >= 0));
                if (veta is not null && tono.PatronColor is { } pc)
                {
                    o.SetSurfaceBackgroundPatternId(solido);
                    o.SetSurfaceBackgroundPatternColor(new Color(r, g, b));
                    o.SetSurfaceForegroundPatternId(veta.Id);
                    o.SetSurfaceForegroundPatternColor(new Color(pc.Item1, pc.Item2, pc.Item3));
                }
                if (tono.Corte is { } c)
                {
                    o.SetCutForegroundPatternId(solido);
                    o.SetCutForegroundPatternColor(new Color(c.Item1, c.Item2, c.Item3));
                }
                if (tono.Linea is { } l)
                {
                    o.SetProjectionLineColor(new Color(l.Item1, l.Item2, l.Item3));
                }
                vista.SetCategoryOverrides(new ElementId(tono.Categoria), o);
            }
            catch (Exception ex)
            {
                Logger.Warn($"3D habitación: paleta en {tono.Categoria}: {ex.Message}");
            }
        }
    }

    /// <summary>Categorías que abarcan varias habitaciones y se dejan siempre (el corte las recorta).</summary>
    private static readonly HashSet<BuiltInCategory> Extensas = new()
    {
        BuiltInCategory.OST_Floors, BuiltInCategory.OST_Ceilings, BuiltInCategory.OST_Roofs,
        BuiltInCategory.OST_StructuralFraming, BuiltInCategory.OST_Stairs, BuiltInCategory.OST_Railings,
    };

    /// <summary>
    ///   Oculta en la vista lo que no es de la habitación: el margen de la caja
    ///   dejaba ver tocones de los muros vecinos sobre el corte. Se quedan los muros
    ///   del contorno, sus puertas y ventanas, lo que esté dentro y las categorías
    ///   extensas (suelos, techos). Solo afecta a esta vista.
    /// </summary>
    private static void SoloLaHabitacion(Document doc, View3D vista, Room habitacion)
    {
        try
        {
            doc.Regenerate();
            var contorno = new HashSet<ElementId>();
            foreach (var anillo in habitacion.GetBoundarySegments(new SpatialElementBoundaryOptions()))
            {
                foreach (var segmento in anillo)
                {
                    if (segmento.ElementId != ElementId.InvalidElementId)
                    {
                        contorno.Add(segmento.ElementId);
                    }
                }
            }
            var z = (habitacion.get_BoundingBox(null)?.Min.Z ?? 0) + 1.0;
            var ocultar = new List<ElementId>();
            foreach (var e in new FilteredElementCollector(doc, vista.Id).WhereElementIsNotElementType())
            {
                if (e.Category is null || contorno.Contains(e.Id))
                {
                    continue;
                }
                var bic = (BuiltInCategory)e.Category.Id.Value;
                if (Extensas.Contains(bic) || bic == BuiltInCategory.OST_Rooms)
                {
                    continue;
                }
                // Puertas y ventanas: se quedan las de los muros del contorno.
                if (e is FamilyInstance { Host: { } anfitrion } && contorno.Contains(anfitrion.Id))
                {
                    continue;
                }
                var caja = e.get_BoundingBox(vista);
                if (caja is null)
                {
                    continue;
                }
                var centro = new XYZ((caja.Min.X + caja.Max.X) / 2, (caja.Min.Y + caja.Max.Y) / 2, z);
                if (habitacion.IsPointInRoom(centro))
                {
                    continue;
                }
                if (e.CanBeHidden(vista))
                {
                    ocultar.Add(e.Id);
                }
            }
            if (ocultar.Count > 0)
            {
                vista.HideElements(ocultar);
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"3D habitación: no pude ocultar lo ajeno a la habitación: {ex.Message}");
        }
    }

    /// <summary>
    ///   Pregunta antes de crear: son elementos nuevos en todo el nivel, aunque se
    ///   deshacen con Ctrl+Z. Devuelve true si se crearon.
    /// </summary>
    private static bool OfrecerHabitaciones(Document doc, Level nivel, Phase fase)
    {
        var dialogo = new TaskDialog("Pascore · 3D Habitación")
        {
            MainInstruction = $"«{nivel.Name}» no tiene habitaciones de Revit.",
            MainContent = "Pascore puede crearlas en cada espacio cerrado por muros, como «Colocar habitaciones " +
                          "automáticamente», y nombrarlas con los textos que el plano ya tiene (SALA, COCINA…). " +
                          "Se deshace con Ctrl+Z.",
            CommonButtons = TaskDialogCommonButtons.Cancel,
        };
        dialogo.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Crear las habitaciones y elegir una");
        if (dialogo.Show() != TaskDialogResult.CommandLink1)
        {
            return false;
        }
        try
        {
            if (HabitacionesAuto.Crear(doc, nivel, fase) > 0)
            {
                return true;
            }
            TaskDialog.Show("Pascore · 3D Habitación",
                "No hay espacios cerrados por muros en este nivel: no se creó ninguna habitación.");
        }
        catch (Exception ex)
        {
            Logger.Warn($"3D habitación: no se pudieron crear las habitaciones: {ex.Message}");
            TaskDialog.Show("Pascore · 3D Habitación", "No se pudieron crear las habitaciones: " + ex.Message);
        }
        return false;
    }

    /// <summary>Categorías que «se apoyan» en una pared: la cámara debe mirar hacia esa pared.</summary>
    private static readonly BuiltInCategory[] Apoyo =
    {
        BuiltInCategory.OST_Furniture, BuiltInCategory.OST_Casework, BuiltInCategory.OST_PlumbingFixtures,
        BuiltInCategory.OST_FurnitureSystems,
    };

    /// <summary>
    ///   Desde qué esquina mirar: (fx, fy) con ±1. Se conservan las dos paredes del
    ///   fondo con lo que se apoya en ellas (cabecero, sofá, encimera: una cama de
    ///   4 m² en 12 m² vale 10 puntos) y las ventanas (1 punto), y se cortan las dos
    ///   cercanas, que deberían ser las de las puertas (2 puntos cada una).
    /// </summary>
    internal static (int, int) MejorEsquina(Document doc, Room habitacion, BoundingBoxXYZ caja)
    {
        var mn = caja.Min;
        var mx = caja.Max;
        var z = mn.Z + 1.0;
        var tol = 0.7 / Pie;
        var apoyo = new Dictionary<char, double> { ['W'] = 0, ['E'] = 0, ['S'] = 0, ['N'] = 0 };
        var puertas = new Dictionary<char, int> { ['W'] = 0, ['E'] = 0, ['S'] = 0, ['N'] = 0 };
        var ventanas = new Dictionary<char, int> { ['W'] = 0, ['E'] = 0, ['S'] = 0, ['N'] = 0 };

        char? LadoDe(BoundingBoxXYZ b)
        {
            var d = new (char Lado, double Dist)[]
            {
                // En valor absoluto: un mueble que asoma en el muro daba distancia negativa
                // y ganaba la pared equivocada.
                ('W', Math.Abs(b.Min.X - mn.X)), ('E', Math.Abs(mx.X - b.Max.X)),
                ('S', Math.Abs(b.Min.Y - mn.Y)), ('N', Math.Abs(mx.Y - b.Max.Y)),
            };
            var menor = d.OrderBy(x => x.Dist).First();
            return menor.Dist < tol ? menor.Lado : null;
        }

        bool EnCaja(XYZ c) => c.X >= mn.X - tol && c.X <= mx.X + tol && c.Y >= mn.Y - tol && c.Y <= mx.Y + tol;

        foreach (var categoria in Apoyo)
        {
            foreach (var e in new FilteredElementCollector(doc).OfCategory(categoria).WhereElementIsNotElementType())
            {
                var b = e.get_BoundingBox(null);
                if (b is null)
                {
                    continue;
                }
                var c = new XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, z);
                if (!EnCaja(c) || !habitacion.IsPointInRoom(c))
                {
                    continue;
                }
                if (LadoDe(b) is { } lado)
                {
                    apoyo[lado] += (b.Max.X - b.Min.X) * (b.Max.Y - b.Min.Y);
                }
            }
        }
        foreach (var (categoria, cuenta) in new[] { (BuiltInCategory.OST_Windows, ventanas), (BuiltInCategory.OST_Doors, puertas) })
        {
            foreach (var e in new FilteredElementCollector(doc).OfCategory(categoria).WhereElementIsNotElementType())
            {
                var b = e.get_BoundingBox(null);
                if (b is null)
                {
                    continue;
                }
                var c = new XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, z);
                if (EnCaja(c) && LadoDe(b) is { } lado)
                {
                    cuenta[lado]++;
                }
            }
        }

        var area = Math.Max((mx.X - mn.X) * (mx.Y - mn.Y), 1.0);
        var mejor = (1, 1);
        double? puntos = null;
        foreach (var (fx, fy) in new[] { (1, 1), (-1, 1), (-1, -1), (1, -1) })
        {
            var fondo = new[] { fx > 0 ? 'E' : 'W', fy > 0 ? 'N' : 'S' };
            var cerca = new[] { fx > 0 ? 'W' : 'E', fy > 0 ? 'S' : 'N' };
            var p = fondo.Sum(k => apoyo[k]) / area * 30 + fondo.Sum(k => ventanas[k]) * 1.0
                    + cerca.Sum(k => puertas[k]) * 2.0 - fondo.Sum(k => puertas[k]) * 1.0
                    - cerca.Sum(k => apoyo[k]) / area * 30;
            if (puntos is null || p > puntos)
            {
                mejor = (fx, fy);
                puntos = p;
            }
        }
        return mejor;
    }

    internal static View3D? PlantillaEn(Document doc) =>
        new FilteredElementCollector(doc).OfClass(typeof(View3D)).Cast<View3D>()
            .FirstOrDefault(v => v.IsTemplate && v.Name == PlantillaNombre);

    /// <summary>
    ///   La plantilla de presentación del proyecto; si no la tiene, la copia del
    ///   archivo de estándares que viaja con el complemento (recursos\). Llamar
    ///   fuera de una transacción. Null si no hay archivo: la vista sale sin sombras.
    /// </summary>
    internal static View3D? AsegurarPlantilla(Autodesk.Revit.ApplicationServices.Application app, Document doc)
    {
        var existente = PlantillaEn(doc);
        if (existente is not null)
        {
            return existente;
        }
        foreach (var ruta in ArchivosEstandar(app))
        {
            Document? origen = null;
            try
            {
                origen = app.OpenDocumentFile(ruta);
                var tpl = PlantillaEn(origen);
                if (tpl is null)
                {
                    continue;
                }
                using (var tx = new Transaction(doc, "Pascore: plantilla de presentación 3D"))
                {
                    tx.Start();
                    ElementTransformUtils.CopyElements(origen, new List<ElementId> { tpl.Id }, doc,
                        Transform.Identity, new CopyPasteOptions());
                    tx.Commit();
                }
                return PlantillaEn(doc);
            }
            catch (Exception ex)
            {
                Logger.Warn($"3D habitación: no se pudo traer la plantilla de {ruta}: {ex.Message}");
            }
            finally
            {
                origen?.Close(false);
            }
        }
        Logger.Warn("3D habitación: sin plantilla de presentación; la vista sale sin sombras.");
        return null;
    }

    /// <summary>Archivos de estándares del año de Revit o anteriores (Revit abre los antiguos).</summary>
    private static IEnumerable<string> ArchivosEstandar(Autodesk.Revit.ApplicationServices.Application app)
    {
        var carpeta = Path.Combine(Path.GetDirectoryName(typeof(Habitacion3DCommand).Assembly.Location) ?? "", "recursos");
        if (!int.TryParse(app.VersionNumber, out var anio))
        {
            yield break;
        }
        for (var y = anio; y >= 2024; y--)
        {
            var ruta = Path.Combine(carpeta, $"Pascore_Presentacion_3D_{y}.rvt");
            if (File.Exists(ruta))
            {
                yield return ruta;
            }
        }
    }

    /// <summary>Estilo &lt;Líneas medias&gt;; si no aparece, el de sistema más cercano a grosor 3.</summary>
    private static ElementId? EstiloSilueta(Document doc)
    {
        var lineas = doc.Settings.Categories.get_Item(BuiltInCategory.OST_Lines);
        if (lineas is null)
        {
            return null;
        }
        ElementId? mejor = null;
        var distancia = int.MaxValue;
        foreach (Category sub in lineas.SubCategories)
        {
            var estilo = sub.GetGraphicsStyle(GraphicsStyleType.Projection);
            if (estilo is null)
            {
                continue;
            }
            var nombre = sub.Name.ToLowerInvariant();
            if (SiluetaNombres.Any(n => nombre.Contains(n)))
            {
                return estilo.Id;
            }
            var grosor = sub.GetLineWeight(GraphicsStyleType.Projection) ?? 0;
            if (nombre.StartsWith("<") && grosor >= 3 && grosor <= 5 && Math.Abs(grosor - 3) < distancia)
            {
                distancia = Math.Abs(grosor - 3);
                mejor = estilo.Id;
            }
        }
        return mejor;
    }

    private static string NombreHabitacion(Room r)
    {
        var nombre = r.get_Parameter(BuiltInParameter.ROOM_NAME)?.AsString();
        var numero = r.get_Parameter(BuiltInParameter.ROOM_NUMBER)?.AsString();
        if (string.IsNullOrWhiteSpace(nombre))
        {
            nombre = "Habitación";
        }
        return string.IsNullOrWhiteSpace(numero) ? nombre! : $"{nombre} {numero}";
    }

    private static string NombreLibre(Document doc, string base_)
    {
        var usados = new HashSet<string>(new FilteredElementCollector(doc).OfClass(typeof(View))
            .Cast<View>().Select(v => v.Name), StringComparer.OrdinalIgnoreCase);
        if (!usados.Contains(base_))
        {
            return base_;
        }
        for (var i = 2; i < 1000; i++)
        {
            var candidato = $"{base_} ({i})";
            if (!usados.Contains(candidato))
            {
                return candidato;
            }
        }
        return base_ + " " + Guid.NewGuid().ToString("N").Substring(0, 6);
    }

    private sealed class SoloHabitaciones : ISelectionFilter
    {
        public bool AllowElement(Element elem) => elem is Room room && room.Area > 0;
        public bool AllowReference(Reference reference, XYZ position) => false;
    }
}
