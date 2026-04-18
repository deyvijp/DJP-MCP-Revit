using Autodesk.Revit.DB;

namespace DJPMCP.Plugin.Shared;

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
    ///   Execute the command against a live Revit document.
    ///   Implementations MUST wrap Revit API writes in a Transaction with rollback on exception.
    /// </summary>
    /// <param name="doc">Active Revit document.</param>
    /// <param name="payloadJson">JSON string with tool arguments.</param>
    /// <returns>JSON string with the result payload.</returns>
    string Execute(Document doc, string payloadJson);
}
