using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Auto techo: un techo (falso techo) por habitación con el contorno de
///   acabado, a la altura que diga la habitación o, si no dice nada, a 2,70 m.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AutoTechoCommand : IExternalCommand
{
    private const double AlturaPorDefectoM = 2.70;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;

        var habitaciones = Recintos.Elegir(uidoc, "Toca las habitaciones que quieren techo; Esc para terminar");
        if (habitaciones.Count == 0)
        {
            return Result.Cancelled;
        }

        var tipo = new FilteredElementCollector(doc).OfClass(typeof(CeilingType)).FirstElementId();
        if (tipo is null || tipo == ElementId.InvalidElementId)
        {
            TaskDialog.Show("Pascore · Auto techo", "El proyecto no tiene ningún tipo de techo.");
            return Result.Failed;
        }

        var creados = new List<ElementId>();
        var fallidas = new List<string>();
        using (var tx = new Transaction(doc, "Pascore: auto techo"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);
            foreach (var habitacion in habitaciones)
            {
                try
                {
                    var techo = Crear(doc, habitacion, tipo);
                    if (techo is null)
                    {
                        fallidas.Add(Recintos.Nombre(habitacion));
                    }
                    else
                    {
                        creados.Add(techo.Id);
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warn($"Auto techo: {Recintos.Nombre(habitacion)}: {ex.Message}");
                    fallidas.Add(Recintos.Nombre(habitacion));
                }
            }
            tx.Commit();
        }

        if (creados.Count > 0)
        {
            uidoc.Selection.SetElementIds(creados);
        }
        if (fallidas.Count > 0)
        {
            TaskDialog.Show("Pascore · Auto techo",
                $"Techos creados: {creados.Count}. Sin techo por contorno abierto o sin nivel: " +
                string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Auto techo: {creados.Count} techos, {fallidas.Count} habitaciones sin techo.");
        return Result.Succeeded;
    }

    private static Ceiling? Crear(Document doc, Room habitacion, ElementId tipo)
    {
        var nivel = habitacion.Level;
        if (nivel is null)
        {
            return null;
        }
        var lazos = Recintos.LazosDeAcabado(habitacion, nivel.Elevation, new Dictionary<ElementId, List<Curve>>());
        if (lazos.Count == 0)
        {
            return null;
        }

        var techo = Ceiling.Create(doc, lazos, tipo, nivel.Id);
        var desfase = techo.get_Parameter(BuiltInParameter.CEILING_HEIGHTABOVELEVEL_PARAM);
        if (desfase is not null && !desfase.IsReadOnly)
        {
            desfase.Set(Altura(habitacion));
        }
        return techo;
    }

    /// <summary>
    ///   La altura del techo en pies: el número del acabado de techo si lo hay,
    ///   si no el desfase superior de la habitación, y si no 2,70 m.
    /// </summary>
    private static double Altura(Room habitacion)
    {
        var escrita = Recintos.NumeroEnTexto(habitacion.get_Parameter(BuiltInParameter.ROOM_FINISH_CEILING));
        if (escrita.HasValue && escrita.Value > 0)
        {
            return escrita.Value / Recintos.Pie;
        }
        var superior = habitacion.get_Parameter(BuiltInParameter.ROOM_UPPER_OFFSET);
        if (superior is not null && superior.HasValue && superior.AsDouble() > 0.5)
        {
            return superior.AsDouble();
        }
        return AlturaPorDefectoM / Recintos.Pie;
    }
}
