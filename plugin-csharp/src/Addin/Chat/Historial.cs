using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>Un mensaje tal como se ve en el panel.</summary>
internal sealed class MensajeGuardado
{
    [JsonPropertyName("quien")]
    public string Quien { get; set; } = "";

    [JsonPropertyName("texto")]
    public string Texto { get; set; } = "";

    [JsonPropertyName("hora")]
    public DateTime Hora { get; set; }

    /// <summary>Rutas de los archivos adjuntos, para volver a enseñarlos al reabrir Revit.</summary>
    [JsonPropertyName("adjuntos")]
    public List<string>? Adjuntos { get; set; }
}

/// <summary>
///   La conversación del panel, guardada en disco para que siga ahí al volver a
///   abrir Revit. El agente ya recuerda la sesión de Claude por su cuenta; sin
///   esto el panel estrenaba conversación en cada arranque y ese recuerdo no
///   servía de nada.
///
///   Un archivo por versión de Revit: con 2024 y 2025 abiertos a la vez, cada
///   uno sigue su propia conversación.
/// </summary>
internal sealed class Historial
{
    /// <summary>Lo que se conserva: suficiente para retomar, sin crecer sin fin.</summary>
    private const int MaxMensajes = 80;

    /// <summary>Lo mismo que el agente recuerda la sesión; pasado eso no hay nada que retomar.</summary>
    private static readonly TimeSpan Caducidad = TimeSpan.FromDays(14);

    private const string Anio =
#if REVIT2024
        "2024";
#elif REVIT2025
        "2025";
#else
        "2026";
#endif

    private static string Ruta => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
        "Pascore", $"conversacion-{Anio}.json");

    [JsonPropertyName("sesion")]
    public string Sesion { get; set; } = Guid.NewGuid().ToString();

    [JsonPropertyName("mensajes")]
    public List<MensajeGuardado> Mensajes { get; set; } = new();

    public static Historial Nuevo() => new();

    /// <summary>La conversación guardada, o una nueva si no hay, caducó o el archivo no se lee.</summary>
    public static Historial Cargar()
    {
        try
        {
            if (!File.Exists(Ruta))
            {
                return Nuevo();
            }
            var h = JsonSerializer.Deserialize<Historial>(File.ReadAllText(Ruta));
            if (h is null || string.IsNullOrWhiteSpace(h.Sesion) || h.Mensajes is null)
            {
                return Nuevo();
            }
            if (h.Mensajes.Count > 0 && DateTime.Now - h.Mensajes[h.Mensajes.Count - 1].Hora > Caducidad)
            {
                return Nuevo();
            }
            return h;
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo leer la conversación guardada: {ex.Message}");
            return Nuevo();
        }
    }

    public void Anotar(string quien, string texto, DateTime hora, IEnumerable<string>? adjuntos = null)
    {
        var lista = adjuntos is null ? null : new List<string>(adjuntos);
        Mensajes.Add(new MensajeGuardado
        {
            Quien = quien,
            Texto = texto,
            Hora = hora,
            Adjuntos = lista is { Count: > 0 } ? lista : null,
        });
        if (Mensajes.Count > MaxMensajes)
        {
            Mensajes.RemoveRange(0, Mensajes.Count - MaxMensajes);
        }
    }

    /// <summary>
    ///   Escribe a un temporal y lo cambia de golpe: un Revit que se cierra a
    ///   mitad de escritura no puede dejar el archivo a medias. Nunca lanza.
    /// </summary>
    public void Guardar()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(Ruta)!);
            var temporal = Ruta + ".tmp";
            File.WriteAllText(temporal, JsonSerializer.Serialize(this));
            if (File.Exists(Ruta))
            {
                File.Replace(temporal, Ruta, null);
            }
            else
            {
                File.Move(temporal, Ruta);
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"No se pudo guardar la conversación: {ex.Message}");
        }
    }
}
