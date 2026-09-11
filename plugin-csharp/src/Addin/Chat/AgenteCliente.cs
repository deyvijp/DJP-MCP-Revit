using System;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>Un proveedor de modelo que ofrece el agente.</summary>
internal sealed class Proveedor
{
    [JsonPropertyName("id")]
    public string Id { get; set; } = "";

    [JsonPropertyName("titulo")]
    public string Titulo { get; set; } = "";

    [JsonPropertyName("modelos")]
    public string[] Modelos { get; set; } = Array.Empty<string>();

    /// <summary>Cómo llamar a la credencial en la ventana. Vacío si no hace falta ninguna.</summary>
    [JsonPropertyName("credencial")]
    public string Credencial { get; set; } = "";

    [JsonPropertyName("nota")]
    public string Nota { get; set; } = "";

    public override string ToString() => Titulo;
}

/// <summary>Cómo está configurado el agente ahora mismo.</summary>
internal sealed class EstadoAgente
{
    [JsonPropertyName("proveedor")]
    public string? Proveedor { get; set; }

    [JsonPropertyName("titulo")]
    public string? Titulo { get; set; }

    [JsonPropertyName("modelo")]
    public string? Modelo { get; set; }

    [JsonPropertyName("clave_puesta")]
    public bool ClavePuesta { get; set; }

    [JsonPropertyName("necesita_clave")]
    public bool NecesitaClave { get; set; }

    [JsonPropertyName("cifrada")]
    public bool Cifrada { get; set; }

    /// <summary>Resumen corto para la barra de estado del chat.</summary>
    public string Resumen()
    {
        if (string.IsNullOrEmpty(Proveedor))
        {
            return "sin modelo configurado";
        }
        var nombre = string.IsNullOrEmpty(Titulo) ? Proveedor! : Titulo!;
        return ClavePuesta ? $"{nombre} · {Modelo}" : $"{nombre} · falta la credencial";
    }
}

/// <summary>Lo que hace falta para que el usuario complete el inicio de sesión en el navegador.</summary>
internal sealed class InicioSesion
{
    [JsonPropertyName("ok")]
    public bool Ok { get; set; }

    [JsonPropertyName("codigo")]
    public string? Codigo { get; set; }

    [JsonPropertyName("url")]
    public string? Url { get; set; }

    [JsonPropertyName("detalle")]
    public string? Detalle { get; set; }
}

/// <summary>Cómo va el inicio de sesión que está en curso.</summary>
internal sealed class EstadoSesion
{
    /// <summary>inactivo · esperando · listo · error</summary>
    [JsonPropertyName("estado")]
    public string Estado { get; set; } = "inactivo";

    [JsonPropertyName("detalle")]
    public string? Detalle { get; set; }
}

/// <summary>La sesión de Claude Code que hay en este equipo.</summary>
internal sealed class SesionClaude
{
    [JsonPropertyName("instalado")]
    public bool Instalado { get; set; }

    [JsonPropertyName("conectado")]
    public bool Conectado { get; set; }

    [JsonPropertyName("correo")]
    public string? Correo { get; set; }

    /// <summary>true si entra por suscripción; false si factura por uso de API.</summary>
    [JsonPropertyName("suscripcion")]
    public bool Suscripcion { get; set; }

    [JsonPropertyName("detalle")]
    public string? Detalle { get; set; }

    public string Resumen()
    {
        if (!Instalado)
        {
            return "Claude Code no está instalado en este equipo.";
        }
        if (!Conectado)
        {
            return "Claude Code está instalado pero sin sesión iniciada.";
        }
        var via = Suscripcion ? "con tu suscripción" : "facturando por uso de API";
        return $"Conectado como {Correo} {via}.";
    }
}

/// <summary>Qué está haciendo el agente mientras trabaja en una petición.</summary>
internal sealed class Progreso
{
    [JsonPropertyName("activo")]
    public bool Activo { get; set; }

