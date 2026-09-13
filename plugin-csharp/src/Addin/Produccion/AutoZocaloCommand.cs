using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Auto zócalo: el rodapié de cada habitación como barridos de muro del tipo
///   «Pascore Zócalo», uno por cara de muro que da a la habitación.
///
///   Es lo que Revit tiene para un rodapié: un perfil que recorre la base del
///   muro, se recorta solo en puertas y huecos, se mide como longitud y se
///   cambia de perfil desde el tipo. Se probó primero como barandilla (lo que
///   hacen otras herramientas): salía de 1,10 m con balaustres y la API no
///   deja quitarlos ni cambiar la estructura de barandal, así que se descartó.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AutoZocaloCommand : IExternalCommand
{
    internal const string TipoNombre = "Pascore Zócalo";

    /// <summary>Perfiles de rodapié por preferencia: una imposta plana de 19 x 89 mm es un zócalo de verdad.</summary>
    private static readonly string[] Perfiles = { "19 x 89", "19 x 140", "Imposta", "Fascia", "Zócalo", "Rodapié", "Skirting" };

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

        var creados = new List<ElementId>();
        var fallidas = new List<string>();
        using (var tx = new Transaction(doc, "Pascore: auto zócalo"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);
            var tipo = AsegurarTipo(doc);
            if (tipo is null)
            {
                tx.RollBack();
                TaskDialog.Show("Pascore · Auto zócalo",
                    "El proyecto no tiene ningún tipo de barrido de muro del que partir (Barrido de muro › Cornisa o Cubrejuntas).");
                return Result.Failed;
            }
            // Una cara de muro que da a dos habitaciones (un pasillo, una sala en L) lleva un solo zócalo.
            var hechas = Existentes(doc, tipo);
            foreach (var habitacion in habitaciones)
            {
                try
                {
                    var tramos = Crear(doc, habitacion, tipo, hechas);
                    if (tramos.Count == 0 && !hechas.Any())
                    {
                        fallidas.Add(Recintos.Nombre(habitacion));
                    }
                    creados.AddRange(tramos);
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
                $"Zócalos creados: {creados.Count}. Sin zócalo (sin muros que la cierren): " + string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Auto zócalo: {creados.Count} barridos, {fallidas.Count} habitaciones sin zócalo.");
        return Result.Succeeded;
    }

    /// <summary>Un barrido por cara de muro del contorno que mira a la habitación.</summary>
    private static List<ElementId> Crear(Document doc, Room habitacion, ElementId tipo, HashSet<string> hechas)
    {
        var salida = new List<ElementId>();
        if (habitacion.Location is not LocationPoint centroHab)
        {
            return salida;
        }
        var centro = centroHab.Point;
        // El zócalo arranca en el pavimento acabado: el número del texto «Acabado del suelo», si lo hay.
        var base_ = Recintos.NumeroEnTexto(habitacion.get_Parameter(BuiltInParameter.ROOM_FINISH_FLOOR)) ?? 0.0;

        foreach (var anillo in habitacion.GetBoundarySegments(Recintos.OpcionesAcabado()))
        {
            foreach (var segmento in anillo)
            {
                if (doc.GetElement(segmento.ElementId) is not Wall muro || muro.Location is not LocationCurve eje)
                {
                    continue;
                }
                var medio = eje.Curve.Evaluate(0.5, true);
                var hacia = new XYZ(centro.X - medio.X, centro.Y - medio.Y, 0);
                // Orientation apunta al lado exterior del muro: si la habitación está ahí, el zócalo va en esa cara.
                var lado = hacia.DotProduct(muro.Orientation) > 0 ? WallSide.Exterior : WallSide.Interior;
                var clave = $"{muro.Id.Value}:{lado}";
                if (!hechas.Add(clave))
                {
                    continue;
                }
                try
                {
                    salida.Add(CrearApoyado(doc, muro, tipo, lado, habitacion.Level.ProjectElevation + base_ / Recintos.Pie).Id);
                }
                catch (Exception ex)
                {
                    // Un muro cortina o uno sin caras no admite barridos: se sigue con el resto.
                    Logger.Warn($"Auto zócalo: muro {muro.Id.Value} sin barrido: {ex.Message}");
                }
            }
        }
        return salida;
    }

    /// <summary>
    ///   El barrido con su base en la cota del pavimento. «Distance» mide hasta el
    ///   origen del perfil, y ese origen depende del perfil (medido: el de cornisa
    ///   cuelga 18 cm por debajo del punto). Se crea, se mide dónde quedó y se
    ///   vuelve a crear corregido si no apoya en el suelo.
    /// </summary>
    private static WallSweep CrearApoyado(Document doc, Wall muro, ElementId tipo, WallSide lado, double zSuelo)
    {
        var distancia = zSuelo - (muro.get_BoundingBox(null)?.Min.Z ?? zSuelo);
        var barrido = WallSweep.Create(muro, tipo, Info(lado, distancia));
        doc.Regenerate();
        var caja = barrido.get_BoundingBox(null);
        if (caja is not null && Math.Abs(caja.Min.Z - zSuelo) > 0.002 / Recintos.Pie)
        {
            var corregida = distancia + (zSuelo - caja.Min.Z);
            doc.Delete(barrido.Id);
            barrido = WallSweep.Create(muro, tipo, Info(lado, corregida));
        }
        return barrido;
    }

    private static WallSweepInfo Info(WallSide lado, double distancia) => new(WallSweepType.Sweep, false)
    {
        WallSide = lado,
        Distance = distancia,
        DistanceMeasuredFrom = DistanceMeasuredFrom.Base,
    };

    /// <summary>Caras de muro que ya tienen un zócalo de Pascore, para no duplicarlo.</summary>
    private static HashSet<string> Existentes(Document doc, ElementId tipo)
    {
        var claves = new HashSet<string>();
        foreach (var barrido in new FilteredElementCollector(doc).OfClass(typeof(WallSweep)).Cast<WallSweep>())
        {
            if (barrido.GetTypeId() != tipo)
            {
                continue;
            }
            try
            {
                var info = barrido.GetWallSweepInfo();
                foreach (var idMuro in barrido.GetHostIds())
                {
                    claves.Add($"{idMuro.Value}:{info.WallSide}");
                }
            }
            catch (Exception)
            {
                // Barrido sin anfitrión (huérfano): no cuenta.
            }
        }
        return claves;
    }

    /// <summary>El tipo «Pascore Zócalo»: un barrido de muro con perfil de imposta plana.</summary>
    private static ElementId? AsegurarTipo(Document doc)
    {
        var tipos = new FilteredElementCollector(doc).OfClass(typeof(ElementType))
            .OfCategory(BuiltInCategory.OST_Cornices).Cast<ElementType>().ToList();
        var existente = tipos.FirstOrDefault(t => Recintos.NombreTipo(t) == TipoNombre);
        if (existente is not null)
        {
            return existente.Id;
        }
        var base_ = tipos.FirstOrDefault(t => t.FamilyName.IndexOf("arrido", StringComparison.OrdinalIgnoreCase) >= 0
                                              || t.FamilyName.IndexOf("Sweep", StringComparison.OrdinalIgnoreCase) >= 0)
                    ?? tipos.FirstOrDefault();
        if (base_ is null)
        {
            return null;
        }
        try
        {
            var nuevo = base_.Duplicate(TipoNombre);
            var perfil = Perfil(doc);
            var parametro = nuevo.get_Parameter(BuiltInParameter.WALL_SWEEP_PROFILE_PARAM);
            if (perfil is not null && parametro is { IsReadOnly: false })
            {
                parametro.Set(perfil.Id);
            }
            Logger.Info($"Auto zócalo: tipo «{TipoNombre}» creado a partir de «{Recintos.NombreTipo(base_)}» con perfil " +
                        $"«{(perfil is null ? "el del original" : Recintos.NombreTipo(perfil))}».");
            return nuevo.Id;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Auto zócalo: no se pudo duplicar el tipo de barrido: {ex.Message}");
            return base_.Id;
        }
    }

    private static FamilySymbol? Perfil(Document doc)
    {
        var perfiles = new FilteredElementCollector(doc).OfClass(typeof(FamilySymbol))
            .OfCategory(BuiltInCategory.OST_ProfileFamilies).Cast<FamilySymbol>().ToList();
        foreach (var clave in Perfiles)
        {
            var hallado = perfiles.FirstOrDefault(p =>
                Recintos.NombreTipo(p).IndexOf(clave, StringComparison.OrdinalIgnoreCase) >= 0 ||
                p.FamilyName.IndexOf(clave, StringComparison.OrdinalIgnoreCase) >= 0);
            if (hallado is not null)
            {
                return hallado;
            }
        }
        return null;
    }
}
