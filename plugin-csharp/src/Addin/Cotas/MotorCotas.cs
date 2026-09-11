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
    public CaraMuro(Reference referencia, XYZ normal, XYZ punto, TipoCara tipo,
        double muroMinDerecha, double muroMinArriba)
    {
        Referencia = referencia;
        Normal = normal;
        Punto = punto;
        Tipo = tipo;
        MuroMinDerecha = muroMinDerecha;
        MuroMinArriba = muroMinArriba;
    }

    public Reference Referencia { get; }
    public XYZ Normal { get; }
    public XYZ Punto { get; }
    public TipoCara Tipo { get; }

    /// <summary>Borde del muro al que pertenece la cara, sobre el eje horizontal de la vista.</summary>
    public double MuroMinDerecha { get; }

    /// <summary>Borde del muro al que pertenece la cara, sobre el eje vertical de la vista.</summary>
    public double MuroMinArriba { get; }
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

    /// <summary>
    ///   Ancho de la banda de fachada, en metros. Solo los muros que llegan a esa
    ///   franja entran en la cadena de ese lado.
    ///
    ///   Sin este filtro la cadena se apoya en muros del extremo opuesto del
    ///   edificio y Revit dibuja la línea de referencia atravesando toda la planta.
    ///   Medido sobre un chalet real: 50 y 70 referencias por cadena, ilegible.
    ///   Con la banda: 8 y 14. Es además la convención de dibujo — la cota de una
    ///   fachada mide lo que esa fachada ve.
    /// </summary>
    public const double BandaFachadaM = 0.30;

    /// <summary>
    ///   Segmento más corto que merece dibujarse, en mm sobre el papel. Por debajo
    ///   de esto el número no cabe y la cadena se convierte en un borrón: dos caras
    ///   así de próximas se colapsan en una sola referencia.
    /// </summary>
    public const double SegmentoMinimoMmPapel = 2.5;

    /// <summary>Dos caras más juntas que esto sobre el eje medido son siempre la misma referencia.</summary>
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
    public static List<CaraMuro> Caras(IEnumerable<Wall> muros, View vista, XYZ derecha, XYZ arriba)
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

            var caja = muro.get_BoundingBox(null);
            if (caja is null)
            {
                continue;
            }
            double minDer = double.MaxValue;
            double minArr = double.MaxValue;
            foreach (var x in new[] { caja.Min.X, caja.Max.X })
            foreach (var y in new[] { caja.Min.Y, caja.Max.Y })
            {
                var esquina = new XYZ(x, y, caja.Min.Z);
                minDer = Math.Min(minDer, esquina.DotProduct(derecha));
                minArr = Math.Min(minArr, esquina.DotProduct(arriba));
            }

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

                    caras.Add(new CaraMuro(cara.Reference, plana.FaceNormal, plana.Origin, tipo, minDer, minArr));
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
        IEnumerable<CaraMuro> caras, XYZ direccion, Nivel nivel,
        double minimoSegmento, Func<CaraMuro, bool>? enLaBanda)
    {
        var alineadas = caras.Where(c => Math.Abs(c.Normal.DotProduct(direccion)) > 0.99);

        if (nivel != Nivel.Huecos)
        {
            alineadas = alineadas.Where(c => c.Tipo != TipoCara.Jamba);
        }

        // La general mide de extremo a extremo del conjunto, así que no se recorta
        // a la fachada: si lo hiciera dejaría fuera un cuerpo saliente del edificio.
        if (nivel != Nivel.General && enLaBanda is not null)
        {
            alineadas = alineadas.Where(enLaBanda);
        }

        var ordenadas = alineadas
            .Select(c => (referencia: c.Referencia, posicion: c.Punto.DotProduct(direccion)))
            .OrderBy(c => c.posicion)
            .ToList();

        double corte = Math.Max(ToleranciaFt, minimoSegmento);
        var unicas = new List<(Reference referencia, double posicion)>();
        foreach (var cara in ordenadas)
        {
            // El índice desde el final ([^1]) necesita System.Index, que no existe en net48 (Revit 2024).
            if (unicas.Count == 0 ||
                Math.Abs(cara.posicion - unicas[unicas.Count - 1].posicion) > corte)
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

    /// <summary>
    ///   Aparta el texto de los segmentos demasiado estrechos para contenerlo.
    ///
    ///   Revit no lo hace solo: cuando el número es más ancho que su segmento lo
    ///   deja encima igual, y dos seguidos se tocan —«0.200.40»— que es el fallo
    ///   que delata una cadena automática. Aquí se empujan hacia fuera del dibujo
    ///   alternando dos alturas, que es como se resuelve a mano.
    /// </summary>
    /// <param name="cota">La cota cuyos segmentos se revisan.</param>
    /// <param name="haciaFuera">Sentido que aleja el texto del edificio.</param>
    /// <param name="alturaTextoModelo">Altura del texto ya llevada a unidades de modelo.</param>
    public static int EscalonarTextos(Dimension cota, XYZ haciaFuera, double alturaTextoModelo)
    {
        if (alturaTextoModelo <= 0)
        {
            return 0;
        }

        int numero;
        try
        {
            numero = cota.NumberOfSegments;
        }
        catch (Exception)
        {
            return 0;
        }
        if (numero < 2)
        {
            return 0;
        }

        int movidos = 0;
        int seguidos = 0;
        foreach (DimensionSegment segmento in cota.Segments)
        {
            double? valor = segmento.Value;
            if (valor is null)
            {
                seguidos = 0;
                continue;
            }

            // El ancho real del número: 0,62 de la altura por carácter es la
            // proporción de las fuentes estrechas que usa Revit para cotas.
            int caracteres = segmento.ValueString?.Length ?? 4;
            double ancho = caracteres * alturaTextoModelo * 0.62;
            if (valor.Value >= ancho)
            {
                seguidos = 0;
                continue;
            }

            seguidos++;
            double salto = alturaTextoModelo * (seguidos % 2 == 1 ? 1.7 : 3.0);
            try
            {
                segmento.TextPosition = segmento.TextPosition + haciaFuera.Multiply(salto);
                movidos++;
            }
            catch (Exception)
            {
                // Algún segmento no admite mover el texto; el resto sí.
            }
        }
        return movidos;
    }

    /// <summary>Altura del texto del tipo de cota, llevada a unidades de modelo.</summary>
    public static double AlturaTexto(DimensionType tipo, View vista)
    {
        var p = tipo.get_Parameter(BuiltInParameter.TEXT_SIZE);
        return p is null ? 0.0 : p.AsDouble() * vista.Scale;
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
