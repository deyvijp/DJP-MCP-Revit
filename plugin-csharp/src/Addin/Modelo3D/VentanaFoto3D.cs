using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using DJPMCP.Plugin.Addin.Chat;

using Grid = System.Windows.Controls.Grid;
using Image = System.Windows.Controls.Image;
using Point = System.Windows.Point;
using Rectangle = System.Windows.Shapes.Rectangle;
using TextBox = System.Windows.Controls.TextBox;
using Visibility = System.Windows.Visibility;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   3D desde una foto: se abre, pega (Ctrl+V) o arrastra una imagen, se
///   recorta la pieza con el ratón y se indica su altura real.
/// </summary>
internal sealed class VentanaFoto3D : Window
{
    /// <summary>Lado máximo que se envía: más no mejora el modelo y tarda en subir.</summary>
    private const int LadoMaximo = 1536;

    private readonly Image _vista = new()
    {
        Stretch = Stretch.Uniform,
        HorizontalAlignment = HorizontalAlignment.Center,
        VerticalAlignment = VerticalAlignment.Center,
    };
    private readonly Canvas _lienzo = new() { Background = Brushes.Transparent, Cursor = Cursors.Cross };
    private readonly Rectangle _marco = new()
    {
        Stroke = new SolidColorBrush(System.Windows.Media.Color.FromRgb(0xE0, 0x3B, 0x3B)),
        StrokeThickness = 2,
        Fill = new SolidColorBrush(System.Windows.Media.Color.FromArgb(0x22, 0xE0, 0x3B, 0x3B)),
        Visibility = Visibility.Collapsed,
    };
    private readonly TextBlock _pista;
    private readonly TextBox _altura = DialogoPieza.Caja("");
    private readonly TextBox _nombre = DialogoPieza.Caja("Mueble IA");
    private readonly CheckBox _familia = new() { Content = "Como familia", IsChecked = false, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(10, 0, 0, 4) };
    private readonly Button _procesar;
    private BitmapSource? _imagen;
    private Point? _inicio;
    private Int32Rect? _recorte;

    public VentanaFoto3D()
    {
        Title = "Pascore · 3D desde foto";
        Width = 860;
        Height = 700;
        MinWidth = 560;
        MinHeight = 420;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;
        AllowDrop = true;

        var abrir = Boton("Abrir imagen…", Paleta.Chip, Paleta.Texto);
        abrir.Click += (_, _) => Abrir();
        var pegar = Boton("Pegar (Ctrl+V)", Paleta.Chip, Paleta.Texto);
        pegar.Click += (_, _) => Pegar();
        _altura.Width = 80;
        _nombre.Width = 170;

        var barra = new WrapPanel { Margin = new Thickness(12, 10, 12, 6) };
        barra.Children.Add(abrir);
        barra.Children.Add(pegar);
        barra.Children.Add(Rotulo("Altura en Revit (mm)"));
        barra.Children.Add(_altura);
        barra.Children.Add(Rotulo("Nombre"));
        barra.Children.Add(_nombre);
        _familia.Foreground = Paleta.Texto;
        _familia.ToolTip = "Familia de Mobiliario: se renombra, se duplica y se carga en otros proyectos, pero la malla se ve en blanco con aristas. " +
                           "Sin marcar, forma directa con sus colores (recomendado).";
        barra.Children.Add(_familia);

        _pista = new TextBlock
        {
            Text = "Abre, pega o arrastra una foto. Arrastra sobre ella para recortar la pieza; sin recorte se usa la imagen entera.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11.5,
            Margin = new Thickness(14, 0, 14, 8),
            TextWrapping = TextWrapping.Wrap,
        };

        _lienzo.Children.Add(_marco);
        var zona = new Grid { Background = Paleta.FondoEntrada, Margin = new Thickness(12, 0, 12, 0), ClipToBounds = true };
        zona.Children.Add(_vista);
        zona.Children.Add(_lienzo);
        _lienzo.MouseLeftButtonDown += (_, e) => Empezar(e);
        _lienzo.MouseMove += (_, e) => Mover(e);
        _lienzo.MouseLeftButtonUp += (_, _) => Terminar();
        zona.SizeChanged += (_, _) => PintarMarco();

        _procesar = Boton("Procesar imagen y enviar a la IA", Paleta.Azul, Brushes.White);
        _procesar.Height = 40;
        _procesar.Margin = new Thickness(12, 10, 12, 12);
        _procesar.HorizontalAlignment = HorizontalAlignment.Stretch;
        _procesar.IsEnabled = false;
        _procesar.Click += (_, _) => Procesar();

        var raiz = new DockPanel();
        DockPanel.SetDock(barra, Dock.Top);
        DockPanel.SetDock(_pista, Dock.Top);
        DockPanel.SetDock(_procesar, Dock.Bottom);
        raiz.Children.Add(barra);
        raiz.Children.Add(_pista);
        raiz.Children.Add(_procesar);
        raiz.Children.Add(zona);
        Content = raiz;

        KeyDown += (_, e) =>
        {
            if (e.Key == Key.V && Keyboard.Modifiers.HasFlag(ModifierKeys.Control))
            {
                Pegar();
            }
            else if (e.Key == Key.Escape)
            {
                DialogResult = false;
            }
        };
        Drop += (_, e) =>
        {
            if (e.Data.GetData(DataFormats.FileDrop) is string[] archivos && archivos.Length > 0)
            {
                Cargar(archivos[0]);
            }
        };
    }

