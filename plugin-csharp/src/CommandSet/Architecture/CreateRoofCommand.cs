using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Architecture;

/// <summary>
///   Creates a <see cref="FootPrintRoof"/> from a 2D polygon footprint at the
///   given level — the most common roof type in residential projects. Mirrors
///   the polygon-input pattern of <see cref="CreateFloorCommand"/>: an array
///   of <c>{x, y}</c> points in meters defines a closed boundary.
///
///   Slope handling:
///     • <c>flat=true</c> ⇒ no slope on any edge (flat roof, regardless of <c>slope</c>).
///     • <c>slope</c> set + <c>flat=false</c> ⇒ slope (degrees) is applied to ALL edges
///       producing a hip roof. Pass null to leave the roof flat.
///
///   For more advanced gable / mono-pitch geometry the caller must enable
///   slope on a subset of edges via a future command — out of scope here.
/// </summary>
internal sealed class CreateRoofCommand : IDjpCommand
{
    public string Name => "Architecture.CreateRoof";

    public string Description =>
        "Create a FootPrintRoof from a 2D boundary polygon. " +
        "Params: boundary [{x,y},...] (≥3 points), level_name, " +
        "roof_type_name?, slope (degrees)?, flat=false, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<RoofParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        if (args.Boundary is null || args.Boundary.Count < 3)
            throw new InvalidOperationException("'boundary' needs at least 3 points.");

        var level = ResolveLevel(doc, args.LevelName)
            ?? throw new InvalidOperationException(
                $"Level '{args.LevelName ?? "<first>"}' not found.");

        var roofType = ResolveRoofType(doc, args.RoofTypeName)
            ?? throw new InvalidOperationException(
                $"Roof type '{args.RoofTypeName ?? "<first>"}' not found.");

        // Build CurveArray from the boundary points (closed polygon).
        var pts = args.Boundary.Select(p => new XYZ(
            UnitUtils.ConvertToInternalUnits(p.X, UnitTypeId.Meters),
            UnitUtils.ConvertToInternalUnits(p.Y, UnitTypeId.Meters),
            level.Elevation)).ToList();

        var curveArray = new CurveArray();
        int edgeCount = 0;
        for (int i = 0; i < pts.Count; i++)
        {
            var a = pts[i];
            var b = pts[(i + 1) % pts.Count];
            if (a.DistanceTo(b) < 1e-6) continue;
            curveArray.Append(Line.CreateBound(a, b));
            edgeCount++;
        }
        if (edgeCount < 3)
            throw new InvalidOperationException(
                "Boundary collapsed to fewer than 3 edges after dedup.");

        double area = ComputeArea(args.Boundary);
        double? slopeDeg = (args.Flat || args.Slope is null) ? null : args.Slope;

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                level_name = level.Name,
                roof_type_name = roofType.Name,
                slope_deg = slopeDeg,
                flat = args.Flat || args.Slope is null,
                footprint_area_m2 = area,
                edge_count = edgeCount,
                note = "Preview only.",
            }, Json.Options);
        }

        long createdId;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, "Pascore: CreateRoof"))
        {
            try
            {
                var modelCurves = new ModelCurveArray();
                var roof = doc.Create.NewFootPrintRoof(
                    curveArray, level, roofType, out modelCurves);

                if (slopeDeg is { } deg)
                {
                    double rad = deg * Math.PI / 180.0;
                    foreach (ModelCurve mc in modelCurves)
                    {
                        roof.set_DefinesSlope(mc, true);
                        roof.set_SlopeAngle(mc, rad);
                    }
                }

                createdId = roof.Id.Value;
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"CreateRoof commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateRoof committed: id={createdId} type='{roofType.Name}' " +
            $"level='{level.Name}' slope_deg={(slopeDeg?.ToString("0.##") ?? "flat")}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            roof_type = roofType.Name,
            level = level.Name,
            slope_deg = slopeDeg,
            footprint_area_m2 = area,
            warnings = warnings.Distinct().ToList(),
        }, Json.Options);
    }

    private static double ComputeArea(List<Point2D> poly)
    {
        // Shoelace.
        double sum = 0;
        int n = poly.Count;
        for (int i = 0; i < n; i++)
        {
            var a = poly[i];
            var b = poly[(i + 1) % n];
            sum += a.X * b.Y - b.X * a.Y;
        }
        return Math.Abs(sum) / 2.0;
    }

    private static Level? ResolveLevel(Document doc, string? name)
    {
        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level)).Cast<Level>()
            .OrderBy(l => l.Elevation).ToList();
        if (levels.Count == 0) return null;
        if (string.IsNullOrWhiteSpace(name)) return levels[0];
        return levels.FirstOrDefault(l =>
            string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static RoofType? ResolveRoofType(Document doc, string? name)
    {
        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(RoofType)).Cast<RoofType>().ToList();
        if (types.Count == 0) return null;
        if (string.IsNullOrWhiteSpace(name)) return types[0];
        return types.FirstOrDefault(t =>
            string.Equals(t.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private sealed class RoofParams
    {
        [JsonPropertyName("boundary")] public List<Point2D>? Boundary { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("roof_type_name")] public string? RoofTypeName { get; set; }
        [JsonPropertyName("slope")] public double? Slope { get; set; }
        [JsonPropertyName("flat")] public bool Flat { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
    }
}
