using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Returns the <see cref="Room"/> at a 2D point (if any), and a list of
///   walls whose location curve passes within <c>radius_m</c> of the point.
///   Used by the agent to introspect what it already placed before proposing
///   moves or deletions.
/// </summary>
internal sealed class GetElementAtCommand : IDjpCommand
{
    public string Name => "Query.GetElementAt";

    public string Description =>
        "Returns Room at a point (if any) and walls within a radius. " +
        "Params: x, y (meters), radius_m=0.3, level_name?";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<QueryParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        var xFt = UnitUtils.ConvertToInternalUnits(args.X, UnitTypeId.Meters);
        var yFt = UnitUtils.ConvertToInternalUnits(args.Y, UnitTypeId.Meters);
        var radiusFt = UnitUtils.ConvertToInternalUnits(args.RadiusM, UnitTypeId.Meters);
        var point = new XYZ(xFt, yFt, 0.3);  // slightly above floor to ensure inside room volume

        object? roomInfo = null;
        var room = doc.GetRoomAtPoint(point);
        if (room is not null)
        {
            roomInfo = new
            {
                id = room.Id.Value,
                name = room.Name,
                number = room.Number,
                area_m2 = UnitUtils.ConvertFromInternalUnits(room.Area, UnitTypeId.SquareMeters),
            };
        }

        var nearbyWalls = new List<object>();
        foreach (Wall w in new FilteredElementCollector(doc).OfClass(typeof(Wall)))
        {
            if (w.Location is not LocationCurve loc) continue;
            var curve = loc.Curve;
            var proj = curve.Project(new XYZ(xFt, yFt, 0));
            if (proj is null) continue;
            if (proj.Distance <= radiusFt)
            {
                nearbyWalls.Add(new
                {
                    id = w.Id.Value,
                    type_name = w.Name,
                    distance_m = UnitUtils.ConvertFromInternalUnits(proj.Distance, UnitTypeId.Meters),
                    length_m = UnitUtils.ConvertFromInternalUnits(curve.Length, UnitTypeId.Meters),
                });
            }
        }

        return JsonSerializer.Serialize(new
        {
            query_point = new { x = args.X, y = args.Y },
            room = roomInfo,
            walls_within_radius = nearbyWalls,
            radius_m = args.RadiusM,
        }, Json.Options);
    }

    private sealed class QueryParams
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("radius_m")] public double RadiusM { get; set; } = 0.3;
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
    }
}
