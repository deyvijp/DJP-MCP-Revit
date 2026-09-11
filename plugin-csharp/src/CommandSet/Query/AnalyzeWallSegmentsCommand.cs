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
///   Identifies the walls that can host openings (doors/windows) inside a
///   2D bounding box and annotates each with flags the LLM needs to reason:
///   is the wall exterior (facade) or interior (adjacent to another room)?
///   load-bearing (thickness hint)? how much length is still free after the
///   openings it already hosts?
///
///   This is the "zonas de anclaje" layer: instead of letting the LLM pick
///   (x, y) at random, the layout engine asks here for the candidate
///   segments and their properties — and chooses among validated options.
/// </summary>
internal sealed class AnalyzeWallSegmentsCommand : IDjpCommand
{
    public string Name => "Query.AnalyzeWallSegments";

    public string Description =>
        "Return walls near the bbox with flags: cardinal side, is_exterior, "
        + "is_load_bearing_hint, can_host_door/window, available_length_m. "
        + "Params: x_min, y_min, x_max, y_max, level_name?, margin_m?=0.10.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<AnalyzeParams>(payloadJson, Json.Options)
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

        double margin = args.MarginM > 0 ? args.MarginM : 0.10;
        double xMin = args.XMin - margin, yMin = args.YMin - margin;
        double xMax = args.XMax + margin, yMax = args.YMax + margin;

        // Collect rooms on this level to compute adjacency.
        var rooms = new List<Room>();
        var roomCollector = new FilteredElementCollector(doc)
            .OfCategory(BuiltInCategory.OST_Rooms);
        foreach (var el in roomCollector)
        {
            if (el is not Room r) continue;
            if (r.Area < 0.01) continue;
            if (level != null && r.LevelId != level.Id) continue;
            rooms.Add(r);
        }

        // Collect openings to know how much length is already used.
        var openings = new List<(ElementId hostWallId, double offset, double width)>();
        foreach (var bic in new[] { BuiltInCategory.OST_Doors, BuiltInCategory.OST_Windows })
        {
            foreach (FamilyInstance inst in new FilteredElementCollector(doc)
                .OfCategory(bic).OfClass(typeof(FamilyInstance)).Cast<FamilyInstance>())
            {
                if (inst.Host is not Wall w) continue;
                var widthParam = inst.Symbol?.get_Parameter(BuiltInParameter.FURNITURE_WIDTH)
                                 ?? inst.Symbol?.get_Parameter(BuiltInParameter.DOOR_WIDTH)
                                 ?? inst.Symbol?.get_Parameter(BuiltInParameter.GENERIC_WIDTH);
                double width = widthParam?.AsDouble() ?? 0.8 / FT_TO_M;
                var lp = (inst.Location as LocationPoint)?.Point;
                if (lp == null) continue;
                // Compute offset of opening center along the wall's curve.
                var curve = (w.Location as LocationCurve)?.Curve;
                if (curve == null) continue;
                var start = curve.GetEndPoint(0);
                var along = (lp - start).DotProduct(
                    (curve.GetEndPoint(1) - start).Normalize());
                openings.Add((w.Id, along, width));
            }
        }

        var segments = new List<object>();
        var wallCollector = new FilteredElementCollector(doc).OfClass(typeof(Wall));
        if (level != null)
            wallCollector = wallCollector.WherePasses(new ElementLevelFilter(level.Id));

