using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Auto suelo: un suelo por habitación, con el contorno de acabado y una
///   lengüeta bajo cada puerta para que el pavimento llegue hasta el eje del
///   muro y no quede la franja de muro vista en el umbral.
///
///   La lengüeta se resuelve en geometría: la habitación se extruye como sólido,
///   se le une un prisma por puerta y el contorno del suelo es la cara inferior
///   del resultado. Así los arcos y los huecos interiores salen solos.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AutoSueloCommand : IExternalCommand
{
    /// <summary>Cuánto pasa la lengüeta del eje del muro, para que dos suelos vecinos se solapen y no dejen rendija.</summary>
    private const double MargenM = 0.01;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;

        var habitaciones = Recintos.Elegir(uidoc, "Toca las habitaciones que quieren suelo; Esc para terminar");
        if (habitaciones.Count == 0)
        {
            return Result.Cancelled;
        }

        var tipo = TipoDeSuelo(doc);
        if (tipo is null)
        {
            TaskDialog.Show("Pascore · Auto suelo", "El proyecto no tiene ningún tipo de suelo.");
            return Result.Failed;
        }

        var puertas = Recintos.Puertas(doc);
        var creados = new List<ElementId>();
        var fallidas = new List<string>();
        using (var tx = new Transaction(doc, "Pascore: auto suelo"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);
            foreach (var habitacion in habitaciones)
            {
                try
                {
                    var suelo = Crear(doc, habitacion, tipo, puertas);
                    if (suelo is null)
                    {
                        fallidas.Add(Recintos.Nombre(habitacion));
                    }
                    else
                    {
                        creados.Add(suelo.Id);
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warn($"Auto suelo: {Recintos.Nombre(habitacion)}: {ex.Message}");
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
            TaskDialog.Show("Pascore · Auto suelo",
                $"Suelos creados: {creados.Count}. Sin suelo por contorno abierto o sin nivel: " +
                string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Auto suelo: {creados.Count} suelos, {fallidas.Count} habitaciones sin suelo.");
        return Result.Succeeded;
    }

    /// <summary>El suelo de una habitación; null si el contorno no cierra.</summary>
    private static Floor? Crear(Document doc, Room habitacion, ElementId tipo, List<FamilyInstance> puertas)
    {
        var nivel = habitacion.Level;
        if (nivel is null)
        {
            return null;
        }
        var z = nivel.Elevation;
        var porMuro = new Dictionary<ElementId, List<Curve>>();
        var lazos = Recintos.LazosDeAcabado(habitacion, z, porMuro);
        if (lazos.Count == 0)
        {
            return null;
        }

        var contorno = ConLenguetas(habitacion, lazos, porMuro, puertas, z) ?? lazos;
        var suelo = Floor.Create(doc, contorno, tipo, nivel.Id);

        var altura = Recintos.NumeroEnTexto(habitacion.get_Parameter(BuiltInParameter.ROOM_FINISH_FLOOR));
        var desfase = suelo.get_Parameter(BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM);
        if (desfase is not null && !desfase.IsReadOnly)
        {
            desfase.Set(altura.HasValue ? altura.Value / Recintos.Pie : 0.0);
        }
        return suelo;
    }

    /// <summary>
    ///   El contorno con una lengüeta por puerta que da a la habitación. Null si
    ///   no hay puertas o la geometría no coopera: entonces vale el contorno tal cual.
    /// </summary>
    private static List<CurveLoop>? ConLenguetas(Room habitacion, List<CurveLoop> lazos,
        Dictionary<ElementId, List<Curve>> porMuro, List<FamilyInstance> puertas, double z)
    {
        var propias = puertas.Where(p => p.Host is Wall muro && porMuro.ContainsKey(muro.Id)).ToList();
        if (propias.Count == 0)
        {
            return null;
        }

        Solid solido;
        try
        {
            solido = GeometryCreationUtilities.CreateExtrusionGeometry(lazos, XYZ.BasisZ, 1.0);
        }
        catch (Exception ex)
        {
            Logger.Warn($"Auto suelo: no se pudo extruir {Recintos.Nombre(habitacion)}: {ex.Message}");
            return null;
        }

        var unidas = 0;
        foreach (var puerta in propias)
        {
            var lengueta = Lengueta(habitacion, puerta, porMuro, z);
            if (lengueta is null)
            {
                continue;
            }
            try
            {
                var prisma = GeometryCreationUtilities.CreateExtrusionGeometry(new List<CurveLoop> { lengueta }, XYZ.BasisZ, 1.0);
                solido = BooleanOperationsUtils.ExecuteBooleanOperation(solido, prisma, BooleanOperationsType.Union);
                unidas++;
            }
            catch (Exception ex)
            {
                Logger.Warn($"Auto suelo: lengüeta descartada en {Recintos.Nombre(habitacion)}: {ex.Message}");
            }
        }
        return unidas == 0 ? null : Recintos.LazosCaraInferior(solido);
    }

    /// <summary>
    ///   El rectángulo bajo una puerta: tan ancho como la hoja, desde dentro de la
    ///   habitación hasta un pelo más allá del eje del muro. El lado se decide
    ///   preguntando a la habitación qué punto está dentro.
    /// </summary>
    private static CurveLoop? Lengueta(Room habitacion, FamilyInstance puerta,
        Dictionary<ElementId, List<Curve>> porMuro, double z)
    {
        if (puerta.Host is not Wall muro || puerta.Location is not LocationPoint posicion)
        {
            return null;
        }
        var centro = new XYZ(posicion.Point.X, posicion.Point.Y, z);
        var ancho = Recintos.AnchoPuerta(puerta);
        var medioMuro = muro.Width / 2.0;

        // Solo las puertas que están sobre un tramo de este muro que cierra la habitación.
        if (!porMuro[muro.Id].Any(c => c.Distance(centro) <= medioMuro + ancho / 2.0 + 0.5))
        {
            return null;
        }

        var mano = new XYZ(puerta.HandOrientation.X, puerta.HandOrientation.Y, 0).Normalize();
        var frente = new XYZ(puerta.FacingOrientation.X, puerta.FacingOrientation.Y, 0).Normalize();
        var sonda = medioMuro + 0.5;
        var zSonda = z + 1.0;
        var haciaFrente = habitacion.IsPointInRoom(new XYZ(centro.X + frente.X * sonda, centro.Y + frente.Y * sonda, zSonda));
        var haciaAtras = habitacion.IsPointInRoom(new XYZ(centro.X - frente.X * sonda, centro.Y - frente.Y * sonda, zSonda));
        XYZ haciaDentro;
        if (haciaFrente == haciaAtras)
        {
            // Ni un lado ni otro (puerta en esquina o muro curvo): hacia el centro de la habitación.
            if (habitacion.Location is not LocationPoint centroHab)
            {
                return null;
            }
            var alCentro = new XYZ(centroHab.Point.X - centro.X, centroHab.Point.Y - centro.Y, 0);
            haciaDentro = frente.DotProduct(alCentro) >= 0 ? frente : -frente;
        }
        else
        {
            haciaDentro = haciaFrente ? frente : -frente;
        }

        var fondo = medioMuro + MargenM / Recintos.Pie;
        var dentro = centro + haciaDentro * fondo;
        var fuera = centro - haciaDentro * (MargenM / Recintos.Pie);
        var medioAncho = mano * (ancho / 2.0);
        var lazo = new CurveLoop();
        lazo.Append(Line.CreateBound(dentro - medioAncho, dentro + medioAncho));
        lazo.Append(Line.CreateBound(dentro + medioAncho, fuera + medioAncho));
        lazo.Append(Line.CreateBound(fuera + medioAncho, fuera - medioAncho));
        lazo.Append(Line.CreateBound(fuera - medioAncho, dentro - medioAncho));
        return lazo;
    }

    /// <summary>El tipo de suelo por defecto del proyecto; si no hay, el primero que exista.</summary>
    private static ElementId? TipoDeSuelo(Document doc)
    {
        var porDefecto = doc.GetDefaultElementTypeId(ElementTypeGroup.FloorType);
        if (porDefecto is not null && porDefecto != ElementId.InvalidElementId && doc.GetElement(porDefecto) is FloorType)
        {
            return porDefecto;
        }
        var primero = new FilteredElementCollector(doc).OfClass(typeof(FloorType)).Cast<FloorType>()
            .FirstOrDefault(t => !t.IsFoundationSlab);
        return primero?.Id;
    }
}
