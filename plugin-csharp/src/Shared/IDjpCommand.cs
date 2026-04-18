using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Shared;

/// <summary>
///   Per-request context handed to <see cref="IDjpCommand.Execute"/>.
///   <see cref="Document"/> is nullable because read-only commands such as
///   <c>System.Ping</c> should work even without an active document open.
///   Kept as a plain class (not a record) for compatibility with the .NET
///   Framework 4.8 target used by Revit 2024.
/// </summary>
public sealed class CommandContext
{
    public UIApplication UiApp { get; }
    public Document? Document { get; }

    public CommandContext(UIApplication uiApp, Document? document)
    {
        UiApp = uiApp;
        Document = document;
    }
}

/// <summary>
///   Contract implemented by every hot-loadable command in CommandSet.
///   Serialize inputs/outputs as JSON (System.Text.Json) so the WS layer stays agnostic.
/// </summary>
public interface IDjpCommand
{
    /// <summary>Stable name surfaced to the orchestrator, e.g. "Quantities.WallsByLevel".</summary>
    string Name { get; }

    /// <summary>One-line description used when listing commands to the LLM.</summary>
    string Description { get; }

    /// <summary>
    ///   Execute the command against a live Revit session.
    ///   Implementations MUST wrap Revit API writes in a Transaction with rollback on exception.
    ///   Always invoked on Revit's UI thread (via <c>RevitDispatcher</c>/<c>ExternalEvent</c>),
    ///   so the Revit API is safe to touch directly — no further marshalling required.
    /// </summary>
    /// <param name="ctx">Active Revit UI application and (optional) active document.</param>
    /// <param name="payloadJson">JSON string with tool arguments.</param>
    /// <returns>JSON string with the result payload.</returns>
    string Execute(CommandContext ctx, string payloadJson);
}
