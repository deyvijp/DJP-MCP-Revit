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

/// <summary>La cara visible del panel: conversación, caja de texto y estado del agente.</summary>
internal sealed class VistaChat : UserControl
{
    private readonly StackPanel _hilo = new() { Margin = new Thickness(10, 10, 10, 10) };
    private readonly ScrollViewer _scroll;
    private readonly TextBox _entrada;
    private readonly Button _enviar;
    private readonly TextBlock _estado;
    private readonly AgenteCliente _agente = new();
    private Historial _historial = Historial.Cargar();
    private string _sesion;

    // Adjuntos preparados para el próximo mensaje: se ven como etiquetas
    // encima de la caja de escribir.
    private readonly List<string> _adjuntos = new();
    private readonly WrapPanel _etiquetas = new() { Margin = new Thickness(10, 8, 10, 0) };
    private readonly TextBlock _avisoAdjunto;

    private bool _ocupado;

    private const string CodigoOculto = "Código de acceso ••••••";

    /// <summary>Lo que el asistente sabe abrir: imágenes y PDF los ve; el resto los lee.</summary>
    private static readonly string[] Extensiones =
        { ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".xlsx", ".xls", ".csv", ".docx", ".txt", ".md" };

    private static readonly string[] ExtensionesImagen = { ".png", ".jpg", ".jpeg", ".gif", ".webp" };
    private const long TamanoMaximo = 25L * 1024 * 1024;
    private const int MaxAdjuntos = 8;

    public VistaChat()
    {
        _sesion = _historial.Sesion;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        var raiz = new Grid();
        raiz.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        raiz.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        raiz.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        // --- barra de estado ---
        _estado = new TextBlock
        {
            Text = "Comprobando el agente…",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
        };
        var rotulo = new TextBlock
        {
            Text = "ASISTENTE",
            Foreground = Paleta.TextoTenue,
            FontSize = 9,
            FontWeight = FontWeights.SemiBold,
            Margin = new Thickness(0, 0, 0, 3),
        };
        rotulo.SetValue(TextBlock.TextAlignmentProperty, TextAlignment.Left);
        var pilaCabecera = new StackPanel { Margin = new Thickness(12, 7, 6, 7) };
        pilaCabecera.Children.Add(rotulo);
        pilaCabecera.Children.Add(_estado);

        var nueva = new Button
        {
            Content = "Nueva",
            ToolTip = "Empezar una conversación nueva",
            Padding = new Thickness(8, 2, 8, 2),
            Margin = new Thickness(0, 0, 8, 0),
            VerticalAlignment = VerticalAlignment.Center,
            Background = Paleta.FondoEntrada,
            Foreground = Paleta.Texto,
            BorderBrush = Paleta.Borde,
            FontSize = 11,
            Cursor = Cursors.Hand,
        };
        BotonPlano.Aplicar(nueva);
        nueva.Click += (_, _) => _ = NuevaConversacionAsync();

        var filaCabecera = new Grid();
        filaCabecera.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        filaCabecera.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        Grid.SetColumn(pilaCabecera, 0);
        Grid.SetColumn(nueva, 1);
        filaCabecera.Children.Add(pilaCabecera);
        filaCabecera.Children.Add(nueva);

        var cabecera = new Border
        {
            Background = Paleta.Barra,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(0, 0, 0, 1),
            Child = filaCabecera,
        };
        Grid.SetRow(cabecera, 0);
        raiz.Children.Add(cabecera);

        // --- conversación ---
        _scroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _hilo,
        };
        Grid.SetRow(_scroll, 1);
        raiz.Children.Add(_scroll);

        // --- caja de escribir ---
        _entrada = new TextBox
        {
            AcceptsReturn = true,
            TextWrapping = TextWrapping.Wrap,
            MinHeight = 58,
            MaxHeight = 160,
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            Background = Paleta.FondoEntrada,
            Foreground = Paleta.Texto,
            BorderBrush = Paleta.Borde,
            CaretBrush = Paleta.Texto,
            Padding = new Thickness(8, 6, 8, 6),
            FontSize = 12,
        };
        _entrada.PreviewKeyDown += AlTeclear;

        // Clip para adjuntar: el glifo de Windows, sin imágenes aparte.
        var adjuntar = new Button
        {
            Content = "",
            FontFamily = new FontFamily("Segoe MDL2 Assets"),
            FontSize = 14,
            Width = 30,
            Height = 26,
            Margin = new Thickness(6, 0, 0, 0),
            VerticalAlignment = VerticalAlignment.Bottom,
            Background = Paleta.FondoEntrada,
            Foreground = Paleta.Texto,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(1),
            ToolTip = "Adjuntar imágenes o documentos. También puedes pegar una captura con Ctrl+V " +
                      "o arrastrar archivos al panel.",
        };
        BotonPlano.Aplicar(adjuntar);
        adjuntar.Click += (_, _) => ElegirArchivos();

