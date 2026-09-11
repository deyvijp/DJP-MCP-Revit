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
///   Semantic room context: for a target 2D bbox, identifies facade sides
///   (exterior, no neighbour), interior sides (adjacent to another room),
///   the adjacent rooms themselves, and whether there are plumbing/electrical
///   clues nearby (via simple heuristics).
///
///   This is the "adyacencia" layer: the layout engine uses it to decide
///   e.g. "place the bathroom's wet wall against the one that already shares
///   plumbing with the kitchen" or "put the bedroom window on the facade".
/// </summary>
internal sealed class GetRoomContextCommand : IDjpCommand
{
    public string Name => "Query.GetRoomContext";

    public string Description =>
        "Return adjacency context for a 2D bbox: which cardinal sides are "
        + "facade vs interior, what rooms are adjacent, plumbing hints. "
        + "Params: x_min, y_min, x_max, y_max, level_name?.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<ContextParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        Level? level = null;
        if (!string.IsNullOrWhiteSpace(args.LevelName))
        {
            level = new FilteredElementCollector(doc).OfClass(typeof(Level))
                .Cast<Level>()
                .FirstOrDefault(l => string.Equals(
                    l.Name, args.LevelName, StringComparison.OrdinalIgnoreCase));
            if (level == null)
                throw new InvalidOperationException($"Level '{args.LevelName}' not found.");
        }

        // 4 cardinal probes, each 15cm outside the bbox center of that side.
        double cx = (args.XMin + args.XMax) / 2;
        double cy = (args.YMin + args.YMax) / 2;
        double probeStep = 0.15 / FT_TO_M;  // 15cm in feet

        var probes = new[]
        {
            ("north", new XYZ(cx / FT_TO_M, args.YMax / FT_TO_M + probeStep, 0)),
            ("south", new XYZ(cx / FT_TO_M, args.YMin / FT_TO_M - probeStep, 0)),
            ("east",  new XYZ(args.XMax / FT_TO_M + probeStep, cy / FT_TO_M, 0)),
            ("west",  new XYZ(args.XMin / FT_TO_M - probeStep, cy / FT_TO_M, 0)),
        };

        var rooms = new List<Room>();
        foreach (var el in new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms))
        {
            if (el is not Room r) continue;
            if (r.Area < 0.01) continue;
            if (level != null && r.LevelId != level.Id) continue;
            rooms.Add(r);
        }

        var cardinalInfo = new Dictionary<string, object>();
        var adjacentRooms = new Dictionary<long, object>();
        var facadeSides = new List<string>();
        var interiorSides = new List<string>();

        foreach (var (side, probe) in probes)
        {
            Room? hit = null;
            foreach (var r in rooms)
            {
                if (r.IsPointInRoom(probe))
                {
                    hit = r;
                    break;
                }
            }

            if (hit == null)
            {
                facadeSides.Add(side);
                cardinalInfo[side] = new { is_exterior = true, adjacent_room_id = (long?)null };
            }
            else
            {
                interiorSides.Add(side);
                cardinalInfo[side] = new
                {
                    is_exterior = false,
                    adjacent_room_id = hit.Id.Value,
                    adjacent_room_name = hit.Name,
                };
                adjacentRooms[hit.Id.Value] = new
                {
                    room_id = hit.Id.Value,
                    name = hit.Name,
                    area_m2 = Math.Round(hit.Area * FT2_TO_M2, 3),
                    touches_side = side,
                };
            }
        }

        // Plumbing hint: any PlumbingFixture within 2m of the bbox?
        // This helps "share the wet wall / column with the adjacent bathroom/kitchen".
        var plumbingNearby = new List<object>();
        foreach (FamilyInstance inst in new FilteredElementCollector(doc)
            .OfCategory(BuiltInCategory.OST_PlumbingFixtures)
            .OfClass(typeof(FamilyInstance)).Cast<FamilyInstance>())
        {
            if (level != null)
            {
                var lvlParam = inst.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM);
                if (lvlParam != null && lvlParam.AsElementId() != level.Id) continue;
            }
            var lp = (inst.Location as LocationPoint)?.Point;
            if (lp == null) continue;
            double pxM = lp.X * FT_TO_M, pyM = lp.Y * FT_TO_M;
            // Distance to the bbox.
            double ddx = Math.Max(0, Math.Max(args.XMin - pxM, pxM - args.XMax));
            double ddy = Math.Max(0, Math.Max(args.YMin - pyM, pyM - args.YMax));
            double dist = Math.Sqrt(ddx * ddx + ddy * ddy);
            if (dist > 2.0) continue;
            plumbingNearby.Add(new
            {
                id = inst.Id.Value,
                family = inst.Symbol?.FamilyName,
                type = inst.Symbol?.Name,
                distance_m = Math.Round(dist, 3),
                location = new { x = Math.Round(pxM, 3), y = Math.Round(pyM, 3) },
            });
        }

        return JsonSerializer.Serialize(new
        {
            bbox_m = new { x_min = args.XMin, y_min = args.YMin, x_max = args.XMax, y_max = args.YMax },
            level = level?.Name,
            cardinal = cardinalInfo,
            facade_sides = facadeSides,
            interior_sides = interiorSides,
            adjacent_rooms = adjacentRooms.Values.ToList(),
            plumbing_nearby = plumbingNearby,
        }, Json.Options);
    }

    private const double FT_TO_M = 0.3048;
    private const double FT2_TO_M2 = FT_TO_M * FT_TO_M;

    private sealed class ContextParams
    {
        [JsonPropertyName("x_min")] public double XMin { get; set; }
        [JsonPropertyName("y_min")] public double YMin { get; set; }
        [JsonPropertyName("x_max")] public double XMax { get; set; }
        [JsonPropertyName("y_max")] public double YMax { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
    }
}
