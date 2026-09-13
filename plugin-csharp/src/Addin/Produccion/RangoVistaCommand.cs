using System;
using System.Collections.Generic;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;
using DJPMCP.Plugin.Addin.Modelo3D;

using Grid = System.Windows.Controls.Grid;
using TextBox = System.Windows.Controls.TextBox;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Rango de vista en cotas absolutas: en vez de «desfase respecto al nivel
///   asociado», cada plano se escribe como la cota real en metros, que es como
///   se piensa en obra («corto a +1,20»). Al aceptar, cada plano queda referido
///   al nivel de la vista con el desfase que corresponda.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class RangoVistaCommand : IExternalCommand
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
        if (uidoc.ActiveView is not ViewPlan vista || vista.GenLevel is null)
        {
            TaskDialog.Show("Pascore · Rango de vista", "Abre una vista de planta: el rango de vista solo existe ahí.");
            return Result.Cancelled;
        }
        var nivel = vista.GenLevel;
        var rango = vista.GetViewRange();

        var ventana = new VentanaRangoVista(nivel.Name, nivel.Elevation * Recintos.Pie,
            Absoluta(doc, rango, PlanViewPlane.TopClipPlane, nivel),
            Absoluta(doc, rango, PlanViewPlane.CutPlane, nivel),
            Absoluta(doc, rango, PlanViewPlane.BottomClipPlane, nivel),
            Absoluta(doc, rango, PlanViewPlane.ViewDepthPlane, nivel));
        new WindowInteropHelper(ventana).Owner = commandData.Application.MainWindowHandle;
        if (ventana.ShowDialog() != true)
        {
            return Result.Cancelled;
        }

        using var tx = new Transaction(doc, "Pascore: rango de vista");
        tx.Start();
        try
        {
            var nuevo = vista.GetViewRange();
            Fijar(nuevo, PlanViewPlane.TopClipPlane, ventana.SuperiorM, nivel);
            Fijar(nuevo, PlanViewPlane.CutPlane, ventana.CorteM, nivel);
            Fijar(nuevo, PlanViewPlane.BottomClipPlane, ventana.InferiorM, nivel);
            Fijar(nuevo, PlanViewPlane.ViewDepthPlane, ventana.ProfundidadM, nivel);
            vista.SetViewRange(nuevo);
            tx.Commit();
        }
        catch (Exception ex)
        {
            tx.RollBack();
            Logger.Warn($"Rango de vista: {ex.Message}");
            TaskDialog.Show("Pascore · Rango de vista",
                "Revit no acepta ese rango. Tiene que cumplirse superior ≥ corte ≥ inferior ≥ profundidad.\n\n" + ex.Message);
            return Result.Failed;
        }
        return Result.Succeeded;
    }

    /// <summary>La cota absoluta de un plano en metros; null si el plano es ilimitado.</summary>
    private static double? Absoluta(Document doc, PlanViewRange rango, PlanViewPlane plano, Level nivelVista)
    {
        var idNivel = rango.GetLevelId(plano);
        if (idNivel == PlanViewRange.Unlimited)
        {
            return null;
        }
        var elevacion = nivelVista.Elevation;
        if (idNivel != PlanViewRange.Current && idNivel != ElementId.InvalidElementId
            && doc.GetElement(idNivel) is Level otro)
        {
            elevacion = otro.Elevation;
        }
        else if (idNivel == PlanViewRange.LevelBelow)
        {
            // «Nivel inferior» no es un elemento: se busca el más alto por debajo.
            elevacion = NivelInferior(doc, nivelVista)?.Elevation ?? elevacion;
        }
        return (elevacion + rango.GetOffset(plano)) * Recintos.Pie;
    }

    private static Level? NivelInferior(Document doc, Level nivel)
    {
        Level? mejor = null;
        foreach (Level otro in new FilteredElementCollector(doc).OfClass(typeof(Level)))
        {
            if (otro.Elevation < nivel.Elevation - 0.001 && (mejor is null || otro.Elevation > mejor.Elevation))
            {
                mejor = otro;
            }
        }
        return mejor;
    }

    /// <summary>Un plano referido al nivel de la vista; una cota vacía deja el plano como estaba.</summary>
    private static void Fijar(PlanViewRange rango, PlanViewPlane plano, double? absolutaM, Level nivel)
    {
        if (!absolutaM.HasValue)
        {
            return;
        }
        rango.SetLevelId(plano, nivel.Id);
        rango.SetOffset(plano, absolutaM.Value / Recintos.Pie - nivel.Elevation);
    }
}

