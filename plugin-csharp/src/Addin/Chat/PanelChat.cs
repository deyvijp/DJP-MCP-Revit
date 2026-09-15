using System;
using System.Collections.Generic;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Autodesk.Revit.UI;

// Revit define sus propios Grid (rejilla del modelo) y TextBox (el de la
// cinta), y entran por using global. Aquí siempre queremos los de WPF.
using Grid = System.Windows.Controls.Grid;
using TextBox = System.Windows.Controls.TextBox;
// Revit 2025 trae además su propio ContextMenu en Autodesk.Revit.UI.
using ContextMenu = System.Windows.Controls.ContextMenu;
using Image = System.Windows.Controls.Image;
using Doc = System.Windows.Documents;
using Visibility = System.Windows.Visibility;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   El panel de chat de Pascore, acoplado en la interfaz de Revit.
///
///   Se construye en código y no en XAML a propósito: compilar XAML cambia de
///   plumbing entre net48 (Revit 2024) y net8 (2025+), y no merece la pena
///   arriesgar el soporte de tres versiones por ahorrar unas líneas.
///
///   Revit exige registrar el panel durante <c>OnStartup</c>, así que la
///   instancia es única y vive toda la sesión.
/// </summary>
internal sealed class PanelChat : IDockablePaneProvider
{
    /// <summary>Identificador del panel. No puede cambiar entre versiones o Revit lo trata como otro.</summary>
    public static readonly Guid Identificador = new("6D3F2A41-8C57-4B9E-A2D1-5F7C9B0E4A63");

    public static PanelChat Instancia { get; } = new();

    private readonly VistaChat _vista = new();

    private PanelChat()
    {
    }

    public void SetupDockablePane(DockablePaneProviderData data)
    {
        data.FrameworkElement = _vista;
        data.InitialState = new DockablePaneState
        {
            DockPosition = DockPosition.Right,
        };
    }

    /// <summary>Avisa al panel de que ya se puede sondear al agente.</summary>
    public void Despertar() => _vista.ComprobarAgente();
}

/// <summary>
///   Pascore Chat: título, pestañas Chat / Acciones / Historial, chips con el
///   contexto activo de Revit, la conversación y la caja de escribir.
/// </summary>
internal sealed class VistaChat : UserControl
{
    private readonly StackPanel _hilo = new() { Margin = new Thickness(12, 10, 12, 10) };
    private readonly ScrollViewer _scroll;
    private readonly TextBox _entrada;
    private readonly TextBlock _marcaAgua;
    private readonly Border _enviar;
    private readonly TextBlock _iconoEnviar;
    private readonly TextBlock _estado;
    private readonly WrapPanel _contexto = new();
    private readonly Border _marcoContexto;
    private readonly StackPanel _acciones = new() { Margin = new Thickness(12, 10, 12, 10) };
    private readonly StackPanel _historialLista = new() { Margin = new Thickness(12, 10, 12, 10) };
    private readonly Dictionary<string, (Button boton, Border subrayado, UIElement pagina)> _pestanas = new();
    private readonly AgenteCliente _agente = new();
    private Historial _historial = Historial.Cargar();
    private string _sesion;

    // Adjuntos preparados para el próximo mensaje: se ven como etiquetas
    // encima de la caja de escribir.
    private readonly List<string> _adjuntos = new();
    private readonly WrapPanel _etiquetas = new() { Margin = new Thickness(12, 8, 12, 0) };
    private readonly TextBlock _avisoAdjunto;

    private bool _ocupado;

    private const string CodigoOculto = "Código de acceso ••••••";

    /// <summary>Lo que el asistente sabe abrir: imágenes y PDF los ve; el resto los lee.</summary>
    private static readonly string[] Extensiones =
        { ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".xlsx", ".xls", ".csv", ".docx", ".txt", ".md" };

    private static readonly string[] ExtensionesImagen = { ".png", ".jpg", ".jpeg", ".gif", ".webp" };
    private const long TamanoMaximo = 25L * 1024 * 1024;
    private const int MaxAdjuntos = 8;

    /// <summary>Accesos rápidos: rótulo, qué se manda y para qué sirve.</summary>
    private static readonly (string rotulo, string peticion, string detalle)[] Rapidos =
    {
        ("Revisar modelo", "Revisa el modelo abierto y dime qué falta o qué está mal, por prioridad.",
            "Auditoría del modelo abierto: qué falta, qué está mal y por dónde empezar."),
        ("Explicar selección", "Explícame qué tengo seleccionado en Revit y qué conviene revisar de eso.",
            "Qué es lo seleccionado, sus medidas y qué conviene revisar."),
        ("Acotar planta", "Acota la planta activa como lo hace el estudio.",
            "Cadenas de cotas exteriores en la planta activa, al estilo del estudio."),
        ("Rotular espacios", "Rotula los espacios de la planta activa con nombre, área y N.P.T. como lo hace el estudio.",
            "Nombre, área y N.P.T. de cada espacio, con la convención del estudio."),
        ("Presupuesto", "Prepara el presupuesto de este modelo en PDF y Excel.",
            "Cubicación y presupuesto en PDF y Excel, con los precios del estudio."),
        ("Memoria descriptiva", "Redacta la memoria descriptiva de este proyecto para licencia.",
            "Memoria descriptiva del proyecto, lista para la licencia."),
        ("Juego de planos", "Monta el juego de planos de este modelo como lo entrega el estudio.",
            "Láminas, vistas y cajetín como los entrega el estudio."),
        ("Revisar juego de planos", "Revisa el juego de planos de este modelo contra el R-005 y la práctica del estudio, y dime qué corregir.",
            "Auditoría de las láminas contra el R-005 y la práctica del estudio."),
        ("Secciones y estructura", "Crea las secciones de este modelo y el prediseño estructural (cimentación, columnas, vigas) como lo hace el estudio.",
            "Cortes, cimentación, columnas y vigas de prediseño, con sus detalles."),
        ("Detalles de cocina y baño", "Prepara los detalles de cocina y baños de este modelo: planta ampliada y alzados interiores con acabados.",
            "Planta 1:25 y alzados interiores con las etiquetas de acabado."),
        ("Distribución", "Revisa la distribución de esta planta contra las reglas del estudio y el R-016, y corrige lo que falle.",
            "Vestíbulo, zonas de día y noche, baños, cocina, puertas y ventanas según el estudio y el R-016."),
        ("Accesibilidad", "Revisa este modelo contra el R-007 (sin barreras) y dime qué no cumple.",
            "Rampas, anchos, baños y circulaciones contra el R-007."),
        ("Estacionamiento", "Calcula las plazas de estacionamiento que exige el R-002 para este proyecto y compáralas con las del modelo.",
            "Plazas exigidas por el R-002 frente a las dibujadas."),
        ("Programa de áreas", "Saca el programa de áreas de este modelo: espacios, áreas por uso y circulación, y dime si están en proporción.",
            "Áreas por uso, circulación y proporciones."),
        ("Lámina de presentación", "Prepara una lámina de presentación de este modelo con la planta amueblada y el estilo del estudio.",
            "Planta amueblada, estilo visual y composición para el cliente."),
        ("Exportar vista", "Exporta la vista activa a imagen y dame la ruta.",
            "La vista activa a PNG, lista para enviar."),
        ("Cantidades", "Saca las cantidades de obra de este modelo por partida.",
            "Cubicación por partida, dentro de Revit."),
    };

    /// <summary>Con qué asistente trabaja el agente ahora (claudecode, codexcli, agycli).</summary>
    private string? _proveedorActual;

    private readonly Button _cuenta = BotonChip("Cuenta  \u25BE", "Tu cuenta: iniciar o cerrar sesión, cambiar de cuenta");

    public VistaChat()
    {
        _sesion = _historial.Sesion;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        var raiz = new Grid();
        // Todas las barras de desplazamiento del panel (conversación, acciones,
        // historial y la caja de escribir) con el estilo fino de Revit.
        raiz.Resources.Add(typeof(System.Windows.Controls.Primitives.ScrollBar), BarraPlana.Estilo(Paleta.Oscuro));
        raiz.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        raiz.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        raiz.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        raiz.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        // --- título y estado ---
        var titulo = new TextBlock
        {
            Text = "Pascore Chat",
            Foreground = Paleta.Texto,
            FontSize = 15,
            FontWeight = FontWeights.SemiBold,
        };
        _estado = new TextBlock
        {
            Text = "Comprobando el agente…",
            Foreground = Paleta.TextoTenue,
            FontSize = 10.5,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 2, 0, 0),
        };
        var pilaTitulo = new StackPanel { Margin = new Thickness(14, 10, 6, 6) };
        pilaTitulo.Children.Add(titulo);
        pilaTitulo.Children.Add(_estado);

        var nueva = BotonChip("+  Nueva", "Empezar una conversación nueva; la actual queda en Historial");
        nueva.Margin = new Thickness(0, 10, 10, 0);
        nueva.VerticalAlignment = VerticalAlignment.Top;
        nueva.Click += (_, _) => _ = NuevaConversacionAsync();

