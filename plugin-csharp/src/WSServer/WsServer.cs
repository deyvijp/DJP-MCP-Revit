using System;
using System.Collections.Concurrent;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using DJPMCP.Plugin.Addin;
using Fleck;

namespace DJPMCP.Plugin.WSServer;

/// <summary>
///   WebSocket server embedded in the Revit plugin.
///   Accepts a single authenticated client at a time (LLM orchestrator), keeps the
///   connection alive with a ping/pong heartbeat, and forwards command requests to
///   the <see cref="OnCommandRequest"/> delegate that Fase C wires to the
///   <c>RevitDispatcher</c>. Protocol details live in <c>docs/architecture.md</c>.
/// </summary>
internal sealed class WsServer
{
    private readonly string _url;
    private readonly string _expectedToken;
    private readonly ConcurrentDictionary<Guid, WsSession> _sessions = new();
    private WebSocketServer? _server;

    public WsServer(string url, string expectedToken)
    {
        _url = url ?? throw new ArgumentNullException(nameof(url));
        _expectedToken = expectedToken ?? throw new ArgumentNullException(nameof(expectedToken));
    }

    /// <summary>
    ///   Callback invoked for every authenticated command frame. Wired by
    ///   <c>DjpApplication.OnStartup</c> to <c>RevitDispatcher.EnqueueAsync</c>
    ///   so commands run on Revit's UI thread via <c>ExternalEvent</c>.
    ///   Returning a JSON string becomes the <c>result</c> payload; throwing becomes
    ///   an <c>error</c> envelope.
    /// </summary>
    public Func<CommandRequest, Task<string>>? OnCommandRequest { get; set; }

    public bool IsRunning => _server is not null;

    public int SessionCount => _sessions.Count;

    public void Start()
    {
        if (_server is not null)
        {
            Logger.Warn("WsServer.Start called while already running; ignored.");
            return;
        }

        FleckLog.Level = LogLevel.Warn;
        FleckLog.LogAction = (level, msg, ex) =>
        {
            if (level >= LogLevel.Warn)
            {
                Logger.Warn($"Fleck: {msg}{(ex is null ? "" : $" | {ex.GetType().Name}: {ex.Message}")}");
            }
        };

        _server = new WebSocketServer(_url) { RestartAfterListenError = true };
        _server.Start(socket =>
        {
            socket.OnOpen = () => OnOpen(socket);
            socket.OnClose = () => OnClose(socket);
            socket.OnError = ex => OnError(socket, ex);
            socket.OnMessage = msg => OnMessage(socket, msg);
        });

        Logger.Info($"WsServer started on {_url}");
    }

    public void Stop()
    {
        if (_server is null)
        {
            return;
        }

        foreach (var session in _sessions.Values)
        {
            try { session.Socket.Close(); } catch { /* best-effort */ }
        }
        _sessions.Clear();

        try
        {
            _server.Dispose();
        }
        catch (Exception ex)
        {
            Logger.Warn($"Error disposing WsServer: {ex.Message}");
        }
        _server = null;
        Logger.Info("WsServer stopped.");
    }

    private void OnOpen(IWebSocketConnection socket)
    {
        var session = new WsSession(socket);
        _sessions[socket.ConnectionInfo.Id] = session;
        Logger.Info($"WS open id={socket.ConnectionInfo.Id} from {socket.ConnectionInfo.ClientIpAddress}");
    }

    private void OnClose(IWebSocketConnection socket)
    {
        if (_sessions.TryRemove(socket.ConnectionInfo.Id, out var session))
        {
            session.Dispose();
        }
        Logger.Info($"WS close id={socket.ConnectionInfo.Id}");
    }

    private void OnError(IWebSocketConnection socket, Exception ex)
    {
        Logger.Warn($"WS error id={socket.ConnectionInfo.Id}: {ex.GetType().Name}: {ex.Message}");
    }

    private void OnMessage(IWebSocketConnection socket, string message)
    {
        if (!_sessions.TryGetValue(socket.ConnectionInfo.Id, out var session))
        {
            return;
        }

        JsonDocument doc;
        try
        {
            doc = JsonDocument.Parse(message);
        }
        catch (JsonException ex)
        {
            Logger.Warn($"WS malformed frame id={socket.ConnectionInfo.Id}: {ex.Message}");
            socket.Close(CloseCodes.ProtocolViolation);
            return;
        }

        using (doc)
        {
            var root = doc.RootElement;

            if (root.TryGetProperty("type", out var typeEl) && typeEl.ValueKind == JsonValueKind.String)
            {
                HandleControl(session, typeEl.GetString()!, root);
                return;
            }

            if (!session.Authenticated)
            {
                Logger.Warn($"WS unauthenticated command rejected id={socket.ConnectionInfo.Id}");
                socket.Close(CloseCodes.AuthFailed);
                return;
            }

            HandleCommand(session, root);
        }
    }

