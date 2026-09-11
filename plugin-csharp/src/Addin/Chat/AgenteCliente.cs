using System;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>Lo que devuelve el agente: la respuesta y, si las hubo, las acciones que ejecutó.</summary>
internal sealed class RespuestaAgente
{
    [JsonPropertyName("reply")]
    public string? Respuesta { get; set; }

    [JsonPropertyName("actions")]
    public string[]? Acciones { get; set; }

    [JsonPropertyName("error")]
    public string? Error { get; set; }
}

/// <summary>
///   Habla con el agente de Pascore, que corre como proceso aparte.
///
///   El panel no sabe nada de modelos de lenguaje: solo manda texto y pinta lo
///   que le devuelvan. Toda la inteligencia —elegir modelo, encadenar
///   herramientas, aplicar la normativa— vive en el agente, en Python. Así el
///   cliente puede usar Claude, GPT o DeepSeek sin que cambie ni una línea de
///   este plugin, y sin reinstalar nada en Revit.
/// </summary>
internal sealed class AgenteCliente
{
    /// <summary>Dirección del agente. Se puede cambiar por variable de entorno.</summary>
    public const string VariableUrl = "PASCORE_AGENTE_URL";

    private const string UrlPorDefecto = "http://127.0.0.1:8765";

    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromMinutes(3) };

    private readonly string _base;

    public AgenteCliente()
    {
        var url = Environment.GetEnvironmentVariable(VariableUrl);
        _base = (string.IsNullOrWhiteSpace(url) ? UrlPorDefecto : url!).TrimEnd('/');
    }

    public string Direccion => _base;

    /// <summary>¿Está el agente levantado? Sondeo corto para pintar el estado.</summary>
    public async Task<bool> DisponibleAsync(CancellationToken ct = default)
    {
        try
        {
            using var sonda = new CancellationTokenSource(TimeSpan.FromSeconds(2));
            using var unido = CancellationTokenSource.CreateLinkedTokenSource(ct, sonda.Token);
            var r = await Http.GetAsync($"{_base}/salud", unido.Token).ConfigureAwait(false);
            return r.IsSuccessStatusCode;
        }
        catch (Exception)
        {
            return false;
        }
    }

    /// <summary>Manda un mensaje y espera la respuesta completa.</summary>
    public async Task<RespuestaAgente> PreguntarAsync(string mensaje, string sesion, CancellationToken ct = default)
    {
        var cuerpo = JsonSerializer.Serialize(new { message = mensaje, session = sesion });
        using var contenido = new StringContent(cuerpo, Encoding.UTF8, "application/json");

        var r = await Http.PostAsync($"{_base}/chat", contenido, ct).ConfigureAwait(false);
        var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);

        if (!r.IsSuccessStatusCode)
        {
            return new RespuestaAgente { Error = $"El agente respondió {(int)r.StatusCode}. {Recorta(texto)}" };
        }

        try
        {
            return JsonSerializer.Deserialize<RespuestaAgente>(texto) ?? new RespuestaAgente { Error = "Respuesta vacía." };
        }
        catch (JsonException ex)
        {
            return new RespuestaAgente { Error = $"No entendí la respuesta del agente: {ex.Message}" };
        }
    }

    private static string Recorta(string t) => t.Length <= 300 ? t : t.Substring(0, 300) + "…";
}
