using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;

using Grid = System.Windows.Controls.Grid;
using TextBox = System.Windows.Controls.TextBox;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Favoritos: seis huecos de la cinta, cada uno con una familia .rfa que el
///   usuario coloca a menudo. Pulsar el hueco carga la familia si el proyecto
///   no la tiene, activa el tipo pedido (o el primero) y arranca la colocación
///   de Revit, igual que si se hubiera buscado en el explorador de proyecto.
///   Lo elegido se guarda en %APPDATA%\Pascore\favoritos.json.
/// </summary>
internal static class Favoritos
{
    public const int Huecos = 6;

    private static readonly PushButton?[] Botones = new PushButton?[Huecos + 1];

    private static readonly JsonSerializerOptions Json = new()
    {
        WriteIndented = true,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    public static string Ruta =>
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Pascore", "favoritos.json");

    /// <summary>Los seis huecos, vacíos los que no se hayan definido.</summary>
    public static Dictionary<int, FavoritoGuardado> Cargar()
    {
        var huecos = new Dictionary<int, FavoritoGuardado>();
        try
        {
            if (File.Exists(Ruta))
            {
                var leidos = JsonSerializer.Deserialize<Dictionary<string, FavoritoGuardado>>(File.ReadAllText(Ruta), Json);
                if (leidos is not null)
                {
                    foreach (var par in leidos)
                    {
                        if (int.TryParse(par.Key, out var n) && n >= 1 && n <= Huecos && par.Value is not null)
                        {
                            huecos[n] = par.Value;
                        }
                    }
                }
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"Favoritos: no se pudo leer {Ruta}: {ex.Message}");
        }
        for (var n = 1; n <= Huecos; n++)
        {
            if (!huecos.ContainsKey(n))
            {
                huecos[n] = new FavoritoGuardado();
            }
        }
        return huecos;
    }

    public static void Guardar(Dictionary<int, FavoritoGuardado> huecos)
    {
        var directorio = Path.GetDirectoryName(Ruta);
        if (!string.IsNullOrEmpty(directorio))
        {
            Directory.CreateDirectory(directorio);
        }
        var ordenados = new Dictionary<string, FavoritoGuardado>();
        for (var n = 1; n <= Huecos; n++)
        {
            if (huecos.TryGetValue(n, out var hueco) && !hueco.Vacio)
            {
                ordenados[n.ToString()] = hueco;
            }
        }
        File.WriteAllText(Ruta, JsonSerializer.Serialize(ordenados, Json));
        Logger.Info($"Favoritos: {ordenados.Count} huecos guardados en {Ruta}.");
        RefrescarRotulos(huecos);
    }

    /// <summary>La cinta guarda su botón para poder cambiarle el rótulo cuando se redefine el hueco.</summary>
    public static void RegistrarBoton(int hueco, PushButton? boton)
    {
        if (hueco >= 1 && hueco <= Huecos)
        {
            Botones[hueco] = boton;
        }
    }

    /// <summary>«Favorito 3» si está vacío; «3 · Silla» si tiene familia.</summary>
    public static string Rotulo(int hueco, FavoritoGuardado? guardado)
    {
        if (guardado is null || guardado.Vacio)
        {
            return $"Favorito {hueco}";
        }
        var nombre = string.IsNullOrWhiteSpace(guardado.Familia) ? Path.GetFileNameWithoutExtension(guardado.Ruta) : guardado.Familia;
        return string.IsNullOrWhiteSpace(guardado.Tipo) ? $"{hueco} · {nombre}" : $"{hueco} · {nombre} ({guardado.Tipo})";
    }

    private static void RefrescarRotulos(Dictionary<int, FavoritoGuardado> huecos)
    {
        for (var n = 1; n <= Huecos; n++)
        {
            var boton = Botones[n];
            if (boton is null)
            {
                continue;
            }
            try
            {
                boton.ItemText = Rotulo(n, huecos.TryGetValue(n, out var hueco) ? hueco : null);
            }
            catch (Exception ex)
            {
                Logger.Warn($"Favoritos: no se pudo cambiar el rótulo del hueco {n}: {ex.Message}");
            }
        }
    }

    /// <summary>Lo que hace cada botón de hueco: cargar si falta, activar el tipo y colocar.</summary>
    public static Result Colocar(ExternalCommandData commandData, int hueco, ref string message)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        var titulo = $"Pascore · Favorito {hueco}";

        var guardado = Cargar()[hueco];
        if (guardado.Vacio)
        {
            TaskDialog.Show(titulo, $"El favorito {hueco} está vacío. Defínelo en Favoritos → Definir favoritos.");
            return Result.Cancelled;
        }
        if (!File.Exists(guardado.Ruta))
        {
            TaskDialog.Show(titulo, $"No se encuentra el archivo:\n{guardado.Ruta}\n\nVuelve a elegirlo en Definir favoritos.");
            return Result.Cancelled;
        }

        var nombreFamilia = string.IsNullOrWhiteSpace(guardado.Familia) ? Path.GetFileNameWithoutExtension(guardado.Ruta) : guardado.Familia;
        var familia = BuscarFamilia(doc, nombreFamilia);
        if (familia is null)
        {
            using var tx = new Transaction(doc, "Pascore: cargar favorito");
            tx.Start();
            Recintos.SinAvisos(tx);
            try
            {
                if (!doc.LoadFamily(guardado.Ruta, out familia))
                {
                    // Ya estaba con otro nombre o Revit no la acepta: se busca por el nombre del archivo.
                    familia = BuscarFamilia(doc, Path.GetFileNameWithoutExtension(guardado.Ruta));
                }
                tx.Commit();
            }
            catch (Exception ex)
            {
                tx.RollBack();
                Logger.Warn($"Favoritos: no se pudo cargar {guardado.Ruta}: {ex.Message}");
                TaskDialog.Show(titulo, $"Revit no pudo cargar la familia:\n{ex.Message}");
                return Result.Failed;
            }
        }
        if (familia is null)
        {
            TaskDialog.Show(titulo, "La familia no se cargó en el proyecto. Comprueba que el .rfa es de esta versión de Revit o anterior.");
            return Result.Failed;
        }

        var simbolo = ElegirTipo(doc, familia, guardado.Tipo);
        if (simbolo is null)
        {
            TaskDialog.Show(titulo, $"La familia «{familia.Name}» no tiene tipos que colocar.");
            return Result.Failed;
        }
        if (!simbolo.IsActive)
        {
            using var tx = new Transaction(doc, "Pascore: activar tipo favorito");
            tx.Start();
            simbolo.Activate();
            tx.Commit();
        }

        try
        {
            uidoc.PromptForFamilyInstancePlacement(simbolo);
        }
        catch (Autodesk.Revit.Exceptions.OperationCanceledException)
        {
            // Esc durante la colocación: lo normal al terminar.
        }
        catch (Autodesk.Revit.Exceptions.InvalidOperationException ex)
        {
            TaskDialog.Show(titulo, $"Esta familia no se puede colocar en la vista activa.\n{ex.Message}");
            return Result.Cancelled;
        }
        Logger.Info($"Favoritos: hueco {hueco}, «{familia.Name}» tipo «{Recintos.NombreTipo(simbolo)}».");
        return Result.Succeeded;
    }

