using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Auto zócalo: el rodapié de cada habitación como una pieza continua por
///   anillo de contorno («Pascore Zócalo», categoría Muros), con las esquinas
///   ingletadas y los huecos de las puertas descontados.
///
///   Se probaron antes las dos vías nativas: la barandilla (sale de 1,10 m con
///   balaustres y la API no deja cambiar el tipo) y el barrido de muro (uno por
///   cara, pero en las esquinas entre muros de distinto grosor quedan huecos y
///   la API no permite alargarlos). La banda extruida del contorno de acabado,
///   desplazado 15 mm hacia dentro y de 89 mm de alto, cierra siempre.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AutoZocaloCommand : IExternalCommand
{
    internal const string Nombre = "Pascore Zócalo";

    /// <summary>Espesor y altura del rodapié, en metros.</summary>
    private const double EspesorM = 0.015;
    private const double AltoM = 0.089;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;

        var habitaciones = Recintos.Elegir(uidoc, "Toca las habitaciones que quieren zócalo; Esc para terminar");
        if (habitaciones.Count == 0)
        {
            return Result.Cancelled;
        }

        var puertas = Recintos.Puertas(doc);
        var creados = new List<ElementId>();
        var fallidas = new List<string>();
        using (var tx = new Transaction(doc, "Pascore: auto zócalo"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);
            var material = Material(doc);
            var categoria = Categoria(doc);
            foreach (var habitacion in habitaciones)
            {
                try
                {
                    var pieza = Crear(doc, habitacion, puertas, categoria, material);
                    if (pieza is null)
                    {
                        fallidas.Add(Recintos.Nombre(habitacion));
                    }
                    else
                    {
                        creados.Add(pieza.Id);
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warn($"Auto zócalo: {Recintos.Nombre(habitacion)}: {ex.Message}");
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
            TaskDialog.Show("Pascore · Auto zócalo",
                $"Zócalos creados: {creados.Count}. Sin zócalo (contorno abierto): " + string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Auto zócalo: {creados.Count} piezas, {fallidas.Count} habitaciones sin zócalo.");
        return Result.Succeeded;
    }

    /// <summary>La banda de rodapié de una habitación (todos sus anillos), sin las puertas.</summary>
    private static DirectShape? Crear(Document doc, Room habitacion, List<FamilyInstance> puertas, ElementId categoria, ElementId material)
    {
        var nivel = habitacion.Level;
        if (nivel is null)
        {
            return null;
        }
        var z = nivel.ProjectElevation + (Recintos.NumeroEnTexto(habitacion.get_Parameter(BuiltInParameter.ROOM_FINISH_FLOOR)) ?? 0.0) / Recintos.Pie;
        var espesor = EspesorM / Recintos.Pie;
        var alto = AltoM / Recintos.Pie;
        var solidos = new List<GeometryObject>();

        foreach (var anillo in habitacion.GetBoundarySegments(Recintos.OpcionesAcabado()))
        {
            var lazo = new CurveLoop();
            foreach (var segmento in anillo)
            {
                var curva = Recintos.Aplanar(segmento.GetCurve(), z);
                if (curva is not null && curva.Length > 1e-4)
                {
                    lazo.Append(curva);
                }
            }
            if (lazo.NumberOfCurves() < 3)
            {
                continue;
            }
            Solid banda;
            try
            {
                // Hacia dentro de la habitación: el sentido del lazo dice de qué lado queda.
                var signo = lazo.IsCounterclockwise(XYZ.BasisZ) ? -1.0 : 1.0;
                var interior = CurveLoop.CreateViaOffset(lazo, signo * espesor, XYZ.BasisZ);
                banda = GeometryCreationUtilities.CreateExtrusionGeometry(new List<CurveLoop> { lazo, interior }, XYZ.BasisZ, alto);
            }
            catch (Exception ex)
            {
                Logger.Warn($"Auto zócalo: anillo de {Recintos.Nombre(habitacion)} descartado: {ex.Message}");
                continue;
            }
            banda = SinPuertas(banda, habitacion, puertas, z, alto);
            solidos.Add(banda);
        }
        if (solidos.Count == 0)
        {
            return null;
        }

        var pieza = DirectShape.CreateElement(doc, categoria);
        pieza.ApplicationId = "Pascore";
        pieza.ApplicationDataId = habitacion.UniqueId;
        pieza.SetShape(solidos);
        pieza.SetName(Nombre + " · " + Recintos.Nombre(habitacion));
        if (material != ElementId.InvalidElementId)
        {
            // Las formas directas no tienen material propio: se pinta cada cara.
            foreach (var solido in solidos.OfType<Solid>())
            {
                foreach (Face cara in solido.Faces)
                {
                    try
                    {
                        doc.Paint(pieza.Id, cara, material);
                    }
                    catch (Exception)
                    {
                        // Alguna cara no admite pintura: se queda con el color de la categoría.
                    }
                }
            }
        }
        return pieza;
    }

    /// <summary>Resta un prisma por puerta que da a la habitación, un poco más ancho que la hoja.</summary>
    private static Solid SinPuertas(Solid banda, Room habitacion, List<FamilyInstance> puertas, double z, double alto)
    {
        var zSonda = z + 1.0;
        foreach (var puerta in puertas)
        {
            if (puerta.Location is not LocationPoint posicion)
            {
                continue;
            }
            var c = posicion.Point;
            var frente = new XYZ(puerta.FacingOrientation.X, puerta.FacingOrientation.Y, 0).Normalize();
            var mano = new XYZ(puerta.HandOrientation.X, puerta.HandOrientation.Y, 0).Normalize();
            var sonda = 0.8;
            var daALaHabitacion = habitacion.IsPointInRoom(new XYZ(c.X + frente.X * sonda, c.Y + frente.Y * sonda, zSonda))
                                  || habitacion.IsPointInRoom(new XYZ(c.X - frente.X * sonda, c.Y - frente.Y * sonda, zSonda));
            if (!daALaHabitacion)
            {
                continue;
            }
            var medio = Recintos.AnchoPuerta(puerta) / 2.0 + 0.02 / Recintos.Pie;
            var fondo = 0.6 / Recintos.Pie;
            var esquinas = new[]
            {
                c + mano * medio + frente * fondo, c - mano * medio + frente * fondo,
                c - mano * medio - frente * fondo, c + mano * medio - frente * fondo,
            };
            var lazo = new CurveLoop();
            for (var i = 0; i < 4; i++)
            {
                var p0 = new XYZ(esquinas[i].X, esquinas[i].Y, z - 0.1);
                var p1 = new XYZ(esquinas[(i + 1) % 4].X, esquinas[(i + 1) % 4].Y, z - 0.1);
                lazo.Append(Line.CreateBound(p0, p1));
            }
            try
            {
                var prisma = GeometryCreationUtilities.CreateExtrusionGeometry(new List<CurveLoop> { lazo }, XYZ.BasisZ, alto + 0.5);
                banda = BooleanOperationsUtils.ExecuteBooleanOperation(banda, prisma, BooleanOperationsType.Difference);
            }
            catch (Exception ex)
            {
                Logger.Warn($"Auto zócalo: hueco de puerta {puerta.Id.Value} no restado: {ex.Message}");
            }
        }
        return banda;
    }

    /// <summary>Muros si el proyecto lo admite para formas directas; si no, modelo genérico.</summary>
    private static ElementId Categoria(Document doc)
    {
        var muros = new ElementId(BuiltInCategory.OST_Walls);
        return DirectShape.IsValidCategoryId(muros, doc) ? muros : new ElementId(BuiltInCategory.OST_GenericModel);
    }

    /// <summary>Material «Pascore Zócalo» (madera clara), creado la primera vez.</summary>
    private static ElementId Material(Document doc)
    {
        var existente = new FilteredElementCollector(doc).OfClass(typeof(Autodesk.Revit.DB.Material))
            .Cast<Autodesk.Revit.DB.Material>().FirstOrDefault(m => m.Name == Nombre);
        if (existente is not null)
        {
            return existente.Id;
        }
        try
        {
            var id = Autodesk.Revit.DB.Material.Create(doc, Nombre);
            var material = (Autodesk.Revit.DB.Material)doc.GetElement(id);
            material.Color = new Color(214, 196, 168);
            material.UseRenderAppearanceForShading = false;
            return id;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Auto zócalo: sin material propio: {ex.Message}");
            return ElementId.InvalidElementId;
        }
    }
}
