using System;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using DJPMCP.Plugin.Addin.Chat;

using TextBox = System.Windows.Controls.TextBox;
using Grid = System.Windows.Controls.Grid;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>Nombre y altura de la pieza antes de colocarla.</summary>
internal sealed class DialogoPieza : Window
{
    private readonly TextBox _nombre;
    private readonly TextBox _altura;
    // Por defecto forma directa: probado en Revit 2025, la malla importada en una
    // familia se pinta en blanco con todas sus aristas (Revit no aplica bien los
    // materiales del OBJ), mientras que la forma directa sale con sus colores.
    private readonly CheckBox _familia = new()
    {
        Content = "Como familia de Mobiliario (se renombra, duplica y carga en otros proyectos; se ve en blanco con aristas)",
        IsChecked = false,
        Margin = new Thickness(0, 4, 0, 10),
    };

    public DialogoPieza(string nombre, string? altoArchivo)
    {
        Title = "Pascore · Importar modelo 3D";
        Width = 380;
        SizeToContent = SizeToContent.Height;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        _nombre = Caja(nombre);
        _altura = Caja("");
        var pila = new StackPanel { Margin = new Thickness(16) };
        pila.Children.Add(Rotulo("Nombre del tipo en Revit"));
        pila.Children.Add(_nombre);
        pila.Children.Add(Rotulo("Altura en Revit (mm)"));
        pila.Children.Add(_altura);
        pila.Children.Add(new TextBlock
        {
            Text = altoArchivo is null
                ? "Vacío: el tamaño que trae el archivo."
                : $"Vacío: el tamaño que trae el archivo ({altoArchivo} de alto).",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            Margin = new Thickness(0, 4, 0, 12),
            TextWrapping = TextWrapping.Wrap,
        });
        _familia.Foreground = Paleta.Texto;
        _familia.FontSize = 11.5;
        pila.Children.Add(_familia);
        var aceptar = new Button
        {
            Content = "Colocar",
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
        Loaded += (_, _) => _altura.Focus();
        KeyDown += (_, e) =>
        {
            if (e.Key == Key.Escape)
            {
                DialogResult = false;
            }
        };
    }

    public string Nombre { get; private set; } = "";

    /// <summary>Metros; 0 si se deja el tamaño del archivo.</summary>
    public double AlturaM { get; private set; }

    /// <summary>Familia cargable (por defecto) o forma directa.</summary>
    public bool ComoFamilia { get; private set; }

    private void Aceptar()
    {
        var texto = _altura.Text.Trim().Replace(',', '.');
        if (texto.Length > 0)
        {
            if (!double.TryParse(texto, NumberStyles.Float, CultureInfo.InvariantCulture, out var mm) || mm < 10 || mm > 50000)
            {
                MessageBox.Show(this, "Escribe la altura en milímetros, entre 10 y 50 000.", "Pascore");
                return;
            }
            AlturaM = mm / 1000.0;
        }
        Nombre = string.IsNullOrWhiteSpace(_nombre.Text) ? "Modelo 3D" : _nombre.Text.Trim();
        ComoFamilia = _familia.IsChecked == true;
        DialogResult = true;
    }

    private static TextBlock Rotulo(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.Texto,
        FontSize = 12,
        Margin = new Thickness(0, 6, 0, 4),
    };

    internal static TextBox Caja(string texto) => new()
    {
        Text = texto,
        Background = Paleta.FondoEntrada,
        Foreground = Paleta.Texto,
        BorderBrush = Paleta.Borde,
        CaretBrush = Paleta.Texto,
        Padding = new Thickness(6, 4, 6, 4),
        FontSize = 12.5,
    };
}
