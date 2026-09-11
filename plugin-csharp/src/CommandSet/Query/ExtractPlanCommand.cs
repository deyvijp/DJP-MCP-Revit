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
///   Serializes the spatial-semantic state of the active document into a
///   single structured payload — the "LLM-native" view of the plan.
///
///   In contrast to a PNG export (rasterized, requires pixel-counting),
///   this command returns **exact coordinates and metadata** so an LLM can:
///   - reason about adjacencies without inference,
///   - propose layout variants from real dimensions,
///   - validate clearances with centimetric precision,
///   - select targets for batch modifications.
///
///   Scope filters (optional): by Level and by 2D bbox in meters. Default
///   returns everything on the active level.
///
///   Schema in the response (all lengths in meters):
///   <list type="bullet">
///     <item><b>document</b> — title, active view, levels count.</item>
///     <item><b>rooms</b> — id, name, number, area, location, bounds.</item>
///     <item><b>walls</b> — id, type, thickness, height, start/end, length,
///           structural_hint.</item>
///     <item><b>openings</b> — doors + windows with host wall, offset,
///           width, sill height, facing vector.</item>
///     <item><b>furniture</b> — FamilyInstances (Mobiliario,
///           Aparatos sanitarios, Electrodomésticos) with bbox and rotation.</item>
///   </list>
/// </summary>
internal sealed class ExtractPlanCommand : IDjpCommand
{
    public string Name => "Query.ExtractPlan";

    public string Description =>
        "Returns the full spatial/semantic state of the plan in one JSON " +
        "(rooms, walls, openings, furniture) — the LLM-native alternative to PNG. " +
        "Params: level_name?, bbox? {x_min,y_min,x_max,y_max}, include_furniture?=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<ExtractParams>(payloadJson, Json.Options)
            ?? new ExtractParams();

        Level? level = null;
        if (!string.IsNullOrWhiteSpace(args.LevelName))
        {
            level = new FilteredElementCollector(doc).OfClass(typeof(Level))
                .Cast<Level>()
                .FirstOrDefault(l => string.Equals(l.Name, args.LevelName, StringComparison.OrdinalIgnoreCase));
            if (level == null)
                throw new InvalidOperationException(
                    $"Level '{args.LevelName}' not found.");
        }

        double? xMin = args.Bbox?.XMin;
        double? yMin = args.Bbox?.YMin;
        double? xMax = args.Bbox?.XMax;
        double? yMax = args.Bbox?.YMax;

        var walls = CollectWalls(doc, level, xMin, yMin, xMax, yMax);
        var rooms = CollectRooms(doc, level, xMin, yMin, xMax, yMax);
        var openings = CollectOpenings(doc, level, xMin, yMin, xMax, yMax);
        var furniture = args.IncludeFurniture
            ? CollectFurniture(doc, level, xMin, yMin, xMax, yMax)
            : new List<object>();

        var payload = new
        {
            document = new
            {
                title = doc.Title,
                active_view = doc.ActiveView?.Name,
                is_workshared = doc.IsWorkshared,
            },
            level_filter = level != null ? level.Name : null,
            bbox_filter = args.Bbox == null ? null : new
            {
                x_min = xMin, y_min = yMin, x_max = xMax, y_max = yMax,
            },
            counts = new
            {
                rooms = rooms.Count,
                walls = walls.Count,
                openings = openings.Count,
                furniture = furniture.Count,
            },
            rooms,
            walls,
            openings,
            furniture,
        };