        _enviar = new Button
        {
            Content = "Enviar",
            Width = 72,
            Height = 26,
            Margin = new Thickness(6, 0, 0, 0),
            Background = Paleta.Acento,
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            Cursor = Cursors.Hand,
            FontSize = 12,
            VerticalAlignment = VerticalAlignment.Bottom,
        };
        BotonPlano.Aplicar(_enviar);

        // Mientras trabaja, el mismo botón detiene la tarea.
        _enviar.Click += (_, _) =>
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

        var fila = new Grid { Margin = new Thickness(10, 8, 10, 4) };
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        Grid.SetColumn(_entrada, 0);
        Grid.SetColumn(adjuntar, 1);
        Grid.SetColumn(_enviar, 2);
        fila.Children.Add(_entrada);
        fila.Children.Add(adjuntar);
        fila.Children.Add(_enviar);

        _avisoAdjunto = new TextBlock
        {
            Foreground = Paleta.Acento,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(12, 6, 12, 0),
            Visibility = System.Windows.Visibility.Collapsed,
        };
        _etiquetas.Visibility = System.Windows.Visibility.Collapsed;

        var pie = new StackPanel();
        pie.Children.Add(_etiquetas);
        pie.Children.Add(_avisoAdjunto);
        pie.Children.Add(fila);
        pie.Children.Add(new TextBlock
        {
            Text = "Intro envía · Mayús+Intro salta de línea · Esc detiene · Ctrl+V pega una captura",
            Foreground = Paleta.TextoTenue,
            FontSize = 10,
            // El panel acoplado puede quedar muy estrecho (visto en Revit 2024):
            // sin esto la última indicación se cortaba.
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(12, 0, 12, 8),
        });

        var marcoPie = new Border
        {
            Background = Paleta.Barra,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(0, 1, 0, 0),
            Child = pie,
        };
        Grid.SetRow(marcoPie, 2);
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

