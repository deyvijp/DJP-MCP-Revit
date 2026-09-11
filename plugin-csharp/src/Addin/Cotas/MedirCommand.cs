using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Cotas;

/// <summary>
///   Mide lo que haya seleccionado sin crear nada en el modelo.
///
///   Es la herramienta que falta cuando uno solo quiere saber un número: cuánto
///   muro hay, cuánta área suman esas habitaciones, a qué distancia están dos
///   elementos. La cinta de Revit obliga a encadenar cotas temporales o abrir
///   una tabla de planificación para responder eso; aquí es un clic y no deja
///   rastro en el modelo.
/// </summary>
[Transaction(TransactionMode.ReadOnly)]
public sealed class MedirCommand : IExternalCommand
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
        var seleccion = uidoc.Selection.GetElementIds().Select(doc.GetElement).Where(e => e is not null).ToList();

        if (seleccion.Count == 0)
        {
            Mostrar("Nada seleccionado",
                "Selecciona lo que quieras medir —muros, habitaciones, suelos, puertas— y vuelve a pulsar.\n\n" +
                "Medir no modifica el modelo.");
            return Result.Cancelled;
        }

        var lineas = new List<string>();

        var muros = seleccion.OfType<Wall>().ToList();
        if (muros.Count > 0)
        {
            double largo = muros.Sum(m => m.Location is LocationCurve c ? c.Curve.Length : 0.0);
            double area = muros.Sum(m => Valor(m, BuiltInParameter.HOST_AREA_COMPUTED));
            double volumen = muros.Sum(m => Valor(m, BuiltInParameter.HOST_VOLUME_COMPUTED));
            lineas.Add($"Muros: {muros.Count}");
            lineas.Add($"   longitud total   {Metros(largo)} m");
            if (area > 0)
            {
                lineas.Add($"   superficie       {MetrosCuadrados(area)} m²");
            }
            if (volumen > 0)
            {
                lineas.Add($"   volumen          {MetrosCubicos(volumen)} m³");
            }
        }

        var habitaciones = seleccion.OfType<Room>().Where(r => r.Area > 0).ToList();
        if (habitaciones.Count > 0)
        {
            lineas.Add($"Habitaciones: {habitaciones.Count}");
            lineas.Add($"   área total       {MetrosCuadrados(habitaciones.Sum(r => r.Area))} m²");
            lineas.Add($"   perímetro total  {Metros(habitaciones.Sum(r => r.Perimeter))} m");
            foreach (var r in habitaciones.OrderByDescending(r => r.Area).Take(12))
            {
                lineas.Add($"   · {Nombre(r)}  {MetrosCuadrados(r.Area)} m²");
            }
            if (habitaciones.Count > 12)
            {
                lineas.Add($"   · … y {habitaciones.Count - 12} más");
            }
        }

        var suelos = seleccion.OfType<Floor>().ToList();
        if (suelos.Count > 0)
        {
            lineas.Add($"Suelos: {suelos.Count}");
            lineas.Add($"   área total       {MetrosCuadrados(suelos.Sum(s => Valor(s, BuiltInParameter.HOST_AREA_COMPUTED)))} m²");
        }

        foreach (var (categoria, titulo) in new[]
                 {
                     (BuiltInCategory.OST_Doors, "Puertas"),
                     (BuiltInCategory.OST_Windows, "Ventanas"),
                 })
        {
            var piezas = seleccion.OfType<FamilyInstance>()
                .Where(f => f.Category is not null && f.Category.Id == new ElementId(categoria))
                .ToList();
            if (piezas.Count == 0)
            {
                continue;
            }
            lineas.Add($"{titulo}: {piezas.Count}");
            foreach (var grupo in piezas.GroupBy(f => f.Symbol?.Name ?? "sin tipo").OrderByDescending(g => g.Count()))
            {
                lineas.Add($"   · {grupo.Key}  ×{grupo.Count()}");
            }
        }

        // Dos elementos: lo que casi siempre se quiere saber es la distancia entre ellos.
        if (seleccion.Count == 2)
        {
            var a = Centro(seleccion[0]);
            var b = Centro(seleccion[1]);
            if (a is not null && b is not null)
            {
                lineas.Add("Distancia entre los dos elementos");
                lineas.Add($"   en línea recta   {Metros(a.DistanceTo(b))} m");
                lineas.Add($"   en X             {Metros(Math.Abs(a.X - b.X))} m");
                lineas.Add($"   en Y             {Metros(Math.Abs(a.Y - b.Y))} m");
            }
        }

        if (lineas.Count == 0)
        {
            var porCategoria = seleccion
                .Where(e => e.Category is not null)
                .GroupBy(e => e.Category!.Name)
                .OrderByDescending(g => g.Count());
            lineas.Add($"Seleccionados: {seleccion.Count} elementos");
            foreach (var grupo in porCategoria)
            {
                lineas.Add($"   · {grupo.Key}  ×{grupo.Count()}");
            }
            lineas.Add("");
            lineas.Add("Ninguno de ellos tiene una medida que Medir sepa resumir todavía.");
        }

        Mostrar($"Medidas de la selección ({seleccion.Count} elementos)",
            string.Join("\n", lineas));
        return Result.Succeeded;
    }

    private static string Nombre(Room habitacion)
    {
        var p = habitacion.get_Parameter(BuiltInParameter.ROOM_NAME);
        var nombre = p?.AsString();
        return string.IsNullOrWhiteSpace(nombre) ? "sin nombre" : nombre!;
    }

    private static double Valor(Element elemento, BuiltInParameter parametro)
    {
        var p = elemento.get_Parameter(parametro);
        return p is null ? 0.0 : p.AsDouble();
    }

    private static XYZ? Centro(Element elemento)
    {
        if (elemento.Location is LocationPoint punto)
        {
            return punto.Point;
        }
        var caja = elemento.get_BoundingBox(null);
        return caja is null ? null : (caja.Min + caja.Max).Multiply(0.5);
    }

    private static string Metros(double pies)
        => UnitUtils.ConvertFromInternalUnits(pies, UnitTypeId.Meters).ToString("N2", CultureInfo.CurrentCulture);

    private static string MetrosCuadrados(double piesCuadrados)
        => UnitUtils.ConvertFromInternalUnits(piesCuadrados, UnitTypeId.SquareMeters).ToString("N2", CultureInfo.CurrentCulture);

    private static string MetrosCubicos(double piesCubicos)
        => UnitUtils.ConvertFromInternalUnits(piesCubicos, UnitTypeId.CubicMeters).ToString("N2", CultureInfo.CurrentCulture);

    private static void Mostrar(string titulo, string texto)
    {
        var dialogo = new TaskDialog("Pascore")
        {
            MainInstruction = titulo,
            MainContent = texto,
        };
        dialogo.Show();
    }
}
