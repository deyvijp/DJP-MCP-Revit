using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

internal sealed class GetDocumentInfoCommand : IDjpCommand
{
    public string Name => "Query.GetDocumentInfo";

    public string Description =>
        "Returns document title, path, units, active view name, level list.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level))
            .Cast<Level>()
            .OrderBy(l => l.Elevation)
            .Select(l => new
            {
                id = l.Id.Value,
                name = l.Name,
                elevation_m = UnitUtils.ConvertFromInternalUnits(l.Elevation, UnitTypeId.Meters),
            })
            .ToList();

        var lengthUnit = doc.GetUnits().GetFormatOptions(SpecTypeId.Length).GetUnitTypeId();

        return JsonSerializer.Serialize(new
        {
            title = doc.Title,
            path = doc.PathName,
            active_view_name = doc.ActiveView?.Name,
            active_view_id = doc.ActiveView?.Id.Value,
            length_unit = lengthUnit.TypeId,
            level_count = levels.Count,
            levels,
        }, Json.Options);
    }
}
