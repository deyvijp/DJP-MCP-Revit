using System;
using System.Collections.Concurrent;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;

using Grid = System.Windows.Controls.Grid;
using Visibility = System.Windows.Visibility;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   El trabajo de 3D desde foto, sin bloquear Revit: se encarga a la IA, se
///   espera en segundo plano con un aviso de progreso, y al terminar Revit pide
///   dónde colocar la pieza (evento externo: solo ahí se puede tocar el modelo).
///   El GLB queda guardado en %APPDATA%\Pascore\modelos3d por si se quiere
///   volver a colocar con «Importar 3D».
/// </summary>
internal static class Foto3D
{
    private static readonly ColocarPendientes Manejador = new();
    private static ExternalEvent? _evento;

    /// <summary>Crear el evento exige estar en contexto de la API: se llama desde el comando.</summary>
    public static void Preparar() => _evento ??= ExternalEvent.Create(Manejador);

    public static string Carpeta => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Pascore", "modelos3d");

    public static void Lanzar(string clave, byte[] png, double alturaM, string nombre, bool comoFamilia = false)
    {
        var aviso = new AvisoProgreso(nombre);
        aviso.Show();
        var cancelar = new CancellationTokenSource();
        aviso.AlCancelar = cancelar.Cancel;
        Task.Run(async () =>
        {
            try
            {
                aviso.Poner(Meshy.EsPrueba(clave)
                    ? "Modo de prueba de Meshy: llegará un modelo de MUESTRA, no el de tu foto."
                    : "Enviando la foto a la IA…", 0);
                var trabajo = await Meshy.Encargar(clave, png, ImportarMalla.MaxTriangulos, cancelar.Token).ConfigureAwait(false);
                Logger.Info($"3D desde foto: trabajo {trabajo} para «{nombre}».");
                var limite = DateTime.UtcNow.AddMinutes(20);
                string? url = null;
                while (url is null)
                {
                    await Task.Delay(TimeSpan.FromSeconds(5), cancelar.Token).ConfigureAwait(false);
                    var (terminado, progreso, glb, error) = await Meshy.Estado(clave, trabajo, cancelar.Token).ConfigureAwait(false);
                    if (error is not null)
                    {
                        throw new InvalidOperationException(error);
                    }
                    aviso.Poner(Meshy.EsPrueba(clave)
                        ? $"Modo de prueba: modelo de muestra… {progreso} %"
                        : $"La IA está modelando la pieza… {progreso} %", progreso);
                    if (terminado)
                    {
                        url = glb;
                    }
                    else if (DateTime.UtcNow > limite)
                    {
                        throw new TimeoutException("La IA tardó más de 20 minutos. Vuelve a intentarlo más tarde.");
                    }
                }
                aviso.Poner("Descargando el modelo…", 100);
                var bytes = await Meshy.Descargar(url, cancelar.Token).ConfigureAwait(false);
                Directory.CreateDirectory(Carpeta);
                var ruta = Path.Combine(Carpeta, $"{Seguro(nombre)}_{DateTime.Now:yyyyMMdd_HHmmss}.glb");
                File.WriteAllBytes(ruta, bytes);
                var modelo = Glb.Leer(bytes);
                Manejador.Encolar(new Pendiente(nombre, alturaM, modelo, ruta, comoFamilia));
                aviso.Poner("Listo. Vuelve a Revit y toca dónde colocarlo.", 100);
                _evento?.Raise();
                aviso.CerrarEn(TimeSpan.FromSeconds(8));
            }
            catch (OperationCanceledException)
            {
                aviso.Error("Cancelado.");
            }
            catch (Exception ex)
            {
                Logger.Warn($"3D desde foto: {ex.Message}");
                aviso.Error(ex.Message);
            }
        });
    }

    private static string Seguro(string nombre)
    {
        foreach (var c in Path.GetInvalidFileNameChars())
        {
            nombre = nombre.Replace(c, '_');
        }
        return nombre.Length > 40 ? nombre.Substring(0, 40) : nombre;
    }

    private sealed class Pendiente
    {
        public Pendiente(string nombre, double alturaM, ModeloGlb modelo, string ruta, bool comoFamilia)
        {
            Nombre = nombre;
            AlturaM = alturaM;
            Modelo = modelo;
            Ruta = ruta;
            ComoFamilia = comoFamilia;
        }

        public bool ComoFamilia { get; }

        public string Nombre { get; }
        public double AlturaM { get; }
        public ModeloGlb Modelo { get; }
        public string Ruta { get; }
    }

    private sealed class ColocarPendientes : IExternalEventHandler
    {
        private readonly ConcurrentQueue<Pendiente> _cola = new();

        public void Encolar(Pendiente p) => _cola.Enqueue(p);

