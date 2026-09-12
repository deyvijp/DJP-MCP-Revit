using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;

namespace DJPMCP.Plugin.Addin.Vistas;

/// <summary>
///   Habitaciones automáticas: en cada recinto cerrado del nivel, como
///   «Colocar habitaciones automáticamente», y nombradas con el texto que el
///   plano ya tiene dentro («SALA» sobre «21.62 M2»).
///
///   Muchos proyectos del estudio no usan habitaciones de Revit: el nombre es
///   un texto suelto. Sin habitaciones no hay 3D por habitación, ni tablas de
///   áreas, ni acabados por local.
/// </summary>
internal static class HabitacionesAuto
{
    /// <summary>Líneas que no son un nombre: áreas y cotas de piso.</summary>
    private static readonly Regex NoNombre = new(@"(\d+([.,]\d+)?\s*m(2|²))|n\.?\s*p\.?\s*t",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

    /// <summary>Planta abierta: «RECIBIDOR / SALA / COMEDOR», no más.</summary>
    private const int MaxNombres = 3;

    /// <summary>Un texto más largo es una nota, no el nombre del espacio.</summary>
    private const int LargoMaximo = 40;

    public static bool TieneHabitaciones(Document doc, Level? nivel) =>
        new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms).WhereElementIsNotElementType()
            .OfType<Room>().Any(r => r.Area > 0 && (nivel is null || r.LevelId == nivel.Id));

    public static Phase? FaseDeVista(Document doc, View vista)
    {
        if (vista.get_Parameter(BuiltInParameter.VIEW_PHASE)?.AsElementId() is { } id &&
            doc.GetElement(id) is Phase fase)
        {
            return fase;
        }
        return doc.Phases.Size > 0 ? doc.Phases.get_Item(doc.Phases.Size - 1) : null;
    }

    /// <summary>Crea y nombra las habitaciones del nivel en su propia transacción. Devuelve cuántas.</summary>
    public static int Crear(Document doc, Level nivel, Phase fase)
    {
        using var tx = new Transaction(doc, "Pascore: habitaciones automáticas");
        tx.Start();
        // Los avisos de habitaciones (recinto no cerrado, redundante) se descartan:
        // si no, Revit abre un diálogo al confirmar.
        var opciones = tx.GetFailureHandlingOptions();
        opciones.SetFailuresPreprocessor(new SinAvisos());
        tx.SetFailureHandlingOptions(opciones);

        var ids = doc.Create.NewRooms2(nivel, fase);
        doc.Regenerate();
        var textos = TextosDelNivel(doc, nivel);
        var z = nivel.ProjectElevation + 1.0;
        var hechas = 0;
        foreach (var id in ids)
        {
            if (doc.GetElement(id) is not Room habitacion || habitacion.Area <= 0)
            {
                continue;
            }
            var nombre = Nombre(habitacion, textos, z);
            if (nombre is not null)
            {
                habitacion.get_Parameter(BuiltInParameter.ROOM_NAME)?.Set(nombre);
            }
            hechas++;
        }
        tx.Commit();
        Logger.Info($"Habitaciones automáticas: {hechas} en {nivel.Name}.");
        return hechas;
    }

    private static List<(string Texto, XYZ Punto)> TextosDelNivel(Document doc, Level nivel)
    {
        var vistas = new HashSet<ElementId>(new FilteredElementCollector(doc).OfClass(typeof(ViewPlan))
            .Cast<ViewPlan>().Where(v => !v.IsTemplate && v.GenLevel?.Id == nivel.Id).Select(v => v.Id));
        return new FilteredElementCollector(doc).OfClass(typeof(TextNote)).Cast<TextNote>()
            .Where(t => vistas.Contains(t.OwnerViewId) && !string.IsNullOrWhiteSpace(t.Text))
            .Select(t => (t.Text, t.Coord)).ToList();
    }

    internal static string? NombreDeTexto(string texto)
    {
        foreach (var linea in texto.Replace("\r", "\n").Split('\n'))
        {
            var limpia = string.Join(" ", linea.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries));
            // Un nombre tiene al menos dos letras: «1/2» o «+0.15» no lo son.
            if (limpia.Count(char.IsLetter) >= 2 && limpia.Length <= LargoMaximo && !NoNombre.IsMatch(limpia))
            {
                return limpia;
            }
        }
        return null;
    }

    private static string? Nombre(Room habitacion, List<(string Texto, XYZ Punto)> textos, double z)
    {
        var centro = (habitacion.Location as LocationPoint)?.Point;
        var candidatos = new List<(double Distancia, string Nombre)>();
        foreach (var (texto, p) in textos)
        {
            if (!habitacion.IsPointInRoom(new XYZ(p.X, p.Y, z)))
            {
                continue;
            }
            var nombre = NombreDeTexto(texto);
            if (nombre is not null)
            {
                var d = centro is null ? 0 : Math.Pow(p.X - centro.X, 2) + Math.Pow(p.Y - centro.Y, 2);
                candidatos.Add((d, nombre));
            }
        }
        if (candidatos.Count == 0)
        {
            return null;
        }
        // En planta abierta (sin muros entre sala, comedor y recibidor) Revit hace
        // un solo recinto con varios rótulos dentro: se juntan, del centro hacia fuera.
        var nombres = candidatos.OrderBy(c => c.Distancia).Select(c => c.Nombre)
            .Distinct(StringComparer.OrdinalIgnoreCase).Take(MaxNombres);
        return string.Join(" / ", nombres);
    }

    private sealed class SinAvisos : IFailuresPreprocessor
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
}
