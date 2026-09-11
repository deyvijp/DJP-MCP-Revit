using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Returns the list of elements whose bounding box intersects a given 2D
///   rectangle (optionally restricted to a level). Use as a pre-flight check
///   before creating a new construction (bedroom, bathroom, …) to avoid
///   stamping on top of existing walls or furniture — a mistake that bit us
///   repeatedly on 2026-04-19.
/// </summary>
internal sealed class IsZoneEmptyCommand : IDjpCommand
{
    public string Name => "Query.IsZoneEmpty";

    public string Description =>
        "Check whether a 2D rectangle is free of existing elements. " +
        "Params: x_min, y_min, x_max, y_max, level_name?, categories? (default: Walls + FamilyInstances).";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<ZoneParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        double xMinFt = ToFeet(args.XMin);
        double yMinFt = ToFeet(args.YMin);
        double xMaxFt = ToFeet(args.XMax);
        double yMaxFt = ToFeet(args.YMax);

        Level? level = null;
        if (!string.IsNullOrWhiteSpace(args.LevelName))
        {
            level = new FilteredElementCollector(doc).OfClass(typeof(Level))
                .Cast<Level>()
                .FirstOrDefault(l => string.Equals(l.Name, args.LevelName, StringComparison.OrdinalIgnoreCase));
        }

        var categories = args.Categories?.Count > 0
            ? args.Categories
            : new List<string> { "OST_Walls", "OST_Furniture", "OST_Windows", "OST_Doors",
                "OST_PlumbingFixtures", "OST_ElectricalEquipment", "OST_Floors", "OST_Stairs" };

        var hits = new List<object>();
        foreach (var catName in categories)
        {
            if (!Enum.TryParse<BuiltInCategory>(catName, out var bic)) continue;
            var collector = new FilteredElementCollector(doc)
                .OfCategory(bic)
                .WhereElementIsNotElementType();

            foreach (var el in collector)
            {
                if (level != null)
                {
                    // Best-effort level filter via common parameters
                    var lvlParam = el.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM)
                        ?? el.get_Parameter(BuiltInParameter.SCHEDULE_LEVEL_PARAM)
                        ?? el.get_Parameter(BuiltInParameter.WALL_BASE_CONSTRAINT);
                    if (lvlParam != null && lvlParam.StorageType == StorageType.ElementId
                        && lvlParam.AsElementId() != level.Id)
                    {
                        continue;
                    }
                }

                var bb = el.get_BoundingBox(null);
                if (bb == null) continue;

                // 2D overlap test (ignore Z)
                if (bb.Max.X < xMinFt || bb.Min.X > xMaxFt) continue;
                if (bb.Max.Y < yMinFt || bb.Min.Y > yMaxFt) continue;

                hits.Add(new
                {
                    id = el.Id.Value,
                    category = el.Category?.Name,
                    type = el.Name,
                    bbox = new
                    {
                        min = new { x = M(bb.Min.X), y = M(bb.Min.Y) },
                        max = new { x = M(bb.Max.X), y = M(bb.Max.Y) },
                    },
                });

                if (hits.Count > 50) break;  // enough to prove the zone isn't empty
            }
            if (hits.Count > 50) break;
        }

        return JsonSerializer.Serialize(new
        {
            is_empty = hits.Count == 0,
            hit_count = hits.Count,
            hits,
            zone = new { x_min = args.XMin, y_min = args.YMin, x_max = args.XMax, y_max = args.YMax, level_name = args.LevelName },
        }, Json.Options);
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);
    private static double M(double feet) =>
        UnitUtils.ConvertFromInternalUnits(feet, UnitTypeId.Meters);

    private sealed class ZoneParams
    {
        [JsonPropertyName("x_min")] public double XMin { get; set; }
        [JsonPropertyName("y_min")] public double YMin { get; set; }
        [JsonPropertyName("x_max")] public double XMax { get; set; }
        [JsonPropertyName("y_max")] public double YMax { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("categories")] public List<string>? Categories { get; set; }
    }
}
