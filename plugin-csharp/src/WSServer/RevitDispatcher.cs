using System;
using System.Collections.Concurrent;
using System.Text.Json;
using System.Threading.Tasks;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;

namespace DJPMCP.Plugin.WSServer;

/// <summary>
///   Marshals incoming command requests from the WS I/O thread onto Revit's
///   UI thread via <see cref="ExternalEvent"/>. Revit's API is not thread-safe
///   and refuses mutations from anywhere else.
///   Must be instantiated on the UI thread (from <c>OnStartup</c>).
/// </summary>
internal sealed class RevitDispatcher : IExternalEventHandler
{
    private readonly ConcurrentQueue<Pending> _queue = new();
    private readonly ExternalEvent _event;

    public RevitDispatcher()
    {
        _event = ExternalEvent.Create(this);
    }

    public Task<string> EnqueueAsync(CommandRequest request)
    {
        var pending = new Pending(request);
        _queue.Enqueue(pending);
        _event.Raise();
        return pending.Tcs.Task;
    }

    public void Execute(UIApplication app)
    {
        while (_queue.TryDequeue(out var pending))
        {
            try
            {
                var result = Run(app, pending.Request);
                pending.Tcs.TrySetResult(result);
            }
            catch (Exception ex)
            {
                pending.Tcs.TrySetException(ex);
            }
        }
    }

    public string GetName() => "DJPMCP.Dispatcher";

    private static string Run(UIApplication app, CommandRequest request)
    {
        var method = request.Method ?? throw new InvalidOperationException("Missing method.");
        if (!CommandRegistry.TryGet(method, out var command) || command is null)
        {
            throw new CommandNotFoundException(method);
        }

        var ctx = new CommandContext(app, app.ActiveUIDocument?.Document);
        var payload = request.Params.ValueKind == JsonValueKind.Undefined
            ? "{}"
            : request.Params.GetRawText();

        Logger.Info($"Executing '{method}' (doc={ctx.Document?.Title ?? "<none>"})");
        return command.Execute(ctx, payload);
    }

    private sealed class Pending
    {
        public CommandRequest Request { get; }
        public TaskCompletionSource<string> Tcs { get; } = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public Pending(CommandRequest request) => Request = request;
    }
}

/// <summary>
///   Raised by <see cref="RevitDispatcher"/> when a request names a command
///   that is not in the registry. Surfaced to the client as error code
///   <c>UNKNOWN_COMMAND</c>.
/// </summary>
internal sealed class CommandNotFoundException : Exception
{
    public string CommandName { get; }

    public CommandNotFoundException(string name)
        : base($"Unknown command: '{name}'. Use System.ListCommands to discover available commands.")
    {
        CommandName = name;
    }
}