/// <summary>Las cuatro cotas del rango, en metros absolutos, con el nivel de referencia a la vista.</summary>
internal sealed class VentanaRangoVista : Window
{
    private readonly TextBox _superior;
    private readonly TextBox _corte;
    private readonly TextBox _inferior;
    private readonly TextBox _profundidad;

    public VentanaRangoVista(string nivel, double elevacionM, double? superior, double? corte, double? inferior, double? profundidad)
    {
        Title = "Pascore · Rango de vista";
        Width = 380;
        SizeToContent = SizeToContent.Height;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        _superior = DialogoPieza.Caja(Texto(superior));
        _corte = DialogoPieza.Caja(Texto(corte));
        _inferior = DialogoPieza.Caja(Texto(inferior));
        _profundidad = DialogoPieza.Caja(Texto(profundidad));

        var pila = new StackPanel { Margin = new Thickness(16) };
        pila.Children.Add(new TextBlock
        {
            Text = $"Nivel «{nivel}» a {elevacionM.ToString("0.00", CultureInfo.InvariantCulture)} m. " +
                   "Cotas absolutas del proyecto, en metros.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 8),
        });
        var rejilla = new Grid();
        rejilla.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(150) });
        rejilla.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        Fila(rejilla, 0, "Superior", _superior);
        Fila(rejilla, 1, "Plano de corte", _corte);
        Fila(rejilla, 2, "Inferior", _inferior);
        Fila(rejilla, 3, "Profundidad de vista", _profundidad);
        pila.Children.Add(rejilla);
        pila.Children.Add(new TextBlock
        {
            Text = "Vacío: el plano se deja como está.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            Margin = new Thickness(0, 6, 0, 12),
        });

        var aceptar = new Button
        {
            Content = "Aplicar",
            Background = Paleta.Azul,
            Foreground = System.Windows.Media.Brushes.White,
            Padding = new Thickness(16, 7, 16, 7),
            HorizontalAlignment = HorizontalAlignment.Right,
            IsDefault = true,
        };
        BotonPlano.Aplicar(aceptar);
        aceptar.Click += (_, _) => Aceptar();
        pila.Children.Add(aceptar);
        Content = pila;
        Loaded += (_, _) => _corte.Focus();
        KeyDown += (_, e) =>
        {
            if (e.Key == Key.Escape)
            {
                DialogResult = false;
            }
        };
    }

    public double? SuperiorM { get; private set; }
    public double? CorteM { get; private set; }
    public double? InferiorM { get; private set; }
    public double? ProfundidadM { get; private set; }

    private void Aceptar()
    {
        var valores = new List<double?>();
        foreach (var caja in new[] { _superior, _corte, _inferior, _profundidad })
        {
            var texto = caja.Text.Trim().Replace(',', '.');
            if (texto.Length == 0)
            {
                valores.Add(null);
                continue;
            }
            if (!double.TryParse(texto, NumberStyles.Float, CultureInfo.InvariantCulture, out var m))
            {
                MessageBox.Show(this, "Escribe las cotas en metros, por ejemplo 1.20 o -0.30.", "Pascore");
                caja.Focus();
                return;
            }
            valores.Add(m);
        }
        SuperiorM = valores[0];
        CorteM = valores[1];
        InferiorM = valores[2];
        ProfundidadM = valores[3];
        DialogResult = true;
    }

    private static string Texto(double? m) =>
        m.HasValue ? m.Value.ToString("0.00", CultureInfo.InvariantCulture) : "";

    private static void Fila(Grid rejilla, int fila, string rotulo, TextBox caja)
    {
        rejilla.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        var etiqueta = new TextBlock
        {
            Text = rotulo,
            Foreground = Paleta.Texto,
            FontSize = 12,
            VerticalAlignment = VerticalAlignment.Center,
            Margin = new Thickness(0, 4, 8, 4),
        };
        Grid.SetRow(etiqueta, fila);
        Grid.SetColumn(etiqueta, 0);
        caja.Margin = new Thickness(0, 3, 0, 3);
        Grid.SetRow(caja, fila);
        Grid.SetColumn(caja, 1);
        rejilla.Children.Add(etiqueta);
        rejilla.Children.Add(caja);
    }
}
