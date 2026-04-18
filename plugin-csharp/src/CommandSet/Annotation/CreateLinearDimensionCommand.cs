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
///   Creates a Revit <see cref="Dimension"/> that chains N walls' side faces
///   onto a single dimension line. Equivalent to the "Aligned" tool on the
///   Annotate ribbon — fully associative, so moving a wall updates the
///   number automatically.
///
///   Walls created via <c>Wall.Create</c> typically return <c>null</c> from
///   <c>LocationCurve.Curve.Reference</c>, so this command instead resolves
///   each wall to a vertical (non-top/bottom) planar face whose normal is
///   parallel to the dimension-line direction — that face's <c>Reference</c>
///   is the stable handle Revit's dimension engine needs.
/// </summary>
internal sealed class CreateLinearDimensionCommand : IDjpCommand
{
    public string Name => "Annotation.CreateLinearDimension";

    public string Description =>
        "Creates a chain Dimension referencing N walls' side faces. " +
        "Params: wall_ids long[], dim_start{x,y}, dim_end{x,y}, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<DimParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateLinearDimension.");

        if (args.WallIds is null || args.WallIds.Length < 2)
        {
            throw new InvalidOperationException("'wall_ids' must contain at least 2 ids.");
        }
        if (args.DimStart is null || args.DimEnd is null)
        {
            throw new InvalidOperationException("'dim_start' and 'dim_end' are required.");
        }

        var view = doc.ActiveView
            ?? throw new InvalidOperationException("No active view.");

        var lineStart = new XYZ(ToFeet(args.DimStart.X), ToFeet(args.DimStart.Y), 0);
        var lineEnd = new XYZ(ToFeet(args.DimEnd.X), ToFeet(args.DimEnd.Y), 0);
        var dimLine = Line.CreateBound(lineStart, lineEnd);
        var dimDir = (lineEnd - lineStart).Normalize();

        var refs = new ReferenceArray();
        var resolvedNames = new List<string>();
        foreach (var id in args.WallIds)
        {
            var elemId = new ElementId(id);
            var wall = doc.GetElement(elemId) as Wall
                ?? throw new InvalidOperationException(
                    $"Element {id} is not a Wall or does not exist in the active document.");

            var faceRef = FindParallelFaceReference(wall, dimDir)
                ?? throw new InvalidOperationException(
                    $"Wall {id} ('{wall.Name}') has no planar face with normal parallel to the " +
                    "dimension line. Make sure every wall in wall_ids runs perpendicular to the " +
                    "dimension line (vertical walls for a horizontal dim, horizontal walls for a " +
                    "vertical dim).");
            refs.Append(faceRef);
            resolvedNames.Add(wall.Name);
        }

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                walls = resolvedNames,
                wall_count = resolvedNames.Count,
                dim_start = args.DimStart,
                dim_end = args.DimEnd,
                view = view.Name,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long createdId;
        using (var tx = new Transaction(doc, "DJP: CreateLinearDimension"))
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

        Logger.Info($"CreateLinearDimension committed: id={createdId} walls={resolvedNames.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            wall_count = resolvedNames.Count,
            dim_start = args.DimStart,
            dim_end = args.DimEnd,
        }, Json.Options);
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
        [JsonPropertyName("dim_start")] public Point2D? DimStart { get; set; }
        [JsonPropertyName("dim_end")] public Point2D? DimEnd { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
    }
}
