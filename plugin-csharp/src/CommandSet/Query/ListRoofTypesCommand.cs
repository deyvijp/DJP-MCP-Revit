using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Lists every <see cref="RoofType"/> defined in the active document
///   (basic roofs, sloped glazing, etc.). Read-only — no Transaction. Used by
///   <c>Architecture.CreateRoof</c> so the agent can pick a real type name in
///   the user's locale (e.g. "Genérico - 400 mm") before creating the roof.
/// </summary>
internal sealed class ListRoofTypesCommand : IDjpCommand
{
    public string Name => "Query.ListRoofTypes";

    public string Description =>
        "Lists all RoofTypes in the active document. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(RoofType))
            .Cast<RoofType>()
            .OrderBy(r => r.FamilyName)
            .ThenBy(r => r.Name)
            .Select(r => new
            {
                id = r.Id.Value,
                type_name = r.Name,
                family_name = r.FamilyName,
                is_curved = IsCurved(r),
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = types.Count, types }, Json.Options);
    }

    // FamilyName "Sloped Glazing" / curved-edge roof families surface as curved.
    // We can't reliably introspect a RoofType's geometry without an instance,
    // so we expose the FamilyName-based hint and let the caller decide.
    private static bool IsCurved(RoofType r)
    {
        var fam = r.FamilyName ?? string.Empty;
        return fam.IndexOf("curved", StringComparison.OrdinalIgnoreCase) >= 0
            || fam.IndexOf("glazing", StringComparison.OrdinalIgnoreCase) >= 0;
    }
}
