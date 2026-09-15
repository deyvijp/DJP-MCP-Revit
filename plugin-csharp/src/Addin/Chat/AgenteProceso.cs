using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Arranca el agente si no está corriendo.
///
///   Es lo que hace que Pascore sea de instalar y usar: el usuario pulsa Chat y
///   el proceso aparece solo, sin consola ni pasos previos. Se busca primero el
///   ejecutable empaquetado —que es lo que se entrega al cliente, sin exigirle
///   Python— y si no está, el script junto a un Python del sistema, que es como
///   se trabaja en desarrollo.
/// </summary>
internal static class AgenteProceso
{
    /// <summary>Ruta explícita al agente, para instalaciones fuera de lo normal.</summary>
    public const string VariableRuta = "PASCORE_AGENTE_RUTA";

    private const string Ejecutable = "pascore-agente.exe";
    private const string Script = "pascore_agente.py";

    private static DateTime _ultimoIntento = DateTime.MinValue;

    /// <summary>
    ///   Intenta arrancarlo, como mucho una vez por minuto: si el agente se cae a
    ///   mitad de la sesión de Revit, el panel lo levanta de nuevo en vez de
    ///   quedarse diciendo "no disponible" hasta reiniciar Revit.
    /// </summary>
    public static string? AsegurarEncendido()
    {
        if (DateTime.UtcNow - _ultimoIntento < TimeSpan.FromMinutes(1))
        {
            return null;
        }
        _ultimoIntento = DateTime.UtcNow;

        var ruta = Localizar();
        if (ruta is null)
        {
            Logger.Info("Agente no encontrado en disco; no se intenta arrancar.");
            return null;
        }

        try
        {
            var arranque = ruta.EndsWith(".py", StringComparison.OrdinalIgnoreCase)
                ? ConPython(ruta)
                : new ProcessStartInfo(ruta);
            if (arranque is null)
            {
                return null;
            }

            // ShellExecute y no CreateProcess: con UseShellExecute=false el agente
            // heredaba los handles heredables de Revit. En Revit 2024 (.NET 4.8)
            // eso incluía los sockets con los que pyRevit y el puente escuchan
            // (48884 y 17820): al cerrar Revit el agente los mantenía abiertos,
            // los puertos seguían «escuchando» sin nadie detrás y el siguiente
            // Revit no conseguía hablar con pyRevit. pythonw no abre ventana;
            // Hidden cubre el ejecutable empaquetado.
            arranque.UseShellExecute = true;
            arranque.WindowStyle = ProcessWindowStyle.Hidden;
            arranque.WorkingDirectory = Path.GetDirectoryName(ruta) ?? "";
            Process.Start(arranque);
            Logger.Info($"Agente arrancado desde {ruta}.");
            return ruta;
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo arrancar el agente ({ruta}): {ex.Message}");
            return null;
        }
    }

    private static ProcessStartInfo? ConPython(string script)
    {
        // pythonw no abre consola, que es lo que queremos para un servicio.
        foreach (var nombre in new[] { "pythonw.exe", "python.exe" })
        {
            var encontrado = EnElPath(nombre) ?? EnCarpetasDePython(nombre);
            if (encontrado is not null)
            {
                // ArgumentList no existe en net48 (Revit 2024): se entrecomilla a mano.
                return new ProcessStartInfo(encontrado, "\"" + script + "\"");
            }
        }
        Logger.Info("No hay Python en el PATH y no existe el agente empaquetado.");
        return null;
    }

    // El instalador de python.org (y el de winget) no añade Python al PATH por
    // defecto: se busca también donde se instala, la versión más nueva primero.
    private static string? EnCarpetasDePython(string nombre)
    {
        var raices = new[]
        {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python"),
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
        };
        string? mejor = null;
        var mejorVersion = -1;
        foreach (var raiz in raices)
        {
            try
            {
                if (string.IsNullOrEmpty(raiz) || !Directory.Exists(raiz))
                {
                    continue;
                }
                foreach (var carpeta in Directory.GetDirectories(raiz, "Python3*"))
                {
                    // Python312 -> 12; Python39 -> 9 (el orden alfabético pondría 39 delante).
                    var resto = Path.GetFileName(carpeta).Substring("Python3".Length);
                    var candidato = Path.Combine(carpeta, nombre);
                    if (int.TryParse(resto, out var menor) && menor > mejorVersion && File.Exists(candidato))
                    {
                        mejor = candidato;
                        mejorVersion = menor;
                    }
                }
            }
            catch (Exception)
            {
                // Sin permiso para listar una carpeta: se sigue con la siguiente.
            }
        }
        return mejor;
    }

    private static string? EnElPath(string nombre)
    {
        var path = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (var carpeta in path.Split(Path.PathSeparator))
        {
            if (string.IsNullOrWhiteSpace(carpeta))
            {
                continue;
            }
            try
            {
                var candidato = Path.Combine(carpeta.Trim(), nombre);
                // El python.exe de WindowsApps es el alias de la Microsoft Store:
                // no es Python, abre la tienda.
                if (File.Exists(candidato) && candidato.IndexOf("WindowsApps", StringComparison.OrdinalIgnoreCase) < 0)
                {
                    return candidato;
                }
            }
            catch (Exception)
            {
                // Una entrada del PATH con caracteres imposibles no debe romper la búsqueda.
            }
        }
        return null;
    }

    private static string? Localizar()
    {
        var explicita = Environment.GetEnvironmentVariable(VariableRuta);
        if (!string.IsNullOrWhiteSpace(explicita) && File.Exists(explicita))
        {
            return explicita;
        }

        var junto = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        if (string.IsNullOrEmpty(junto))
        {
            return null;
        }

        foreach (var candidato in new[]
                 {
                     Path.Combine(junto!, Ejecutable),
                     Path.Combine(junto!, "agente", Ejecutable),
                     Path.Combine(junto!, Script),
                     Path.Combine(junto!, "agente", Script),
                 })
        {
            if (File.Exists(candidato))
            {
                return candidato;
            }
        }
        return null;
    }
}
