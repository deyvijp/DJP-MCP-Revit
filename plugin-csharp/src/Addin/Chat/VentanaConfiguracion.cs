using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

using Grid = System.Windows.Controls.Grid;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Configuración del modelo, dentro de Revit.
///
///   La ventana no guarda nada por su cuenta: se lo pide al agente, que es quien
///   custodia la credencial y quien la cifra. Así la clave no pasa por el DLL ni
///   queda en ningún archivo que escriba Revit, y cambiar de modelo no obliga a
///   reiniciar nada.
///
///   El catálogo de proveedores tampoco está escrito aquí: se lee del agente. Un
///   proveedor nuevo aparece en el desplegable sin tocar el plugin.
/// </summary>
internal sealed class VentanaConfiguracion : Window
{
    private const string ClaveYaGuardada = "•••••••• (ya guardada)";

    private readonly AgenteCliente _agente;
    private readonly ComboBox _proveedores = new();
    private readonly ComboBox _modelos = new() { IsEditable = true };

    /// <summary>Cuánto razona el asistente antes de responder.</summary>
    private readonly ComboBox _rapidez = new();

    private static readonly (string Id, string Texto)[] Rapideces =
    {
        ("low", "Rápido: respuestas cortas y consultas sencillas"),
        ("medium", "Equilibrado: lo recomendado para trabajar"),
        ("high", "Profundo: presupuestos, juegos de planos, revisiones a fondo"),
    };
    private readonly PasswordBox _clave = new();
    private readonly TextBlock _credencialTitulo = new();
    private readonly TextBlock _nota = new();
    private readonly TextBlock _resultado = new();
    private readonly Button _probar;
    private readonly Button _guardar;
    private readonly Button _sesion;
    private readonly Button _instalar;
    private readonly Button _cerrarSesion;

    private Proveedor[] _catalogo = Array.Empty<Proveedor>();
    private EstadoAgente? _estado;
    private bool _hayClaveGuardada;

    public VentanaConfiguracion(AgenteCliente agente)
    {
        _agente = agente;

        Title = "Pascore · configuración del modelo";
        Width = 520;
        SizeToContent = SizeToContent.Height;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        Background = Paleta.Fondo;

        var pila = new StackPanel { Margin = new Thickness(18) };

        pila.Children.Add(Titulo("Proveedor"));
        _proveedores.Margin = new Thickness(0, 0, 0, 4);
        _proveedores.SelectionChanged += (_, _) => AlCambiarProveedor();
        pila.Children.Add(_proveedores);

        _nota.Foreground = Paleta.TextoTenue;
        _nota.FontSize = 11;
        _nota.TextWrapping = TextWrapping.Wrap;
        _nota.Margin = new Thickness(0, 0, 0, 14);
        pila.Children.Add(_nota);

        pila.Children.Add(Titulo("Modelo"));
        _modelos.Margin = new Thickness(0, 0, 0, 14);
        pila.Children.Add(_modelos);

        pila.Children.Add(Titulo("Rapidez"));
        foreach (var r in Rapideces)
        {
            _rapidez.Items.Add(r.Texto);
        }
        _rapidez.SelectedIndex = 1;
        _rapidez.Margin = new Thickness(0, 0, 0, 14);
        pila.Children.Add(_rapidez);

        _credencialTitulo.Foreground = Paleta.Texto;
        _credencialTitulo.FontWeight = FontWeights.SemiBold;
        _credencialTitulo.FontSize = 12;
        _credencialTitulo.Margin = new Thickness(0, 0, 0, 4);
        pila.Children.Add(_credencialTitulo);

        _clave.Margin = new Thickness(0, 0, 0, 4);
        _clave.Padding = new Thickness(6, 4, 6, 4);
        _clave.Background = Paleta.FondoEntrada;
        _clave.Foreground = Paleta.Texto;
        _clave.BorderBrush = Paleta.Borde;
        pila.Children.Add(_clave);

        _sesion = Boton("Iniciar sesión", secundario: true);
        _sesion.Width = 130;
        _sesion.Margin = new Thickness(0, 0, 0, 4);
        _sesion.HorizontalAlignment = HorizontalAlignment.Left;
        _sesion.Visibility = System.Windows.Visibility.Collapsed;
        _sesion.Click += (_, _) => _ = IniciarSesionAsync();

        // Un cliente por suscripción que no esté en el equipo se instala desde aquí
        // con su instalador oficial; sin consola, sin buscar nada en internet.
        _instalar = Boton("Instalar", secundario: true);
        _instalar.Width = 130;
        _instalar.Margin = new Thickness(8, 0, 0, 4);
        _instalar.Visibility = System.Windows.Visibility.Collapsed;
        _instalar.Click += (_, _) => _ = InstalarAsync();
        // Salir de la cuenta sin consola ni órdenes: un botón, con confirmación.
        _cerrarSesion = Boton("Cerrar sesión", secundario: true);
        _cerrarSesion.Width = 130;
        _cerrarSesion.Margin = new Thickness(8, 0, 0, 4);
        _cerrarSesion.Visibility = System.Windows.Visibility.Collapsed;
        _cerrarSesion.Click += (_, _) => _ = CerrarSesionAsync();
        var filaSesion = new StackPanel { Orientation = Orientation.Horizontal };
        filaSesion.Children.Add(_sesion);
        filaSesion.Children.Add(_instalar);
        filaSesion.Children.Add(_cerrarSesion);
        pila.Children.Add(filaSesion);

        _resultado.TextWrapping = TextWrapping.Wrap;
        _resultado.FontSize = 11;
        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Margin = new Thickness(0, 6, 0, 14);
        pila.Children.Add(_resultado);

        // --- botones ---
        _probar = Boton("Probar", secundario: true);
        _probar.Click += (_, _) => _ = ProbarAsync();

        _guardar = Boton("Guardar", secundario: false);
        _guardar.Click += (_, _) => _ = GuardarAsync();

        var cerrar = Boton("Cerrar", secundario: true);
        cerrar.Click += (_, _) => Close();

        var fila = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            HorizontalAlignment = HorizontalAlignment.Right,
        };
        fila.Children.Add(_probar);
        fila.Children.Add(_guardar);
        fila.Children.Add(cerrar);
        pila.Children.Add(fila);

