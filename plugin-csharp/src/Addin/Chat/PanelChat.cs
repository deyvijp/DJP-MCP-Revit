using System;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Autodesk.Revit.UI;

// Revit define sus propios Grid (rejilla del modelo) y TextBox (el de la
// cinta), y entran por using global. Aquí siempre queremos los de WPF.
using Grid = System.Windows.Controls.Grid;
using TextBox = System.Windows.Controls.TextBox;
// Revit 2025 trae además su propio ContextMenu en Autodesk.Revit.UI.
using ContextMenu = System.Windows.Controls.ContextMenu;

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

    private bool _ocupado;

    private const string CodigoOculto = "Código de acceso ••••••";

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
        Grid.SetColumn(_entrada, 0);
        Grid.SetColumn(_enviar, 1);
        fila.Children.Add(_entrada);
        fila.Children.Add(_enviar);

        var pie = new StackPanel();
        pie.Children.Add(fila);
        pie.Children.Add(new TextBlock
        {
            Text = "Intro envía · Mayús+Intro salta de línea · Esc detiene",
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

        if (_historial.Mensajes.Count == 0)
        {
            Bienvenida();
        }
        else
        {
            foreach (var m in _historial.Mensajes)
            {
                Escribir(m.Quien, m.Texto, m.Quien == "Tú" ? Paleta.BurbujaUsuario : Paleta.BurbujaAgente,
                    hora: m.Hora);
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
            "Trabajo sobre el documento que tengas abierto.",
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
        var texto = _entrada.Text?.Trim();
        if (string.IsNullOrEmpty(texto))
        {
            return;
        }

        _ocupado = true;
        _enviar.Content = "Detener";
        _enviar.Background = Paleta.FondoEntrada;
        _enviar.Foreground = Paleta.Texto;
        _entrada.Clear();
        var enviado = DateTime.Now;
        var burbujaUsuario = Escribir("Tú", texto!, Paleta.BurbujaUsuario, hora: enviado);

        var pensando = Escribir("Pascore", "Pensando…", Paleta.BurbujaAgente);
        var sesion = _sesion;

        // Un presupuesto o un juego de planos tarda minutos: se enseña el paso en
        // curso para que el usuario sepa que el trabajo avanza y en qué.
        using var parar = new System.Threading.CancellationTokenSource();
        var vigilancia = VigilarAsync(sesion, pensando, parar.Token);

        try
        {
            var r = await PreguntarConArranqueAsync(texto!, sesion, pensando).ConfigureAwait(true);
            parar.Cancel();
            _hilo.Children.Remove(pensando);

            // Un código de acceso no se deja a la vista en la conversación.
            if (r.Ocultar && burbujaUsuario.Tag is TextBlock cuerpoUsuario)
            {
                cuerpoUsuario.Inlines.Clear();
                cuerpoUsuario.Text = CodigoOculto;
                cuerpoUsuario.Tag = CodigoOculto;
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
                Recordar(texto!, enviado, cuerpo, r.Ocultar);
            }
        }
        catch (Exception ex)
        {
            parar.Cancel();
            _hilo.Children.Remove(pensando);
            Escribir("Pascore",
                "No pude hablar con el asistente. Lo estoy arrancando de nuevo; vuelve a " +
                "enviar el mensaje en unos segundos.",
                Paleta.BurbujaAgente, aviso: true);
            Logger.Warn($"Fallo al hablar con el agente: {ex.Message}");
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
        string texto, string sesion, Border pensando)
    {
        try
        {
            return await _agente.PreguntarAsync(texto, sesion).ConfigureAwait(true);
        }
        catch (Exception ex) when (ConexionRechazada(ex))
        {
            Logger.Info("El agente no estaba en marcha: se arranca y se reenvía el mensaje.");
            if (pensando.Tag is TextBlock cuerpo)
            {
                cuerpo.Text = "Arrancando el asistente…";
            }
            AgenteProceso.AsegurarEncendido();
            for (var i = 0; i < 20; i++)
            {
                await System.Threading.Tasks.Task.Delay(1000).ConfigureAwait(true);
                if (await _agente.EstadoAsync().ConfigureAwait(true) is not null)
                {
                    return await _agente.PreguntarAsync(texto, sesion).ConfigureAwait(true);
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

    private async System.Threading.Tasks.Task VigilarAsync(string sesion, Border burbuja,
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
            if (ct.IsCancellationRequested || !p.Activo || burbuja.Tag is not TextBlock cuerpo)
            {
                continue;
            }
            var paso = string.IsNullOrWhiteSpace(p.Paso) ? "Pensando" : p.Paso!;
            var linea = p.Segundos >= 5 ? $"{paso}…  ({FormatoTiempo(p.Segundos)})" : $"{paso}…";
            // Con un comando activo (Alinear, Mover…) o un diálogo abierto, Revit
            // no atiende al asistente y la consulta se queda en cola sin avisar:
            // visto con Alinear, un minuto largo en «Consultando el modelo».
            if (paso.IndexOf("modelo", StringComparison.OrdinalIgnoreCase) >= 0 && p.Segundos >= 30)
            {
                linea += "\n· Si Revit tiene un comando activo (Alinear, Mover…) o un diálogo abierto, " +
                         "pulsa Esc: mientras tanto no puede atender al asistente.";
            }
            // Solo se baja al final si el usuario ya estaba ahí: si subió a leer
            // algo, el sondeo no puede arrancarlo de donde está cada segundo y medio.
            var alFinal = _scroll.VerticalOffset >= _scroll.ScrollableHeight - 48;
            // Si ya hay respuesta escrita se enseña mientras crece, con el paso
            // en curso debajo; si no, solo el paso.
            cuerpo.Text = string.IsNullOrWhiteSpace(p.Texto) ? linea : $"{p.Texto!.Trim()} ▍\n\n· {linea}";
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
    private void Recordar(string pregunta, DateTime enviada, string respuesta, bool ocultar)
    {
        if (ocultar || pregunta.StartsWith("/", StringComparison.Ordinal))
        {
            return;
        }
        // Cada mensaje con su hora: en un presupuesto de cinco minutos, la
        // pregunta y la respuesta no son del mismo minuto.
        _historial.Anotar("Tú", pregunta, enviada);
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

    /// <summary>
    ///   Rutas de archivo que se abren con un clic. El agente entrega presupuestos,
    ///   láminas e imágenes en disco: copiar la ruta a mano para abrirlos sería
    ///   justo la fricción que el panel existe para quitar.
    /// </summary>
    private static readonly System.Text.RegularExpressions.Regex Ruta = new(
        @"https?://[^\s""<>]+|[A-Za-z]:\\[^\r\n""<>|*?]*?\.(?:pdf|xlsx|xls|csv|png|jpg|jpeg|html|md|docx|rvt|dwg|mp4)\b",
        System.Text.RegularExpressions.RegexOptions.IgnoreCase);

    private static void ConEnlaces(TextBlock destino, string texto)
    {
        int desde = 0;
        foreach (System.Text.RegularExpressions.Match m in Ruta.Matches(texto))
        {
            if (m.Index > desde)
            {
                destino.Inlines.Add(new System.Windows.Documents.Run(texto.Substring(desde, m.Index - desde)));
            }
            var ruta = m.Value;
            var esWeb = ruta.StartsWith("http", StringComparison.OrdinalIgnoreCase);
            var visible = esWeb && ruta.Length > 60 ? "Abrir la página de inicio de sesión" : ruta;
            var enlace = new System.Windows.Documents.Hyperlink(new System.Windows.Documents.Run(visible))
            {
                Foreground = Paleta.Acento,
                ToolTip = "Abrir",
                Cursor = Cursors.Hand,
            };
            enlace.Click += (_, _) => Abrir(ruta);
            destino.Inlines.Add(enlace);
            desde = m.Index + m.Length;
        }
        if (desde < texto.Length)
        {
            destino.Inlines.Add(new System.Windows.Documents.Run(texto.Substring(desde)));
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
    ///   Clic derecho › Copiar. El texto del panel no se puede seleccionar, y sin
    ///   esto una cifra o una ruta había que volver a teclearla.
    /// </summary>
    private static ContextMenu MenuCopiar(TextBlock cuerpo)
    {
        var menu = MenuPlano.Crear();
        menu.Items.Add(MenuPlano.Opcion("Copiar", () =>
        {
            try
            {
                System.Windows.Clipboard.SetText(cuerpo.Tag as string ?? cuerpo.Text ?? "");
            }
            catch (Exception ex)
            {
                // El portapapeles puede estar tomado por otro programa un instante.
                Logger.Warn($"No se pudo copiar: {ex.Message}");
            }
        }));
        return menu;
    }

    private Border Escribir(string quien, string texto, Brush fondo, bool aviso = false, DateTime? hora = null)
    {
        var cuando = hora ?? DateTime.Now;
        var formato = cuando.Date == DateTime.Today ? "HH:mm" : "dd/MM HH:mm";
        var cabecera = new TextBlock
        {
            Text = $"{quien} · {cuando.ToString(formato, CultureInfo.CurrentCulture)}",
            Foreground = Paleta.TextoTenue,
            FontSize = 10,
            Margin = new Thickness(0, 0, 0, 3),
        };
        var cuerpo = new TextBlock
        {
            Foreground = aviso ? Paleta.Acento : Paleta.Texto,
            TextWrapping = TextWrapping.Wrap,
            FontSize = 12,
            LineHeight = 17,
            // El texto limpio, para copiarlo sin reconstruirlo desde los enlaces.
            Tag = texto,
        };
        ConEnlaces(cuerpo, texto);

        var pila = new StackPanel();
        pila.Children.Add(cabecera);
        pila.Children.Add(cuerpo);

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
            ContextMenu = MenuCopiar(cuerpo),
        };

        var fila2 = new Grid { Margin = new Thickness(0, 0, 0, 6) };
        fila2.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        fila2.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        Grid.SetColumn(filete, 0);
        Grid.SetColumn(caja, 1);
        fila2.Children.Add(filete);
        fila2.Children.Add(caja);

        // El cuerpo se guarda en el Tag para poder reescribirlo mientras se trabaja.
        var burbuja = new Border { Child = fila2, Tag = cuerpo };

        _hilo.Children.Add(burbuja);
        _scroll.ScrollToEnd();
        return burbuja;
    }
}
