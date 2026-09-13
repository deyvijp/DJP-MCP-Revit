using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Vistas;

/// <summary>
///   Habitaciones: crea las habitaciones de Revit en los espacios cerrados por
///   muros del nivel de la planta activa (o de todos los niveles desde una vista
///   3D) y las nombra con los textos que el plano ya tiene («SALA», «COCINA»).
///
///   Muchos proyectos del estudio llevan el nombre como texto suelto; sin
///   habitaciones no hay 3D por habitación, ni áreas, ni tablas ni acabados.
///   Es lo mismo que ofrece 3D Habitación cuando no las encuentra, pero desde
///   la cinta y para todo el nivel de una vez. Se deshace con Ctrl+Z.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class HabitacionesCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        var vista = uidoc.ActiveView;
        var fase = HabitacionesAuto.FaseDeVista(doc, vista);
        if (fase is null)
        {
            TaskDialog.Show("Pascore · Habitaciones", "El proyecto no tiene fases: no puedo crear habitaciones.");
            return Result.Failed;
        }

        var niveles = vista is ViewPlan { GenLevel: { } nivelPlanta }
            ? new List<Level> { nivelPlanta }
            : new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>().OrderBy(l => l.ProjectElevation).ToList();
        var pendientes = niveles.Where(n => !HabitacionesAuto.TieneHabitaciones(doc, n)).ToList();
        if (pendientes.Count == 0)
        {
            TaskDialog.Show("Pascore · Habitaciones",
                niveles.Count == 1
                    ? $"«{niveles[0].Name}» ya tiene habitaciones. Las nuevas se crearían encima: borra las que sobren antes."
                    : "Todos los niveles ya tienen habitaciones.");
            return Result.Cancelled;
        }

        var dialogo = new TaskDialog("Pascore · Habitaciones")
        {
            MainInstruction = pendientes.Count == 1
                ? $"Crear las habitaciones de «{pendientes[0].Name}»"
                : $"Crear las habitaciones de {pendientes.Count} niveles",
            MainContent = "Una por cada espacio cerrado por muros, nombrada con los textos que ya tiene el plano " +
                          "(SALA, COCINA…). En planta abierta se juntan los rótulos. Se deshace con Ctrl+Z.\n\n" +
                          string.Join(", ", pendientes.Select(n => n.Name)),
            CommonButtons = TaskDialogCommonButtons.Cancel,
        };
        dialogo.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Crear las habitaciones");
        if (dialogo.Show() != TaskDialogResult.CommandLink1)
        {
            return Result.Cancelled;
        }

        var total = 0;
        var resumen = new List<string>();
        foreach (var nivel in pendientes)
        {
            try
            {
                var n = HabitacionesAuto.Crear(doc, nivel, fase);
                total += n;
                resumen.Add($"{nivel.Name}: {n}");
            }
            catch (Exception ex)
            {
                Logger.Warn($"Habitaciones: {nivel.Name}: {ex.Message}");
                resumen.Add($"{nivel.Name}: error ({ex.Message})");
            }
        }
        TaskDialog.Show("Pascore · Habitaciones",
            total == 0
                ? "No encontré espacios cerrados por muros en ese nivel."
                : $"Habitaciones creadas: {total}.\n" + string.Join("\n", resumen) +
                  "\n\nRevisa los nombres en la planta; los que no tenían texto quedan como «Habitación»."); 
        return Result.Succeeded;
    }
}
