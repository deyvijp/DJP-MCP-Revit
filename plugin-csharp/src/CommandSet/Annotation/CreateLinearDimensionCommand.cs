using System;
using System.Collections.Generic;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Annotation;

/// <summary>
///   Creates a Revit <see cref="Dimension"/> that chains N references onto a
///   single dimension line. Equivalent to the "Aligned" tool on the Annotate
///   ribbon — fully associative, so moving a referenced wall / door / window
///   updates the number automatically.
///
///   Two input modes (mutually exclusive):
///
///   <list type="bullet">
///     <item><b>Legacy</b>: <c>wall_ids[]</c> only. Each wall contributes one
///     side-face reference perpendicular to the dim-line direction.</item>
///     <item><b>Mixed</b>: <c>targets[]</c> with <c>kind</c> = "wall" |
///     "door" | "window" and optional <c>side</c> = "left" | "right" | "both"
///     for openings. Use this to cote door/window positions against adjacent
///     walls — typical bedroom cotas.</item>
///   </list>
///
///   Walls created via <c>Wall.Create</c> typically return <c>null</c> from
///   <c>LocationCurve.Curve.Reference</c>, so this command resolves walls to
///   a planar face whose normal is parallel to the dim-line direction. For
///   doors/windows it uses <c>FamilyInstance.GetReferences</c> with
///   <c>FamilyInstanceReferenceType.Left</c> / <c>Right</c> — those are the
///   jambs, the stable handles Revit's dimension engine understands.
/// </summary>
internal sealed class CreateLinearDimensionCommand : IDjpCommand
{
    public string Name => "Annotation.CreateLinearDimension";

