using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;
using DJPMCP.Plugin.Shared;

namespace DJPMCP.Plugin.WSServer;

/// <summary>
///   Process-wide registry of <see cref="IDjpCommand"/> instances keyed by
///   <see cref="IDjpCommand.Name"/>. Thread-safe; populated once during
///   <c>DjpApplication.OnStartup</c> before the WS server accepts connections.
/// </summary>
internal static class CommandRegistry
{
    private static readonly ConcurrentDictionary<string, IDjpCommand> _commands =
        new(StringComparer.Ordinal);

    public static void Register(IDjpCommand command)
    {
        if (command is null) throw new ArgumentNullException(nameof(command));
        if (string.IsNullOrWhiteSpace(command.Name))
        {
            throw new ArgumentException("IDjpCommand.Name must be non-empty.", nameof(command));
        }
        if (!_commands.TryAdd(command.Name, command))
        {
            throw new InvalidOperationException($"Command '{command.Name}' already registered.");
        }
    }

    public static bool TryGet(string name, out IDjpCommand? command)
        => _commands.TryGetValue(name, out command);

    public static IReadOnlyCollection<IDjpCommand> All
        => _commands.Values.OrderBy(c => c.Name, StringComparer.Ordinal).ToList();

    public static int Count => _commands.Count;

    internal static void Clear() => _commands.Clear();
}
