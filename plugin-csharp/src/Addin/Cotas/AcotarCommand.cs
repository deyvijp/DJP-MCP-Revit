using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Cotas;

/// <summary>
///   Acota una planta con las cadenas que pida cada variante del botón.
///
///   Reglas de uso que definen la experiencia:
///     · Sin selección acota toda la planta visible; con selección, solo eso.
///     · No pregunta nada y no avisa cuando sale bien: las cotas aparecidas
///       son la confirmación. Solo habla cuando algo no se pudo hacer.
///     · Todo ocurre en una única transacción, así que un Ctrl+Z lo deshace entero.
///     · Volver a pulsar sustituye las cotas de Pascore de esa zona en vez de
///       duplicarlas, de modo que el botón se puede pulsar sin miedo.
///
///   Las cadenas se arman sobre los ejes de la vista, no sobre los del mundo, para
///   que una planta con el recorte girado siga leyendo horizontal y vertical como
///   las ve el usuario.
/// </summary>
public abstract class AcotarBase : IExternalCommand
{
    /// <summary>Qué cadenas dibuja esta variante, de dentro hacia fuera.</summary>
    protected abstract IReadOnlyList<Nivel> Niveles { get; }

    /// <summary>Nombre de la transacción, que es lo que el usuario ve en el Deshacer.</summary>
    protected abstract string Titulo { get; }

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }

        var doc = uidoc.Document;
        var vista = doc.ActiveView;

        if (vista is not ViewPlan)
        {
            Aviso("Vista no válida",
                "Acotar trabaja sobre una planta. Abre una vista de planta y vuelve a intentarlo.");
            return Result.Cancelled;
        }
        if (vista.IsTemplate || !vista.CanBePrinted)
        {
            Aviso("Vista no válida", "Esta vista no admite anotaciones.");
            return Result.Cancelled;
        }

        // Sin selección se acota la planta entera: es el gesto más frecuente y
        // obligar a seleccionar primero sería fricción sin ganancia.
        var seleccionados = uidoc.Selection.GetElementIds()
            .Select(doc.GetElement)
            .OfType<Wall>()
            .ToList();
        bool esVistaCompleta = seleccionados.Count == 0;

        var muros = esVistaCompleta
            ? new FilteredElementCollector(doc, vista.Id).OfClass(typeof(Wall)).Cast<Wall>().ToList()
            : seleccionados;

        if (muros.Count == 0)
        {
            Aviso("Nada que acotar",
                "No hay muros en esta vista.\n\n" +
                "Si querías acotar solo una parte, selecciona esos muros y vuelve a pulsar.");
            return Result.Cancelled;
        }

        var derecha = vista.RightDirection.Normalize();
        var arriba = vista.UpDirection.Normalize();

        var caras = MotorCotas.Caras(muros, vista, derecha, arriba);
        if (caras.Count == 0)
        {
            Aviso("Sin caras utilizables",
                "No pude obtener las caras de los muros. Comprueba que son muros rectos y visibles en esta vista.");
            return Result.Cancelled;
        }

        var limites = Limites(muros, derecha, arriba);
        if (limites is null)
        {
            Aviso("Sin extensión medible", "No pude calcular la extensión de los muros en esta vista.");
            return Result.Cancelled;
        }
        var (minDer, maxDer, minArr, maxArr) = limites.Value;

        int creadas = 0;
        int sustituidas = 0;
        var faltaron = new List<string>();

        using var tx = new Transaction(doc, Titulo);
        tx.Start();
        try
        {
            var tipo = MotorCotas.Tipo(doc);
            if (tipo is null)
            {
                tx.RollBack();
                Aviso("Sin tipo de cota", "El proyecto no tiene ningún tipo de cota lineal que poder usar.");
                return Result.Cancelled;
            }

            sustituidas = BorrarAnteriores(doc, vista, derecha, arriba, minDer, maxDer, minArr, maxArr);

            // Segmento mínimo legible, traducido de papel a modelo por la escala.
            double minimoSegmento = MotorCotas.EnPlanta(MotorCotas.SegmentoMinimoMmPapel, vista);
            double alturaTexto = MotorCotas.AlturaTexto(tipo, vista);
            double banda = UnitUtils.ConvertToInternalUnits(MotorCotas.BandaFachadaM, UnitTypeId.Meters);

            // Cada cadena se apoya solo en los muros que llegan a su fachada: los del
            // extremo contrario harían que la línea de referencia cruzase la planta entera.
            Func<CaraMuro, bool> bandaInferior = c => c.MuroMinArriba <= minArr + banda;
            Func<CaraMuro, bool> bandaIzquierda = c => c.MuroMinDerecha <= minDer + banda;

            // (dirección medida, eje sobre el que se desplaza la cadena, borde de partida)
            var ejes = new[]
            {
                (medida: derecha, apoyo: arriba, borde: minArr, nombre: "horizontal", banda: bandaInferior),
                (medida: arriba, apoyo: derecha, borde: minDer, nombre: "vertical", banda: bandaIzquierda),
            };

            foreach (var eje in ejes)
            {
                bool algunaEnEsteEje = false;
                var yaDibujadas = new List<List<double>>();

                foreach (var nivel in Niveles)
                {
                    var cadena = MotorCotas.Cadena(caras, eje.medida, nivel, minimoSegmento, eje.banda);
                    if (cadena.Count < 2)
                    {
                        continue;
                    }

                    // Si esta cadena mide exactamente lo mismo que otra ya dibujada en
                    // el mismo eje, dibujarla otra vez solo ensucia el plano.
                    var posiciones = cadena.Select(c => c.posicion).ToList();
                    if (yaDibujadas.Any(p => MismasPosiciones(p, posiciones)))
                    {
                        continue;
                    }

                    double separacion = MotorCotas.EnPlanta(MotorCotas.SeparacionDe(nivel), vista);
                    double sobreApoyo = eje.borde - separacion;

                    var desde = eje.medida.Multiply(cadena[0].posicion) + eje.apoyo.Multiply(sobreApoyo);
                    var hasta = eje.medida.Multiply(cadena[cadena.Count - 1].posicion) + eje.apoyo.Multiply(sobreApoyo);
                    if (desde.DistanceTo(hasta) < 1e-6)
                    {
                        continue;
                    }

                    var referencias = new ReferenceArray();
                    foreach (var c in cadena)
                    {
                        referencias.Append(c.referencia);
                    }

                    var cota = doc.Create.NewDimension(vista, Line.CreateBound(desde, hasta), referencias, tipo);
                    if (cota is not null)
                    {
                        // La cadena está fuera del edificio, así que alejarse del
                        // dibujo es ir en sentido contrario al eje de apoyo.
                        MotorCotas.EscalonarTextos(cota, eje.apoyo.Negate(), alturaTexto);
                        creadas++;
                        algunaEnEsteEje = true;
                        yaDibujadas.Add(posiciones);
                    }
                }

                if (!algunaEnEsteEje)
                {
                    faltaron.Add(eje.nombre);
                }
            }

            if (creadas == 0)
            {
                tx.RollBack();
                Aviso("No se pudo acotar",
                    "Hacen falta al menos dos caras de muro enfrentadas en un mismo eje.\n\n" +
                    "Selecciona muros paralelos entre sí, o amplía la selección.");
                return Result.Cancelled;
            }

            tx.Commit();
        }
        catch (Exception ex)
        {
            if (tx.HasStarted())
            {
                tx.RollBack();
            }
            message = $"No se pudo acotar: {ex.Message}";
            return Result.Failed;
        }

        Logger.Info($"Pascore acotar: {creadas} cadenas, {sustituidas} sustituidas, " +
                    $"{muros.Count} muros, vista completa={esVistaCompleta}.");

        // Camino feliz: silencio. Las cotas en pantalla son la confirmación.
        if (faltaron.Count > 0)
        {
            Aviso("Acotado parcial",
                $"Se dibujó el eje que sí tenía caras enfrentadas, pero no el {string.Join(" ni el ", faltaron)}.\n\n" +
                "Suele pasar cuando los muros de ese eje no son paralelos entre sí.");
        }

        return Result.Succeeded;
    }

    /// <summary>
    ///   Retira las cotas de Pascore que ocupan la zona que vamos a volver a acotar,
    ///   para que pulsar el botón dos veces no apile cadenas encima de cadenas.
    ///   No toca las cotas del usuario: solo las del tipo "Pascore".
    /// </summary>
    private static int BorrarAnteriores(Document doc, View vista, XYZ derecha, XYZ arriba,
        double minDer, double maxDer, double minArr, double maxArr)
    {
        double margen = MotorCotas.EnPlanta(MotorCotas.SeparacionGeneralMm * 1.6, vista);
        var condenadas = new List<ElementId>();

        foreach (var cota in MotorCotas.NuestrasEn(doc, vista))
        {
            // Ojo: Dimension.Origin LANZA si la cota tiene más de un segmento, que
            // es justo el caso de una cadena. Usar la línea de cota es lo único
            // que funciona para todas por igual. Costó una duplicación real de
            // cadenas al volver a pulsar el botón.
            XYZ? punto = null;
            try
            {
                if (cota.Curve is Line linea)
                {
                    punto = linea.Origin;
                }
            }
            catch (Exception)
            {
                // Sin geometría legible: se deja en paz.
            }
            if (punto is null)
            {
                continue;
            }

            double sobreDer = punto.DotProduct(derecha);
            double sobreArr = punto.DotProduct(arriba);
            if (sobreDer >= minDer - margen && sobreDer <= maxDer + margen &&
                sobreArr >= minArr - margen && sobreArr <= maxArr + margen)
            {
                condenadas.Add(cota.Id);
            }
        }

        if (condenadas.Count > 0)
        {
            doc.Delete(condenadas);
        }
        return condenadas.Count;
    }

    private static bool MismasPosiciones(List<double> a, List<double> b)
    {
        if (a.Count != b.Count)
        {
            return false;
        }
        for (int i = 0; i < a.Count; i++)
        {
            if (Math.Abs(a[i] - b[i]) > 0.03)
            {
                return false;
            }
        }
        return true;
    }

    /// <summary>Extensión de los muros medida sobre los ejes de la vista.</summary>
    private static (double minDer, double maxDer, double minArr, double maxArr)? Limites(
        IEnumerable<Wall> muros, XYZ derecha, XYZ arriba)
    {
        double minDer = double.MaxValue, maxDer = double.MinValue;
        double minArr = double.MaxValue, maxArr = double.MinValue;
        bool alguno = false;

        foreach (var muro in muros)
        {
            var caja = muro.get_BoundingBox(null);
            if (caja is null)
            {
                continue;
            }
            foreach (var x in new[] { caja.Min.X, caja.Max.X })
            foreach (var y in new[] { caja.Min.Y, caja.Max.Y })
            {
                var esquina = new XYZ(x, y, caja.Min.Z);
                double d = esquina.DotProduct(derecha);
                double a = esquina.DotProduct(arriba);
                minDer = Math.Min(minDer, d);
                maxDer = Math.Max(maxDer, d);
                minArr = Math.Min(minArr, a);
                maxArr = Math.Max(maxArr, a);
                alguno = true;
            }
        }

        return alguno ? (minDer, maxDer, minArr, maxArr) : null;
    }

    protected static void Aviso(string titulo, string texto)
    {
        var dialogo = new TaskDialog("Pascore")
        {
            MainInstruction = titulo,
            MainContent = texto,
        };
        dialogo.Show();
    }
}

/// <summary>Las tres cadenas: huecos, paños y general. Es la acción por defecto.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarPlantaCommand : AcotarBase
{
    protected override IReadOnlyList<Nivel> Niveles { get; } =
        new[] { Nivel.Huecos, Nivel.Panos, Nivel.General };

    protected override string Titulo => "Pascore: acotar planta";
}

/// <summary>Solo la cadena de huecos, la más pegada al dibujo.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarHuecosCommand : AcotarBase
{
    protected override IReadOnlyList<Nivel> Niveles { get; } = new[] { Nivel.Huecos };

    protected override string Titulo => "Pascore: acotar huecos";
}

/// <summary>Solo la cadena de paños: cuerpos de muro, sin huecos.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarPanosCommand : AcotarBase
{
    protected override IReadOnlyList<Nivel> Niveles { get; } = new[] { Nivel.Panos };

    protected override string Titulo => "Pascore: acotar paños";
}

/// <summary>Solo la medida general, de extremo a extremo.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarGeneralCommand : AcotarBase
{
    protected override IReadOnlyList<Nivel> Niveles { get; } = new[] { Nivel.General };

    protected override string Titulo => "Pascore: acotar general";
}
