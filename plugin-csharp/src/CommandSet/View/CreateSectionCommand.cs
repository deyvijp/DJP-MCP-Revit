using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.View;

/// <summary>
///   Creates a section view (corte) cutting through the building between two
///   plan points (start, end) and bounded vertically by two named levels.
///
///   The section line direction defines the local X-axis of the view; the
///   look-at direction (perpendicular to that line, in plan) is the view's
///   negative Z (Revit convention). Depth defaults to 5 m behind the cut
///   plane — enough to capture interior walls, furniture and openings on a
///   typical residential floor without dragging in the rest of the building.
///
///   Wraps the write in a <see cref="TxHelper"/> transaction so warnings are
///   captured and the rollback path is consistent with the rest of the
///   CommandSet. Read of <see cref="ViewFamilyType"/> and <see cref="Level"/>
///   happens before the transaction starts; nothing is mutated unless
///   <c>dry_run=false</c>.
/// </summary>
internal sealed class CreateSectionCommand : IDjpCommand
{
    public string Name => "View.CreateSection";

    public string Description =>
        "Creates a section view (corte) between two plan points bounded by two levels. " +
        "Params: start{x,y}, end{x,y} (meters), bottom_level_name, top_level_name, " +
        "name, view_family_type_name?, depth_m=5.0, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document. Open a model before calling View.CreateSection.");

        var args = JsonSerializer.Deserialize<CreateSectionParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateSection.");

        if (args.Start is null || args.End is null)
        {
            throw new InvalidOperationException("'start' and 'end' are required.");
        }
        if (string.IsNullOrWhiteSpace(args.Name))
        {
            throw new InvalidOperationException("'name' is required.");
        }
        if (string.IsNullOrWhiteSpace(args.BottomLevelName))
        {
            throw new InvalidOperationException("'bottom_level_name' is required.");
        }
        if (string.IsNullOrWhiteSpace(args.TopLevelName))
        {
            throw new InvalidOperationException("'top_level_name' is required.");
        }

        var lengthM = args.Start.DistanceTo(args.End);
        if (lengthM < 0.001)
        {
            throw new InvalidOperationException("Section line length is effectively zero (start ≈ end).");
        }

        var bottom = ResolveLevel(doc, args.BottomLevelName)
            ?? throw new InvalidOperationException(
                $"Level not found: '{args.BottomLevelName}'.");
        var top = ResolveLevel(doc, args.TopLevelName)
            ?? throw new InvalidOperationException(
                $"Level not found: '{args.TopLevelName}'.");

        if (top.Elevation <= bottom.Elevation)
        {
            throw new InvalidOperationException(
                $"top_level ('{top.Name}', elev={top.Elevation:F3}ft) must be above " +
                $"bottom_level ('{bottom.Name}', elev={bottom.Elevation:F3}ft).");
        }

        var viewType = ResolveSectionViewFamilyType(doc, args.ViewFamilyTypeName)
            ?? throw new InvalidOperationException(
                $"Section ViewFamilyType not found: '{args.ViewFamilyTypeName ?? "<first Section>"}'.");

        var depthM = args.DepthM <= 0 ? 5.0 : args.DepthM;

        // Local coordinate system for the section.
        //   - rightDir (X)  : along the section line, start -> end
        //   - upDir    (Y)  : world Z (vertical)
        //   - viewDir  (Z)  : right × up  (look-at direction; into the depth)
        var p1 = new XYZ(ToFeet(args.Start.X), ToFeet(args.Start.Y), 0);
        var p2 = new XYZ(ToFeet(args.End.X), ToFeet(args.End.Y), 0);
        var rightDir = (p2 - p1).Normalize();
        var upDir = XYZ.BasisZ;
        var viewDir = rightDir.CrossProduct(upDir).Normalize();

        var midPlan = (p1 + p2) * 0.5;
        var midZ = (bottom.Elevation + top.Elevation) * 0.5;
        var origin = new XYZ(midPlan.X, midPlan.Y, midZ);

        var t = Transform.Identity;
        t.Origin = origin;
        t.BasisX = rightDir;
        t.BasisY = upDir;
        t.BasisZ = viewDir;

        var halfLengthFt = ToFeet(lengthM) * 0.5;
        var halfHeightFt = (top.Elevation - bottom.Elevation) * 0.5;
        var depthFt = ToFeet(depthM);

        // BBox is in the section's local CS:
        //   X = along the cut line, Y = vertical, Z = depth into the building.
        // Min.Z = 0 keeps the cut plane at the section line; Max.Z = depth.
        var bbox = new BoundingBoxXYZ
        {
            Transform = t,
            Min = new XYZ(-halfLengthFt, -halfHeightFt, 0),
            Max = new XYZ(halfLengthFt, halfHeightFt, depthFt),
        };

        if (args.DryRun)
        {
            Logger.Info(
                $"CreateSection dry-run: name='{args.Name}' len={lengthM:F3}m " +
                $"bottom='{bottom.Name}' top='{top.Name}' depth={depthM:F2}m");
            return Serialize(new CreateSectionResult
            {
                DryRun = true,
                ElementId = null,
                Name = args.Name!,
                LengthM = lengthM,
                DepthM = depthM,
                BottomLevelName = bottom.Name,
                TopLevelName = top.Name,
                ViewFamilyTypeName = viewType.Name,
                Origin = new Point3D { X = args.Start.X, Y = args.Start.Y, Z = 0 },
                ViewDirection = new Point3D
                {
                    X = viewDir.X, Y = viewDir.Y, Z = viewDir.Z,
                },
                Bbox = BuildBboxOut(args.Start, args.End, bottom.Elevation, top.Elevation, depthM),
                Note = "Preview only — no transaction committed. Re-call with dry_run=false to apply.",
            });
        }

        long createdId;
        string finalName;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, "Pascore: CreateSection"))
        {
            try
            {
                var section = ViewSection.CreateSection(doc, viewType.Id, bbox);
                if (section is null)
                {
                    throw new InvalidOperationException(
                        "ViewSection.CreateSection returned null.");
                }
                // Rename — Revit appends a numeric suffix on collision.
                try { section.Name = args.Name!; }
                catch (Exception) { /* keep auto-name on collision */ }

                createdId = section.Id.Value;
                finalName = section.Name;

                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"Section commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateSection committed: id={createdId} name='{finalName}' " +
            $"len={lengthM:F3}m warnings={warnings.Count}");

        return Serialize(new CreateSectionResult
        {
            DryRun = false,
            ElementId = createdId,
            Name = finalName,
            LengthM = lengthM,
            DepthM = depthM,
            BottomLevelName = bottom.Name,
            TopLevelName = top.Name,
            ViewFamilyTypeName = viewType.Name,
            Origin = new Point3D
            {
                X = (args.Start.X + args.End.X) * 0.5,
                Y = (args.Start.Y + args.End.Y) * 0.5,
                Z = 0,
            },
            ViewDirection = new Point3D
            {
                X = viewDir.X, Y = viewDir.Y, Z = viewDir.Z,
            },
            Bbox = BuildBboxOut(args.Start, args.End, bottom.Elevation, top.Elevation, depthM),
            Warnings = warnings.ToList(),
        });
    }

    private static BboxOut BuildBboxOut(
        Point2D start, Point2D end, double bottomFt, double topFt, double depthM)
    {
        return new BboxOut
        {
            LengthM = start.DistanceTo(end),
            DepthM = depthM,
            HeightM = UnitUtils.ConvertFromInternalUnits(topFt - bottomFt, UnitTypeId.Meters),
        };
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private static Level? ResolveLevel(Document doc, string? name)
    {
        if (string.IsNullOrWhiteSpace(name)) return null;
        return new FilteredElementCollector(doc)
            .OfClass(typeof(Level))
            .Cast<Level>()
            .FirstOrDefault(l =>
                string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static ViewFamilyType? ResolveSectionViewFamilyType(Document doc, string? name)
    {
        var sections = new FilteredElementCollector(doc)
            .OfClass(typeof(ViewFamilyType))
            .Cast<ViewFamilyType>()
            .Where(t => t.ViewFamily == ViewFamily.Section)
            .ToList();
        if (sections.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return sections[0];
        }
        return sections.FirstOrDefault(t =>
            string.Equals(t.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static string Serialize(CreateSectionResult result) =>
        JsonSerializer.Serialize(result, Json.Options);

    private sealed class CreateSectionParams
    {
        [JsonPropertyName("start")] public Point2D? Start { get; set; }
        [JsonPropertyName("end")] public Point2D? End { get; set; }
        [JsonPropertyName("bottom_level_name")] public string? BottomLevelName { get; set; }
        [JsonPropertyName("top_level_name")] public string? TopLevelName { get; set; }
        [JsonPropertyName("name")] public string? Name { get; set; }
        [JsonPropertyName("view_family_type_name")] public string? ViewFamilyTypeName { get; set; }
        [JsonPropertyName("depth_m")] public double DepthM { get; set; } = 5.0;
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }

        public double DistanceTo(Point2D other)
        {
            var dx = X - other.X;
            var dy = Y - other.Y;
            return Math.Sqrt(dx * dx + dy * dy);
        }
    }

    private sealed class Point3D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("z")] public double Z { get; set; }
    }

    private sealed class BboxOut
    {
        [JsonPropertyName("length_m")] public double LengthM { get; set; }
        [JsonPropertyName("depth_m")] public double DepthM { get; set; }
        [JsonPropertyName("height_m")] public double HeightM { get; set; }
    }

    private sealed class CreateSectionResult
    {
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; }
        [JsonPropertyName("element_id")] public long? ElementId { get; set; }
        [JsonPropertyName("name")] public string Name { get; set; } = "";
        [JsonPropertyName("length_m")] public double LengthM { get; set; }
        [JsonPropertyName("depth_m")] public double DepthM { get; set; }
        [JsonPropertyName("bottom_level_name")] public string BottomLevelName { get; set; } = "";
        [JsonPropertyName("top_level_name")] public string TopLevelName { get; set; } = "";
        [JsonPropertyName("view_family_type_name")] public string ViewFamilyTypeName { get; set; } = "";
        [JsonPropertyName("origin")] public Point3D Origin { get; set; } = new();
        [JsonPropertyName("view_direction")] public Point3D ViewDirection { get; set; } = new();
        [JsonPropertyName("bbox")] public BboxOut Bbox { get; set; } = new();
        [JsonPropertyName("note")] public string? Note { get; set; }
        [JsonPropertyName("warnings")] public List<string>? Warnings { get; set; }
    }
}