        // Tu cuenta a la vista: quién está conectado y, al pulsar, iniciar o
        // cerrar sesión o cambiar de cuenta sin escribir órdenes.
        _cuenta.Margin = new Thickness(0, 10, 6, 0);
        _cuenta.VerticalAlignment = VerticalAlignment.Top;
        _cuenta.Click += (_, _) => AbrirMenuCuenta();
        var botonesTitulo = new StackPanel { Orientation = System.Windows.Controls.Orientation.Horizontal };
        botonesTitulo.Children.Add(_cuenta);
        botonesTitulo.Children.Add(nueva);

        var filaTitulo = new Grid();
        filaTitulo.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        filaTitulo.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        Grid.SetColumn(pilaTitulo, 0);
        Grid.SetColumn(botonesTitulo, 1);
        filaTitulo.Children.Add(pilaTitulo);
        filaTitulo.Children.Add(botonesTitulo);

        // --- pestañas ---
        var pestanas = new StackPanel
        {
            Orientation = System.Windows.Controls.Orientation.Horizontal,
            Margin = new Thickness(8, 0, 8, 0),
        };
        var cabecera = new StackPanel { Background = Paleta.Barra };
        cabecera.Children.Add(filaTitulo);
        cabecera.Children.Add(pestanas);
        var marcoCabecera = new Border
        {
            Background = Paleta.Barra,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(0, 0, 0, 1),
            Child = cabecera,
        };
        Grid.SetRow(marcoCabecera, 0);
        raiz.Children.Add(marcoCabecera);

        // --- contexto activo ---
        var rotuloContexto = new TextBlock
        {
            Text = "CONTEXTO ACTIVO",
            Foreground = Paleta.TextoTenue,
            FontSize = 9.5,
            FontWeight = FontWeights.SemiBold,
            Margin = new Thickness(0, 0, 0, 5),
        };
        var pilaContexto = new StackPanel { Margin = new Thickness(14, 10, 14, 6) };
        pilaContexto.Children.Add(rotuloContexto);
        pilaContexto.Children.Add(_contexto);
        _marcoContexto = new Border { Child = pilaContexto };
        Grid.SetRow(_marcoContexto, 1);
        raiz.Children.Add(_marcoContexto);
        PintarContexto(ContextoRevit.Actual);
        ContextoRevit.Cambio += chips =>
        {
            try
            {
                Dispatcher.BeginInvoke(new Action(() => PintarContexto(chips)), DispatcherPriority.Background);
            }
            catch (Exception ex)
            {
                Logger.Warn($"No se pudo pintar el contexto: {ex.Message}");
            }
        };