    private static Family? BuscarFamilia(Document doc, string nombre) =>
        new FilteredElementCollector(doc).OfClass(typeof(Family)).Cast<Family>()
            .FirstOrDefault(f => string.Equals(f.Name, nombre, StringComparison.OrdinalIgnoreCase));

    /// <summary>El tipo con ese nombre, o el primero si no se pidió ninguno o no existe.</summary>
    private static FamilySymbol? ElegirTipo(Document doc, Family familia, string? tipo)
    {
        var simbolos = familia.GetFamilySymbolIds().Select(doc.GetElement).OfType<FamilySymbol>().ToList();
        if (simbolos.Count == 0)
        {
            return null;
        }
        if (!string.IsNullOrWhiteSpace(tipo))
        {
            var pedido = simbolos.FirstOrDefault(s => string.Equals(Recintos.NombreTipo(s), tipo, StringComparison.OrdinalIgnoreCase));
            if (pedido is not null)
            {
                return pedido;
            }
            Logger.Warn($"Favoritos: la familia «{familia.Name}» no tiene el tipo «{tipo}»; se usa el primero.");
        }
        return simbolos.OrderBy(s => Recintos.NombreTipo(s), StringComparer.CurrentCultureIgnoreCase).First();
    }
}

/// <summary>Un hueco del archivo de favoritos.</summary>
internal sealed class FavoritoGuardado
{
    [JsonPropertyName("ruta")]
    public string Ruta { get; set; } = "";

