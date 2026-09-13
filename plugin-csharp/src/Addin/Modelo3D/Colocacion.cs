using System;
using System.Collections.Generic;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Selection;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   Dónde va la pieza: en planta se toca un punto y queda apoyada en el nivel;
///   en 3D se toca el suelo (o cualquier cara) y queda apoyada ahí.
/// </summary>
internal static class Colocacion
{
    public static Result Ejecutar(UIDocument uidoc, ModeloGlb modelo, string nombre, double alturaM, bool comoFamilia = false)
    {
        var doc = uidoc.Document;
        XYZ punto;
        try
        {
            if (uidoc.ActiveView is ViewPlan { GenLevel: { } nivel })
            {
                var p = uidoc.Selection.PickPoint($"Toca dónde colocar «{nombre}»");
                punto = new XYZ(p.X, p.Y, nivel.ProjectElevation);
            }
            else
            {
                var referencia = uidoc.Selection.PickObject(ObjectType.PointOnElement,
                    $"Toca el suelo donde colocar «{nombre}»");
                punto = referencia.GlobalPoint;
            }
        }
        catch (Autodesk.Revit.Exceptions.OperationCanceledException)
        {
            return Result.Cancelled;
        }
        catch (Autodesk.Revit.Exceptions.InvalidOperationException)
        {
            TaskDialog.Show("Pascore · Modelos 3D",
                "En esta vista no se puede elegir un punto. Abre una planta o una vista 3D y vuelve a intentarlo.");
            return Result.Cancelled;
        }

        if (comoFamilia)
        {
            try
            {
                var simbolo = FamiliaMalla.Crear(doc.Application, doc, modelo, nombre, alturaM);
                var instancia = FamiliaMalla.Colocar(doc, simbolo, punto);
                uidoc.Selection.SetElementIds(new List<ElementId> { instancia.Id });
                return Result.Succeeded;
            }
            catch (Exception ex)
            {
                // Sin plantilla de familia o con un OBJ que Revit rechace: la forma
                // directa sigue valiendo, y se avisa de por qué no salió como familia.
                Logger.Warn($"Modelo 3D: no salió como familia, va como forma directa: {ex.Message}");
                TaskDialog.Show("Pascore · Modelos 3D",
                    "No pude crear la familia (" + ex.Message + "). La pieza va como forma directa.");
            }
        }

        DirectShape pieza;
        using (var tx = new Transaction(doc, $"Pascore: {nombre}"))
        {
            tx.Start();
            pieza = ImportarMalla.Crear(doc, modelo, nombre, punto, alturaM);
            tx.Commit();
        }
        uidoc.Selection.SetElementIds(new List<ElementId> { pieza.Id });
        return Result.Succeeded;
    }
}
