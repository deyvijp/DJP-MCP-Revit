using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>Hacia dónde se alinean las anotaciones.</summary>
internal enum Alineacion
{
    Izquierda,
    Derecha,
    Arriba,
    Abajo,
    CentroHorizontal,
    CentroVertical,
}

/// <summary>
///   Alinear etiquetas, textos y anotaciones genéricas de la vista activa: la
///   arista elegida de cada una se lleva a la más extrema del grupo (o al
///   promedio, en los centrados). Se mueve el elemento entero, así que las
///   etiquetas con directriz conservan su directriz.
/// </summary>
internal static class AlinearEtiquetas
{
    public static Result Ejecutar(ExternalCommandData commandData, Alineacion alineacion, ref string message)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        var vista = uidoc.ActiveView;

        var anotaciones = new List<Anotacion>();
        foreach (var id in uidoc.Selection.GetElementIds())
        {
            var elemento = doc.GetElement(id);
            if (elemento is null || !EsAnotacion(elemento))
            {
                continue;
            }
            var caja = elemento.get_BoundingBox(vista);
            if (caja is not null)
            {
                anotaciones.Add(new Anotacion(elemento.Id, caja));
            }
        }
        if (anotaciones.Count < 2)
        {
            TaskDialog.Show("Pascore · Alinear",
                "Selecciona al menos dos etiquetas, textos o anotaciones genéricas de esta vista.");
            return Result.Cancelled;
        }

        var objetivo = Objetivo(anotaciones, alineacion);
        using var tx = new Transaction(doc, "Pascore: alinear anotaciones");
        tx.Start();
        Recintos.SinAvisos(tx);
        var movidas = 0;
        foreach (var anotacion in anotaciones)
        {
            var salto = objetivo - Referencia(anotacion.Caja, alineacion);
            if (Math.Abs(salto) < 1e-6)
            {
                continue;
            }
            var desplazamiento = EsHorizontal(alineacion) ? new XYZ(salto, 0, 0) : new XYZ(0, salto, 0);
            try
            {
                ElementTransformUtils.MoveElement(doc, anotacion.Id, desplazamiento);
                movidas++;
            }
            catch (Exception ex)
            {
                Logger.Warn($"Alinear: no se pudo mover {anotacion.Id}: {ex.Message}");
            }
        }
        tx.Commit();
        Logger.Info($"Alinear ({alineacion}): {movidas} de {anotaciones.Count} anotaciones movidas.");
        return Result.Succeeded;
    }

    private static bool EsAnotacion(Element e) =>
        e is IndependentTag || e is TextNote
        || e.Category?.BuiltInCategory == BuiltInCategory.OST_GenericAnnotation;

    private static bool EsHorizontal(Alineacion a) =>
        a is Alineacion.Izquierda or Alineacion.Derecha or Alineacion.CentroHorizontal;

    /// <summary>La coordenada de la caja que se alinea, según la dirección.</summary>
    private static double Referencia(BoundingBoxXYZ caja, Alineacion a) => a switch
    {
        Alineacion.Izquierda => caja.Min.X,
        Alineacion.Derecha => caja.Max.X,
        Alineacion.CentroHorizontal => (caja.Min.X + caja.Max.X) / 2.0,
        Alineacion.Arriba => caja.Max.Y,
        Alineacion.Abajo => caja.Min.Y,
        _ => (caja.Min.Y + caja.Max.Y) / 2.0,
    };

    /// <summary>La coordenada a la que van todas: la más extrema, o el promedio para centrar.</summary>
    private static double Objetivo(List<Anotacion> anotaciones, Alineacion a)
    {
        var referencias = anotaciones.Select(x => Referencia(x.Caja, a)).ToList();
        return a switch
        {
            Alineacion.Izquierda or Alineacion.Abajo => referencias.Min(),
            Alineacion.Derecha or Alineacion.Arriba => referencias.Max(),
            _ => referencias.Average(),
        };
    }

    private sealed class Anotacion
    {
        public Anotacion(ElementId id, BoundingBoxXYZ caja)
        {
            Id = id;
            Caja = caja;
        }

        public ElementId Id { get; }
        public BoundingBoxXYZ Caja { get; }
    }
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearIzquierdaCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.Izquierda, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearDerechaCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.Derecha, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearArribaCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.Arriba, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearAbajoCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.Abajo, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearCentroHorizontalCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.CentroHorizontal, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class AlinearCentroVerticalCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        AlinearEtiquetas.Ejecutar(commandData, Alineacion.CentroVertical, ref message);
}
