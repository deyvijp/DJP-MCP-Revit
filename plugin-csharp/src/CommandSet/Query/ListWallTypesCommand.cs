using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Lists every <see cref="WallType"/> defined in the active document
///   (Basic, Stacked, Curtain). Read-only. Used by the MCP resource
///   <c>revit://wall_types</c> so the LLM can pick a real type name before
///   calling <c>Architecture.CreateWall</c>, matching the user's locale
///   (e.g. "15CM", "Partición con capa de yeso").
/// </summary>
internal sealed class ListWallTypesCommand : IDjpCommand
{
    public string Name => "Query.ListWallTypes";

    public string Description =>
        "Lists all WallTypes in the active document. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(WallType))
            .Cast<WallType>()
            .OrderBy(w => w.Kind.ToString())
            .ThenBy(w => w.Name)
            .Select(w => new
            {
                id = w.Id.Value,
                type_name = w.Name,
                kind = w.Kind.ToString(),
                width_m = SafeWidthMeters(w),
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = types.Count, types }, Json.Options);
    }

    // CurtainWall/StackedWall throw when Width is accessed — return null for those.
    private static double? SafeWidthMeters(WallType w)
    {
        try
        {
            if (w.Kind != WallKind.Basic) return null;
            return UnitUtils.ConvertFromInternalUnits(w.Width, UnitTypeId.Meters);
        }
        catch
        {
            return null;
        }
    }
}
