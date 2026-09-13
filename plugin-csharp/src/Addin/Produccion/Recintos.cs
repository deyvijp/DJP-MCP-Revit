using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Selection;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Lo que comparten los comandos que trabajan sobre habitaciones: elegirlas,
///   sacar su contorno de acabado como lazos planos, leer números escritos en
///   los textos de acabado y tragarse los avisos de Revit al crear elementos.
/// </summary>
internal static class Recintos
{
    public const double Pie = 0.3048;

    /// <summary>
    ///   Las habitaciones seleccionadas con área; si no hay ninguna, se piden con
    ///   el cursor (varias, Esc para terminar). Lista vacía si el usuario cancela.
    /// </summary>
    public static List<Room> Elegir(UIDocument uidoc, string pista)
    {
        var doc = uidoc.Document;
        var habitaciones = uidoc.Selection.GetElementIds()
            .Select(doc.GetElement).OfType<Room>().Where(r => r.Area > 0).ToList();
        if (habitaciones.Count > 0)
        {
            return habitaciones;
        }
        try
        {
            var referencias = uidoc.Selection.PickObjects(ObjectType.Element, new SoloHabitaciones(), pista);
            habitaciones.AddRange(referencias.Select(r => doc.GetElement(r)).OfType<Room>());
        }
        catch (Autodesk.Revit.Exceptions.OperationCanceledException)
        {
            // Esc sin elegir nada: no hay nada que hacer.
        }
        return habitaciones;
    }

    /// <summary>El contorno por la cara de acabado de los muros, que es donde llega el suelo.</summary>
    public static SpatialElementBoundaryOptions OpcionesAcabado() => new()
    {
        SpatialElementBoundaryLocation = SpatialElementBoundaryLocation.Finish,
    };

    /// <summary>
    ///   Los lazos del contorno de acabado, aplanados a la cota <paramref name="z"/>.
    ///   <paramref name="porMuro"/> recoge las curvas de cada muro que cierra la
    ///   habitación, para saber qué puertas dan a ella.
    /// </summary>
    public static List<CurveLoop> LazosDeAcabado(Room habitacion, double z, Dictionary<ElementId, List<Curve>> porMuro)
    {
        var lazos = new List<CurveLoop>();
        var contorno = habitacion.GetBoundarySegments(OpcionesAcabado());
        if (contorno is null)
        {
            return lazos;
        }
        foreach (var anillo in contorno)
        {
            var curvas = new List<Curve>();
            foreach (var segmento in anillo)
            {
                var curva = Aplanar(segmento.GetCurve(), z);
                if (curva is null)
                {
                    continue;
                }
                curvas.Add(curva);
                if (segmento.ElementId != ElementId.InvalidElementId)
                {
                    if (!porMuro.TryGetValue(segmento.ElementId, out var lista))
                    {
                        lista = new List<Curve>();
                        porMuro[segmento.ElementId] = lista;
                    }
                    lista.Add(curva);
                }
            }
            try
            {
                lazos.Add(CurveLoop.Create(curvas));
            }
            catch (Exception ex)
            {
                // Un anillo abierto o con un hueco: se salta y el resto sigue.
                Logger.Warn($"Recintos: anillo descartado en {Nombre(habitacion)}: {ex.Message}");
            }
        }
        return lazos;
    }

    /// <summary>La misma curva a la cota z; null si es demasiado corta. Los arcos se conservan.</summary>
    public static Curve? Aplanar(Curve curva, double z)
    {
        var a = new XYZ(curva.GetEndPoint(0).X, curva.GetEndPoint(0).Y, z);
        var b = new XYZ(curva.GetEndPoint(1).X, curva.GetEndPoint(1).Y, z);
        if (a.DistanceTo(b) < 0.001)
        {
            return null;
        }
        if (curva is Arc)
        {
            var medio = curva.Evaluate(0.5, true);
            var m = new XYZ(medio.X, medio.Y, z);
            var recto = (m - a).Normalize().CrossProduct((b - a).Normalize()).IsAlmostEqualTo(XYZ.Zero);
            return recto ? Line.CreateBound(a, b) : Arc.Create(a, b, m);
        }
        return Line.CreateBound(a, b);
    }

    /// <summary>
    ///   El número que haya en un texto de acabado («0.05», «Cerámica 0,10»), en
    ///   metros; null si no hay ninguno. Los acabados suelen ser un material y
    ///   no un número, así que lo normal es que devuelva null.
    /// </summary>
    public static double? NumeroEnTexto(Parameter? parametro)
    {
        if (parametro is null || !parametro.HasValue || parametro.StorageType != StorageType.String)
        {
            return null;
        }
        var texto = parametro.AsString();
        if (string.IsNullOrWhiteSpace(texto))
        {
            return null;
        }
        var coincidencia = Regex.Match(texto, @"[-+]?\d+(?:[.,]\d+)?");
        if (!coincidencia.Success)
        {
            return null;
        }
        return double.TryParse(coincidencia.Value.Replace(',', '.'), NumberStyles.Float,
            CultureInfo.InvariantCulture, out var valor) ? valor : null;
    }