        public string GetName() => "Pascore: colocar modelo 3D";

        public void Execute(UIApplication app)
        {
            while (_cola.TryDequeue(out var p))
            {
                try
                {
                    var uidoc = app.ActiveUIDocument;
                    if (uidoc is null)
                    {
                        TaskDialog.Show("Pascore · 3D desde foto",
                            $"«{p.Nombre}» está listo, pero no hay ningún proyecto abierto. Quedó guardado en:\n{p.Ruta}\n\n" +
                            "Ábrelo con «Importar 3D».");
                        continue;
                    }
                    var aviso = new TaskDialog("Pascore · 3D desde foto")
                    {
                        MainInstruction = $"«{p.Nombre}» está listo",
                        MainContent = "Toca en la planta, o en el suelo de una vista 3D, dónde colocarlo.\n\n" +
                                      $"Si lo dejas para luego, quedó guardado en {p.Ruta} y se coloca con «Importar 3D».",
                        CommonButtons = TaskDialogCommonButtons.Cancel,
                    };
                    aviso.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Colocarlo ahora");
                    if (aviso.Show() == TaskDialogResult.CommandLink1)
                    {
                        Colocacion.Ejecutar(uidoc, p.Modelo, p.Nombre, p.AlturaM, p.ComoFamilia);
                    }
                }
                catch (Exception ex)
                {
                    Logger.Warn($"3D desde foto: no se pudo colocar: {ex.Message}");
                    TaskDialog.Show("Pascore · 3D desde foto", "No se pudo colocar el modelo: " + ex.Message);
                }
            }
        }
    }

    /// <summary>Aviso pequeño abajo a la derecha: el trabajo sigue aunque se cierre.</summary>
    private sealed class AvisoProgreso : Window
    {
        private readonly TextBlock _texto;
        private readonly ProgressBar _barra;
        private readonly Button _cancelar;

        public AvisoProgreso(string nombre)
        {
            Title = "Pascore · 3D desde foto";
            Width = 340;
            SizeToContent = SizeToContent.Height;
            ResizeMode = ResizeMode.NoResize;
            WindowStyle = WindowStyle.ToolWindow;
            Topmost = true;
            ShowInTaskbar = false;
            Background = Paleta.Fondo;
            FontFamily = Paleta.Tipografia;
            var area = SystemParameters.WorkArea;
            Left = area.Right - Width - 16;
            Top = area.Bottom - 150;

            _texto = new TextBlock { Foreground = Paleta.Texto, TextWrapping = TextWrapping.Wrap, FontSize = 12 };
            _barra = new ProgressBar { Height = 6, Maximum = 100, Margin = new Thickness(0, 8, 0, 8), Foreground = Paleta.Azul };
            _cancelar = new Button
            {
                Content = "Cancelar",
                Background = Paleta.Chip,
                Foreground = Paleta.Texto,
                Padding = new Thickness(10, 4, 10, 4),
                HorizontalAlignment = HorizontalAlignment.Right,
            };
            BotonPlano.Aplicar(_cancelar);
            _cancelar.Click += (_, _) => AlCancelar?.Invoke();
            var pila = new StackPanel { Margin = new Thickness(14) };
            pila.Children.Add(new TextBlock { Text = nombre, Foreground = Paleta.Texto, FontWeight = FontWeights.SemiBold, FontSize = 13 });
            pila.Children.Add(_texto);
            pila.Children.Add(_barra);
            pila.Children.Add(_cancelar);
            Content = pila;
        }

        public Action? AlCancelar { get; set; }

        public void Poner(string texto, int progreso) => Hilo(() =>
        {
            _texto.Text = texto;
            _barra.Value = progreso;
        });

        public void Error(string texto) => Hilo(() =>
        {
            _texto.Text = texto;
            _texto.Foreground = Paleta.Acento;
            _barra.Visibility = Visibility.Collapsed;
            _cancelar.Content = "Cerrar";
            AlCancelar = Close;
        });

        public void CerrarEn(TimeSpan espera) => Hilo(() =>
        {
            _cancelar.Content = "Cerrar";
            AlCancelar = Close;
            var reloj = new System.Windows.Threading.DispatcherTimer { Interval = espera };
            reloj.Tick += (_, _) =>
            {
                reloj.Stop();
                Close();
            };
            reloj.Start();
        });

        private void Hilo(Action accion)
        {
            try
            {
                Dispatcher.BeginInvoke(new Action(() =>
                {
                    try
                    {
                        accion();
                    }
                    catch (Exception)
                    {
                        // La ventana ya se cerró: el trabajo sigue igual.
                    }
                }));
            }
            catch (Exception)
            {
            }
        }
    }
}
