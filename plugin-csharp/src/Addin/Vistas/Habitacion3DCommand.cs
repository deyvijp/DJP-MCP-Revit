using System;
using System.Collections.Generic;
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
            try
            {
                var referencia = uidoc.Selection.PickObject(ObjectType.Element, new SoloHabitaciones(),
                    "Toca la habitación que quieres ver en 3D");
                if (doc.GetElement(referencia) is Room elegida)
                {
                    habitaciones.Add(elegida);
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

        View3D? ultima = null;
        using (var tx = new Transaction(doc, "Pascore: 3D habitación"))
        {
            tx.Start();
            foreach (var habitacion in habitaciones)
            {
                ultima = Crear(doc, habitacion, tipo3d.Id) ?? ultima;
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
    public static View3D? Crear(Document doc, Room habitacion, ElementId tipo3d)
    {
        var caja = habitacion.get_BoundingBox(null);
        if (caja is null)
        {
            return null;
        }

        var nivel = doc.GetElement(habitacion.LevelId) as Level;
        var suelo = nivel?.Elevation ?? caja.Min.Z;
        var alto = habitacion.UnboundedHeight > 0.5 / Pie ? habitacion.UnboundedHeight : 3.0 / Pie;
        var margen = MargenM / Pie;

        var recorte = new BoundingBoxXYZ
        {
            Transform = Transform.Identity,
            Min = new XYZ(caja.Min.X - margen, caja.Min.Y - margen, suelo - 0.10 / Pie),
            Max = new XYZ(caja.Max.X + margen, caja.Max.Y + margen, suelo + alto - 0.05 / Pie),
        };

        var vista = View3D.CreateIsometric(doc, tipo3d);
        vista.Name = NombreLibre(doc, "3D · " + NombreHabitacion(habitacion));
        vista.SetSectionBox(recorte);
        vista.IsSectionBoxActive = true;

        // Mirando desde el suroeste y desde arriba, como en las presentaciones.
        var centro = (recorte.Min + recorte.Max) / 2.0;
        var frente = new XYZ(1, 1, -1).Normalize();
        var arriba = new XYZ(1, 1, 2).Normalize();
        vista.SetOrientation(new ViewOrientation3D(centro - frente * (25.0 / Pie), arriba, frente));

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
        catch (Exception)
        {
            // Sin fases no hay nada que heredar.
        }

        vista.DisplayStyle = DisplayStyle.Realistic;
        vista.DetailLevel = ViewDetailLevel.Fine;
        try
        {
            vista.get_Parameter(BuiltInParameter.GRAPHIC_DISPLAY_OPTIONS_SHADOWS)?.Set(1);
        }
        catch (Exception)
        {
            // Sin sombras se ve igual de bien; no merece fallar por esto.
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
        return vista;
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
        public bool AllowElement(Element elem) => elem is Room;
        public bool AllowReference(Reference reference, XYZ position) => false;
    }
}