    public string Description =>
        "Creates a chain Dimension referencing walls, doors and/or windows. " +
        "Either wall_ids long[] (legacy) OR targets[{kind, id, side?}] (mixed), " +
        "plus dim_start{x,y}, dim_end{x,y}, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<DimParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateLinearDimension.");

        bool useTargets = args.Targets is not null && args.Targets.Count > 0;
        bool useWalls = args.WallIds is not null && args.WallIds.Length > 0;

        if (useTargets && useWalls)
            throw new InvalidOperationException(
                "Provide either 'wall_ids' (legacy) OR 'targets' (mixed), not both.");
        if (!useTargets && !useWalls)
            throw new InvalidOperationException(
                "Either 'wall_ids' or 'targets' is required.");
        if (args.DimStart is null || args.DimEnd is null)
            throw new InvalidOperationException("'dim_start' and 'dim_end' are required.");

        var view = doc.ActiveView
            ?? throw new InvalidOperationException("No active view.");

        var lineStart = new XYZ(ToFeet(args.DimStart.X), ToFeet(args.DimStart.Y), 0);
        var lineEnd = new XYZ(ToFeet(args.DimEnd.X), ToFeet(args.DimEnd.Y), 0);
        var dimLine = Line.CreateBound(lineStart, lineEnd);
        var dimDir = (lineEnd - lineStart).Normalize();

        var refs = new ReferenceArray();
        var resolvedNames = new List<string>();
        int refCount = 0;

        if (useTargets)
        {
            foreach (var t in args.Targets!)
            {
                var kind = (t.Kind ?? "").ToLowerInvariant();
                if (t.Id <= 0)
                    throw new InvalidOperationException($"target.id required (got {t.Id}).");
                var elem = doc.GetElement(new ElementId(t.Id))
                    ?? throw new InvalidOperationException($"Element {t.Id} not found.");

                switch (kind)
                {
                    case "wall":
                        var w = elem as Wall
                            ?? throw new InvalidOperationException(
                                $"Element {t.Id} declared kind='wall' but is {elem.GetType().Name}.");
                        var wallRef = FindParallelFaceReference(w, dimDir)
                            ?? throw new InvalidOperationException(
                                $"Wall {t.Id} has no face parallel to the dim line. " +
                                "Walls in the chain must run perpendicular to the dim line.");
                        refs.Append(wallRef);
                        resolvedNames.Add($"wall:{w.Name}");
                        refCount++;
                        break;

                    case "door":
                    case "window":
                        var inst = elem as FamilyInstance
                            ?? throw new InvalidOperationException(
                                $"Element {t.Id} declared kind='{kind}' but is {elem.GetType().Name}.");
                        var side = (t.Side ?? "both").ToLowerInvariant();
                        int appended = AppendJambRefs(inst, side, refs);
                        if (appended == 0)
                            throw new InvalidOperationException(
                                $"{kind} {t.Id} exposed no jamb references for side='{side}'. " +
                                "Try side='center' or check the family definition.");
                        resolvedNames.Add($"{kind}:{inst.Name}:{side}");
                        refCount += appended;
                        break;

                    default:
                        throw new InvalidOperationException(
                            $"target.kind must be 'wall', 'door' or 'window' (got '{t.Kind}').");
                }
            }
        }
        else
        {
            foreach (var id in args.WallIds!)
            {
                var wall = doc.GetElement(new ElementId(id)) as Wall
                    ?? throw new InvalidOperationException(
                        $"Element {id} is not a Wall or does not exist in the active document.");
                var faceRef = FindParallelFaceReference(wall, dimDir)
                    ?? throw new InvalidOperationException(
                        $"Wall {id} ('{wall.Name}') has no planar face with normal parallel to the " +
                        "dimension line. Make sure every wall in wall_ids runs perpendicular to the " +
                        "dimension line (vertical walls for a horizontal dim, horizontal walls for a " +
                        "vertical dim).");
                refs.Append(faceRef);
                resolvedNames.Add($"wall:{wall.Name}");
                refCount++;
            }
        }

        if (refCount < 2)
            throw new InvalidOperationException(
                $"Need at least 2 references to create a dimension (got {refCount}).");

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                targets = resolvedNames,
                ref_count = refCount,
                dim_start = args.DimStart,
                dim_end = args.DimEnd,
                view = view.Name,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long createdId;
        using (var tx = new Transaction(doc, "Pascore: CreateLinearDimension"))
        {
            tx.Start();
            try
            {
                var dim = doc.Create.NewDimension(view, dimLine, refs);
                createdId = dim.Id.Value;
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info($"CreateLinearDimension committed: id={createdId} refs={refCount}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            ref_count = refCount,
            targets = resolvedNames,
            dim_start = args.DimStart,
            dim_end = args.DimEnd,
        }, Json.Options);
    }

    /// <summary>
    ///   Append door/window jamb references to <paramref name="refs"/>.
    ///   Revit exposes jambs as <see cref="FamilyInstanceReferenceType.Left"/>
    ///   and <see cref="FamilyInstanceReferenceType.Right"/> for hosted
    ///   families. <c>side="center"</c> resolves to
    ///   <see cref="FamilyInstanceReferenceType.CenterLeftRight"/>.
    /// </summary>
    private static int AppendJambRefs(FamilyInstance inst, string side, ReferenceArray refs)
    {
        int added = 0;
        if (side == "left" || side == "both")
            added += AppendRefs(inst, FamilyInstanceReferenceType.Left, refs);
        if (side == "right" || side == "both")
            added += AppendRefs(inst, FamilyInstanceReferenceType.Right, refs);
        if (side == "center")
            added += AppendRefs(inst, FamilyInstanceReferenceType.CenterLeftRight, refs);
        return added;
    }

    private static int AppendRefs(FamilyInstance inst, FamilyInstanceReferenceType kind, ReferenceArray refs)
    {
        int added = 0;
        var list = inst.GetReferences(kind);
        if (list is null) return 0;
        foreach (var r in list)
        {
            if (r is null) continue;
            refs.Append(r);
            added++;
        }
        return added;
    }

    /// <summary>
    ///   Returns the <see cref="Reference"/> of a vertical planar face of the
    ///   wall whose normal is parallel to <paramref name="dimDir"/>. That is
    ///   the face Revit's NewDimension needs to chain a linear dimension
    ///   perpendicular to the wall's length.
    /// </summary>
    private static Reference? FindParallelFaceReference(Wall wall, XYZ dimDir)
    {
        var opts = new Options
        {
            ComputeReferences = true,
            IncludeNonVisibleObjects = false,
        };
        var geom = wall.get_Geometry(opts);
        if (geom is null)
        {
            return null;
        }
        foreach (GeometryObject obj in geom)
        {
            if (obj is not Solid solid || solid.Faces.Size == 0)
            {
                continue;
            }
            foreach (Face face in solid.Faces)
            {
                if (face is not PlanarFace pf || face.Reference is null)
                {
                    continue;
                }
                // Skip top / bottom faces.
                if (Math.Abs(pf.FaceNormal.Z) > 0.01)
                {
                    continue;
                }
                // Want the face whose normal is parallel (or anti-parallel) to dimDir.
                if (Math.Abs(pf.FaceNormal.DotProduct(dimDir)) > 0.99)
                {
                    return face.Reference;
                }
            }
        }
        return null;
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class DimParams
    {
        [JsonPropertyName("wall_ids")] public long[]? WallIds { get; set; }
        [JsonPropertyName("targets")] public List<DimTarget>? Targets { get; set; }
        [JsonPropertyName("dim_start")] public Point2D? DimStart { get; set; }
        [JsonPropertyName("dim_end")] public Point2D? DimEnd { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class DimTarget
    {
        [JsonPropertyName("kind")] public string? Kind { get; set; }
        [JsonPropertyName("id")] public long Id { get; set; }
        [JsonPropertyName("side")] public string? Side { get; set; }
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
    }
}
