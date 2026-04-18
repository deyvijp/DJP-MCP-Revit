using System;
using System.Text.Json;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Access;

/// <summary>
///   Cheapest possible round-trip. Read-only, no Transaction. Works whether
///   or not a document is open — the orchestrator uses this both as a health
///   probe and to surface "no active document" situations to the user.
/// </summary>
internal sealed class PingCommand : IDjpCommand
{
    public string Name => "System.Ping";

    public string Description =>
        "Returns Revit version, build, and active document title. Read-only, no Transaction.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var app = ctx.UiApp.Application;
        var response = new
        {
            ok = true,
            revit_version = app.VersionNumber,
            revit_build = app.VersionBuild,
            revit_language = app.Language.ToString(),
            has_active_document = ctx.Document is not null,
            document_title = ctx.Document?.Title,
            document_path = ctx.Document?.PathName,
            server_time_utc = DateTime.UtcNow.ToString("o"),
        };
        return JsonSerializer.Serialize(response, Json.Options);
    }
}
