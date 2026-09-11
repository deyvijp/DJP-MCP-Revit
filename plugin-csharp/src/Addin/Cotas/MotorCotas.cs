using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.DB;

namespace DJPMCP.Plugin.Addin.Cotas;

/// <summary>Qué parte del muro produce una cara acotable.</summary>
internal enum TipoCara
{
    /// <summary>Cara larga del muro. Da la posición del paño.</summary>
    Pano,

    /// <summary>Testa del muro, en un extremo de su curva de situación.</summary>
    Extremo,

    /// <summary>Mocheta de un hueco: puerta o ventana que corta el muro.</summary>
    Jamba,
}

/// <summary>Los tres niveles de cadena de un plano de arquitectura.</summary>
public enum Nivel
{
    /// <summary>La más pegada al dibujo: paños, testas y mochetas de huecos.</summary>
    Huecos,

    /// <summary>Intermedia: solo cuerpos de muro, sin huecos.</summary>
    Panos,

    /// <summary>La exterior: una sola medida de extremo a extremo.</summary>
    General,
}

internal sealed class CaraMuro
{
    public CaraMuro(Reference referencia, XYZ normal, XYZ punto, TipoCara tipo)
    {
        Referencia = referencia;
        Normal = normal;
        Punto = punto;
        Tipo = tipo;
    }

    public Reference Referencia { get; }
    public XYZ Normal { get; }
    public XYZ Punto { get; }
    public TipoCara Tipo { get; }
}

/// <summary>
///   Construye las cadenas de cota de una planta.
///
///   La referencia estable de un muro es una cara planar obtenida con
///   <c>ComputeReferences</c>: la línea de situación devuelve null en muros
///   creados por API, y además la cara es lo que hace la cota asociativa —
///   mueves el muro y el número sigue.
///
///   Clasificar la cara contra la dirección del muro es lo que permite separar
///   los tres niveles de cadena. Una cara cuya normal va en la dirección del
///   muro es una testa (si cae en un extremo de la curva) o la mocheta de un
///   hueco (si cae por el medio). Una cara perpendicular a esa dirección es el
///   paño. Con eso se arma la cadena de huecos, la de paños y la general sin
///   tener que preguntar nada a las familias de puerta o ventana.
/// </summary>
internal static class MotorCotas
{
    /// <summary>Nombre del tipo de cota que crea Pascore. Es también su marca de autoría.</summary>
    public const string NombreTipo = "Pascore";

    /// <summary>Separación de cada cadena respecto al dibujo, en mm sobre el papel.</summary>
    public const double SeparacionHuecosMm = 8.0;
    public const double SeparacionPanosMm = 16.0;
    public const double SeparacionGeneralMm = 24.0;

    /// <summary>Dos caras más juntas que esto sobre el eje medido son la misma referencia.</summary>
    private const double ToleranciaFt = 0.03;

    /// <summary>Margen para decidir si una cara cae en el extremo de la curva del muro (~15 mm).</summary>
    private const double MargenExtremoFt = 0.05;

    /// <summary>Convierte una distancia de papel a unidades internas según la escala de la vista.</summary>
    public static double EnPlanta(double mmPapel, View vista)
    {
        double metros = mmPapel / 1000.0 * vista.Scale;
        return UnitUtils.ConvertToInternalUnits(metros, UnitTypeId.Meters);
    }

    public static double SeparacionDe(Nivel nivel) => nivel switch
    {
        Nivel.Huecos => SeparacionHuecosMm,
        Nivel.Panos => SeparacionPanosMm,
        _ => SeparacionGeneralMm,
    };

