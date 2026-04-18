using System.Text.Json;
using System.Text.Json.Serialization;

namespace DJPMCP.Plugin.WSServer;

/// <summary>
///   Control frame payload (`{"type": "hello"|"ping"|"pong", ...}`).
///   Hello carries the bearer token negotiated with the orchestrator.
/// </summary>
internal sealed class ControlMessage
{
    [JsonPropertyName("type")]
    public string? Type { get; set; }

    [JsonPropertyName("token")]
    public string? Token { get; set; }
}

/// <summary>
///   Command request frame (JSON-RPC-like).
///   `id` is an opaque correlation string (uuid4 from the Python side).
/// </summary>
internal sealed class CommandRequest
{
    [JsonPropertyName("id")]
    public string? Id { get; set; }

    [JsonPropertyName("method")]
    public string? Method { get; set; }

    [JsonPropertyName("params")]
    public JsonElement Params { get; set; }
}

/// <summary>
///   Error envelope mirrored after JSON-RPC error objects.
/// </summary>
internal sealed class ErrorPayload
{
    [JsonPropertyName("code")]
    public string Code { get; set; } = "";

    [JsonPropertyName("message")]
    public string Message { get; set; } = "";
}

/// <summary>
///   Wire protocol close codes (RFC 6455 reserved 4000–4999).
/// </summary>
internal static class CloseCodes
{
    public const int AuthFailed = 4401;
    public const int ProtocolViolation = 4400;
}

/// <summary>
///   Canonical JSON serializer options used by both server and tests.
///   camelCase out; lenient read.
/// </summary>
internal static class Json
{
    public static readonly JsonSerializerOptions Options = new()
    {
        PropertyNameCaseInsensitive = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };
}