    /// <summary>Todas las puertas colocadas del proyecto.</summary>
    public static List<FamilyInstance> Puertas(Document doc) =>
        new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Doors)
            .WhereElementIsNotElementType().Cast<FamilyInstance>().ToList();

    /// <summary>Ancho de una puerta en pies; si la familia no lo declara, 90 cm.</summary>
    public static double AnchoPuerta(FamilyInstance puerta)
    {
        foreach (var candidato in new[]
                 {
                     puerta.get_Parameter(BuiltInParameter.DOOR_WIDTH),
                     puerta.Symbol.get_Parameter(BuiltInParameter.DOOR_WIDTH),
                     puerta.get_Parameter(BuiltInParameter.FAMILY_WIDTH_PARAM),
                     puerta.Symbol.get_Parameter(BuiltInParameter.FAMILY_WIDTH_PARAM),
                     puerta.LookupParameter("Ancho"),
                     puerta.Symbol.LookupParameter("Ancho"),
                     puerta.LookupParameter("Width"),
                     puerta.Symbol.LookupParameter("Width"),
                 })
        {
            if (candidato is not null && candidato.HasValue && candidato.StorageType == StorageType.Double)
            {
                var ancho = candidato.AsDouble();
                if (ancho > 0.01)
                {
                    return ancho;
                }
            }
        }
        return 0.90 / Pie;
    }

    /// <summary>Los lazos de la cara inferior de un sólido; null si no tiene cara plana mirando abajo.</summary>
    public static List<CurveLoop>? LazosCaraInferior(Solid solido)
    {
        var lazos = new List<CurveLoop>();
        foreach (Face cara in solido.Faces)
        {
            if (cara is PlanarFace plana && plana.FaceNormal.IsAlmostEqualTo(-XYZ.BasisZ))
            {
                lazos.AddRange(plana.GetEdgesAsCurveLoops());
            }
        }
        return lazos.Count > 0 ? lazos : null;
    }

    /// <summary>El trozo de una curva entre dos parámetros (sin normalizar); null si no se puede.</summary>
    public static Curve? SubCurva(Curve curva, double desde, double hasta)
    {
        try
        {
            var a = curva.Evaluate(desde, false);
            var b = curva.Evaluate(hasta, false);
            if (a.DistanceTo(b) < 0.001)
            {
                return null;
            }
            if (curva is Arc)
            {
                return Arc.Create(a, b, curva.Evaluate((desde + hasta) / 2.0, false));
            }
            return Line.CreateBound(a, b);
        }
        catch (Exception)
        {
            return null;
        }
    }

    public static string Nombre(Room habitacion)
    {
        var nombre = habitacion.get_Parameter(BuiltInParameter.ROOM_NAME)?.AsString();
        var numero = habitacion.get_Parameter(BuiltInParameter.ROOM_NUMBER)?.AsString();
        if (string.IsNullOrWhiteSpace(nombre))
        {
            nombre = "Habitación";
        }
        return string.IsNullOrWhiteSpace(numero) ? nombre! : $"{nombre} {numero}";
    }

    /// <summary>Nombre de un tipo sin pasar por <c>Element.Name</c>, que en algunos tipos de sistema no es fiable.</summary>
    public static string NombreTipo(ElementType tipo) =>
        tipo.get_Parameter(BuiltInParameter.SYMBOL_NAME_PARAM)?.AsString() ?? tipo.Name;

    /// <summary>
    ///   Los avisos (suelos que se solapan, líneas que se tocan…) no deben parar
    ///   un comando que crea decenas de elementos: se descartan y se sigue.
    /// </summary>
    public static void SinAvisos(Transaction tx)
    {
        var opciones = tx.GetFailureHandlingOptions();
        opciones.SetFailuresPreprocessor(new Silenciador());
        tx.SetFailureHandlingOptions(opciones);
    }

    private sealed class Silenciador : IFailuresPreprocessor
    {
        public FailureProcessingResult PreprocessFailures(FailuresAccessor fa)
        {
            foreach (var f in fa.GetFailureMessages())
            {
                if (f.GetSeverity() == FailureSeverity.Warning)
                {
                    fa.DeleteWarning(f);
                }
            }
            return FailureProcessingResult.Continue;
        }
    }

    private sealed class SoloHabitaciones : ISelectionFilter
    {
        public bool AllowElement(Element elem) => elem is Room room && room.Area > 0;
        public bool AllowReference(Reference reference, XYZ position) => false;
    }
}
