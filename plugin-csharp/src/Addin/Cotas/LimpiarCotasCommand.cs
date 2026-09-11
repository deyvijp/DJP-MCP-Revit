using System;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Cotas;

/// <summary>
///   Borra de la vista activa las cotas creadas por Pascore, y solo esas.
///
///   Es lo que permite acotar sin miedo: si el resultado no convence, se limpia
///   y se vuelve a empezar sin tocar ni una de las cotas que puso el usuario a
///   mano. El criterio de autoría es el tipo de cota "Pascore".
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class LimpiarCotasCommand : IExternalCommand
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
        var vista = doc.ActiveView;

        var nuestras = MotorCotas.NuestrasEn(doc, vista);
        if (nuestras.Count == 0)
        {
            var vacio = new TaskDialog("Pascore")
            {
                MainInstruction = "No hay nada que limpiar",
                MainContent = $"En «{vista.Name}» no hay ninguna cota creada por Pascore.\n\n" +
                              "Las cotas que pusiste a mano no se tocan nunca.",
            };
            vacio.Show();
            return Result.Cancelled;
        }

        var confirmar = new TaskDialog("Pascore")
        {
            MainInstruction = $"¿Borrar {nuestras.Count} cota(s) de Pascore?",
            MainContent = $"Se borrarán solo las cotas del tipo «{MotorCotas.NombreTipo}» que hay en " +
                          $"«{vista.Name}». Las cotas que hayas puesto a mano se quedan como están.",
            CommonButtons = TaskDialogCommonButtons.Yes | TaskDialogCommonButtons.No,
            DefaultButton = TaskDialogResult.No,
        };
        if (confirmar.Show() != TaskDialogResult.Yes)
        {
            return Result.Cancelled;
        }

        using var tx = new Transaction(doc, "Pascore: limpiar cotas");
        tx.Start();
        try
        {
            doc.Delete(nuestras.Select(d => d.Id).ToList());
            tx.Commit();
        }
        catch (Exception ex)
        {
            if (tx.HasStarted())
            {
                tx.RollBack();
            }
            message = $"No se pudieron borrar las cotas: {ex.Message}";
            return Result.Failed;
        }

        Logger.Info($"Pascore limpiar: {nuestras.Count} cotas borradas en «{vista.Name}».");
        return Result.Succeeded;
    }
}
