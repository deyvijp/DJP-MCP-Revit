using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Auto zócalo: el rodapié de cada habitación como barandillas del tipo
///   «Pascore Zócalo», un tramo por paño de muro y cortado en las puertas.
///
///   Una barandilla es lo que Revit ofrece para «un perfil que sigue una línea
///   pegado a la pared»: se mide como longitud, se corta con el muro en sección
///   y se puede cambiar de perfil desde el tipo. El tipo se crea duplicando el
///   primero del proyecto si no existe; traer un perfil de zócalo de verdad
///   desde un .rvt de recursos (como la plantilla de presentación 3D) es la
///   siguiente mejora.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AutoZocaloCommand : IExternalCommand
{
    internal const string TipoNombre = "Pascore Zócalo";

    /// <summary>Tramos más cortos que esto (3 cm) son restos del corte por puertas: no se dibujan.</summary>
    private const double TramoMinimoM = 0.03;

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
            var tipo = AsegurarTipo(doc);
            if (tipo is null)
            {
                tx.RollBack();
                TaskDialog.Show("Pascore · Auto zócalo", "El proyecto no tiene ningún tipo de barandilla del que partir.");
                return Result.Failed;
            }
            foreach (var habitacion in habitaciones)
            {
                try
                {
                    var tramos = Crear(doc, habitacion, tipo, puertas);
                    if (tramos.Count == 0)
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
                $"Tramos de zócalo creados: {creados.Count}. Sin zócalo: " + string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Auto zócalo: {creados.Count} tramos, {fallidas.Count} habitaciones sin zócalo.");
        return Result.Succeeded;
    }

    /// <summary>Los tramos de una habitación: un paño de muro cada uno, sin las puertas.</summary>
    private static List<ElementId> Crear(Document doc, Room habitacion, ElementId tipo, List<FamilyInstance> puertas)
    {
        var tramos = new List<ElementId>();
        var nivel = habitacion.Level;
        if (nivel is null)
        {
            return tramos;
        }
        var contorno = habitacion.GetBoundarySegments(Recintos.OpcionesAcabado());
        if (contorno is null)
        {
            return tramos;
        }

        var z = nivel.Elevation;
        var altura = Recintos.NumeroEnTexto(habitacion.get_Parameter(BuiltInParameter.ROOM_FINISH_FLOOR));
        var desfase = altura.HasValue ? altura.Value / Recintos.Pie : 0.0;

        foreach (var anillo in contorno)
        {
            var muros = new HashSet<ElementId>(anillo.Select(s => s.ElementId).Where(id => id != ElementId.InvalidElementId));
            var propias = puertas.Where(p => p.Host is Wall muro && muros.Contains(muro.Id)).ToList();
            foreach (var pano in UnirColineales(anillo, z))
            {
                foreach (var tramo in SinPuertas(pano, propias, z))
                {
                    if (tramo.Length < TramoMinimoM / Recintos.Pie)
                    {
                        continue;
                    }
                    var lazo = new CurveLoop();
                    lazo.Append(tramo);
                    var barandilla = Railing.Create(doc, lazo, tipo, nivel.Id);
                    var base_ = barandilla.get_Parameter(BuiltInParameter.STAIRS_RAILING_HEIGHT_OFFSET)
                                ?? barandilla.LookupParameter("Desfase de base")
                                ?? barandilla.LookupParameter("Base Offset");
                    if (base_ is not null && !base_.IsReadOnly && Math.Abs(desfase) > 1e-6)
                    {
                        base_.Set(desfase);
                    }
                    tramos.Add(barandilla.Id);
                }
            }
        }
        return tramos;
    }

    /// <summary>
    ///   Los segmentos del contorno fundidos por paños: dos rectos seguidos y
    ///   alineados son un solo tramo, también al cerrar el anillo. Los arcos
    ///   quedan como están.
    /// </summary>
    private static List<Curve> UnirColineales(IList<BoundarySegment> anillo, double z)
    {
        var curvas = anillo.Select(s => Recintos.Aplanar(s.GetCurve(), z))
            .Where(c => c is not null && c.Length > 0.01).Cast<Curve>().ToList();
        if (curvas.Count <= 1)
        {
            return curvas;
        }

        var panos = new List<Curve> { curvas[0] };
        for (var i = 1; i < curvas.Count; i++)
        {
            var ultimo = panos[panos.Count - 1];
            if (Alineados(ultimo, curvas[i]))
            {
                panos[panos.Count - 1] = Line.CreateBound(ultimo.GetEndPoint(0), curvas[i].GetEndPoint(1));
            }
            else
            {
                panos.Add(curvas[i]);
            }
        }
        // El anillo cierra: si el último paño sigue en el primero, son el mismo.
        if (panos.Count > 1 && Alineados(panos[panos.Count - 1], panos[0]))
        {
            panos[0] = Line.CreateBound(panos[panos.Count - 1].GetEndPoint(0), panos[0].GetEndPoint(1));
            panos.RemoveAt(panos.Count - 1);
        }
        return panos;
    }

    private static bool Alineados(Curve a, Curve b) =>
        a is Line la && b is Line lb
        && la.Direction.CrossProduct(lb.Direction).IsAlmostEqualTo(XYZ.Zero)
        && la.Direction.DotProduct(lb.Direction) > 0
        && a.GetEndPoint(1).IsAlmostEqualTo(b.GetEndPoint(0));

    /// <summary>
    ///   El paño sin los huecos de puerta: cada puerta se proyecta sobre la curva
    ///   y se retira medio ancho a cada lado (en un arco, medido en ángulo).
    /// </summary>
    private static List<Curve> SinPuertas(Curve pano, List<FamilyInstance> puertas, double z)
    {
        var inicio = pano.GetEndParameter(0);
        var fin = pano.GetEndParameter(1);
        var huecos = new List<Hueco>();
        foreach (var puerta in puertas)
        {
            if (puerta.Host is not Wall muro || puerta.Location is not LocationPoint posicion)
            {
                continue;
            }
            var centro = new XYZ(posicion.Point.X, posicion.Point.Y, z);
            if (pano.Distance(centro) > muro.Width / 2.0 + 0.1)
            {
                continue;
            }
            var proyeccion = pano.Project(centro);
            if (proyeccion is null)
            {
                continue;
            }
            var medio = Recintos.AnchoPuerta(puerta) / 2.0;
            if (pano is Arc arco)
            {
                medio /= arco.Radius;
            }
            var desde = Math.Max(inicio, Math.Min(fin, proyeccion.Parameter - medio));
            var hasta = Math.Max(inicio, Math.Min(fin, proyeccion.Parameter + medio));
            if (hasta > desde + 0.001)
            {
                huecos.Add(new Hueco(desde, hasta));
            }
        }
        if (huecos.Count == 0)
        {
            return new List<Curve> { pano };
        }

        var tramos = new List<Curve>();
        var cursor = inicio;
        foreach (var hueco in huecos.OrderBy(h => h.Desde))
        {
            if (hueco.Desde > cursor + 0.001)
            {
                var tramo = Recintos.SubCurva(pano, cursor, hueco.Desde);
                if (tramo is not null)
                {
                    tramos.Add(tramo);
                }
            }
            cursor = Math.Max(cursor, hueco.Hasta);
        }
        if (fin > cursor + 0.001)
        {
            var tramo = Recintos.SubCurva(pano, cursor, fin);
            if (tramo is not null)
            {
                tramos.Add(tramo);
            }
        }
        return tramos;
    }

    /// <summary>
    ///   El tipo «Pascore Zócalo»; si no existe, un duplicado del primer tipo de
    ///   barandilla del proyecto con ese nombre. Llamar dentro de la transacción.
    /// </summary>
    private static ElementId? AsegurarTipo(Document doc)
    {
        var tipos = new FilteredElementCollector(doc).OfClass(typeof(RailingType)).Cast<RailingType>().ToList();
        var existente = tipos.FirstOrDefault(t => Recintos.NombreTipo(t) == TipoNombre);
        if (existente is not null)
        {
            return existente.Id;
        }
        var base_ = tipos.FirstOrDefault();
        if (base_ is null)
        {
            return null;
        }
        try
        {
            // El perfil del duplicado es el de la barandilla original. Un perfil
            // de rodapié de verdad vendrá de un .rvt de recursos, como la plantilla 3D.
            var nuevo = base_.Duplicate(TipoNombre);
            Logger.Info($"Auto zócalo: tipo «{TipoNombre}» creado a partir de «{Recintos.NombreTipo(base_)}».");
            return nuevo.Id;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Auto zócalo: no se pudo duplicar el tipo de barandilla: {ex.Message}");
            return base_.Id;
        }
    }

    private sealed class Hueco
    {
        public Hueco(double desde, double hasta)
        {
            Desde = desde;
            Hasta = hasta;
        }

        public double Desde { get; }
        public double Hasta { get; }
    }
}