    /// <summary>
    ///   Caras verticales acotables de los muros dados, ya clasificadas.
    ///   Descarta muros curvos: su acotado no es una cadena lineal.
    /// </summary>
    public static List<CaraMuro> Caras(IEnumerable<Wall> muros, View vista)
    {
        var opciones = new Options
        {
            ComputeReferences = true,
            IncludeNonVisibleObjects = false,
            View = vista,
        };

        var caras = new List<CaraMuro>();
        foreach (var muro in muros)
        {
            if (muro.Location is not LocationCurve situacion || situacion.Curve is not Line eje)
            {
                continue;
            }

            XYZ inicio = eje.GetEndPoint(0);
            XYZ direccion = (eje.GetEndPoint(1) - inicio).Normalize();
            double largo = eje.Length;

            GeometryElement? geometria;
            try
            {
                geometria = muro.get_Geometry(opciones);
            }
            catch (Exception)
            {
                continue;
            }
            if (geometria is null)
            {
                continue;
            }

            foreach (var objeto in geometria)
            {
                if (objeto is not Solid solido || solido.Faces.Size == 0)
                {
                    continue;
                }
                foreach (Face cara in solido.Faces)
                {
                    if (cara is not PlanarFace plana || cara.Reference is null)
                    {
                        continue;
                    }
                    // Las caras superior e inferior no dan ninguna cota en planta.
                    if (Math.Abs(plana.FaceNormal.Z) > 0.01)
                    {
                        continue;
                    }

                    double contraEje = Math.Abs(plana.FaceNormal.DotProduct(direccion));
                    TipoCara tipo;
                    if (contraEje > 0.99)
                    {
                        double avance = (plana.Origin - inicio).DotProduct(direccion);
                        tipo = avance < MargenExtremoFt || avance > largo - MargenExtremoFt
                            ? TipoCara.Extremo
                            : TipoCara.Jamba;
                    }
                    else if (contraEje < 0.05)
                    {
                        tipo = TipoCara.Pano;
                    }
                    else
                    {
                        // Cara oblicua (encuentro en ángulo): no pertenece a ninguna cadena.
                        continue;
                    }

                    caras.Add(new CaraMuro(cara.Reference, plana.FaceNormal, plana.Origin, tipo));
                }
            }
        }
        return caras;
    }

    /// <summary>
    ///   Referencias de una cadena, ordenadas sobre <paramref name="direccion"/> y
    ///   colapsadas para que dos caras coincidentes no generen un segmento de valor cero.
    /// </summary>
    public static List<(Reference referencia, double posicion)> Cadena(
        IEnumerable<CaraMuro> caras, XYZ direccion, Nivel nivel)
    {
        var alineadas = caras.Where(c => Math.Abs(c.Normal.DotProduct(direccion)) > 0.99);

        if (nivel != Nivel.Huecos)
        {
            alineadas = alineadas.Where(c => c.Tipo != TipoCara.Jamba);
        }

        var ordenadas = alineadas
            .Select(c => (referencia: c.Referencia, posicion: c.Punto.DotProduct(direccion)))
            .OrderBy(c => c.posicion)
            .ToList();

        var unicas = new List<(Reference referencia, double posicion)>();
        foreach (var cara in ordenadas)
        {
            // El índice desde el final ([^1]) necesita System.Index, que no existe en net48 (Revit 2024).
            if (unicas.Count == 0 ||
                Math.Abs(cara.posicion - unicas[unicas.Count - 1].posicion) > ToleranciaFt)
            {
                unicas.Add(cara);
            }
        }

        if (nivel == Nivel.General && unicas.Count > 2)
        {
            unicas = new List<(Reference, double)> { unicas[0], unicas[unicas.Count - 1] };
        }

        return unicas;
    }

    /// <summary>
    ///   El tipo de cota de Pascore, creado la primera vez duplicando el tipo lineal
    ///   por defecto del proyecto. Que todas nuestras cotas compartan tipo es lo que
    ///   permite reconocerlas después: para volver a acotar sin duplicar, para
    ///   limpiarlas, y para que el usuario reestile todas de una vez desde el tipo.
    ///   Debe llamarse dentro de una transacción abierta.
    /// </summary>
    public static DimensionType? Tipo(Document doc)
    {
        var existente = new FilteredElementCollector(doc)
            .OfClass(typeof(DimensionType))
            .Cast<DimensionType>()
            .FirstOrDefault(t => t.Name == NombreTipo && t.StyleType == DimensionStyleType.Linear);
        if (existente is not null)
        {
            return existente;
        }

        var baseId = doc.GetDefaultElementTypeId(ElementTypeGroup.LinearDimensionType);
        if (doc.GetElement(baseId) is not DimensionType plantilla)
        {
            plantilla = new FilteredElementCollector(doc)
                .OfClass(typeof(DimensionType))
                .Cast<DimensionType>()
                .FirstOrDefault(t => t.StyleType == DimensionStyleType.Linear)!;
        }
        if (plantilla is null)
        {
            return null;
        }

        try
        {
            return plantilla.Duplicate(NombreTipo) as DimensionType;
        }
        catch (Exception)
        {
            return plantilla;
        }
    }

    /// <summary>¿La creó Pascore? Se reconoce por el tipo.</summary>
    public static bool EsNuestra(Dimension cota, Document doc)
        => doc.GetElement(cota.GetTypeId()) is DimensionType tipo && tipo.Name == NombreTipo;

    /// <summary>Todas las cotas de Pascore presentes en una vista.</summary>
    public static List<Dimension> NuestrasEn(Document doc, View vista)
        => new FilteredElementCollector(doc, vista.Id)
            .OfClass(typeof(Dimension))
            .Cast<Dimension>()
            .Where(d => EsNuestra(d, doc))
            .ToList();
}
