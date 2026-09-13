using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Acotar líneas: una cota por cada línea seleccionada, apoyada en sus dos
///   extremos y separada 40 cm a un lado. Si la línea es un separador de
///   habitación, la cota se pone hacia dentro de la habitación que cierra y
///   recoge además las jambas de las puertas y ventanas que caen sobre ella,
///   de modo que salga la cadena completa del paño. Los tramos cortos llevan
///   el texto apartado para que no se pisen entre sí.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarLineasCommand : IExternalCommand
{
    /// <summary>Separación de la cota respecto a la línea, en pies.</summary>
    private const double Separacion = 0.40 / Recintos.Pie;

    /// <summary>Por debajo de esta longitud el texto no cabe entre los tiques.</summary>
    private const double TramoCorto = 0.35 / Recintos.Pie;

    /// <summary>Cuánto se aparta el texto de un tramo corto, en pies.</summary>
    private const double SaltoTexto = 0.25 / Recintos.Pie;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        var vista = uidoc.ActiveView;
        if (vista is View3D || vista.IsTemplate)
        {
            TaskDialog.Show("Pascore · Acotar líneas", "Las cotas van en una vista 2D: planta, sección, alzado o dibujo.");
            return Result.Cancelled;
        }

        var lineas = uidoc.Selection.GetElementIds().Select(doc.GetElement).OfType<CurveElement>()
            .Where(c => c.GeometryCurve is not null && c.GeometryCurve.IsBound).ToList();
        if (lineas.Count == 0)
        {
            TaskDialog.Show("Pascore · Acotar líneas",
                "Selecciona líneas de detalle o separadores de habitación y vuelve a pulsar.");
            return Result.Cancelled;
        }

        var tipo = TipoPascore(doc);
        var contexto = lineas.Any(EsSeparador) && vista is ViewPlan ? new ContextoHabitaciones(doc, vista) : null;

        var hechas = 0;
        using (var tx = new Transaction(doc, "Pascore: acotar líneas"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);
            var creadas = new List<CotaCreada>();
            foreach (var linea in lineas)
            {
                var cota = contexto is not null && EsSeparador(linea)
                    ? CotaDeSeparador(doc, vista, linea, contexto, tipo)
                    : CotaSimple(doc, vista, linea, tipo);
                if (cota is not null)
                {
                    creadas.Add(cota);
                }
            }
            if (creadas.Count > 0)
            {
                // Las posiciones de texto solo son de fiar con la cota regenerada.
                doc.Regenerate();
                foreach (var cota in creadas)
                {
                    ApartarTextosCortos(cota);
                }
            }
            hechas = creadas.Count;
            tx.Commit();
        }

        Logger.Info($"Acotar líneas: {hechas} cotas de {lineas.Count} líneas en «{vista.Name}».");
        if (hechas < lineas.Count)
        {
            TaskDialog.Show("Pascore · Acotar líneas",
                $"Se acotaron {hechas} de {lineas.Count} líneas. Las demás no ofrecen referencias en esta vista " +
                "(curvas sin extremos o líneas de otra vista).");
        }
        return hechas > 0 ? Result.Succeeded : Result.Cancelled;
    }

    private static bool EsSeparador(CurveElement linea) =>
        linea.Category is not null && linea.Category.Id.Value == (long)BuiltInCategory.OST_RoomSeparationLines;

    /// <summary>El tipo de cota «Pascore» si el proyecto lo tiene; si no, null y se usa el de por defecto.</summary>
    private static DimensionType? TipoPascore(Document doc) =>
        new FilteredElementCollector(doc).OfClass(typeof(DimensionType)).Cast<DimensionType>()
            .FirstOrDefault(t => t.StyleType == DimensionStyleType.Linear &&
                                 string.Equals(Recintos.NombreTipo(t), "Pascore", StringComparison.OrdinalIgnoreCase));

    /// <summary>Cota entre los dos extremos de la línea, a un lado cualquiera.</summary>
    private static CotaCreada? CotaSimple(Document doc, View vista, CurveElement linea, DimensionType? tipo)
    {
        var curva = linea.GeometryCurve;
        var geo = new Geometria(curva, vista);
        var refs = new List<Referencia>();
        Anadir(refs, curva.GetEndPointReference(0), geo.A, geo);
        Anadir(refs, curva.GetEndPointReference(1), geo.B, geo);
        return Crear(doc, vista, geo, refs, tipo, linea);
    }

    /// <summary>
    ///   Cota del separador hacia dentro de su habitación, con los extremos y
    ///   las jambas de los huecos que descansan sobre la línea.
    /// </summary>
    private static CotaCreada? CotaDeSeparador(Document doc, View vista, CurveElement linea,
        ContextoHabitaciones contexto, DimensionType? tipo)
    {
        var curva = linea.GeometryCurve;
        var geo = new Geometria(curva, vista);
        if (contexto.HabitacionDe(linea.Id) is { } habitacion)
        {
            var sonda = new XYZ(geo.Medio.X, geo.Medio.Y, contexto.CotaZ(habitacion)) + geo.Perpendicular * 1.0;
            if (!habitacion.IsPointInRoom(sonda))
            {
                geo = geo.Volteada();
            }
        }

        var refs = new List<Referencia>();
        Anadir(refs, curva.GetEndPointReference(0), geo.A, geo);
        Anadir(refs, curva.GetEndPointReference(1), geo.B, geo);
        foreach (var hueco in contexto.Huecos)
        {
            if (hueco.Location is not LocationPoint punto)
            {
                continue;
            }
            var mano = hueco.HandOrientation;
            if (Math.Abs(mano.DotProduct(geo.Direccion)) < 0.95)
            {
                continue;
            }
            var centro = new XYZ(punto.Point.X, punto.Point.Y, geo.Medio.Z);
            var alLargo = (centro - geo.A).DotProduct(geo.Direccion);
            var separado = (centro - geo.A).CrossProduct(geo.Direccion).GetLength();
            if (alLargo < -0.5 || alLargo > geo.Longitud + 0.5 || separado > 2.5)
            {
                continue;
            }
            var mitad = Recintos.AnchoPuerta(hueco) / 2.0;
            var izquierda = ReferenciaDe(hueco, FamilyInstanceReferenceType.Left);
            var derecha = ReferenciaDe(hueco, FamilyInstanceReferenceType.Right);
            if (izquierda is null || derecha is null)
            {
                continue;
            }
            Anadir(refs, izquierda, centro - mano * mitad, geo);
            Anadir(refs, derecha, centro + mano * mitad, geo);
        }
        return Crear(doc, vista, geo, refs, tipo, linea);
    }

    private static Reference? ReferenciaDe(FamilyInstance instancia, FamilyInstanceReferenceType clase)
    {
        try
        {
            return instancia.GetReferences(clase).FirstOrDefault();
        }
        catch (Exception)
        {
            return null;
        }
    }

    /// <summary>Guarda la referencia con su posición a lo largo de la línea, sin repetir puntos.</summary>
    private static void Anadir(List<Referencia> refs, Reference? referencia, XYZ punto, Geometria geo)
    {
        if (referencia is null)
        {
            return;
        }
        var posicion = (punto - geo.A).DotProduct(geo.Direccion);
        if (refs.Any(r => Math.Abs(r.Posicion - posicion) < 0.005))
        {
            return;
        }
        refs.Add(new Referencia(referencia, posicion));
    }

    private static CotaCreada? Crear(Document doc, View vista, Geometria geo, List<Referencia> refs,
        DimensionType? tipo, CurveElement linea)
    {
        if (refs.Count < 2)
        {
            return null;
        }
        var arreglo = new ReferenceArray();
        foreach (var r in refs.OrderBy(r => r.Posicion))
        {
            arreglo.Append(r.Ref);
        }
        var eje = Line.CreateUnbound(geo.Medio + geo.Perpendicular * Separacion, geo.Direccion);
        try
        {
            var cota = doc.Create.NewDimension(vista, eje, arreglo);
            if (tipo is not null)
            {
                cota.DimensionType = tipo;
            }
            return new CotaCreada(cota, geo);
        }
        catch (Exception ex)
        {
            Logger.Warn($"Acotar líneas: la línea {linea.Id.Value} no se pudo acotar: {ex.Message}");
            return null;
        }
    }

    /// <summary>
    ///   Los textos de los tramos cortos se apartan de la línea de cota; dos
    ///   cortos seguidos se escalonan para que tampoco se pisen entre ellos.
    /// </summary>
    private static void ApartarTextosCortos(CotaCreada creada)
    {
        var cota = creada.Cota;
        var geo = creada.Geometria;
        try
        {
            if (cota.Segments.Size == 0)
            {
                if (cota.Value is { } valor && valor > 0 && valor < TramoCorto)
                {
                    cota.TextPosition = cota.TextPosition + geo.Perpendicular * SaltoTexto;
                }
                return;
            }
            var seguidos = 0;
            foreach (DimensionSegment tramo in cota.Segments)
            {
                if (tramo.Value is { } valor && valor > 0 && valor < TramoCorto)
                {
                    seguidos++;
                    var salto = SaltoTexto * (seguidos % 2 == 1 ? 1 : 2);
                    tramo.TextPosition = tramo.TextPosition + geo.Perpendicular * salto;
                }
                else
                {
                    seguidos = 0;
                }
            }
        }
        catch (Exception ex)
        {
            // La cota ya está; que el texto quede donde Revit lo puso no es un error.
            Logger.Warn($"Acotar líneas: no se pudo apartar el texto de la cota {cota.Id.Value}: {ex.Message}");
        }
    }

    /// <summary>Extremos, dirección y perpendicular (en el plano de la vista) de la línea acotada.</summary>
    private sealed class Geometria
    {
        public Geometria(Curve curva, View vista)
            : this(curva.GetEndPoint(0), curva.GetEndPoint(1), vista.ViewDirection, false)
        {
        }

        private Geometria(XYZ a, XYZ b, XYZ normal, bool volteada)
        {
            A = a;
            B = b;
            Normal = normal;
            Direccion = (b - a).Normalize();
            Longitud = a.DistanceTo(b);
            Medio = (a + b) / 2.0;
            var perpendicular = Direccion.CrossProduct(normal);
            if (perpendicular.IsZeroLength())
            {
                perpendicular = Direccion.CrossProduct(XYZ.BasisZ);
            }
            perpendicular = perpendicular.Normalize();
            Perpendicular = volteada ? -perpendicular : perpendicular;
            Volteo = volteada;
        }

        public XYZ A { get; }
        public XYZ B { get; }
        public XYZ Normal { get; }
        public XYZ Direccion { get; }
        public XYZ Perpendicular { get; }
        public XYZ Medio { get; }
        public double Longitud { get; }
        private bool Volteo { get; }

        public Geometria Volteada() => new(A, B, Normal, !Volteo);
    }

    private sealed class Referencia
    {
        public Referencia(Reference referencia, double posicion)
        {
            Ref = referencia;
            Posicion = posicion;
        }

        public Reference Ref { get; }
        public double Posicion { get; }
    }

    private sealed class CotaCreada
    {
        public CotaCreada(Dimension cota, Geometria geometria)
        {
            Cota = cota;
            Geometria = geometria;
        }

        public Dimension Cota { get; }
        public Geometria Geometria { get; }
    }

    /// <summary>Qué habitación cierra cada separador de la vista, y los huecos que pueden caer sobre ellos.</summary>
    private sealed class ContextoHabitaciones
    {
        private readonly Dictionary<ElementId, Room> _porLinea = new();

        public ContextoHabitaciones(Document doc, View vista)
        {
            var habitaciones = new FilteredElementCollector(doc, vista.Id).OfCategory(BuiltInCategory.OST_Rooms)
                .WhereElementIsNotElementType().OfType<Room>().Where(r => r.Area > 0);
            var opciones = new SpatialElementBoundaryOptions();
            foreach (var habitacion in habitaciones)
            {
                var contorno = habitacion.GetBoundarySegments(opciones);
                if (contorno is null)
                {
                    continue;
                }
                foreach (var anillo in contorno)
                {
                    foreach (var segmento in anillo)
                    {
                        if (segmento.ElementId != ElementId.InvalidElementId && !_porLinea.ContainsKey(segmento.ElementId))
                        {
                            _porLinea[segmento.ElementId] = habitacion;
                        }
                    }
                }
            }

            var categorias = new HashSet<long>
            {
                (long)BuiltInCategory.OST_Doors,
                (long)BuiltInCategory.OST_Windows,
                (long)BuiltInCategory.OST_DetailComponents,
                (long)BuiltInCategory.OST_GenericModel,
            };
            Huecos = new FilteredElementCollector(doc, vista.Id).OfClass(typeof(FamilyInstance))
                .Cast<FamilyInstance>()
                .Where(f => f.Category is not null && categorias.Contains(f.Category.Id.Value))
                .ToList();
        }

        public List<FamilyInstance> Huecos { get; }

        public Room? HabitacionDe(ElementId linea) => _porLinea.TryGetValue(linea, out var habitacion) ? habitacion : null;

        /// <summary>Una cota dentro del volumen de la habitación, para sondear con IsPointInRoom.</summary>
        public double CotaZ(Room habitacion) =>
            habitacion.Location is LocationPoint punto ? punto.Point.Z : habitacion.Level?.Elevation ?? 0.0;
    }
}