        foreach (Wall w in wallCollector.Cast<Wall>())
        {
            if (w.Location is not LocationCurve lc) continue;
            var curve = lc.Curve;
            if (curve == null) continue;

            var s = curve.GetEndPoint(0);
            var e = curve.GetEndPoint(1);
            double sxM = s.X * FT_TO_M, syM = s.Y * FT_TO_M;
            double exM = e.X * FT_TO_M, eyM = e.Y * FT_TO_M;

            // Filter by bbox: wall is 'near the bbox' if any endpoint is inside
            // (with margin) OR the wall bbox overlaps our bbox.
            double wMinX = Math.Min(sxM, exM), wMaxX = Math.Max(sxM, exM);
            double wMinY = Math.Min(syM, eyM), wMaxY = Math.Max(syM, eyM);
            if (wMaxX < xMin || wMinX > xMax) continue;
            if (wMaxY < yMin || wMinY > yMax) continue;

            double thicknessM = w.Width * FT_TO_M;
            double lengthM = curve.Length * FT_TO_M;

            // Cardinal side inference — simplistic: horizontal walls are N/S,
            // vertical are E/W. Cross-check with bbox center to decide which.
            string cardinal;
            double dx = Math.Abs(exM - sxM), dy = Math.Abs(eyM - syM);
            double cx = (args.XMin + args.XMax) / 2;
            double cy = (args.YMin + args.YMax) / 2;
            double wallCy = (syM + eyM) / 2;
            double wallCx = (sxM + exM) / 2;
            if (dx > dy)
            {
                cardinal = wallCy > cy ? "north" : "south";
            }
            else
            {
                cardinal = wallCx > cx ? "east" : "west";
            }

            // Adjacency: does another room touch the 'outside' of this wall?
            // Heuristic: sample a point just outside the wall (perpendicular
            // to its direction, stepped by thickness + 5cm) and check if any
            // Room boundary contains it.
            var dir = (e - s).Normalize();
            var perp = new XYZ(-dir.Y, dir.X, 0);  // rotate 90° CCW
            // Decide which side is 'outside' relative to the bbox center.
            var midFt = (s + e) * 0.5;
            var probePos = midFt + perp * (w.Width / 2 + 0.15 / FT_TO_M);
            var probeNeg = midFt - perp * (w.Width / 2 + 0.15 / FT_TO_M);
            // Choose the probe that points AWAY from the bbox interior.
            var center3D = new XYZ(cx / FT_TO_M, cy / FT_TO_M, 0);
            var probe = (probePos - center3D).GetLength() > (probeNeg - center3D).GetLength()
                ? probePos : probeNeg;

            ElementId? neighborRoomId = null;
            string? neighborRoomName = null;
            foreach (var r in rooms)
            {
                if (r.IsPointInRoom(new XYZ(probe.X, probe.Y, (s.Z + e.Z) / 2)))
                {
                    neighborRoomId = r.Id;
                    neighborRoomName = r.Name;
                    break;
                }
            }

            bool isExterior = neighborRoomId == null;
            bool isLoadBearingHint = thicknessM >= 0.14;

            // Available length after subtracting existing openings on this wall.
            double usedLength = 0;
            var existingOnThis = new List<object>();
            foreach (var op in openings.Where(o => o.hostWallId == w.Id))
            {
                double widthM = op.width * FT_TO_M;
                usedLength += widthM + 0.20;  // 20cm jamb/margin
                existingOnThis.Add(new
                {
                    offset_m = Math.Round(op.offset * FT_TO_M, 3),
                    width_m = Math.Round(widthM, 3),
                });
            }
            double available = Math.Max(0, lengthM - usedLength);

            segments.Add(new
            {
                wall_id = w.Id.Value,
                wall_type = w.WallType?.Name,
                cardinal,
                start = new { x = Math.Round(sxM, 3), y = Math.Round(syM, 3) },
                end = new { x = Math.Round(exM, 3), y = Math.Round(eyM, 3) },
                length_m = Math.Round(lengthM, 3),
                thickness_cm = Math.Round(thicknessM * 100, 2),
                is_exterior = isExterior,
                is_load_bearing_hint = isLoadBearingHint,
                can_host_door = available >= 0.90,
                can_host_window = available >= 0.70,
                available_length_m = Math.Round(available, 3),
                existing_openings = existingOnThis,
                adjacent_room_id = neighborRoomId?.Value,
                adjacent_room_name = neighborRoomName,
            });
        }

        return JsonSerializer.Serialize(new
        {
            bbox_m = new { x_min = args.XMin, y_min = args.YMin, x_max = args.XMax, y_max = args.YMax },
            level = level?.Name,
            segment_count = segments.Count,
            segments,
        }, Json.Options);
    }

    private const double FT_TO_M = 0.3048;

    private sealed class AnalyzeParams
    {
        [JsonPropertyName("x_min")] public double XMin { get; set; }
        [JsonPropertyName("y_min")] public double YMin { get; set; }
        [JsonPropertyName("x_max")] public double XMax { get; set; }
        [JsonPropertyName("y_max")] public double YMax { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("margin_m")] public double MarginM { get; set; } = 0.10;
    }
}