    private void HandleControl(WsSession session, string type, JsonElement root)
    {
        switch (type)
        {
            case "hello":
                var token = root.TryGetProperty("token", out var t) && t.ValueKind == JsonValueKind.String
                    ? t.GetString()
                    : null;
                if (!string.Equals(token, _expectedToken, StringComparison.Ordinal))
                {
                    Logger.Warn($"WS auth failed id={session.Socket.ConnectionInfo.Id}");
                    session.Socket.Close(CloseCodes.AuthFailed);
                    return;
                }
                session.MarkAuthenticated();
                Logger.Info($"WS auth OK id={session.Socket.ConnectionInfo.Id}");
                session.Socket.Send("{\"type\":\"hello_ok\"}");
                return;

            case "ping":
                session.Socket.Send("{\"type\":\"pong\"}");
                return;

            case "pong":
                session.MarkAlive();
                return;

            default:
                Logger.Warn($"WS unknown control type='{type}' id={session.Socket.ConnectionInfo.Id}");
                return;
        }
    }

    private void HandleCommand(WsSession session, JsonElement root)
    {
        CommandRequest? request;
        try
        {
            request = root.Deserialize<CommandRequest>(Json.Options);
        }
        catch (JsonException ex)
        {
            Logger.Warn($"WS bad command frame id={session.Socket.ConnectionInfo.Id}: {ex.Message}");
            return;
        }

        if (request is null || string.IsNullOrEmpty(request.Id) || string.IsNullOrEmpty(request.Method))
        {
            SendError(session, request?.Id ?? "", "BAD_REQUEST", "Missing id or method");
            return;
        }

        // Pin non-null locals so net48's lack of NotNullWhen annotations on
        // string.IsNullOrEmpty doesn't force null-forgiving at every call site.
        var requestId = request.Id!;
        var requestMethod = request.Method!;

        var handler = OnCommandRequest;
        if (handler is null)
        {
            SendError(session, requestId, "NOT_IMPLEMENTED", "Command dispatcher not wired.");
            return;
        }

        // Hand off to a task so the Fleck I/O thread is never blocked waiting
        // for Revit's UI thread to drain the ExternalEvent queue.
        _ = Task.Run(async () =>
        {
            try
            {
                var resultJson = await handler(request).ConfigureAwait(false);
                if (!session.Socket.IsAvailable)
                {
                    Logger.Warn($"Client disconnected before response for id={requestId}");
                    return;
                }
                var envelope = $"{{\"id\":{JsonSerializer.Serialize(requestId)},\"result\":{resultJson}}}";
                await session.Socket.Send(envelope).ConfigureAwait(false);
            }
            catch (CommandNotFoundException ex)
            {
                SendError(session, requestId, "UNKNOWN_COMMAND", ex.Message);
            }
            catch (Exception ex)
            {
                Logger.Error($"Command '{requestMethod}' threw", ex);
                SendError(session, requestId, "COMMAND_FAILED", $"{ex.GetType().Name}: {ex.Message}");
            }
        });
    }

    private static void SendError(WsSession session, string id, string code, string message)
    {
        if (!session.Socket.IsAvailable) return;
        var payload = new
        {
            id,
            error = new ErrorPayload { Code = code, Message = message },
        };
        session.Socket.Send(JsonSerializer.Serialize(payload, Json.Options));
    }
}

/// <summary>
///   Per-connection state. Tracks auth status and the last-seen timestamp so
///   Fase C can add an idle watchdog without reworking the transport.
/// </summary>
internal sealed class WsSession : IDisposable
{
    public IWebSocketConnection Socket { get; }
    public bool Authenticated { get; private set; }
    public DateTime LastSeenUtc { get; private set; } = DateTime.UtcNow;

    private int _disposed;

    public WsSession(IWebSocketConnection socket)
    {
        Socket = socket;
    }

    public void MarkAuthenticated()
    {
        Authenticated = true;
        LastSeenUtc = DateTime.UtcNow;
    }

    public void MarkAlive() => LastSeenUtc = DateTime.UtcNow;

    public void Dispose()
    {
        if (Interlocked.Exchange(ref _disposed, 1) == 1) return;
    }
}
