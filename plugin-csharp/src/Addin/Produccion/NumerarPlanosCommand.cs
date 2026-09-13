using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;
using DJPMCP.Plugin.Addin.Modelo3D;

using TextBox = System.Windows.Controls.TextBox;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Numerar planos: renumera las hojas seguidas como {prefijo}{n}{sufijo}, en
///   el orden de su número actual. Antes de poner los números definitivos cada
///   hoja pasa por un nombre provisional: si la A-02 tiene que ser A-01 mientras
///   la A-01 aún existe, Revit rechazaría el duplicado a mitad de camino.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class NumerarPlanosCommand : IExternalCommand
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

        var todas = new FilteredElementCollector(doc).OfClass(typeof(ViewSheet)).Cast<ViewSheet>()
            .Where(h => !h.IsPlaceholder).OrderBy(h => h.SheetNumber, StringComparer.OrdinalIgnoreCase).ToList();
        if (todas.Count == 0)
        {
            TaskDialog.Show("Pascore · Numerar planos", "El proyecto no tiene planos.");
            return Result.Cancelled;
        }
        var seleccionadas = uidoc.Selection.GetElementIds().Select(doc.GetElement).OfType<ViewSheet>()
            .Where(h => !h.IsPlaceholder).OrderBy(h => h.SheetNumber, StringComparer.OrdinalIgnoreCase).ToList();

        var ventana = new VentanaNumerarPlanos(seleccionadas.Count, todas.Count);
        new WindowInteropHelper(ventana).Owner = commandData.Application.MainWindowHandle;
        if (ventana.ShowDialog() != true)
        {
            return Result.Cancelled;
        }
        var hojas = ventana.SoloSeleccionadas ? seleccionadas : todas;

        // Los números nuevos no pueden chocar con hojas que se quedan fuera.
        var nuevos = hojas.Select((_, i) => $"{ventana.Prefijo}{ventana.Inicio + i}{ventana.Sufijo}").ToList();
        var dentro = new HashSet<ElementId>(hojas.Select(h => h.Id));
        var ocupados = todas.Where(h => !dentro.Contains(h.Id)).Select(h => h.SheetNumber)
            .Where(nuevos.Contains).ToList();
        if (ocupados.Count > 0)
        {
            TaskDialog.Show("Pascore · Numerar planos",
                "Esos números ya los tienen planos que no entran en la numeración: " + string.Join(", ", ocupados) + ".");
            return Result.Cancelled;
        }

        var fallidas = new List<string>();
        using (var tx = new Transaction(doc, "Pascore: numerar planos"))
        {
            tx.Start();
            var marca = Guid.NewGuid().ToString("N").Substring(0, 6);
            for (var i = 0; i < hojas.Count; i++)
            {
                hojas[i].SheetNumber = $"~{marca}-{i}";
            }
            for (var i = 0; i < hojas.Count; i++)
            {
                try
                {
                    hojas[i].SheetNumber = nuevos[i];
                }
                catch (Exception ex)
                {
                    Logger.Warn($"Numerar planos: «{hojas[i].Name}» no admite {nuevos[i]}: {ex.Message}");
                    fallidas.Add(hojas[i].Name);
                }
            }
            tx.Commit();
        }

        if (fallidas.Count > 0)
        {
            TaskDialog.Show("Pascore · Numerar planos",
                $"Planos renumerados: {hojas.Count - fallidas.Count}. Quedaron con número provisional: " +
                string.Join(", ", fallidas) + ".");
        }
        Logger.Info($"Numerar planos: {hojas.Count - fallidas.Count} de {hojas.Count}.");
        return Result.Succeeded;
    }
}

/// <summary>Prefijo, número inicial, sufijo y si se numeran solo las hojas seleccionadas.</summary>
internal sealed class VentanaNumerarPlanos : Window
{
    private readonly TextBox _prefijo = DialogoPieza.Caja("A-");
    private readonly TextBox _inicio = DialogoPieza.Caja("1");
    private readonly TextBox _sufijo = DialogoPieza.Caja("");
    private readonly CheckBox _soloSeleccion;

    public VentanaNumerarPlanos(int seleccionadas, int total)
    {
        Title = "Pascore · Numerar planos";
        Width = 380;
        SizeToContent = SizeToContent.Height;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        _soloSeleccion = new CheckBox
        {
            Content = seleccionadas > 0
                ? $"Solo los {seleccionadas} planos seleccionados (de {total})"
                : $"Solo los seleccionados (no hay ninguno; se numeran los {total})",
            IsChecked = seleccionadas > 0,
            IsEnabled = seleccionadas > 0,
            Foreground = Paleta.Texto,
            FontSize = 12,
            Margin = new Thickness(0, 10, 0, 12),
        };

        var pila = new StackPanel { Margin = new Thickness(16) };
        pila.Children.Add(Rotulo("Prefijo"));
        pila.Children.Add(_prefijo);
        pila.Children.Add(Rotulo("Número inicial"));
        pila.Children.Add(_inicio);
        pila.Children.Add(Rotulo("Sufijo"));
        pila.Children.Add(_sufijo);
        pila.Children.Add(_soloSeleccion);
        pila.Children.Add(new TextBlock
        {
            Text = "Los planos se numeran en el orden de su número actual.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            Margin = new Thickness(0, 0, 0, 12),
        });
        var aceptar = new Button
        {
            Content = "Numerar",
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
        Loaded += (_, _) => _inicio.Focus();
        KeyDown += (_, e) =>
        {
            if (e.Key == Key.Escape)
            {
                DialogResult = false;
            }
        };
    }

    public string Prefijo { get; private set; } = "";
    public string Sufijo { get; private set; } = "";
    public int Inicio { get; private set; } = 1;
    public bool SoloSeleccionadas { get; private set; }

    private void Aceptar()
    {
        if (!int.TryParse(_inicio.Text.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var inicio) || inicio < 0)
        {
            MessageBox.Show(this, "El número inicial tiene que ser un entero desde 0.", "Pascore");
            _inicio.Focus();
            return;
        }
        Prefijo = _prefijo.Text.Trim();
        Sufijo = _sufijo.Text.Trim();
        Inicio = inicio;
        SoloSeleccionadas = _soloSeleccion.IsChecked == true;
        DialogResult = true;
    }

    private static TextBlock Rotulo(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.Texto,
        FontSize = 12,
        Margin = new Thickness(0, 6, 0, 4),
    };
}