    [JsonPropertyName("familia")]
    public string Familia { get; set; } = "";

    [JsonPropertyName("tipo")]
    public string Tipo { get; set; } = "";

    [JsonIgnore]
    public bool Vacio => string.IsNullOrWhiteSpace(Ruta);
}

/// <summary>Los seis huecos en una tabla: ruta del .rfa, botón para elegirlo y tipo opcional.</summary>
internal sealed class VentanaFavoritos : Window
{
    private readonly TextBox[] _rutas = new TextBox[Favoritos.Huecos + 1];
    private readonly TextBox[] _tipos = new TextBox[Favoritos.Huecos + 1];

    public VentanaFavoritos(Dictionary<int, FavoritoGuardado> huecos)
    {
        Title = "Pascore · Definir favoritos";
        Width = 620;
        SizeToContent = SizeToContent.Height;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        var pila = new StackPanel { Margin = new Thickness(16) };
        pila.Children.Add(new TextBlock
        {
            Text = "Cada favorito es un archivo .rfa. El tipo es opcional: vacío coloca el primero de la familia.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 10),
        });

        var tabla = new Grid();
        tabla.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        tabla.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        tabla.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        tabla.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(130) });
        tabla.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        Celda(tabla, Encabezado("Hueco"), 0, 0);
        Celda(tabla, Encabezado("Archivo .rfa"), 0, 1);
        Celda(tabla, Encabezado("Tipo (opcional)"), 0, 3);

        for (var n = 1; n <= Favoritos.Huecos; n++)
        {
            var hueco = n;
            tabla.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            huecos.TryGetValue(n, out var guardado);
            Celda(tabla, new TextBlock
            {
                Text = $"Favorito {n}",
                Foreground = Paleta.Texto,
                FontSize = 12,
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(0, 0, 10, 0),
            }, n, 0);
            _rutas[n] = Caja(guardado?.Ruta ?? "");
            Celda(tabla, _rutas[n], n, 1);
            var elegir = new Button
            {
                Content = "Elegir .rfa",
                Background = Paleta.Chip,
                Foreground = Paleta.Texto,
                Padding = new Thickness(10, 4, 10, 4),
                Margin = new Thickness(6, 3, 6, 3),
            };
            BotonPlano.Aplicar(elegir);
            elegir.Click += (_, _) => Elegir(hueco);
            Celda(tabla, elegir, n, 2);
            _tipos[n] = Caja(guardado?.Tipo ?? "");
            Celda(tabla, _tipos[n], n, 3);
        }
        pila.Children.Add(tabla);

        var pie = new DockPanel { Margin = new Thickness(0, 12, 0, 0) };
        var rutaArchivo = new TextBlock
        {
            Text = Favoritos.Ruta,
            Foreground = Paleta.TextoTenue,
            FontSize = 10,
            VerticalAlignment = VerticalAlignment.Center,
            TextTrimming = TextTrimming.CharacterEllipsis,
            Margin = new Thickness(0, 0, 12, 0),
        };
        DockPanel.SetDock(rutaArchivo, Dock.Left);
        var guardar = new Button
        {
            Content = "Guardar",
            Background = Paleta.Azul,
            Foreground = System.Windows.Media.Brushes.White,
            Padding = new Thickness(16, 7, 16, 7),
            HorizontalAlignment = HorizontalAlignment.Right,
            IsDefault = true,
        };
        BotonPlano.Aplicar(guardar);
        guardar.Click += (_, _) => Guardar();
        pie.Children.Add(guardar);
        pie.Children.Add(rutaArchivo);
        pila.Children.Add(pie);
        Content = pila;
        KeyDown += (_, e) =>
        {
            if (e.Key == Key.Escape)
            {
                DialogResult = false;
            }
        };
    }

    private void Elegir(int hueco)
    {
        var dialogo = new Microsoft.Win32.OpenFileDialog
        {
            Title = $"Familia del favorito {hueco}",
            Filter = "Familias de Revit (*.rfa)|*.rfa",
            CheckFileExists = true,
        };
        var actual = _rutas[hueco].Text.Trim();
        if (actual.Length > 0 && Directory.Exists(Path.GetDirectoryName(actual)))
        {
            dialogo.InitialDirectory = Path.GetDirectoryName(actual);
        }
        if (dialogo.ShowDialog(this) == true)
        {
            _rutas[hueco].Text = dialogo.FileName;
        }
    }

    private void Guardar()
    {
        var huecos = new Dictionary<int, FavoritoGuardado>();
        for (var n = 1; n <= Favoritos.Huecos; n++)
        {
            var ruta = _rutas[n].Text.Trim();
            if (ruta.Length > 0 && !File.Exists(ruta))
            {
                MessageBox.Show(this, $"El archivo del favorito {n} no existe:\n{ruta}", "Pascore");
                _rutas[n].Focus();
                return;
            }
            huecos[n] = new FavoritoGuardado
            {
                Ruta = ruta,
                Familia = ruta.Length > 0 ? Path.GetFileNameWithoutExtension(ruta) : "",
                Tipo = _tipos[n].Text.Trim(),
            };
        }
        try
        {
            Favoritos.Guardar(huecos);
        }
        catch (Exception ex)
        {
            Logger.Warn($"Favoritos: no se pudo guardar {Favoritos.Ruta}: {ex.Message}");
            MessageBox.Show(this, $"No se pudo guardar el archivo de favoritos:\n{ex.Message}", "Pascore");
            return;
        }
        DialogResult = true;
    }

    private static void Celda(Grid tabla, UIElement control, int fila, int columna)
    {
        Grid.SetRow(control, fila);
        Grid.SetColumn(control, columna);
        tabla.Children.Add(control);
    }

    private static TextBlock Encabezado(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.TextoTenue,
        FontSize = 11,
        FontWeight = FontWeights.SemiBold,
        Margin = new Thickness(0, 0, 10, 6),
    };

    private static TextBox Caja(string texto) => new()
    {
        Text = texto,
        Padding = new Thickness(6, 4, 6, 4),
        Margin = new Thickness(0, 3, 0, 3),
        Background = Paleta.FondoEntrada,
        Foreground = Paleta.Texto,
        BorderBrush = Paleta.Borde,
        VerticalContentAlignment = VerticalAlignment.Center,
    };
}

/// <summary>Definir favoritos: la ventana de los seis huecos.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class DefinirFavoritosCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var ventana = new VentanaFavoritos(Favoritos.Cargar());
        new WindowInteropHelper(ventana).Owner = commandData.Application.MainWindowHandle;
        return ventana.ShowDialog() == true ? Result.Succeeded : Result.Cancelled;
    }
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito1Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 1, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito2Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 2, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito3Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 3, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito4Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 4, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito5Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 5, ref message);
}

[Transaction(TransactionMode.Manual)]
public sealed class Favorito6Command : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements) =>
        Favoritos.Colocar(commandData, 6, ref message);
}