        if (_historial.Mensajes.Count == 0)
        {
            Bienvenida();
        }
        else
        {
            foreach (var m in _historial.Mensajes)
            {
                Escribir(m.Quien, m.Texto, m.Quien == "Tú" ? Paleta.BurbujaUsuario : Paleta.BurbujaAgente,
                    hora: m.Hora, adjuntos: m.Adjuntos, animar: false);
            }
        }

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
            "documentos con el clip, pegar una captura con Ctrl+V o arrastrarlos aquí.",
            Paleta.BurbujaAgente);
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

            PintarEstado($"Modelo: {estado.Resumen()}",
                estado.ClavePuesta ? Paleta.TextoTenue : Paleta.Acento);
        }
        catch (Exception ex)
        {
            Logger.Warn($"Comprobación del agente fallida: {ex.Message}");
            PintarEstado("No se pudo comprobar el agente.", Paleta.Acento);
        }
    }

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

        _ocupado = true;
        _enviar.Content = "Detener";
        _enviar.Background = Paleta.FondoEntrada;
        _enviar.Foreground = Paleta.Texto;
        _entrada.Clear();
        _adjuntos.Clear();
        PintarAdjuntos();
        AvisarAdjunto(null);
        var enviado = DateTime.Now;
        var burbujaUsuario = Escribir("Tú", texto, Paleta.BurbujaUsuario, hora: enviado, adjuntos: adjuntos);

        // Un presupuesto o un juego de planos tarda minutos: aro girando, el paso
        // en curso con su reloj y los pasos ya hechos, como en los chats de
        // escritorio, para que se vea que el trabajo avanza y en qué.
        var indicador = new IndicadorTrabajo();
        var pensando = Burbuja("Pascore", DateTime.Now, Paleta.BurbujaAgente, false, indicador, null, indicador);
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
                Escribir("Pascore", r.Error!, Paleta.BurbujaAgente, aviso: true);
            }
            else
            {
                var cuerpo = string.IsNullOrWhiteSpace(r.Respuesta) ? "(sin respuesta)" : r.Respuesta!;
                if (r.Acciones is { Length: > 0 })
                {
                    cuerpo += "\n\nHecho en el modelo:\n· " + string.Join("\n· ", r.Acciones);
                }
                Escribir("Pascore", cuerpo, Paleta.BurbujaAgente);
                Recordar(texto, adjuntos, enviado, cuerpo, r.Ocultar);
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
                Paleta.BurbujaAgente, aviso: true);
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
            _ocupado = false;
            _enviar.IsEnabled = true;
            _enviar.Content = "Enviar";
            _enviar.Background = Paleta.Acento;
            _enviar.Foreground = Brushes.White;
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

    private static string FormatoTiempo(int s) => s < 60 ? $"{s} s" : $"{s / 60} min {s % 60:00} s";

    private async System.Threading.Tasks.Task DetenerAsync()
    {
        try
        {
            _enviar.IsEnabled = false;
            _enviar.Content = "Deteniendo…";
            await _agente.DetenerAsync(_sesion).ConfigureAwait(true);
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo detener la tarea: {ex.Message}");
        }
    }

    private async System.Threading.Tasks.Task NuevaConversacionAsync()
    {
        if (_ocupado)
        {
            return;
        }
        var anterior = _sesion;
        _historial = Historial.Nuevo();
        _sesion = _historial.Sesion;
        _historial.Guardar();
        _hilo.Children.Clear();
        Bienvenida();
        await _agente.OlvidarAsync(anterior).ConfigureAwait(true);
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
        _avisoAdjunto.Visibility = string.IsNullOrEmpty(texto)
            ? System.Windows.Visibility.Collapsed
            : System.Windows.Visibility.Visible;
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
                Background = Paleta.FondoEntrada,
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
                Background = Paleta.FondoEntrada,
                BorderBrush = Paleta.Borde,
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(Paleta.Redondeo),
                Padding = new Thickness(6, 2, 2, 2),
                Margin = new Thickness(0, 0, 6, 4),
                Child = contenido,
            });
        }
        _etiquetas.Visibility = _adjuntos.Count > 0
            ? System.Windows.Visibility.Visible
            : System.Windows.Visibility.Collapsed;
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
                BorderBrush = Paleta.Borde,
                BorderThickness = new Thickness(1),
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
    private RichTextBox CrearCuerpo(string texto, bool aviso)
    {
        var color = aviso ? Paleta.Acento : Paleta.Texto;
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
            FontSize = 12,
            VerticalScrollBarVisibility = ScrollBarVisibility.Disabled,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            SelectionBrush = Paleta.Acento,
            FocusVisualStyle = null,
        };
        cuerpo.Document.PagePadding = new Thickness(0);
        cuerpo.Document.FontFamily = Paleta.Tipografia;
        cuerpo.Document.FontSize = 12;
        cuerpo.Document.LineHeight = 17;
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

    private Border Escribir(string quien, string texto, Brush fondo, bool aviso = false, DateTime? hora = null,
        IReadOnlyList<string>? adjuntos = null, bool animar = true)
    {
        var cuerpo = CrearCuerpo(texto, aviso);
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
        return Burbuja(quien, hora ?? DateTime.Now, fondo, aviso, contenido, MenuCopiar(cuerpo), cuerpo, animar);
    }

    /// <summary>El marco común de todos los mensajes: cabecera con quién y cuándo, filete y caja.</summary>
    private Border Burbuja(string quien, DateTime cuando, Brush fondo, bool aviso, UIElement contenido,
        ContextMenu? menu, object? etiqueta, bool animar = true)
    {
        var formato = cuando.Date == DateTime.Today ? "HH:mm" : "dd/MM HH:mm";
        var cabecera = new TextBlock
        {
            Text = $"{quien} · {cuando.ToString(formato, CultureInfo.CurrentCulture)}",
            Foreground = Paleta.TextoTenue,
            FontSize = 10,
            Margin = new Thickness(0, 0, 0, 3),
        };
        var pila = new StackPanel();
        pila.Children.Add(cabecera);
        pila.Children.Add(contenido);

        // Filete a la izquierda en vez de burbuja: es el lenguaje de Revit para
        // distinguir bloques sin meter formas ajenas al programa.
        var filete = new Border
        {
            Width = 3,
            Background = aviso ? Paleta.Acento
                : quien == "Tú" ? Paleta.Borde : Paleta.Acento,
        };

        var caja = new Border
        {
            Background = fondo,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(0, 1, 1, 1),
            CornerRadius = new CornerRadius(0, Paleta.Redondeo, Paleta.Redondeo, 0),
            Padding = new Thickness(9, 7, 9, 8),
            Child = pila,
            ContextMenu = menu,
        };

        var fila2 = new Grid { Margin = new Thickness(0, 0, 0, 6) };
        fila2.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        fila2.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        Grid.SetColumn(filete, 0);
        Grid.SetColumn(caja, 1);
        fila2.Children.Add(filete);
        fila2.Children.Add(caja);

        var burbuja = new Border { Child = fila2, Tag = etiqueta };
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