        // --- páginas: conversación, acciones, historial ---
        _scroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _hilo,
        };
        var scrollAcciones = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _acciones,
            Visibility = Visibility.Collapsed,
        };
        var scrollHistorial = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _historialLista,
            Visibility = Visibility.Collapsed,
        };
        var paginas = new Grid();
        paginas.Children.Add(_scroll);
        paginas.Children.Add(scrollAcciones);
        paginas.Children.Add(scrollHistorial);
        Grid.SetRow(paginas, 2);
        raiz.Children.Add(paginas);

        foreach (var (nombre, pagina) in new[] { ("Chat", (UIElement)_scroll), ("Acciones", scrollAcciones), ("Historial", scrollHistorial) })
        {
            var boton = new Button
            {
                Content = nombre,
                Background = Brushes.Transparent,
                Foreground = Paleta.TextoTenue,
                BorderThickness = new Thickness(0),
                Padding = new Thickness(8, 4, 8, 6),
                FontSize = 12.5,
                Cursor = Cursors.Hand,
            };
            BotonPlano.Aplicar(boton);
            var subrayado = new Border { Height = 2, Background = Paleta.Azul, Visibility = Visibility.Collapsed };
            var pila = new StackPanel { Margin = new Thickness(0, 0, 6, 0) };
            pila.Children.Add(boton);
            pila.Children.Add(subrayado);
            pestanas.Children.Add(pila);
            _pestanas[nombre] = (boton, subrayado, pagina);
            var esta = nombre;
            boton.Click += (_, _) => MostrarPestana(esta);
        }
        MostrarPestana("Chat");
        PintarAcciones();

        // --- caja de escribir ---
        _entrada = new TextBox
        {
            AcceptsReturn = true,
            TextWrapping = TextWrapping.Wrap,
            MinHeight = 24,
            MaxHeight = 150,
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            Background = Brushes.Transparent,
            Foreground = Paleta.Texto,
            BorderThickness = new Thickness(0),
            CaretBrush = Paleta.Texto,
            Padding = new Thickness(0),
            FontSize = 12.5,
            VerticalAlignment = VerticalAlignment.Center,
        };
        _entrada.PreviewKeyDown += AlTeclear;
        _marcaAgua = new TextBlock
        {
            Text = "Pregunta o describe un cambio…",
            Foreground = Paleta.TextoTenue,
            FontSize = 12.5,
            IsHitTestVisible = false,
            VerticalAlignment = VerticalAlignment.Center,
        };
        _entrada.TextChanged += (_, _) =>
            _marcaAgua.Visibility = string.IsNullOrEmpty(_entrada.Text) ? Visibility.Visible : Visibility.Collapsed;
        var capaEntrada = new Grid();
        capaEntrada.Children.Add(_marcaAgua);
        capaEntrada.Children.Add(_entrada);

        // Clip para adjuntar: el glifo de Windows, sin imágenes aparte.
        var adjuntar = new Button
        {
            Content = "",
            FontFamily = new FontFamily("Segoe MDL2 Assets"),
            FontSize = 14,
            Width = 28,
            Height = 28,
            Margin = new Thickness(6, 0, 0, 0),
            VerticalAlignment = VerticalAlignment.Bottom,
            Background = Brushes.Transparent,
            Foreground = Paleta.TextoTenue,
            BorderThickness = new Thickness(0),
            ToolTip = "Adjuntar imágenes o documentos. También puedes pegar una captura con Ctrl+V " +
                      "o arrastrar archivos al panel.",
        };
        BotonPlano.Aplicar(adjuntar);
        adjuntar.Click += (_, _) => ElegirArchivos();

        // Enviar: botón redondo azul con flecha; mientras trabaja, cuadrado de parar.
        _iconoEnviar = new TextBlock
        {
            Text = "",
            FontFamily = new FontFamily("Segoe MDL2 Assets"),
            FontSize = 13,
            Foreground = Brushes.White,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
        };
        _enviar = new Border
        {
            Width = 30,
            Height = 30,
            CornerRadius = new CornerRadius(15),
            Background = Paleta.Azul,
            Margin = new Thickness(6, 0, 0, 0),
            VerticalAlignment = VerticalAlignment.Bottom,
            Cursor = Cursors.Hand,
            ToolTip = "Enviar (Intro)",
            Child = _iconoEnviar,
        };
        _enviar.MouseLeftButtonUp += (_, _) =>
        {
            if (_ocupado)
            {
                _ = DetenerAsync();
            }
            else
            {
                _ = EnviarAsync();
            }
        };
        _enviar.MouseEnter += (_, _) => _enviar.Opacity = 0.85;
        _enviar.MouseLeave += (_, _) => _enviar.Opacity = 1;

        var filaEntrada = new Grid();
        filaEntrada.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        filaEntrada.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        filaEntrada.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        Grid.SetColumn(capaEntrada, 0);
        Grid.SetColumn(adjuntar, 1);
        Grid.SetColumn(_enviar, 2);
        filaEntrada.Children.Add(capaEntrada);
        filaEntrada.Children.Add(adjuntar);
        filaEntrada.Children.Add(_enviar);

        var cajaEntrada = new Border
        {
            Background = Paleta.FondoEntrada,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(Paleta.RedondeoBurbuja),
            Padding = new Thickness(12, 8, 8, 8),
            Margin = new Thickness(12, 6, 12, 4),
            Child = filaEntrada,
        };
        _entrada.GotKeyboardFocus += (_, _) => cajaEntrada.BorderBrush = Paleta.Azul;
        _entrada.LostKeyboardFocus += (_, _) => cajaEntrada.BorderBrush = Paleta.Borde;
        // Clic en cualquier parte de la caja lleva el foco al texto.
        cajaEntrada.MouseLeftButtonUp += (_, _) => _entrada.Focus();

        // Accesos rápidos encima de la caja.
        var rapidos = new WrapPanel { Margin = new Thickness(12, 8, 12, 0) };
        foreach (var (rotulo, peticion, detalle) in Rapidos)
        {
            if (rapidos.Children.Count >= 3)
            {
                break;
            }
            var chip = BotonChip(rotulo, detalle);
            var texto = peticion;
            chip.Click += (_, _) => _ = EnviarRapido(texto);
            rapidos.Children.Add(chip);
        }
        var mas = BotonChip("Más…", "Todas las acciones");
        mas.Click += (_, _) => MostrarPestana("Acciones");
        rapidos.Children.Add(mas);

        _avisoAdjunto = new TextBlock
        {
            Foreground = Paleta.Acento,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(14, 6, 14, 0),
            Visibility = Visibility.Collapsed,
        };
        _etiquetas.Visibility = Visibility.Collapsed;

        var pie = new StackPanel();
        pie.Children.Add(rapidos);
        pie.Children.Add(_etiquetas);
        pie.Children.Add(_avisoAdjunto);
        pie.Children.Add(cajaEntrada);
        pie.Children.Add(new TextBlock
        {
            Text = "Intro envía · Mayús+Intro salta de línea · Esc detiene · Ctrl+V pega una captura",
            Foreground = Paleta.TextoTenue,
            FontSize = 9.5,
            // El panel acoplado puede quedar muy estrecho (visto en Revit 2024):
            // sin esto la última indicación se cortaba.
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(14, 0, 14, 8),
        });

        var marcoPie = new Border
        {
            Background = Paleta.Fondo,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(0, 1, 0, 0),
            Child = pie,
        };
        Grid.SetRow(marcoPie, 3);
        raiz.Children.Add(marcoPie);

        Content = raiz;

        // Archivos arrastrados desde el Explorador a cualquier parte del panel.
        // En la fase previa, para que la caja de texto no se los quede como texto.
        AllowDrop = true;
        PreviewDragOver += (_, e) =>
        {
            if (e.Data.GetDataPresent(DataFormats.FileDrop))
            {
                e.Effects = DragDropEffects.Copy;
                e.Handled = true;
            }
        };
        PreviewDrop += (_, e) =>
        {
            try
            {
                if (e.Data.GetData(DataFormats.FileDrop) is string[] archivos)
                {
                    foreach (var archivo in archivos)
                    {
                        AgregarAdjunto(archivo);
                    }
                    e.Handled = true;
                }
            }
            catch (Exception ex)
            {
                Logger.Warn($"No se pudo adjuntar lo arrastrado: {ex.Message}");
            }
        };

        PintarConversacion();

        // Revit muestra solo los paneles nuevos la primera vez que arranca, y
        // restaura los que el usuario dejó abiertos: en ninguno de los dos casos
        // se pasa por el botón Chat. Sin esto la cabecera se quedaba en
        // "Comprobando el agente…" hasta que alguien pulsara Chat.
        // Se difiere al despachador y a baja prioridad: durante el arranque de
        // Revit estos eventos llegan sin contexto de sincronización, el await
        // continuaba en un hilo del pool y tocar la interfaz desde ahí lanzaba
        // una excepción que tumbaba Revit entero. Visto en Revit 2024.
        Loaded += (_, _) => ComprobarEnUi();
        IsVisibleChanged += (_, e) =>
        {
            if (e.NewValue is true)
            {
                ComprobarEnUi();
            }
        };
    }

    // ------------------------------------------------------------------
    // Cabecera, pestañas y contexto
    // ------------------------------------------------------------------

    private static Button BotonChip(string texto, string ayuda)
    {
        var chip = new Button
        {
            Content = texto,
            ToolTip = ayuda,
            Padding = new Thickness(10, 4, 10, 5),
            Margin = new Thickness(0, 0, 6, 6),
            Background = Paleta.Chip,
            Foreground = Paleta.Texto,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(1),
            FontSize = 11.5,
            Cursor = Cursors.Hand,
        };
        BotonPlano.Aplicar(chip, Paleta.RedondeoBurbuja);
        return chip;
    }

    private void MostrarPestana(string nombre)
    {
        // Sin desconstruir el par: net48 (Revit 2024) no trae KeyValuePair.Deconstruct.
        foreach (var par in _pestanas)
        {
            var (boton, subrayado, pagina) = par.Value;
            var activa = par.Key == nombre;
            boton.Foreground = activa ? Paleta.AzulTexto : Paleta.TextoTenue;
            subrayado.Visibility = activa ? Visibility.Visible : Visibility.Collapsed;
            pagina.Visibility = activa ? Visibility.Visible : Visibility.Collapsed;
        }
        if (nombre == "Historial")
        {
            PintarHistorial();
        }
        // Al construir el panel las pestañas se pintan antes que la caja de
        // escribir: sin el guardia, el panel entero se quedaba sin registrar.
        if (nombre == "Chat" && _entrada is not null)
        {
            _entrada.Focus();
        }
    }

    private void PintarContexto(IReadOnlyList<string> chips)
    {
        _contexto.Children.Clear();
        foreach (var chip in chips)
        {
            _contexto.Children.Add(new Border
            {
                Background = Paleta.Chip,
                CornerRadius = new CornerRadius(Paleta.RedondeoBurbuja),
                Padding = new Thickness(10, 4, 10, 5),
                Margin = new Thickness(0, 0, 6, 6),
                Child = new TextBlock { Text = chip, Foreground = Paleta.Texto, FontSize = 11.5 },
            });
        }
        _marcoContexto.Visibility = chips.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>La pestaña Acciones: cada acceso rápido con su explicación.</summary>
    private void PintarAcciones()
    {
        _acciones.Children.Clear();
        _acciones.Children.Add(new TextBlock
        {
            Text = "Atajos de lo que el asistente hace de una vez sobre el modelo abierto; cada acción " +
                   "se deshace con Ctrl+Z en Revit. No es una lista cerrada: en el chat puedes pedirle " +
                   "cualquier otra cosa con tus palabras.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11.5,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(2, 0, 2, 10),
        });
        foreach (var (rotulo, peticion, detalle) in Rapidos)
        {
            var pila = new StackPanel();
            pila.Children.Add(new TextBlock
            {
                Text = rotulo,
                Foreground = Paleta.Texto,
                FontSize = 12.5,
                FontWeight = FontWeights.SemiBold,
            });
            pila.Children.Add(new TextBlock
            {
                Text = detalle,
                Foreground = Paleta.TextoTenue,
                FontSize = 11.5,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 3, 0, 0),
            });
            var tarjeta = new Border
            {
                Background = Paleta.BurbujaAgente,
                BorderBrush = Paleta.Borde,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(Paleta.RedondeoBurbuja),
                Padding = new Thickness(12, 10, 12, 10),
                Margin = new Thickness(0, 0, 0, 8),
                Cursor = Cursors.Hand,
                Child = pila,
            };
            var texto = peticion;
            tarjeta.MouseLeftButtonUp += (_, _) => _ = EnviarRapido(texto);
            tarjeta.MouseEnter += (_, _) => tarjeta.BorderBrush = Paleta.Azul;
            tarjeta.MouseLeave += (_, _) => tarjeta.BorderBrush = Paleta.Borde;
            _acciones.Children.Add(tarjeta);
        }
    }

    /// <summary>La pestaña Historial: la conversación actual y las anteriores.</summary>
    private void PintarHistorial()
    {
        _historialLista.Children.Clear();
        var todas = new List<Historial> { _historial };
        todas.AddRange(Historial.Anteriores());
        foreach (var h in todas)
        {
            var actual = h.Sesion == _sesion;
            var pila = new StackPanel();
            pila.Children.Add(new TextBlock
            {
                Text = actual ? h.Titulo + "  · actual" : h.Titulo,
                Foreground = Paleta.Texto,
                FontSize = 12.5,
                TextWrapping = TextWrapping.Wrap,
            });
            pila.Children.Add(new TextBlock
            {
                Text = $"{h.Ultima.ToString("dd/MM HH:mm", CultureInfo.CurrentCulture)} · {h.Mensajes.Count} mensajes",
                Foreground = Paleta.TextoTenue,
                FontSize = 11,
                Margin = new Thickness(0, 3, 0, 0),
            });
            var tarjeta = new Border
            {
                Background = Paleta.BurbujaAgente,
                BorderBrush = actual ? Paleta.Azul : Paleta.Borde,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(Paleta.RedondeoBurbuja),
                Padding = new Thickness(12, 10, 12, 10),
                Margin = new Thickness(0, 0, 0, 8),
                Cursor = Cursors.Hand,
                Child = pila,
            };
            var esta = h;
            tarjeta.MouseLeftButtonUp += (_, _) => Retomar(esta);
            _historialLista.Children.Add(tarjeta);
        }
        if (todas.Count == 1 && _historial.Mensajes.Count == 0)
        {
            _historialLista.Children.Add(new TextBlock
            {
                Text = "Aquí quedarán las conversaciones anteriores.",
                Foreground = Paleta.TextoTenue,
                FontSize = 11.5,
            });
        }
    }

    private void Retomar(Historial h)
    {
        if (_ocupado || h.Sesion == _sesion)
        {
            MostrarPestana("Chat");
            return;
        }
        _historial.Archivar();
        Historial.QuitarDeAnteriores(h.Sesion);
        _historial = h;
        _sesion = h.Sesion;
        _historial.Guardar();
        PintarConversacion();
        MostrarPestana("Chat");
    }

    private void PintarConversacion()
    {
        _hilo.Children.Clear();
        if (_historial.Mensajes.Count == 0)
        {
            Bienvenida();
            return;
        }
        foreach (var m in _historial.Mensajes)
        {
            Escribir(m.Quien, m.Texto, hora: m.Hora, adjuntos: m.Adjuntos, animar: false);
        }
    }

    private void ComprobarEnUi()
    {
        try
        {
            Dispatcher.BeginInvoke(new Action(ComprobarAgente), DispatcherPriority.ApplicationIdle);
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo programar la comprobación del agente: {ex.Message}");
        }
    }

    /// <summary>
    ///   Escribe en la cabecera desde cualquier hilo. Un fallo al pintar no puede
    ///   escapar nunca: dentro de Revit, una excepción sin capturar en otro hilo
    ///   cierra el programa y el usuario pierde su trabajo.
    /// </summary>
    private void PintarEstado(string texto, Brush color)
    {
        void Pintar()
        {
            _estado.Text = texto;
            _estado.Foreground = color;
        }

        try
        {
            if (Dispatcher.CheckAccess())
            {
                Pintar();
            }
            else
            {
                Dispatcher.BeginInvoke(new Action(Pintar));
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo pintar el estado del agente: {ex.Message}");
        }
    }

    private void Bienvenida()
    {
        Escribir("Pascore",
            "Pídeme lo que necesites del modelo: acotar una planta, sacar cantidades, " +
            "montar un juego de planos o preparar un presupuesto.\n\n" +
            "Trabajo sobre el documento que tengas abierto. Puedes adjuntarme imágenes y " +
            "documentos con el clip, pegar una captura con Ctrl+V o arrastrarlos aquí.");
    }

    /// <summary>
    ///   Sondea el agente y refleja en la barra qué modelo hay puesto. Si no
    ///   contesta, intenta arrancarlo antes de darlo por perdido: es lo que
    ///   permite que el usuario solo tenga que pulsar Chat.
    /// </summary>
    public async void ComprobarAgente()
    {
        // async void no puede dejar escapar nada: se reenviaría a un hilo sin
        // manejador y cerraría Revit.
        try
        {
            var estado = await _agente.EstadoAsync().ConfigureAwait(true);

            if (estado is null && AgenteProceso.AsegurarEncendido() is not null)
            {
                await System.Threading.Tasks.Task.Delay(1500).ConfigureAwait(true);
                estado = await _agente.EstadoAsync().ConfigureAwait(true);
            }

            if (estado is null)
            {
                PintarEstado($"Agente no disponible en {_agente.Direccion}. Arráncalo para poder conversar.",
                    Paleta.Acento);
                return;
            }

            PintarEstado(estado.Resumen(), estado.ClavePuesta ? Paleta.TextoTenue : Paleta.Acento);
            _ = PintarCuentaAsync(estado.Proveedor);
        }
        catch (Exception ex)
        {
            Logger.Warn($"Comprobación del agente fallida: {ex.Message}");
            PintarEstado("No se pudo comprobar el agente.", Paleta.Acento);
        }
    }

    // ------------------------------------------------------------------
    // Cuenta
    // ------------------------------------------------------------------

    /// <summary>
    ///   Pinta en el chip de la cuenta quién está conectado. Como PintarEstado:
    ///   desde cualquier hilo y sin dejar escapar nada.
    /// </summary>
    private async System.Threading.Tasks.Task PintarCuentaAsync(string? proveedor)
    {
        try
        {
            var texto = "Cuenta  \u25BE";
            var ayuda = "Tu cuenta: iniciar o cerrar sesión, cambiar de cuenta";
            Brush color = Paleta.Texto;
            _proveedorActual = proveedor;
            if (proveedor is "claudecode" or "codexcli" or "agycli")
            {
                var s = await _agente.SesionCliAsync(proveedor).ConfigureAwait(false);
                var asistente = NombreAsistente(proveedor);
                ayuda = s.Resumen() + "\n\nPulsa para cambiar entre Claude, ChatGPT y Gemini, o para iniciar o cerrar sesión.";
                if (s.Conectado)
                {
                    texto = "\u25CF  " + asistente +
                            (string.IsNullOrWhiteSpace(s.Correo) ? "" : " \u00B7 " + CorreoCorto(s.Correo!)) + "  \u25BE";
                }
                else if (s.Instalado)
                {
                    texto = asistente + " \u00B7 Iniciar sesión  \u25BE";
                    color = Paleta.Acento;
                }
            }

            void Pintar()
            {
                _cuenta.Content = texto;
                _cuenta.ToolTip = ayuda;
                _cuenta.Foreground = color;
            }

            if (Dispatcher.CheckAccess())
            {
                Pintar();
            }
            else
            {
                _ = Dispatcher.BeginInvoke(new Action(Pintar));
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo pintar la cuenta: {ex.Message}");
        }
    }

    /// <summary>Como llama la gente a cada asistente.</summary>
    private static string NombreAsistente(string? proveedor) => proveedor switch
    {
        "codexcli" => "ChatGPT",
        "agycli" => "Gemini",
        _ => "Claude",
    };

    private bool _vigilandoSesion;

    /// <summary>
    ///   Tras abrir un inicio de sesión mira cada 3 s si ya se entró, y entonces
    ///   pone el chip en verde y dice «Listo». Sin esto el chip seguía en «Iniciar
    ///   sesión» después de entrar y el usuario, creyendo que no había entrado,
    ///   pulsaba «Cambiar de cuenta» (pasó el 2026-09-15 y perdió la sesión).
    /// </summary>
    private async System.Threading.Tasks.Task VigilarInicioSesionAsync()
    {
        if (_vigilandoSesion)
        {
            return;
        }
        _vigilandoSesion = true;
        try
        {
            var prov = _proveedorActual ?? "claudecode";
            // Cambiando de cuenta la anterior puede seguir conectada: vale cuando
            // cambia el correo o cuando se pasa de «sin sesión» a «conectado».
            var antes = await _agente.SesionCliAsync(prov).ConfigureAwait(true);
            for (int i = 0; i < 100; i++)
            {
                await System.Threading.Tasks.Task.Delay(3000).ConfigureAwait(true);
                var s = await _agente.SesionCliAsync(prov).ConfigureAwait(true);
                if (s.Conectado && (!antes.Conectado || s.Correo != antes.Correo))
                {
                    await PintarCuentaAsync(prov).ConfigureAwait(true);
                    Escribir("Pascore", "Listo: " + s.Resumen() + " Ya puedes pedirme lo que necesites.");
                    return;
                }
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"Vigilancia del inicio de sesión fallida: {ex.Message}");
        }
        finally
        {
            _vigilandoSesion = false;
        }
    }

    private static string CorreoCorto(string correo)
    {
        var i = correo.IndexOf('@');
        var nombre = i > 0 ? correo.Substring(0, i) : correo;
        return nombre.Length > 18 ? nombre.Substring(0, 17) + "\u2026" : nombre;
    }

    private void AbrirMenuCuenta()
    {
        try
        {
            var menu = MenuPlano.Crear();
            // Cambiar de asistente es una opción, no una orden: la conversación sigue
            // y el agente le pasa al nuevo lo que se habló.
            foreach (var (id, nombre) in new[] { ("claudecode", "Claude"), ("codexcli", "ChatGPT"), ("agycli", "Gemini") })
            {
                var marca = id == _proveedorActual ? "\u2713  " : "      ";
                var frase = "usar " + nombre;
                menu.Items.Add(MenuPlano.Opcion(marca + "Trabajar con " + nombre, () => _ = AccionCuentaAsync(frase)));
            }
            menu.Items.Add(MenuPlano.Opcion("¿Con qué cuenta estoy?", () => _ = AccionCuentaAsync("¿con qué cuenta estoy?")));
            menu.Items.Add(MenuPlano.Opcion("Iniciar sesión", () => _ = AccionCuentaAsync("iniciar sesión")));
            menu.Items.Add(MenuPlano.Opcion("Cambiar de cuenta", () => _ = AccionCuentaAsync("cambiar de cuenta")));
            menu.Items.Add(MenuPlano.Opcion("Cerrar sesión", () =>
            {
                var r = System.Windows.MessageBox.Show(
                    "¿Cerrar la sesión de tu cuenta en este equipo?\n\n" +
                    "Para volver a entrar basta con escribir «iniciar sesión» en el chat.",
                    "Pascore", MessageBoxButton.YesNo, MessageBoxImage.Question, MessageBoxResult.No);
                if (r == MessageBoxResult.Yes)
                {
                    _ = AccionCuentaAsync("cerrar sesión");
                }
            }));
            menu.Items.Add(MenuPlano.Opcion("Configuración del modelo\u2026", AbrirConfiguracion));
            menu.PlacementTarget = _cuenta;
            menu.Placement = System.Windows.Controls.Primitives.PlacementMode.Bottom;
            menu.IsOpen = true;
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo abrir el menú de la cuenta: {ex.Message}");
        }
    }

    /// <summary>Las opciones de la cuenta van por el chat con la frase de siempre.</summary>
    private async System.Threading.Tasks.Task AccionCuentaAsync(string frase)
    {
        try
        {
            if (_ocupado)
            {
                PintarEstado("Espera a que termine la tarea en curso o pulsa Detener.", Paleta.Acento);
                return;
            }
            await EnviarRapido(frase).ConfigureAwait(true);
            ComprobarAgente();
        }
        catch (Exception ex)
        {
            Logger.Warn($"Acción de la cuenta fallida: {ex.Message}");
        }
    }

    private void AbrirConfiguracion()
    {
        try
        {
            var ventana = new VentanaConfiguracion(_agente);
            var revit = System.Diagnostics.Process.GetCurrentProcess().MainWindowHandle;
            if (revit != IntPtr.Zero)
            {
                new System.Windows.Interop.WindowInteropHelper(ventana).Owner = revit;
            }
            ventana.Guardado += ComprobarAgente;
            ventana.ShowDialog();
            ComprobarAgente();
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo abrir la configuración: {ex.Message}");
        }
    }

    // ------------------------------------------------------------------
    // Enviar
    // ------------------------------------------------------------------

    private void AlTeclear(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Escape && _ocupado)
        {
            e.Handled = true;
            _ = DetenerAsync();
            return;
        }
        // Ctrl+V con una captura o con archivos copiados: se adjuntan. Con
        // texto, se pega el texto como siempre.
        if (e.Key == Key.V && (Keyboard.Modifiers & ModifierKeys.Control) == ModifierKeys.Control)
        {
            if (PegarAdjunto())
            {
                e.Handled = true;
            }
            return;
        }
        if (e.Key != Key.Return && e.Key != Key.Enter)
        {
            return;
        }
        // Mayús+Intro parte la línea; Intro a secas envía, que es lo que espera
        // cualquiera que haya usado un chat.
        if ((Keyboard.Modifiers & ModifierKeys.Shift) == ModifierKeys.Shift)
        {
            return;
        }
        e.Handled = true;
        _ = EnviarAsync();
    }

    private System.Threading.Tasks.Task EnviarRapido(string peticion)
    {
        if (_ocupado)
        {
            return System.Threading.Tasks.Task.CompletedTask;
        }
        MostrarPestana("Chat");
        _entrada.Text = peticion;
        return EnviarAsync();
    }

    private void PonerOcupado(bool ocupado)
    {
        _ocupado = ocupado;
        _iconoEnviar.Text = ocupado ? "" : "";
        _enviar.Background = ocupado ? Paleta.Chip : Paleta.Azul;
        _enviar.ToolTip = ocupado ? "Detener (Esc)" : "Enviar (Intro)";
    }

    private async System.Threading.Tasks.Task EnviarAsync()
    {
        if (_ocupado)
        {
            return;
        }
        var texto = _entrada.Text?.Trim() ?? "";
        var adjuntos = _adjuntos.ToArray();
        if (texto.Length == 0 && adjuntos.Length == 0)
        {
            return;
        }

        PonerOcupado(true);
        _entrada.Clear();
        _adjuntos.Clear();
        PintarAdjuntos();
        AvisarAdjunto(null);
        var enviado = DateTime.Now;
        if (!texto.StartsWith("/", StringComparison.Ordinal))
        {
            _ultimaPeticion = texto;
            _ultimosAdjuntos = adjuntos;
        }
        var burbujaUsuario = Escribir("Tú", texto, hora: enviado, adjuntos: adjuntos);

        // Un presupuesto o un juego de planos tarda minutos: aro girando, el paso
        // en curso con su reloj y los pasos ya hechos, como en los chats de
        // escritorio, para que se vea que el trabajo avanza y en qué.
        var indicador = new IndicadorTrabajo();
        var pensando = Burbuja("Pascore", DateTime.Now, false, indicador, null, indicador);
        var sesion = _sesion;

        using var parar = new System.Threading.CancellationTokenSource();
        var vigilancia = VigilarAsync(sesion, indicador, parar.Token);

        try
        {
            var r = await PreguntarConArranqueAsync(texto, adjuntos, sesion, indicador).ConfigureAwait(true);
            parar.Cancel();
            indicador.Parar();
            _hilo.Children.Remove(pensando);

            // Un código de acceso no se deja a la vista en la conversación.
            if (r.Ocultar && burbujaUsuario.Tag is RichTextBox cuerpoUsuario)
            {
                PonerTexto(cuerpoUsuario, CodigoOculto);
            }

            if (!string.IsNullOrWhiteSpace(r.Error))
            {
                Escribir("Pascore", r.Error!, aviso: true);
            }
            else
            {
                var cuerpo = string.IsNullOrWhiteSpace(r.Respuesta) ? "(sin respuesta)" : r.Respuesta!;
                if (r.Acciones is { Length: > 0 })
                {
                    cuerpo += "\n\nHecho en el modelo:\n· " + string.Join("\n· ", r.Acciones);
                }
                Escribir("Pascore", cuerpo);
                Recordar(texto, adjuntos, enviado, cuerpo, r.Ocultar);
                if (cuerpo.Contains("Abrí tu navegador"))
                {
                    _ = VigilarInicioSesionAsync();
                }
            }
        }
        catch (Exception ex)
        {
            parar.Cancel();
            indicador.Parar();
            _hilo.Children.Remove(pensando);
            Escribir("Pascore",
                "No pude hablar con el asistente. Lo estoy arrancando de nuevo; vuelve a " +
                "enviar el mensaje en unos segundos.",
                aviso: true);
            Logger.Warn($"Fallo al hablar con el agente: {ex.Message}");
            // Lo escrito y lo adjuntado vuelven a la caja: reenviar es pulsar Intro,
            // no volver a teclear ni a buscar los archivos.
            if (string.IsNullOrEmpty(_entrada.Text))
            {
                _entrada.Text = texto;
                _entrada.CaretIndex = texto.Length;
            }
            foreach (var a in adjuntos)
            {
                if (!_adjuntos.Contains(a))
                {
                    _adjuntos.Add(a);
                }
            }
            PintarAdjuntos();
            ComprobarAgente();
        }
        finally
        {
            try
            {
                await vigilancia.ConfigureAwait(true);
            }
            catch (Exception)
            {
                // La vigilancia solo pinta; que falle no afecta a la respuesta.
            }
            PonerOcupado(false);
            _entrada.Focus();
        }
    }

    /// <summary>
    ///   Pregunta al agente. Si no estaba en marcha —conexión rechazada: el
    ///   mensaje ni siquiera llegó—, lo arranca y lo reenvía una vez, sin que el
    ///   usuario tenga que repetirlo. Si se cae a mitad de una tarea no se
    ///   reenvía nada: podría repetir cambios que ya hizo en el modelo.
    /// </summary>
    private async System.Threading.Tasks.Task<RespuestaAgente> PreguntarConArranqueAsync(
        string texto, string[] adjuntos, string sesion, IndicadorTrabajo indicador)
    {
        try
        {
            return await _agente.PreguntarAsync(texto, sesion, adjuntos).ConfigureAwait(true);
        }
        catch (Exception ex) when (ConexionRechazada(ex))
        {
            Logger.Info("El agente no estaba en marcha: se arranca y se reenvía el mensaje.");
            indicador.Actualizar("Arrancando el asistente", null, false);
            AgenteProceso.AsegurarEncendido();
            for (var i = 0; i < 20; i++)
            {
                await System.Threading.Tasks.Task.Delay(1000).ConfigureAwait(true);
                if (await _agente.EstadoAsync().ConfigureAwait(true) is not null)
                {
                    return await _agente.PreguntarAsync(texto, sesion, adjuntos).ConfigureAwait(true);
                }
            }
            throw;
        }
    }

    private static bool ConexionRechazada(Exception ex)
    {
        // net48 lo envuelve en WebException y net8 no: se recorre la cadena entera.
        for (Exception? e = ex; e is not null; e = e.InnerException)
        {
            if (e is System.Net.Sockets.SocketException s &&
                s.SocketErrorCode == System.Net.Sockets.SocketError.ConnectionRefused)
            {
                return true;
            }
        }
        return false;
    }

    private async System.Threading.Tasks.Task VigilarAsync(string sesion, IndicadorTrabajo indicador,
        System.Threading.CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try
            {
                await System.Threading.Tasks.Task.Delay(1500, ct).ConfigureAwait(true);
            }
            catch (System.Threading.Tasks.TaskCanceledException)
            {
                return;
            }
            var p = await _agente.ProgresoAsync(sesion).ConfigureAwait(true);
            if (ct.IsCancellationRequested || !p.Activo)
            {
                continue;
            }
            var paso = string.IsNullOrWhiteSpace(p.Paso) ? "Pensando" : p.Paso!;
            // Con un comando activo (Alinear, Mover…) o un diálogo abierto, Revit
            // no atiende al asistente y la consulta se queda en cola sin avisar:
            // visto con Alinear, un minuto largo en «Consultando el modelo».
            var pista = paso.IndexOf("modelo", StringComparison.OrdinalIgnoreCase) >= 0 && p.Segundos >= 30;
            // Solo se baja al final si el usuario ya estaba ahí: si subió a leer
            // algo, el sondeo no puede arrancarlo de donde está cada segundo y medio.
            var alFinal = _scroll.VerticalOffset >= _scroll.ScrollableHeight - 48;
            indicador.Actualizar(paso, p.Texto, pista);
            if (alFinal)
            {
                _scroll.ScrollToEnd();
            }
        }
    }

    /// <summary>
    ///   Guarda el intercambio para reabrir la conversación tras reiniciar Revit.
    ///   Las órdenes (/login, /estado…) y el código de acceso no se guardan: son
    ///   de un momento, y el código no debe tocar el disco.
    /// </summary>
    private void Recordar(string pregunta, string[] adjuntos, DateTime enviada, string respuesta, bool ocultar)
    {
        if (ocultar || pregunta.StartsWith("/", StringComparison.Ordinal))
        {
            return;
        }
        // Cada mensaje con su hora: en un presupuesto de cinco minutos, la
        // pregunta y la respuesta no son del mismo minuto.
        _historial.Anotar("Tú", pregunta, enviada, adjuntos);
        _historial.Anotar("Pascore", respuesta, DateTime.Now);
        _historial.Guardar();
    }

    private async System.Threading.Tasks.Task DetenerAsync()
    {
        try
        {
            _enviar.Opacity = 0.5;
            await _agente.DetenerAsync(_sesion).ConfigureAwait(true);
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo detener la tarea: {ex.Message}");
        }
        finally
        {
            _enviar.Opacity = 1;
        }
    }

    private async System.Threading.Tasks.Task NuevaConversacionAsync()
    {
        if (_ocupado)
        {
            return;
        }
        var anterior = _sesion;
        // La conversación que se deja pasa a Historial; el agente sigue
        // recordándola por si se retoma.
        _historial.Archivar();
        _historial = Historial.Nuevo();
        _sesion = _historial.Sesion;
        _historial.Guardar();
        PintarConversacion();
        MostrarPestana("Chat");
        await System.Threading.Tasks.Task.CompletedTask;
        _ = anterior;
    }

    // ------------------------------------------------------------------
    // Adjuntos
    // ------------------------------------------------------------------

    private static bool EsImagen(string ruta) =>
        Array.IndexOf(ExtensionesImagen, System.IO.Path.GetExtension(ruta).ToLowerInvariant()) >= 0;

    private void ElegirArchivos()
    {
        try
        {
            var dialogo = new Microsoft.Win32.OpenFileDialog
            {
                Title = "Adjuntar al chat",
                Multiselect = true,
                Filter = "Imágenes y documentos|*.png;*.jpg;*.jpeg;*.gif;*.webp;*.pdf;*.xlsx;*.xls;*.csv;*.docx;*.txt;*.md" +
                         "|Todos los archivos|*.*",
            };
            var ventana = System.Windows.Window.GetWindow(this);
            var elegido = ventana is null ? dialogo.ShowDialog() : dialogo.ShowDialog(ventana);
            if (elegido == true)
            {
                foreach (var archivo in dialogo.FileNames)
                {
                    AgregarAdjunto(archivo);
                }
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo abrir el selector de archivos: {ex.Message}");
        }
    }

    /// <summary>Añade un archivo a los adjuntos del próximo mensaje, si se puede.</summary>
    private void AgregarAdjunto(string ruta)
    {
        try
        {
            var nombre = System.IO.Path.GetFileName(ruta);
            var extension = System.IO.Path.GetExtension(ruta).ToLowerInvariant();
            string? problema = null;
            if (Array.IndexOf(Extensiones, extension) < 0)
            {
                problema = "ese tipo no se puede adjuntar (imágenes, PDF, Excel, Word, CSV o texto)";
            }
            else if (!System.IO.File.Exists(ruta))
            {
                problema = "no encuentro el archivo";
            }
            else if (new System.IO.FileInfo(ruta).Length > TamanoMaximo)
            {
                problema = "pasa de 25 MB";
            }
            else if (_adjuntos.Count >= MaxAdjuntos && !_adjuntos.Contains(ruta))
            {
                problema = $"como mucho {MaxAdjuntos} adjuntos por mensaje";
            }
            if (problema is not null)
            {
                AvisarAdjunto($"No adjunté {nombre}: {problema}.");
                return;
            }
            if (!_adjuntos.Contains(ruta))
            {
                _adjuntos.Add(ruta);
            }
            AvisarAdjunto(null);
            PintarAdjuntos();
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo adjuntar {ruta}: {ex.Message}");
        }
    }

    /// <summary>
    ///   Ctrl+V: archivos copiados en el Explorador o una captura (Win+Mayús+S).
    ///   Si hay texto se deja pegar como texto, aunque venga con imagen (al copiar
    ///   celdas de Excel llegan las dos cosas). Devuelve true si adjuntó algo.
    /// </summary>
    private bool PegarAdjunto()
    {
        try
        {
            if (System.Windows.Clipboard.ContainsFileDropList())
            {
                foreach (var archivo in System.Windows.Clipboard.GetFileDropList())
                {
                    if (!string.IsNullOrEmpty(archivo))
                    {
                        AgregarAdjunto(archivo!);
                    }
                }
                return true;
            }
            if (System.Windows.Clipboard.ContainsText() || !System.Windows.Clipboard.ContainsImage())
            {
                return false;
            }
            var imagen = System.Windows.Clipboard.GetImage();
            if (imagen is null)
            {
                return false;
            }
            // Sin canal alfa: las capturas llegan a veces con un alfa roto y la
            // imagen guardada sale negra o transparente.
            var opaca = new FormatConvertedBitmap(imagen, PixelFormats.Bgr24, null, 0);
            var ruta = System.IO.Path.Combine(CarpetaAdjuntos(), $"captura-{DateTime.Now:yyyyMMdd-HHmmss-fff}.png");
            var png = new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(opaca));
            using (var archivo = System.IO.File.Create(ruta))
            {
                png.Save(archivo);
            }
            AgregarAdjunto(ruta);
            return true;
        }
        catch (Exception ex)
        {
            // El portapapeles puede estar tomado por otro programa un instante.
            Logger.Warn($"No se pudo pegar del portapapeles: {ex.Message}");
            return false;
        }
    }

    private static bool _adjuntosLimpios;

    /// <summary>Donde se guardan las capturas pegadas; las de más de 14 días se borran.</summary>
    private static string CarpetaAdjuntos()
    {
        var carpeta = System.IO.Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Pascore", "adjuntos");
        System.IO.Directory.CreateDirectory(carpeta);
        if (!_adjuntosLimpios)
        {
            _adjuntosLimpios = true;
            foreach (var archivo in System.IO.Directory.GetFiles(carpeta))
            {
                try
                {
                    if (DateTime.Now - System.IO.File.GetLastWriteTime(archivo) > TimeSpan.FromDays(14))
                    {
                        System.IO.File.Delete(archivo);
                    }
                }
                catch (Exception)
                {
                    // Uno abierto en otro programa se queda para la próxima.
                }
            }
        }
        return carpeta;
    }

    private void AvisarAdjunto(string? texto)
    {
        _avisoAdjunto.Text = texto ?? "";
        _avisoAdjunto.Visibility = string.IsNullOrEmpty(texto) ? Visibility.Collapsed : Visibility.Visible;
    }

    /// <summary>Las etiquetas de los adjuntos preparados, con su × para quitarlos.</summary>
    private void PintarAdjuntos()
    {
        _etiquetas.Children.Clear();
        foreach (var ruta in _adjuntos)
        {
            var contenido = new StackPanel { Orientation = System.Windows.Controls.Orientation.Horizontal };
            if (EsImagen(ruta) && Miniatura(ruta, 48) is { } mini)
            {
                mini.Height = 20;
                mini.Margin = new Thickness(0, 0, 5, 0);
                contenido.Children.Add(mini);
            }
            var nombre = System.IO.Path.GetFileName(ruta);
            contenido.Children.Add(new TextBlock
            {
                Text = nombre.Length > 28 ? nombre.Substring(0, 25) + "…" : nombre,
                Foreground = Paleta.Texto,
                FontSize = 11,
                VerticalAlignment = VerticalAlignment.Center,
                ToolTip = ruta,
            });
            var quitar = new Button
            {
                Content = "×",
                Padding = new Thickness(5, 0, 5, 1),
                Margin = new Thickness(4, 0, 0, 0),
                Background = Paleta.Chip,
                Foreground = Paleta.TextoTenue,
                BorderThickness = new Thickness(0),
                FontSize = 12,
                ToolTip = "Quitar",
            };
            BotonPlano.Aplicar(quitar);
            var esta = ruta;
            quitar.Click += (_, _) =>
            {
                _adjuntos.Remove(esta);
                PintarAdjuntos();
            };
            contenido.Children.Add(quitar);
            _etiquetas.Children.Add(new Border
            {
                Background = Paleta.Chip,
                BorderBrush = Paleta.Borde,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(Paleta.RedondeoBurbuja),
                Padding = new Thickness(8, 2, 2, 2),
                Margin = new Thickness(0, 0, 6, 4),
                Child = contenido,
            });
        }
        _etiquetas.Visibility = _adjuntos.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>
    ///   Miniatura leída a memoria: con el archivo abierto, una captura no se
    ///   podría borrar ni sobrescribir mientras el panel la enseña.
    /// </summary>
    private static Image? Miniatura(string ruta, int ancho)
    {
        try
        {
            var bmp = new BitmapImage();
            using (var archivo = System.IO.File.OpenRead(ruta))
            {
                bmp.BeginInit();
                bmp.StreamSource = archivo;
                bmp.DecodePixelWidth = ancho;
                bmp.CacheOption = BitmapCacheOption.OnLoad;
                bmp.EndInit();
            }
            bmp.Freeze();
            return new Image { Source = bmp, Stretch = Stretch.Uniform };
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo leer la imagen {ruta}: {ex.Message}");
            return null;
        }
    }

    /// <summary>Un adjunto dentro del mensaje: la imagen en pequeño, o el nombre con enlace.</summary>
    private UIElement VistaAdjunto(string ruta)
    {
        var nombre = System.IO.Path.GetFileName(ruta);
        if (!System.IO.File.Exists(ruta))
        {
            return new TextBlock
            {
                Text = nombre + " (ya no está)",
                Foreground = Paleta.TextoTenue,
                FontSize = 11,
                Margin = new Thickness(0, 0, 10, 4),
            };
        }
        if (EsImagen(ruta) && Miniatura(ruta, 400) is { } imagen)
        {
            imagen.MaxWidth = 220;
            imagen.MaxHeight = 140;
            imagen.Cursor = Cursors.Hand;
            imagen.ToolTip = nombre + " · clic para abrirla";
            imagen.MouseLeftButtonUp += (_, _) => Abrir(ruta);
            return new Border
            {
                CornerRadius = new CornerRadius(Paleta.Redondeo),
                ClipToBounds = true,
                Margin = new Thickness(0, 0, 6, 6),
                HorizontalAlignment = HorizontalAlignment.Left,
                Child = imagen,
            };
        }
        var enlace = new Doc.Hyperlink(new Doc.Run("Adjunto: " + nombre))
        {
            Foreground = Paleta.Acento,
            ToolTip = ruta,
            Cursor = Cursors.Hand,
        };
        enlace.Click += (_, _) => Abrir(ruta);
        var linea = new TextBlock { FontSize = 11, Margin = new Thickness(0, 0, 10, 4) };
        linea.Inlines.Add(enlace);
        return linea;
    }

    // ------------------------------------------------------------------
    // Mensajes
    // ------------------------------------------------------------------

    /// <summary>
    ///   Rutas de archivo que se abren con un clic. El agente entrega presupuestos,
    ///   láminas e imágenes en disco: copiar la ruta a mano para abrirlos sería
    ///   justo la fricción que el panel existe para quitar.
    /// </summary>
    private static readonly System.Text.RegularExpressions.Regex Ruta = new(
        @"https?://[^\s""<>]+|[A-Za-z]:\\[^\r\n""<>|*?]*?\.(?:pdf|xlsx|xls|csv|png|jpg|jpeg|html|md|docx|rvt|dwg|mp4)\b",
        System.Text.RegularExpressions.RegexOptions.IgnoreCase);

    private static void ConEnlaces(Doc.InlineCollection destino, string texto)
    {
        int desde = 0;
        foreach (System.Text.RegularExpressions.Match m in Ruta.Matches(texto))
        {
            if (m.Index > desde)
            {
                AgregarTexto(destino, texto.Substring(desde, m.Index - desde));
            }
            var ruta = m.Value;
            var esWeb = ruta.StartsWith("http", StringComparison.OrdinalIgnoreCase);
            var visible = esWeb && ruta.Length > 60 ? "Abrir la página de inicio de sesión" : ruta;
            var enlace = new Doc.Hyperlink(new Doc.Run(visible))
            {
                Foreground = Paleta.Acento,
                ToolTip = "Abrir",
                Cursor = Cursors.Hand,
            };
            enlace.Click += (_, _) => Abrir(ruta);
            destino.Add(enlace);
            desde = m.Index + m.Length;
        }
        if (desde < texto.Length)
        {
            AgregarTexto(destino, texto.Substring(desde));
        }
    }

    /// <summary>En un documento el salto de línea va como elemento propio, no dentro del texto.</summary>
    private static void AgregarTexto(Doc.InlineCollection destino, string texto)
    {
        var lineas = texto.Replace("\r\n", "\n").Split('\n');
        for (var i = 0; i < lineas.Length; i++)
        {
            if (i > 0)
            {
                destino.Add(new Doc.LineBreak());
            }
            if (lineas[i].Length > 0)
            {
                destino.Add(new Doc.Run(lineas[i]));
            }
        }
    }

    private static void Abrir(string ruta)
    {
        try
        {
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(ruta) { UseShellExecute = true });
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo abrir {ruta}: {ex.Message}");
        }
    }

    /// <summary>
    ///   Clic derecho › Copiar (lo seleccionado, o el mensaje entero si no hay
    ///   selección) y Copiar todo. Ctrl+C también copia lo seleccionado.
    /// </summary>
    private static ContextMenu MenuCopiar(RichTextBox cuerpo)
    {
        var menu = MenuPlano.Crear();
        menu.Items.Add(MenuPlano.Opcion("Copiar", () =>
            AlPortapapeles(cuerpo.Selection.IsEmpty ? cuerpo.Tag as string : cuerpo.Selection.Text)));
        menu.Items.Add(MenuPlano.Opcion("Copiar todo", () => AlPortapapeles(cuerpo.Tag as string)));
        return menu;
    }

    private static void AlPortapapeles(string? texto)
    {
        try
        {
            System.Windows.Clipboard.SetText(texto ?? "");
        }
        catch (Exception ex)
        {
            // El portapapeles puede estar tomado por otro programa un instante.
            Logger.Warn($"No se pudo copiar: {ex.Message}");
        }
    }

    /// <summary>
    ///   El texto de un mensaje, seleccionable con el ratón: un TextBlock no deja
    ///   seleccionar, y copiar solo una cifra o una ruta obligaba a copiar el
    ///   mensaje entero. Solo lectura, sin marco y con los enlaces vivos.
    /// </summary>
    private RichTextBox CrearCuerpo(string texto, bool aviso, bool usuario)
    {
        var color = aviso ? Paleta.Acento : usuario && Paleta.Oscuro ? Brushes.White : Paleta.Texto;
        var cuerpo = new RichTextBox
        {
            IsReadOnly = true,
            IsDocumentEnabled = true,
            BorderThickness = new Thickness(0),
            Background = Brushes.Transparent,
            Foreground = color,
            Padding = new Thickness(0),
            Margin = new Thickness(-2, 0, 0, 0),
            FontFamily = Paleta.Tipografia,
            FontSize = 12.5,
            VerticalScrollBarVisibility = ScrollBarVisibility.Disabled,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            SelectionBrush = Paleta.Acento,
            FocusVisualStyle = null,
        };
        cuerpo.Document.PagePadding = new Thickness(0);
        cuerpo.Document.FontFamily = Paleta.Tipografia;
        cuerpo.Document.FontSize = 12.5;
        cuerpo.Document.LineHeight = 18;
        cuerpo.Document.Foreground = color;
        // La caja de texto se queda la rueda aunque no tenga nada que desplazar:
        // se le pasa a la conversación para que siga bajando con el ratón encima.
        cuerpo.PreviewMouseWheel += (_, e) =>
        {
            e.Handled = true;
            _scroll.ScrollToVerticalOffset(_scroll.VerticalOffset - e.Delta / 3.0);
        };
        cuerpo.ContextMenu = MenuCopiar(cuerpo);
        PonerTexto(cuerpo, texto);
        return cuerpo;
    }

    /// <summary>Reescribe un mensaje; en el Tag queda el texto limpio para copiarlo.</summary>
    private static void PonerTexto(RichTextBox cuerpo, string texto)
    {
        var parrafo = new Doc.Paragraph { Margin = new Thickness(0) };
        ConEnlaces(parrafo.Inlines, texto);
        cuerpo.Document.Blocks.Clear();
        cuerpo.Document.Blocks.Add(parrafo);
        cuerpo.Tag = texto;
    }

    private Border Escribir(string quien, string texto, bool aviso = false, DateTime? hora = null,
        IReadOnlyList<string>? adjuntos = null, bool animar = true)
    {
        var usuario = quien == "Tú";
        var cuerpo = CrearCuerpo(texto, aviso, usuario);
        var contenido = new StackPanel();
        // Un mensaje con solo adjuntos no lleva un párrafo vacío.
        if (texto.Length > 0 || adjuntos is not { Count: > 0 })
        {
            contenido.Children.Add(cuerpo);
        }
        if (adjuntos is { Count: > 0 })
        {
            var galeria = new WrapPanel { Margin = new Thickness(0, 5, 0, 0) };
            foreach (var ruta in adjuntos)
            {
                galeria.Children.Add(VistaAdjunto(ruta));
            }
            contenido.Children.Add(galeria);
        }
        // El cuerpo va en el Tag para poder reescribirlo (código de acceso) y copiarlo.
        var burbuja = Burbuja(quien, hora ?? DateTime.Now, aviso, contenido, MenuCopiar(cuerpo), cuerpo, animar);
        if (!usuario && !aviso && texto.Length > 0)
        {
            AgregarBarra(burbuja, texto);
        }
        return burbuja;
    }

    // ------------------------------------------------------------------
    // Barra de iconos bajo cada respuesta: copiar, regenerar, guardar, valorar
    // ------------------------------------------------------------------

    private string? _ultimaPeticion;
    private string[] _ultimosAdjuntos = Array.Empty<string>();

    private static Button Icono(string glifo, string ayuda)
    {
        var b = new Button
        {
            Content = glifo,
            FontFamily = new FontFamily("Segoe MDL2 Assets"),
            FontSize = 12,
            Width = 26,
            Height = 24,
            Margin = new Thickness(0, 0, 2, 0),
            Background = Brushes.Transparent,
            Foreground = Paleta.TextoTenue,
            BorderThickness = new Thickness(0),
            ToolTip = ayuda,
        };
        BotonPlano.Aplicar(b);
        return b;
    }

    /// <summary>
    ///   Los iconos van debajo de la burbuja y solo se ven con el ratón encima,
    ///   como en los chats de escritorio: la conversación queda limpia y cada
    ///   respuesta tiene sus acciones a mano.
    /// </summary>
    private void AgregarBarra(Border burbuja, string texto)
    {
        if (burbuja.Child is not StackPanel pila)
        {
            return;
        }
        var barra = new StackPanel
        {
            Orientation = System.Windows.Controls.Orientation.Horizontal,
            Margin = new Thickness(2, 0, 0, 0),
            Opacity = 0.0,
        };

        var copiar = Icono("", "Copiar la respuesta");
        copiar.Click += (_, _) =>
        {
            AlPortapapeles(texto);
            Confirmar(copiar, "");
        };

        var regenerar = Icono("", "Volver a pedir esta respuesta");
        regenerar.Click += (_, _) => _ = RegenerarAsync();

        var guardar = Icono("", "Guardar la respuesta como archivo de texto");
        guardar.Click += (_, _) => GuardarRespuesta(texto);

        var bien = Icono("", "Buena respuesta");
        var mal = Icono("", "Mala respuesta");
        bien.Click += (_, _) =>
        {
            Valorar(texto, true);
            bien.Foreground = Paleta.AzulTexto;
            mal.Foreground = Paleta.TextoTenue;
        };
        mal.Click += (_, _) =>
        {
            Valorar(texto, false);
            mal.Foreground = Paleta.Acento;
            bien.Foreground = Paleta.TextoTenue;
        };

        barra.Children.Add(copiar);
        barra.Children.Add(regenerar);
        barra.Children.Add(guardar);
        barra.Children.Add(bien);
        barra.Children.Add(mal);
        // La hora ya está al final de la pila: la barra va entre la caja y la hora.
        pila.Children.Insert(1, barra);

        burbuja.MouseEnter += (_, _) => barra.Opacity = 1;
        burbuja.MouseLeave += (_, _) => barra.Opacity = 0;
    }

    /// <summary>Cambia el icono un momento (la marca de «hecho») y lo devuelve.</summary>
    private static void Confirmar(Button boton, string glifo)
    {
        var original = boton.Content;
        boton.Content = glifo;
        boton.Foreground = Paleta.AzulTexto;
        var t = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1.4) };
        t.Tick += (_, _) =>
        {
            t.Stop();
            boton.Content = original;
            boton.Foreground = Paleta.TextoTenue;
        };
        t.Start();
    }

    private System.Threading.Tasks.Task RegenerarAsync()
    {
        if (_ocupado || string.IsNullOrWhiteSpace(_ultimaPeticion))
        {
            return System.Threading.Tasks.Task.CompletedTask;
        }
        _entrada.Text = "Vuelve a hacer lo último que te pedí, mejorando la respuesta: " + _ultimaPeticion;
        return EnviarAsync();
    }

    private void GuardarRespuesta(string texto)
    {
        try
        {
            var dialogo = new Microsoft.Win32.SaveFileDialog
            {
                Title = "Guardar respuesta",
                Filter = "Texto|*.txt|Markdown|*.md",
                FileName = $"Pascore {DateTime.Now:yyyy-MM-dd HHmm}.txt",
            };
            if (dialogo.ShowDialog() == true)
            {
                System.IO.File.WriteAllText(dialogo.FileName, texto, System.Text.Encoding.UTF8);
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo guardar la respuesta: {ex.Message}");
        }
    }

    /// <summary>
    ///   Las valoraciones se guardan en %APPDATA%\Pascore\valoraciones.jsonl: es
    ///   el material con el que se afina el asistente después.
    /// </summary>
    private void Valorar(string respuesta, bool buena)
    {
        try
        {
            var ruta = System.IO.Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Pascore", "valoraciones.jsonl");
            var linea = System.Text.Json.JsonSerializer.Serialize(new
            {
                fecha = DateTime.Now,
                sesion = _sesion,
                buena,
                peticion = _ultimaPeticion,
                respuesta,
            });
            System.IO.File.AppendAllText(ruta, linea + Environment.NewLine, System.Text.Encoding.UTF8);
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo guardar la valoración: {ex.Message}");
        }
    }

    /// <summary>
    ///   El marco común de todos los mensajes: lo del usuario en azul a la
    ///   derecha, lo del asistente en gris a la izquierda, y la hora debajo.
    /// </summary>
    private Border Burbuja(string quien, DateTime cuando, bool aviso, UIElement contenido,
        ContextMenu? menu, object? etiqueta, bool animar = true)
    {
        var usuario = quien == "Tú";
        var formato = cuando.Date == DateTime.Today ? "HH:mm" : "dd/MM HH:mm";

        var caja = new Border
        {
            Background = usuario ? Paleta.BurbujaUsuario : Paleta.BurbujaAgente,
            BorderBrush = aviso ? Paleta.Acento : Paleta.Borde,
            BorderThickness = new Thickness(usuario ? 0 : 1),
            CornerRadius = usuario
                ? new CornerRadius(Paleta.RedondeoBurbuja, Paleta.RedondeoBurbuja, 3, Paleta.RedondeoBurbuja)
                : new CornerRadius(3, Paleta.RedondeoBurbuja, Paleta.RedondeoBurbuja, Paleta.RedondeoBurbuja),
            Padding = new Thickness(12, 9, 12, 10),
            Child = contenido,
            ContextMenu = menu,
            HorizontalAlignment = usuario ? HorizontalAlignment.Right : HorizontalAlignment.Left,
        };
        var hora = new TextBlock
        {
            Text = usuario ? cuando.ToString(formato, CultureInfo.CurrentCulture)
                : $"{quien} · {cuando.ToString(formato, CultureInfo.CurrentCulture)}",
            Foreground = Paleta.TextoTenue,
            FontSize = 9.5,
            Margin = new Thickness(4, 3, 4, 0),
            HorizontalAlignment = usuario ? HorizontalAlignment.Right : HorizontalAlignment.Left,
        };
        var pila = new StackPanel
        {
            Margin = usuario ? new Thickness(36, 0, 0, 10) : new Thickness(0, 0, 24, 10),
        };
        pila.Children.Add(caja);
        pila.Children.Add(hora);

        var burbuja = new Border { Child = pila, Tag = etiqueta };
        // Los mensajes nuevos aparecen con un fundido corto; los que se restauran
        // al abrir Revit, de golpe.
        if (animar)
        {
            burbuja.Opacity = 0;
            burbuja.BeginAnimation(UIElement.OpacityProperty,
                new DoubleAnimation(1, TimeSpan.FromMilliseconds(180)));
        }

        _hilo.Children.Add(burbuja);
        _scroll.ScrollToEnd();
        return burbuja;
    }
}
