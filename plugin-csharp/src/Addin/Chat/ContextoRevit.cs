using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Events;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Lo que el arquitecto tiene entre manos, para los chips de «contexto
///   activo» del panel: la vista, su nivel y lo que hay seleccionado.
///
///   Se lee en el evento Idling de Revit, que es el único sitio donde el panel
///   puede tocar la API sin riesgo; como mucho una vez por segundo y solo
///   lecturas ligeras. El panel se entera por <see cref="Cambio"/>.
/// </summary>
internal static class ContextoRevit
{
    private static readonly Stopwatch _desde = Stopwatch.StartNew();
    private static string _ultimo = "";

    /// <summary>Los chips, ya en texto. Se dispara solo cuando cambian.</summary>
    public static event Action<IReadOnlyList<string>>? Cambio;

    public static IReadOnlyList<string> Actual { get; private set; } = Array.Empty<string>();

    public static void AlReposar(object? sender, IdlingEventArgs e)
    {
        if (_desde.ElapsedMilliseconds < 1000)
        {
            return;
        }
        _desde.Restart();
        try
        {
            var chips = Leer(sender as UIApplication);
            var clave = string.Join("|", chips);
            if (clave == _ultimo)
            {
                return;
            }
            _ultimo = clave;
            Actual = chips;
            Cambio?.Invoke(chips);
        }
        catch (Exception ex)
        {
            // Nada de aquí puede escapar: una excepción en Idling cierra Revit.
            Logger.Warn($"No se pudo leer el contexto: {ex.Message}");
        }
    }

    /// <summary>
    ///   Revit nombra las categorías en plural («Puertas»); con un solo elemento
    ///   el chip iba en singular: «1 puerta», no «1 puertas».
    /// </summary>
    private static string Singular(string categoria)
    {
        var c = categoria.ToLowerInvariant();
        var conocidos = new Dictionary<string, string>
        {
            ["muros"] = "muro", ["puertas"] = "puerta", ["ventanas"] = "ventana", ["suelos"] = "suelo",
            ["techos"] = "techo", ["cubiertas"] = "cubierta", ["pilares"] = "pilar", ["habitaciones"] = "habitación",
            ["escaleras"] = "escalera", ["cotas"] = "cota", ["niveles"] = "nivel", ["rejillas"] = "rejilla",
            ["mobiliario"] = "mueble", ["aparatos sanitarios"] = "aparato sanitario", ["plantas"] = "planta",
            ["barandillas"] = "barandilla", ["rampas"] = "rampa", ["vigas"] = "viga", ["notas de texto"] = "nota de texto",
            ["líneas"] = "línea", ["modelos genéricos"] = "modelo genérico", ["aparcamiento"] = "plaza de aparcamiento",
            ["entorno"] = "elemento de entorno", ["planos"] = "plano", ["ventanas de vista"] = "ventana de vista",
        };
        if (conocidos.TryGetValue(c, out var singular))
        {
            return "1 " + singular;
        }
        return "1 × " + categoria;
    }

    private static List<string> Leer(UIApplication? app)
    {
        var chips = new List<string>();
        var uidoc = app?.ActiveUIDocument;
        if (uidoc is null)
        {
            return chips;
        }
        var doc = uidoc.Document;
        var vista = uidoc.ActiveView;
        if (vista is not null)
        {
            chips.Add(vista.Name);
            var nivel = vista.GenLevel;
            if (nivel is not null)
            {
                chips.Add(nivel.Name);
            }
        }

        var ids = uidoc.Selection.GetElementIds();
        if (ids.Count == 0)
        {
            return chips;
        }
        // Una sola habitación se nombra; el resto se agrupa por categoría.
        if (ids.Count == 1 && doc.GetElement(ids.First()) is Room habitacion)
        {
            var nombre = habitacion.get_Parameter(BuiltInParameter.ROOM_NAME)?.AsString() ?? "Habitación";
            var numero = habitacion.get_Parameter(BuiltInParameter.ROOM_NUMBER)?.AsString();
            chips.Add(string.IsNullOrWhiteSpace(numero) ? nombre : $"{nombre} {numero}");
            return chips;
        }
        var porCategoria = new Dictionary<string, int>();
        foreach (var id in ids.Take(500))
        {
            var categoria = doc.GetElement(id)?.Category?.Name ?? "Elementos";
            porCategoria[categoria] = porCategoria.TryGetValue(categoria, out var n) ? n + 1 : 1;
        }
        foreach (var par in porCategoria.OrderByDescending(p => p.Value).Take(3))
        {
            chips.Add(par.Value == 1 ? Singular(par.Key) : $"{par.Value} {par.Key.ToLowerInvariant()}");
        }
        if (ids.Count > 500)
        {
            chips.Add($"{ids.Count} seleccionados");
        }
        return chips;
    }
}
