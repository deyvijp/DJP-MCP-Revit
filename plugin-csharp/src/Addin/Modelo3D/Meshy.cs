using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   Imagen a 3D con Meshy (api.meshy.ai, «Image to 3D»).
///
///   Se eligió porque acepta la imagen dentro de la petición (data URI, sin paso
///   de subida), con una sola clave y un número exacto de triángulos. La clave
///   se lee de la variable de entorno MESHY_API_KEY o de Documentos\RevitMCP\.env;
///   nunca se guarda en otro sitio ni se escribe en el registro.
/// </summary>
internal static class Meshy
{
    private const string Url = "https://api.meshy.ai/openapi/v1/image-to-3d";
    public const string Variable = "MESHY_API_KEY";

    /// <summary>
    ///   Clave pública del modo de prueba de Meshy: no gasta créditos y devuelve
    ///   siempre un modelo de muestra, no el de la foto.
    /// </summary>
    public const string ClavePrueba = "msy_dummy_api_key_for_test_mode_12345678";

    public static bool EsPrueba(string clave) => clave.StartsWith("msy_dummy", StringComparison.Ordinal);

    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromMinutes(3) };

    public static string? Clave()
    {
        var entorno = Environment.GetEnvironmentVariable(Variable);
        if (!string.IsNullOrWhiteSpace(entorno))
        {
            return entorno.Trim();
        }
        try
        {
            var ruta = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "RevitMCP", ".env");
            if (!File.Exists(ruta))
            {
                return null;
            }
            foreach (var linea in File.ReadAllLines(ruta))
            {
                var l = linea.Trim();
                if (l.StartsWith(Variable + "=", StringComparison.Ordinal))
                {
                    var valor = l.Substring(Variable.Length + 1).Trim().Trim('"', '\'');
                    return valor.Length > 0 ? valor : null;
                }
            }
        }
        catch (Exception)
        {
            // Sin acceso al archivo: como si no hubiera clave.
        }
        return null;
    }

    /// <summary>Encarga el modelo y devuelve el identificador del trabajo.</summary>
    public static async Task<string> Encargar(string clave, byte[] png, int triangulos, CancellationToken cancelar)
    {
        var cuerpo = new Dictionary<string, object>
        {
            ["image_url"] = "data:image/png;base64," + Convert.ToBase64String(png),
            ["ai_model"] = "latest",
            ["topology"] = "triangle",
            ["should_remesh"] = true,
            ["target_polycount"] = Math.Max(1000, Math.Min(triangulos, 100000)),
            ["should_texture"] = true,
            ["enable_pbr"] = false,
            ["target_formats"] = new[] { "glb" },
        };
        using var peticion = new HttpRequestMessage(HttpMethod.Post, Url)
        {
            Content = new StringContent(JsonSerializer.Serialize(cuerpo), Encoding.UTF8, "application/json"),
        };
        peticion.Headers.Authorization = new AuthenticationHeaderValue("Bearer", clave);
        using var respuesta = await Http.SendAsync(peticion, cancelar).ConfigureAwait(false);
        var texto = await respuesta.Content.ReadAsStringAsync().ConfigureAwait(false);
        if (!respuesta.IsSuccessStatusCode)
        {
            throw new InvalidOperationException(Explicar((int)respuesta.StatusCode, texto));
        }
        using var json = JsonDocument.Parse(texto);
        return json.RootElement.GetProperty("result").GetString()
               ?? throw new InvalidOperationException("Meshy no devolvió el identificador del trabajo.");
    }

    /// <summary>Estado del trabajo: (terminado, progreso 0-100, url del GLB o null, error o null).</summary>
    public static async Task<(bool Terminado, int Progreso, string? Glb, string? Error)> Estado(
        string clave, string trabajo, CancellationToken cancelar)
    {
        using var peticion = new HttpRequestMessage(HttpMethod.Get, $"{Url}/{Uri.EscapeDataString(trabajo)}");
        peticion.Headers.Authorization = new AuthenticationHeaderValue("Bearer", clave);
        using var respuesta = await Http.SendAsync(peticion, cancelar).ConfigureAwait(false);
        var texto = await respuesta.Content.ReadAsStringAsync().ConfigureAwait(false);
        if (!respuesta.IsSuccessStatusCode)
        {
            return (true, 0, null, Explicar((int)respuesta.StatusCode, texto));
        }
        using var json = JsonDocument.Parse(texto);
        var r = json.RootElement;
        var estado = r.TryGetProperty("status", out var s) ? s.GetString() : null;
        var progreso = r.TryGetProperty("progress", out var p) && p.ValueKind == JsonValueKind.Number ? p.GetInt32() : 0;
        switch (estado)
        {
            case "SUCCEEDED":
                var glb = r.TryGetProperty("model_urls", out var urls) && urls.TryGetProperty("glb", out var g) ? g.GetString() : null;
                return glb is null ? (true, 100, null, "Meshy terminó pero no entregó el GLB.") : (true, 100, glb, null);
            case "FAILED":
            case "CANCELED":
                var mensaje = r.TryGetProperty("task_error", out var e) && e.TryGetProperty("message", out var m) ? m.GetString() : null;
                return (true, progreso, null, "Meshy no pudo hacer el modelo" + (string.IsNullOrWhiteSpace(mensaje) ? "." : $": {mensaje}"));
            default:
                return (false, progreso, null, null);
        }
    }

    public static async Task<byte[]> Descargar(string url, CancellationToken cancelar)
    {
        using var respuesta = await Http.GetAsync(url, cancelar).ConfigureAwait(false);
        respuesta.EnsureSuccessStatusCode();
        return await respuesta.Content.ReadAsByteArrayAsync().ConfigureAwait(false);
    }

    private static string Explicar(int codigo, string texto) => codigo switch
    {
        401 or 403 => "Meshy rechazó la clave: revisa MESHY_API_KEY (y que el plan incluya la API).",
        402 => "La cuenta de Meshy no tiene créditos suficientes.",
        429 => "Meshy tiene demasiados trabajos en cola: espera un minuto y vuelve a intentarlo.",
        _ => $"Meshy respondió {codigo}: {Recortar(texto)}",
    };

    private static string Recortar(string texto) => texto.Length <= 200 ? texto : texto.Substring(0, 200) + "…";
}