    /// <summary>La pieza recortada, en PNG.</summary>
    public byte[]? Png { get; private set; }

    public double AlturaM { get; private set; }
    public string Nombre { get; private set; } = "Mueble IA";
    public bool ComoFamilia { get; private set; }

    private static Button Boton(string texto, Brush fondo, Brush tinta)
    {
        var b = new Button
        {
            Content = texto,
            Background = fondo,
            Foreground = tinta,
            Padding = new Thickness(12, 6, 12, 6),
            Margin = new Thickness(0, 0, 8, 4),
            FontSize = 12.5,
        };
        BotonPlano.Aplicar(b);
        return b;
    }

    private static TextBlock Rotulo(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.Texto,
        VerticalAlignment = VerticalAlignment.Center,
        Margin = new Thickness(10, 0, 6, 4),
        FontSize = 12,
    };

    private void Abrir()
    {
        var dialogo = new Microsoft.Win32.OpenFileDialog
        {
            Title = "Foto de la pieza",
            Filter = "Imágenes (*.png;*.jpg;*.jpeg;*.webp;*.bmp)|*.png;*.jpg;*.jpeg;*.webp;*.bmp",
        };
        if (dialogo.ShowDialog(this) == true)
        {
            Cargar(dialogo.FileName);
        }
    }