    [JsonPropertyName("paso")]
    public string? Paso { get; set; }

    [JsonPropertyName("pasos")]
    public int Pasos { get; set; }

    [JsonPropertyName("segundos")]
    public int Segundos { get; set; }
}

/// <summary>Resultado de probar la credencial contra el proveedor.</summary>
internal sealed class ResultadoPrueba
{
    [JsonPropertyName("ok")]
    public bool Ok { get; set; }

    [JsonPropertyName("detalle")]
    public string? Detalle { get; set; }

    [JsonPropertyName("error")]
    public string? Error { get; set; }
}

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

    // Un presupuesto o un juego de planos lleva varios minutos de trabajo real:
    // el tope tiene que estar muy por encima de eso.
    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromMinutes(30) };

    private readonly string _base;

    public AgenteCliente()
    {
        var url = Environment.GetEnvironmentVariable(VariableUrl);
        _base = (string.IsNullOrWhiteSpace(url) ? UrlPorDefecto : url!).TrimEnd('/');
    }

    public string Direccion => _base;

    /// <summary>Estado del agente, o null si no responde.</summary>
    public async Task<EstadoAgente?> EstadoAsync(CancellationToken ct = default)
    {
        try
        {
            using var sonda = new CancellationTokenSource(TimeSpan.FromSeconds(3));
            using var unido = CancellationTokenSource.CreateLinkedTokenSource(ct, sonda.Token);
            var r = await Http.GetAsync($"{_base}/salud", unido.Token).ConfigureAwait(false);
            if (!r.IsSuccessStatusCode)
            {
                return null;
            }
            var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
            return JsonSerializer.Deserialize<EstadoAgente>(texto);
        }
        catch (Exception)
        {
            return null;
        }
    }

    /// <summary>Catálogo de proveedores que ofrece el agente.</summary>
    public async Task<Proveedor[]> ProveedoresAsync(CancellationToken ct = default)
    {
        try
        {
            var r = await Http.GetAsync($"{_base}/proveedores", ct).ConfigureAwait(false);
            var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
            using var doc = JsonDocument.Parse(texto);
            var lista = doc.RootElement.GetProperty("proveedores").GetRawText();
            return JsonSerializer.Deserialize<Proveedor[]>(lista) ?? Array.Empty<Proveedor>();
        }
        catch (Exception)
        {
            return Array.Empty<Proveedor>();
        }
    }

    /// <summary>Guarda proveedor, modelo y —si se escribió una nueva— credencial.</summary>
    public async Task<EstadoAgente?> GuardarAsync(string proveedor, string modelo, string? clave,
        CancellationToken ct = default)
    {
        var cuerpo = JsonSerializer.Serialize(new { proveedor, modelo, clave });
        using var contenido = new StringContent(cuerpo, Encoding.UTF8, "application/json");
        var r = await Http.PostAsync($"{_base}/config", contenido, ct).ConfigureAwait(false);
        var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
        if (!r.IsSuccessStatusCode)
        {
            throw new InvalidOperationException(Recorta(texto));
        }
        return JsonSerializer.Deserialize<EstadoAgente>(texto);
    }

    /// <summary>Gasta una llamada mínima contra el proveedor para ver si la credencial sirve.</summary>
    public async Task<ResultadoPrueba> ProbarAsync(string proveedor, string modelo, string? clave,
        CancellationToken ct = default)
    {
        var cuerpo = JsonSerializer.Serialize(new { proveedor, modelo, clave });
        using var contenido = new StringContent(cuerpo, Encoding.UTF8, "application/json");
        var r = await Http.PostAsync($"{_base}/probar", contenido, ct).ConfigureAwait(false);
        var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
        try
        {
            return JsonSerializer.Deserialize<ResultadoPrueba>(texto)
                   ?? new ResultadoPrueba { Ok = false, Detalle = "respuesta vacía" };
        }
        catch (JsonException)
        {
            return new ResultadoPrueba { Ok = false, Detalle = Recorta(texto) };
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

    /// <summary>Arranca el inicio de sesión en Pascore por código de dispositivo.</summary>
    public async Task<InicioSesion> IniciarSesionAsync(CancellationToken ct = default)
    {
        using var contenido = new StringContent("{}", Encoding.UTF8, "application/json");
        var r = await Http.PostAsync($"{_base}/login/iniciar", contenido, ct).ConfigureAwait(false);
        var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
        try
        {
            return JsonSerializer.Deserialize<InicioSesion>(texto)
                   ?? new InicioSesion { Ok = false, Detalle = "respuesta vacía" };
        }
        catch (JsonException)
        {
            return new InicioSesion { Ok = false, Detalle = Recorta(texto) };
        }
    }

    /// <summary>Cómo va el inicio de sesión en curso.</summary>
    public async Task<EstadoSesion> EstadoSesionAsync(CancellationToken ct = default)
    {
        try
        {
            var r = await Http.GetAsync($"{_base}/login/estado", ct).ConfigureAwait(false);
            var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
            return JsonSerializer.Deserialize<EstadoSesion>(texto) ?? new EstadoSesion();
        }
        catch (Exception ex)
        {
            return new EstadoSesion { Estado = "error", Detalle = ex.Message };
        }
    }

    /// <summary>Sesión de Claude Code en este equipo.</summary>
    public async Task<SesionClaude> SesionClaudeAsync(CancellationToken ct = default)
    {
        try
        {
            var r = await Http.GetAsync($"{_base}/claude/estado", ct).ConfigureAwait(false);
            var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
            return JsonSerializer.Deserialize<SesionClaude>(texto) ?? new SesionClaude();
        }
        catch (Exception ex)
        {
            return new SesionClaude { Detalle = ex.Message };
        }
    }

    /// <summary>Dispara el inicio de sesión de Claude Code.</summary>
    public async Task<ResultadoPrueba> ConectarClaudeAsync(CancellationToken ct = default)
    {
        using var contenido = new StringContent("{}", Encoding.UTF8, "application/json");
        var r = await Http.PostAsync($"{_base}/claude/login", contenido, ct).ConfigureAwait(false);
        var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
        try
        {
            return JsonSerializer.Deserialize<ResultadoPrueba>(texto) ?? new ResultadoPrueba();
        }
        catch (JsonException)
        {
            return new ResultadoPrueba { Ok = false, Detalle = Recorta(texto) };
        }
    }

    /// <summary>Qué está haciendo ahora el agente con esta conversación.</summary>
    public async Task<Progreso> ProgresoAsync(string sesion, CancellationToken ct = default)
    {
        try
        {
            using var sonda = new CancellationTokenSource(TimeSpan.FromSeconds(3));
            using var unido = CancellationTokenSource.CreateLinkedTokenSource(ct, sonda.Token);
            var r = await Http.GetAsync($"{_base}/progreso?session={Uri.EscapeDataString(sesion)}", unido.Token)
                .ConfigureAwait(false);
            var texto = await r.Content.ReadAsStringAsync().ConfigureAwait(false);
            return JsonSerializer.Deserialize<Progreso>(texto) ?? new Progreso();
        }
        catch (Exception)
        {
            return new Progreso();
        }
    }

    /// <summary>Empieza una conversación nueva: el agente olvida la anterior.</summary>
    public async Task OlvidarAsync(string sesion, CancellationToken ct = default)
    {
        var cuerpo = JsonSerializer.Serialize(new { session = sesion });
        using var contenido = new StringContent(cuerpo, Encoding.UTF8, "application/json");
        try
        {
            await Http.PostAsync($"{_base}/olvidar", contenido, ct).ConfigureAwait(false);
        }
        catch (Exception)
        {
            // Si no llega, la conversación nueva empieza igual con otra sesión.
        }
    }

    private static string Recorta(string t) => t.Length <= 300 ? t : t.Substring(0, 300) + "…";
}
