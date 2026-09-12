using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.CommandSet.Architecture;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Batch;

/// <summary>
///   Creates N walls inside a <b>single</b> Revit Transaction.
///
///   Delegates to <see cref="CreateWallCommand.CreateWallCore"/> so batch and
///   single-wall paths stay in lock-step. Warnings from every wall land in
///   the same <see cref="CapturingWarningsPreprocessor"/>, de-duplicated in
///   the response. If one wall fails and <c>stop_on_error=true</c>, the
///   whole transaction rolls back — nothing is committed (atomic). With
///   <c>stop_on_error=false</c>, the failing wall is skipped and the rest
///   commit together.
/// </summary>
internal sealed class BatchCreateWallsCommand : IDjpCommand
{
    public string Name => "Batch.CreateWalls";

    public string Description =>
        "Creates N walls in ONE Revit Transaction (atomic). Params: walls[], stop_on_error?, allow_corner_join?, dry_run=true. " +
        "With allow_corner_join=true, a second error-tolerant tx re-enables join at every endpoint so Revit mitres matching corners.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<BatchWallsParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for BatchCreateWalls.");
        if (args.Walls is null || args.Walls.Count == 0)
        {
            throw new InvalidOperationException("'walls' array is required and non-empty.");
        }

        if (args.DryRun)
        {
            var preview = new List<object>(args.Walls.Count);
            foreach (var w in args.Walls)
            {
                preview.Add(new
                {
                    level_name = w.LevelName,
                    wall_type_name = w.WallTypeName,
                    length_m = w.Start is null || w.End is null ? 0 : Distance(w.Start, w.End),
                });
            }
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                count = args.Walls.Count,
                preview,
                note = "Preview only — no transaction committed. Re-call with dry_run=false.",
            }, Json.Options);
        }

        var results = new List<object>(args.Walls.Count);
        var createdIds = new List<long>(args.Walls.Count);
        IReadOnlyList<string> warnings;
        int okCount = 0, errCount = 0;

        using (var tx = TxHelper.Start(doc, $"Pascore: BatchCreateWalls ({args.Walls.Count})"))
        {
            try
            {
                for (int i = 0; i < args.Walls.Count; i++)
                {
                    var spec = args.Walls[i];
                    try
                    {
                        if (spec.Start is null || spec.End is null)
                            throw new InvalidOperationException("'start' and 'end' are required.");
                        if (spec.HeightM <= 0)
                            throw new InvalidOperationException("'height_m' must be > 0.");

                        var level = CreateWallCommand.ResolveLevelShared(doc, spec.LevelName)
                            ?? throw new InvalidOperationException(
                                $"Level not found: '{spec.LevelName ?? "<first level>"}'.");
                        var wallType = CreateWallCommand.ResolveWallTypeShared(doc, spec.WallTypeName)
                            ?? throw new InvalidOperationException(
                                $"Wall type not found: '{spec.WallTypeName ?? "<first basic>"}'.");

                        var p1 = new XYZ(
                            CreateWallCommand.ToFeetShared(spec.Start.X),
                            CreateWallCommand.ToFeetShared(spec.Start.Y), 0);
                        var p2 = new XYZ(
                            CreateWallCommand.ToFeetShared(spec.End.X),
                            CreateWallCommand.ToFeetShared(spec.End.Y), 0);
                        var heightFt = CreateWallCommand.ToFeetShared(spec.HeightM);
                        var lengthM = Distance(spec.Start, spec.End);
                        if (lengthM < 0.001)
                            throw new InvalidOperationException("Wall length is effectively zero.");

                        var id = CreateWallCommand.CreateWallCore(
                            doc, p1, p2, heightFt, level, wallType);

                        // Prevent end-of-transaction auto-join. Revit otherwise
                        // tries to merge coincident endpoints and may raise
                        // "No es posible mantener unidos los elementos" — a
                        // FailureSeverity.Error that rolls the whole batch back.
                        // In a batch we prefer square endings + 100% survival
                        // rate over pretty miters; single-op CreateWall keeps
                        // the default join behavior.
                        if (doc.GetElement(new ElementId(id)) is Wall newWall)
                        {
                            WallUtils.DisallowWallJoinAtEnd(newWall, 0);
                            WallUtils.DisallowWallJoinAtEnd(newWall, 1);
                        }

                        results.Add(new
                        {
                            index = i,
                            ok = true,
                            element_id = id,
                            length_m = lengthM,
                            level_name = level.Name,
                            wall_type_name = wallType.Name,
                        });
                        createdIds.Add(id);
                        okCount++;
                    }
                    catch (Exception ex)
                    {
                        results.Add(new { index = i, ok = false, error = ex.Message });
                        errCount++;
                        if (args.StopOnError) throw;
                    }
                }
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    // Revit can silently roll back when it finds unresolved
                    // failures during regenerate (e.g. too-many-overlaps).
                    // Surfacing this explicitly is critical — otherwise the
                    // caller gets element_ids that point to nothing.
                    throw new InvalidOperationException(
                        $"Transaction did not commit: status={status}. " +
                        $"Captured warnings={warnings.Count}. " +
                        "Likely cause: source model has overlapping walls Revit " +
                        "cannot auto-resolve. Reduce overlap at the Python dedup " +
                        "layer or split into smaller batches.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        var uniqueWarnings = warnings.Distinct().ToList();

        // Post-batch corner cleanup. The main tx used DisallowWallJoinAtEnd on
        // every endpoint to keep a single join failure from rolling the whole
        // batch back. When allow_corner_join=true we run a SECOND, error-tolerant
        // tx that re-enables joining — Revit then mitres matching endpoints on
        // regenerate. If this second tx fails we log and keep going: the walls
        // still exist as they were before the cleanup attempt.
        int cornerJoinAttempted = 0, cornerJoinRestored = 0;
        string? cornerJoinWarning = null;
        if (args.AllowCornerJoin && createdIds.Count > 0)
        {
            cornerJoinAttempted = createdIds.Count;
            using var joinTx = TxHelper.Start(doc, "Pascore: BatchCreateWalls AllowJoin");
            try
            {
                foreach (var id in createdIds)
                {
                    if (doc.GetElement(new ElementId(id)) is Wall w)
                    {
                        WallUtils.AllowWallJoinAtEnd(w, 0);
                        WallUtils.AllowWallJoinAtEnd(w, 1);
                        cornerJoinRestored++;
                    }
                }
                var joinStatus = joinTx.Commit();
                if (joinStatus != TransactionStatus.Committed)
                {
                    cornerJoinWarning = $"AllowJoin tx returned {joinStatus}; corners left square.";
                    Logger.Warn(cornerJoinWarning);
                }
            }
            catch (Exception ex)
            {
                if (joinTx.HasStarted() && !joinTx.HasEnded()) joinTx.RollBack();
                cornerJoinWarning = $"AllowJoin tx threw: {ex.Message}";
                Logger.Warn(cornerJoinWarning);
                cornerJoinRestored = 0;
            }
        }

        Logger.Info(
            $"BatchCreateWalls committed: ok={okCount} err={errCount} " +
            $"warnings={uniqueWarnings.Count} corner_join={cornerJoinRestored}/{cornerJoinAttempted}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            count = args.Walls.Count,
            ok_count = okCount,
            err_count = errCount,
            results,
            warnings = uniqueWarnings,
            corner_join_attempted = cornerJoinAttempted,
            corner_join_restored = cornerJoinRestored,
            corner_join_warning = cornerJoinWarning,
        }, Json.Options);
    }

    private static double Distance(Point2D a, Point2D b)
    {
        var dx = a.X - b.X;
        var dy = a.Y - b.Y;
        return Math.Sqrt(dx * dx + dy * dy);
    }

    private sealed class BatchWallsParams
    {
        [JsonPropertyName("walls")] public List<WallSpec>? Walls { get; set; }
        [JsonPropertyName("stop_on_error")] public bool StopOnError { get; set; } = false;
        [JsonPropertyName("allow_corner_join")] public bool AllowCornerJoin { get; set; } = false;
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class WallSpec
    {
        [JsonPropertyName("start")] public Point2D? Start { get; set; }
        [JsonPropertyName("end")] public Point2D? End { get; set; }
        [JsonPropertyName("height_m")] public double HeightM { get; set; } = 3.0;
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("wall_type_name")] public string? WallTypeName { get; set; }
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
    }
}