    private void Cargar(string ruta)
    {
        try
        {
            var imagen = new BitmapImage();
            imagen.BeginInit();
            imagen.CacheOption = BitmapCacheOption.OnLoad;
            imagen.UriSource = new Uri(ruta);
            imagen.EndInit();
            imagen.Freeze();
            Poner(imagen);
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, "No se pudo abrir la imagen: " + ex.Message, "Pascore");
        }
    }

    private void Pegar()
    {
        if (Clipboard.ContainsImage() && Clipboard.GetImage() is { } imagen)
        {
            Poner(imagen);
        }
        else if (Clipboard.ContainsFileDropList() && Clipboard.GetFileDropList().Cast<string>().FirstOrDefault() is { } ruta)
        {
            Cargar(ruta);
        }
    }

    private void Poner(BitmapSource imagen)
    {
        _imagen = imagen;
        _vista.Source = imagen;
        _recorte = null;
        _marco.Visibility = Visibility.Collapsed;
        _procesar.IsEnabled = true;
    }

    private Point AImagen(Point enLienzo)
    {
        var p = _lienzo.TranslatePoint(enLienzo, _vista);
        var x = Math.Max(0, Math.Min(_vista.ActualWidth, p.X)) / Math.Max(1, _vista.ActualWidth) * _imagen!.PixelWidth;
        var y = Math.Max(0, Math.Min(_vista.ActualHeight, p.Y)) / Math.Max(1, _vista.ActualHeight) * _imagen.PixelHeight;
        return new Point(x, y);
    }

    private void Empezar(MouseButtonEventArgs e)
    {
        if (_imagen is null)
        {
            return;
        }
        _inicio = AImagen(e.GetPosition(_lienzo));
        _lienzo.CaptureMouse();
    }

    private void Mover(MouseEventArgs e)
    {
        if (_inicio is not { } a || _imagen is null || e.LeftButton != MouseButtonState.Pressed)
        {
            return;
        }
        var b = AImagen(e.GetPosition(_lienzo));
        var x = (int)Math.Min(a.X, b.X);
        var y = (int)Math.Min(a.Y, b.Y);
        _recorte = new Int32Rect(x, y, (int)Math.Abs(b.X - a.X), (int)Math.Abs(b.Y - a.Y));
        PintarMarco();
    }

    private void Terminar()
    {
        _lienzo.ReleaseMouseCapture();
        _inicio = null;
        if (_recorte is { } r && (r.Width < 16 || r.Height < 16))
        {
            _recorte = null; // un clic suelto no es un recorte
            _marco.Visibility = Visibility.Collapsed;
        }
    }

    private void PintarMarco()
    {
        if (_recorte is not { } r || _imagen is null)
        {
            _marco.Visibility = Visibility.Collapsed;
            return;
        }
        var ex = _vista.ActualWidth / _imagen.PixelWidth;
        var ey = _vista.ActualHeight / _imagen.PixelHeight;
        var origen = _vista.TranslatePoint(new Point(r.X * ex, r.Y * ey), _lienzo);
        Canvas.SetLeft(_marco, origen.X);
        Canvas.SetTop(_marco, origen.Y);
        _marco.Width = r.Width * ex;
        _marco.Height = r.Height * ey;
        _marco.Visibility = Visibility.Visible;
    }

    private void Procesar()
    {
        if (_imagen is null)
        {
            return;
        }
        var texto = _altura.Text.Trim().Replace(',', '.');
        if (!double.TryParse(texto, NumberStyles.Float, CultureInfo.InvariantCulture, out var mm) || mm < 10 || mm > 50000)
        {
            MessageBox.Show(this,
                "Escribe la altura real de la pieza en milímetros (por ejemplo 450 para una banca). " +
                "La IA no sabe el tamaño: sin la altura, el modelo saldría a cualquier escala.", "Pascore");
            _altura.Focus();
            return;
        }
        BitmapSource fuente = _imagen;
        if (_recorte is { } r && r.Width > 0 && r.Height > 0)
        {
            var dentro = new Int32Rect(r.X, r.Y,
                Math.Min(r.Width, _imagen.PixelWidth - r.X), Math.Min(r.Height, _imagen.PixelHeight - r.Y));
            fuente = new CroppedBitmap(_imagen, dentro);
        }
        var lado = Math.Max(fuente.PixelWidth, fuente.PixelHeight);
        if (lado > LadoMaximo)
        {
            var e = (double)LadoMaximo / lado;
            fuente = new TransformedBitmap(fuente, new ScaleTransform(e, e));
        }
        var codificador = new PngBitmapEncoder();
        codificador.Frames.Add(BitmapFrame.Create(fuente));
        using var memoria = new MemoryStream();
        codificador.Save(memoria);
        Png = memoria.ToArray();
        AlturaM = mm / 1000.0;
        Nombre = string.IsNullOrWhiteSpace(_nombre.Text) ? "Mueble IA" : _nombre.Text.Trim();
        ComoFamilia = _familia.IsChecked == true;
        DialogResult = true;
    }
}
