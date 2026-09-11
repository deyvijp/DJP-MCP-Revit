using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.View;

/// <summary>
///   Read-only enumeration of every <see cref="ViewSheet"/> in the active
///   document with id, number, name and the count of viewports already
///   placed on it. Used by the orchestrator to discover available sheets
///   before <c>Annotation.PlaceViewOnSheet</c>.
/// </summary>
internal sealed class ListSheetsCommand : IDjpCommand
{
    public string Name => "Query.ListSheets";

    public string Description =>
        "Lists all ViewSheets with id, number, name and placed view count. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var viewports = new FilteredElementCollector(doc)
            .OfClass(typeof(Viewport))
            .Cast<Viewport>()
            .GroupBy(vp => vp.SheetId.Value)
            .ToDictionary(g => g.Key, g => g.Count());

        var sheets = new FilteredElementCollector(doc)
            .OfClass(typeof(ViewSheet))
            .Cast<ViewSheet>()
            .OrderBy(s => s.SheetNumber, StringComparer.OrdinalIgnoreCase)
            .Select(s => new
            {
                element_id = s.Id.Value,
                number = s.SheetNumber,
                name = s.Name,
                placed_view_count = viewports.TryGetValue(s.Id.Value, out var n) ? n : 0,
                is_placeholder = s.IsPlaceholder,
            })
            .ToList();

        return JsonSerializer.Serialize(new
        {
            count = sheets.Count,
            sheets,
        }, Json.Options);
    }
}
