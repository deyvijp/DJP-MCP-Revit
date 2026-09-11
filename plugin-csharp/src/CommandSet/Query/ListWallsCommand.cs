using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

internal sealed class ListWallsCommand : IDjpCommand
{
    public string Name => "Query.ListWalls";

    public string Description =>
        "Lists walls in the active document with start/end XY (meters), length, type, and level.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var walls = new FilteredElementCollector(doc)
            .OfClass(typeof(Wall))
            .Cast<Wall>()
            .Select(w =>
            {
                var loc = w.Location as LocationCurve;
                var curve = loc?.Curve;
                double? lenM = curve is null ? null : ToM(curve.Length);
                var p0 = curve?.GetEndPoint(0);
                var p1 = curve?.GetEndPoint(1);
                return new
                {
                    id = w.Id.Value,
                    type_name = w.Name,
                    length_m = lenM,
                    level_id = w.LevelId.Value,
                    start = p0 is null ? null : new { x = ToM(p0.X), y = ToM(p0.Y) },
                    end = p1 is null ? null : new { x = ToM(p1.X), y = ToM(p1.Y) },
                };
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = walls.Count, walls }, Json.Options);
    }

    private static double ToM(double feet) =>
        UnitUtils.ConvertFromInternalUnits(feet, UnitTypeId.Meters);
}