        return JsonSerializer.Serialize(payload, Json.Options);
    }

    // ── Collectors ────────────────────────────────────────────────────

    private static List<object> CollectWalls(
        Document doc, Level? level, double? xMin, double? yMin, double? xMax, double? yMax)
    {
        var results = new List<object>();
        var collector = new FilteredElementCollector(doc).OfClass(typeof(Wall));
        if (level != null) collector = collector.WherePasses(new ElementLevelFilter(level.Id));

        foreach (Wall w in collector.Cast<Wall>())
        {
            if (w.Location is not LocationCurve lc) continue;
            var curve = lc.Curve;
            if (curve == null) continue;

            var s = curve.GetEndPoint(0);
            var e = curve.GetEndPoint(1);
            double sxM = FtToM(s.X), syM = FtToM(s.Y);
            double exM = FtToM(e.X), eyM = FtToM(e.Y);

            if (!InBbox2D(sxM, syM, exM, eyM, xMin, yMin, xMax, yMax)) continue;

            double thicknessM = FtToM(w.Width);
            double heightM = 0;
            var heightParam = w.get_Parameter(BuiltInParameter.WALL_USER_HEIGHT_PARAM);
            if (heightParam != null && heightParam.StorageType == StorageType.Double)
                heightM = FtToM(heightParam.AsDouble());

            var typeName = w.WallType?.Name ?? "";
            // Heuristic: walls 15cm+ as structural_hint; 10cm partitions non-load.
            bool structuralHint = thicknessM >= 0.14;

            results.Add(new
            {
                id = w.Id.Value,
                type = typeName,
                thickness_cm = Math.Round(thicknessM * 100.0, 2),
                height_m = Math.Round(heightM, 3),
                start = new { x = Math.Round(sxM, 3), y = Math.Round(syM, 3) },
                end = new { x = Math.Round(exM, 3), y = Math.Round(eyM, 3) },
                length_m = Math.Round(curve.Length * FT_TO_M, 3),
                structural_hint = structuralHint,
                level = (doc.GetElement(w.LevelId) as Level)?.Name,
            });
        }
        return results;
    }

    private static List<object> CollectRooms(
        Document doc, Level? level, double? xMin, double? yMin, double? xMax, double? yMax)
    {
        var results = new List<object>();
        var collector = new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms);
        foreach (var el in collector)
        {
            if (el is not Room room) continue;
            if (room.Area < 0.01) continue;  // unplaced
            if (level != null && room.LevelId != level.Id) continue;

            var loc = (room.Location as LocationPoint)?.Point;
            double cx = loc != null ? FtToM(loc.X) : 0;
            double cy = loc != null ? FtToM(loc.Y) : 0;

            if (!InBbox2D(cx, cy, cx, cy, xMin, yMin, xMax, yMax)) continue;

            var bb = room.get_BoundingBox(null);
            object? boundsObj = null;
            if (bb != null)
            {
                boundsObj = new
                {
                    x_min = Math.Round(FtToM(bb.Min.X), 3),
                    y_min = Math.Round(FtToM(bb.Min.Y), 3),
                    x_max = Math.Round(FtToM(bb.Max.X), 3),
                    y_max = Math.Round(FtToM(bb.Max.Y), 3),
                };
            }

            results.Add(new
            {
                id = room.Id.Value,
                name = room.Name,
                number = room.Number,
                area_m2 = Math.Round(room.Area * FT2_TO_M2, 3),
                perimeter_m = Math.Round(room.Perimeter * FT_TO_M, 3),
                location = new { x = Math.Round(cx, 3), y = Math.Round(cy, 3) },
                bounds_m = boundsObj,
                level = (doc.GetElement(room.LevelId) as Level)?.Name,
            });
        }
        return results;
    }

    private static List<object> CollectOpenings(
        Document doc, Level? level, double? xMin, double? yMin, double? xMax, double? yMax)
    {
        var results = new List<object>();
        foreach (var bic in new[] { BuiltInCategory.OST_Doors, BuiltInCategory.OST_Windows })
        {
            var collector = new FilteredElementCollector(doc).OfCategory(bic)
                .OfClass(typeof(FamilyInstance));
            foreach (FamilyInstance inst in collector.Cast<FamilyInstance>())
            {
                if (level != null)
                {
                    var lvlParam = inst.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM)
                        ?? inst.get_Parameter(BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM);
                    if (lvlParam != null && lvlParam.StorageType == StorageType.ElementId
                        && lvlParam.AsElementId() != level.Id)
                        continue;
                }

                var loc = (inst.Location as LocationPoint)?.Point;
                double cx = loc != null ? FtToM(loc.X) : 0;
                double cy = loc != null ? FtToM(loc.Y) : 0;
                if (!InBbox2D(cx, cy, cx, cy, xMin, yMin, xMax, yMax)) continue;

                var bb = inst.get_BoundingBox(null);
                object? bbox = bb != null ? new
                {
                    x_min = Math.Round(FtToM(bb.Min.X), 3),
                    y_min = Math.Round(FtToM(bb.Min.Y), 3),
                    x_max = Math.Round(FtToM(bb.Max.X), 3),
                    y_max = Math.Round(FtToM(bb.Max.Y), 3),
                } : null;

                double? sillM = null;
                var sillParam = inst.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM);
                if (sillParam != null && sillParam.StorageType == StorageType.Double)
                    sillM = Math.Round(FtToM(sillParam.AsDouble()), 3);

                results.Add(new
                {
                    id = inst.Id.Value,
                    kind = bic == BuiltInCategory.OST_Doors ? "door" : "window",
                    type = inst.Symbol?.Name,
                    family = inst.Symbol?.FamilyName,
                    host_wall = inst.Host?.Id.Value,
                    location = new { x = Math.Round(cx, 3), y = Math.Round(cy, 3) },
                    facing = new
                    {
                        x = Math.Round(inst.FacingOrientation.X, 3),
                        y = Math.Round(inst.FacingOrientation.Y, 3),
                    },
                    facing_flipped = inst.FacingFlipped,
                    hand_flipped = inst.HandFlipped,
                    sill_height_m = sillM,
                    bbox_m = bbox,
                });
            }
        }
        return results;
    }

    private static List<object> CollectFurniture(
        Document doc, Level? level, double? xMin, double? yMin, double? xMax, double? yMax)
    {
        var results = new List<object>();
        var cats = new[]
        {
            BuiltInCategory.OST_Furniture,
            BuiltInCategory.OST_PlumbingFixtures,
            BuiltInCategory.OST_ElectricalEquipment,
            BuiltInCategory.OST_SpecialityEquipment,
            BuiltInCategory.OST_Casework,
        };
        foreach (var bic in cats)
        {
            var collector = new FilteredElementCollector(doc).OfCategory(bic)
                .OfClass(typeof(FamilyInstance));
            foreach (FamilyInstance inst in collector.Cast<FamilyInstance>())
            {
                if (level != null)
                {
                    var lvlParam = inst.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM)
                        ?? inst.get_Parameter(BuiltInParameter.SCHEDULE_LEVEL_PARAM);
                    if (lvlParam != null && lvlParam.StorageType == StorageType.ElementId
                        && lvlParam.AsElementId() != level.Id)
                        continue;
                }

                var loc = (inst.Location as LocationPoint)?.Point;
                double cx = loc != null ? FtToM(loc.X) : 0;
                double cy = loc != null ? FtToM(loc.Y) : 0;

                var bb = inst.get_BoundingBox(null);
                if (bb == null) continue;
                double bxMin = FtToM(bb.Min.X), byMin = FtToM(bb.Min.Y);
                double bxMax = FtToM(bb.Max.X), byMax = FtToM(bb.Max.Y);

                if (!InBbox2D(bxMin, byMin, bxMax, byMax, xMin, yMin, xMax, yMax)) continue;

                results.Add(new
                {
                    id = inst.Id.Value,
                    category = inst.Category?.Name,
                    category_builtin = bic.ToString(),
                    family = inst.Symbol?.FamilyName,
                    type = inst.Symbol?.Name,
                    location = new { x = Math.Round(cx, 3), y = Math.Round(cy, 3) },
                    rotation_deg = inst.Location is LocationPoint lp
                        ? Math.Round(lp.Rotation * 180.0 / Math.PI, 2)
                        : 0.0,
                    bbox_m = new
                    {
                        x_min = Math.Round(bxMin, 3),
                        y_min = Math.Round(byMin, 3),
                        x_max = Math.Round(bxMax, 3),
                        y_max = Math.Round(byMax, 3),
                        width_m = Math.Round(bxMax - bxMin, 3),
                        depth_m = Math.Round(byMax - byMin, 3),
                    },
                });
            }
        }
        return results;
    }

    // ── Helpers ──────────────────────────────────────────────────────

    private const double FT_TO_M = 0.3048;
    private const double FT2_TO_M2 = FT_TO_M * FT_TO_M;

    private static double FtToM(double feet) => feet * FT_TO_M;

    private static bool InBbox2D(
        double sx, double sy, double ex, double ey,
        double? xMin, double? yMin, double? xMax, double? yMax)
    {
        if (xMin == null && yMin == null && xMax == null && yMax == null) return true;
        double elemMinX = Math.Min(sx, ex), elemMaxX = Math.Max(sx, ex);
        double elemMinY = Math.Min(sy, ey), elemMaxY = Math.Max(sy, ey);
        if (xMax.HasValue && elemMinX > xMax.Value) return false;
        if (xMin.HasValue && elemMaxX < xMin.Value) return false;
        if (yMax.HasValue && elemMinY > yMax.Value) return false;
        if (yMin.HasValue && elemMaxY < yMin.Value) return false;
        return true;
    }

    // ── Params ──────────────────────────────────────────────────────

    private sealed class ExtractParams
    {
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("bbox")] public BboxParam? Bbox { get; set; }
        [JsonPropertyName("include_furniture")] public bool IncludeFurniture { get; set; } = true;
    }

    private sealed class BboxParam
    {
        [JsonPropertyName("x_min")] public double XMin { get; set; }
        [JsonPropertyName("y_min")] public double YMin { get; set; }
        [JsonPropertyName("x_max")] public double XMax { get; set; }
        [JsonPropertyName("y_max")] public double YMax { get; set; }
    }
}
