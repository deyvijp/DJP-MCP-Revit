using System.Linq;
using System.Text.Json;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Access;

/// <summary>
///   Enumerates every <see cref="IDjpCommand"/> currently in the registry.
///   Lets the orchestrator (and the LLM) discover what the plugin can do at
///   runtime rather than hard-coding the list on the Python side.
/// </summary>
internal sealed class ListCommandsCommand : IDjpCommand
{
    public string Name => "System.ListCommands";

    public string Description =>
        "Enumerates all registered command names and descriptions. Read-only, no Transaction.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var items = CommandRegistry.All
            .Select(c => new { name = c.Name, description = c.Description })
            .ToArray();
        return JsonSerializer.Serialize(new { count = items.Length, commands = items }, Json.Options);
    }
}