        Content = pila;
        // Tarea descartada y no async void: una excepción aquí no puede cerrar Revit.
        Loaded += (_, _) => _ = CargarAsync();
    }

    private static TextBlock Titulo(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.Texto,
        FontWeight = FontWeights.SemiBold,
        FontSize = 12,
        Margin = new Thickness(0, 0, 0, 4),
    };

    private static Button Boton(string texto, bool secundario)
    {
        var b = new Button
        {
            Content = texto,
            Width = 96,
            Height = 30,
            Margin = new Thickness(8, 0, 0, 0),
            Background = secundario ? Paleta.FondoEntrada : Paleta.Acento,
            Foreground = secundario ? Paleta.Texto : Brushes.White,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(secundario ? 1 : 0),
            FontWeight = FontWeights.SemiBold,
        };
        BotonPlano.Aplicar(b);
        return b;
    }

    private async System.Threading.Tasks.Task CargarAsync()
    {
        _resultado.Text = "Consultando al agente…";
        _catalogo = await _agente.ProveedoresAsync().ConfigureAwait(true);
        if (_catalogo.Length == 0)
        {
            // Igual que el chat: si el agente no está, se arranca aquí en vez de
            // dejar la lista de proveedores vacía (pasaba al reiniciarlo).
            _resultado.Text = "Arrancando el agente…";
            AgenteProceso.AsegurarEncendido();
            for (int i = 0; i < 15 && _catalogo.Length == 0; i++)
            {
                await System.Threading.Tasks.Task.Delay(1000).ConfigureAwait(true);
                _catalogo = await _agente.ProveedoresAsync().ConfigureAwait(true);
            }
        }
        _estado = await _agente.EstadoAsync().ConfigureAwait(true);

        if (_catalogo.Length == 0)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text =
                $"No hay respuesta del agente en {_agente.Direccion}.\n" +
                "Arráncalo y vuelve a abrir esta ventana.";
            _proveedores.IsEnabled = false;
            _modelos.IsEnabled = false;
            _clave.IsEnabled = false;
            _probar.IsEnabled = false;
            _guardar.IsEnabled = false;
            return;
        }

        _proveedores.ItemsSource = _catalogo;
        var actual = _catalogo.FirstOrDefault(p => p.Id == _estado?.Proveedor) ?? _catalogo[0];
        _proveedores.SelectedItem = actual;

        _hayClaveGuardada = _estado?.ClavePuesta == true && _estado.NecesitaClave;
        if (!string.IsNullOrEmpty(_estado?.Modelo))
        {
            _modelos.Text = _estado!.Modelo;
        }
        var indice = Array.FindIndex(Rapideces, r => r.Id == _estado?.Esfuerzo);
        _rapidez.SelectedIndex = indice >= 0 ? indice : 1;

        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Text = _estado is null
            ? ""
            : _estado.Cifrada
                ? "La credencial guardada está cifrada con tu cuenta de Windows."
                : "";
    }

    private void AlCambiarProveedor()
    {
        if (_proveedores.SelectedItem is not Proveedor p)
        {
            return;
        }

        _modelos.ItemsSource = p.Modelos;
        if (p.Modelos.Length > 0 && (string.IsNullOrWhiteSpace(_modelos.Text) ||
                                     !p.Modelos.Contains(_modelos.Text)))
        {
            _modelos.Text = p.Modelos[0];
        }

        _nota.Text = p.Nota;

        // La cuenta de Pascore no se teclea: se inicia sesión en el navegador y
        // el agente recoge el token, como hace cualquier CLI moderno.
        bool esCuenta = p.Id == "pascore";
        bool esClaudeCode = p.EsCli;
        _sesion.Visibility = esCuenta || esClaudeCode
            ? System.Windows.Visibility.Visible
            : System.Windows.Visibility.Collapsed;
        _instalar.Visibility = System.Windows.Visibility.Collapsed;
        _cerrarSesion.Visibility = System.Windows.Visibility.Collapsed;
        _sesion.Content = esClaudeCode ? "Conectar " + Cuenta(p.Id) : "Iniciar sesión";

        bool pide = !string.IsNullOrEmpty(p.Credencial) && !esCuenta && !esClaudeCode;
        _credencialTitulo.Text = esCuenta
            ? "Sesión de Pascore"
            : esClaudeCode ? "Sesión de " + Cuenta(p.Id)
            : pide ? p.Credencial : "Este proveedor no necesita credencial";

        if (esClaudeCode)
        {
            _ = MostrarSesionClaudeAsync();
        }
        _credencialTitulo.Visibility = System.Windows.Visibility.Visible;
        _clave.Visibility = esCuenta || esClaudeCode
            ? System.Windows.Visibility.Collapsed
            : System.Windows.Visibility.Visible;
        _clave.IsEnabled = pide;
        _clave.Password = "";
        _clave.Tag = pide && _hayClaveGuardada && p.Id == _estado?.Proveedor ? ClaveYaGuardada : null;
        _resultado.Text = _clave.Tag is string aviso ? aviso : "";
    }

    /// <summary>Vacío significa «no la cambies», no «bórrala».</summary>
    private string? ClaveEscrita() =>
        string.IsNullOrEmpty(_clave.Password) ? null : _clave.Password;

    private async System.Threading.Tasks.Task ProbarAsync()
    {
        if (_proveedores.SelectedItem is not Proveedor p)
        {
            return;
        }
        _probar.IsEnabled = false;
        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Text = "Probando contra el proveedor…";
        try
        {
            var r = await _agente.ProbarAsync(p.Id, _modelos.Text, ClaveEscrita()).ConfigureAwait(true);
            _resultado.Foreground = r.Ok ? Paleta.TextoTenue : Paleta.Acento;
            _resultado.Text = r.Ok ? $"Funciona. {r.Detalle}" : $"No funciona. {r.Detalle ?? r.Error}";
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = ex.Message;
        }
        finally
        {
            _probar.IsEnabled = true;
        }
    }

    private async System.Threading.Tasks.Task GuardarAsync()
    {
        if (_proveedores.SelectedItem is not Proveedor p)
        {
            return;
        }
        _guardar.IsEnabled = false;
        try
        {
            var esfuerzo = Rapideces[Math.Max(0, _rapidez.SelectedIndex)].Id;
            _estado = await _agente.GuardarAsync(p.Id, _modelos.Text, ClaveEscrita(), esfuerzo).ConfigureAwait(true);
            _hayClaveGuardada = _estado?.ClavePuesta == true && _estado.NecesitaClave;
            _resultado.Foreground = Paleta.TextoTenue;
            _resultado.Text = $"Guardado. Ahora mismo: {_estado?.Resumen()}";
            Guardado?.Invoke();
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = $"No se pudo guardar: {ex.Message}";
        }
        finally
        {
            _guardar.IsEnabled = true;
        }
    }

    /// <summary>
    ///   Inicio de sesión por código de dispositivo: abre el navegador, enseña el
    ///   código y espera a que el agente recoja el token. El usuario no teclea
    ///   ninguna credencial aquí.
    /// </summary>
    /// <summary>La cuenta detrás de cada cliente, como la nombra la gente.</summary>
    private static string Cuenta(string id) => id switch
    {
        "codexcli" => "ChatGPT",
        "agycli" => "Google",
        _ => "Claude",
    };

    private string ProveedorCli() => (_proveedores.SelectedItem as Proveedor)?.Id ?? "claudecode";

    /// <summary>Pinta quién está conectado en el cliente elegido, si es que hay alguien.</summary>
    private async System.Threading.Tasks.Task MostrarSesionClaudeAsync()
    {
        var id = ProveedorCli();
        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Text = "Consultando la sesión de " + Cuenta(id) + "…";
        var sesion = await _agente.SesionCliAsync(id).ConfigureAwait(true);
        if (ProveedorCli() != id)
        {
            return; // el usuario ya cambió de proveedor mientras se consultaba
        }
        _resultado.Foreground = sesion.Conectado ? Paleta.TextoTenue : Paleta.Acento;
        _resultado.Text = sesion.Resumen();
        _instalar.Visibility = sesion.Instalado
            ? System.Windows.Visibility.Collapsed
            : System.Windows.Visibility.Visible;
        _sesion.IsEnabled = sesion.Instalado;
        // Conectado: se ofrece salir; sin sesión: se ofrece conectar.
        _cerrarSesion.Visibility = sesion.Conectado
            ? System.Windows.Visibility.Visible
            : System.Windows.Visibility.Collapsed;
        _sesion.Visibility = sesion.Conectado
            ? System.Windows.Visibility.Collapsed
            : System.Windows.Visibility.Visible;
    }

    private async System.Threading.Tasks.Task CerrarSesionAsync()
    {
        var id = ProveedorCli();
        var respuesta = System.Windows.MessageBox.Show(this,
            "¿Cerrar la sesión de " + Cuenta(id) + " en este equipo?\n\n" +
            "Para volver a entrar basta con «Conectar " + Cuenta(id) + "» o escribir «iniciar sesión» en el chat.",
            "Pascore", MessageBoxButton.YesNo, MessageBoxImage.Question, MessageBoxResult.No);
        if (respuesta != MessageBoxResult.Yes)
        {
            return;
        }
        _cerrarSesion.IsEnabled = false;
        try
        {
            var r = await _agente.CerrarSesionCliAsync(id).ConfigureAwait(true);
            await MostrarSesionClaudeAsync().ConfigureAwait(true);
            _resultado.Foreground = r.Ok ? Paleta.TextoTenue : Paleta.Acento;
            _resultado.Text = r.Detalle ?? r.Error ?? "";
            Guardado?.Invoke();
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = ex.Message;
        }
        finally
        {
            _cerrarSesion.IsEnabled = true;
        }
    }

    private async System.Threading.Tasks.Task InstalarAsync()
    {
        var id = ProveedorCli();
        _instalar.IsEnabled = false;
        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Text = "Instalando " + Cuenta(id) + " con su instalador oficial… tarda un minuto.";
        try
        {
            var r = await _agente.InstalarCliAsync(id).ConfigureAwait(true);
            _resultado.Foreground = r.Ok ? Paleta.TextoTenue : Paleta.Acento;
            _resultado.Text = r.Detalle ?? "";
            if (r.Ok)
            {
                await MostrarSesionClaudeAsync().ConfigureAwait(true);
            }
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = ex.Message;
        }
        finally
        {
            _instalar.IsEnabled = true;
        }
    }

    private async System.Threading.Tasks.Task IniciarSesionAsync()
    {
        // Los clientes oficiales traen su propio inicio de sesión; no hay que inventarse otro.
        if (_proveedores.SelectedItem is Proveedor pc && pc.EsCli)
        {
            await ConectarClaudeAsync().ConfigureAwait(true);
            return;
        }

        _sesion.IsEnabled = false;
        _resultado.Foreground = Paleta.TextoTenue;
        _resultado.Text = "Pidiendo un código a Pascore…";
        try
        {
            var inicio = await _agente.IniciarSesionAsync().ConfigureAwait(true);
            if (!inicio.Ok)
            {
                _resultado.Foreground = Paleta.Acento;
                _resultado.Text = $"No se pudo iniciar sesión. {inicio.Detalle}";
                return;
            }

            if (!string.IsNullOrWhiteSpace(inicio.Url))
            {
                try
                {
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(inicio.Url!)
                    {
                        UseShellExecute = true,
                    });
                }
                catch (Exception)
                {
                    // Sin navegador por defecto: queda la URL a la vista.
                }
            }

            _resultado.Text =
                $"Confirma en el navegador con el código {inicio.Codigo}.\n{inicio.Url}";

            // Sondeo hasta que el agente tenga el token o se agote el plazo.
            for (int i = 0; i < 120; i++)
            {
                await System.Threading.Tasks.Task.Delay(3000).ConfigureAwait(true);
                var estado = await _agente.EstadoSesionAsync().ConfigureAwait(true);
                if (estado.Estado == "listo")
                {
                    _estado = await _agente.EstadoAsync().ConfigureAwait(true);
                    _hayClaveGuardada = true;
                    _resultado.Foreground = Paleta.TextoTenue;
                    _resultado.Text = $"Sesión iniciada. Ahora mismo: {_estado?.Resumen()}";
                    Guardado?.Invoke();
                    return;
                }
                if (estado.Estado == "error")
                {
                    _resultado.Foreground = Paleta.Acento;
                    _resultado.Text = $"No se completó la sesión. {estado.Detalle}";
                    return;
                }
            }
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = "Se agotó la espera del inicio de sesión.";
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = ex.Message;
        }
        finally
        {
            _sesion.IsEnabled = true;
        }
    }

    private async System.Threading.Tasks.Task ConectarClaudeAsync()
    {
        var id = ProveedorCli();
        _sesion.IsEnabled = false;
        try
        {
            var r = await _agente.ConectarCliAsync(id).ConfigureAwait(true);
            _resultado.Foreground = r.Ok ? Paleta.TextoTenue : Paleta.Acento;
            _resultado.Text = r.Detalle ?? "";

            if (r.Ok)
            {
                // Se espera a que termine en la ventana que se abrió.
                for (int i = 0; i < 60; i++)
                {
                    await System.Threading.Tasks.Task.Delay(3000).ConfigureAwait(true);
                    var sesion = await _agente.SesionCliAsync(id).ConfigureAwait(true);
                    if (sesion.Conectado)
                    {
                        _resultado.Foreground = Paleta.TextoTenue;
                        _resultado.Text = sesion.Resumen();
                        Guardado?.Invoke();
                        return;
                    }
                }
                _resultado.Foreground = Paleta.Acento;
                _resultado.Text = "Se agotó la espera del inicio de sesión de " + Cuenta(id) + ".";
            }
        }
        catch (Exception ex)
        {
            _resultado.Foreground = Paleta.Acento;
            _resultado.Text = ex.Message;
        }
        finally
        {
            _sesion.IsEnabled = true;
        }
    }

    /// <summary>Avisa al panel de chat para que refresque su barra de estado.</summary>
    public event Action? Guardado;
}
