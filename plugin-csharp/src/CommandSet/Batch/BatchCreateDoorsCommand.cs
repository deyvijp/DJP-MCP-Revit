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
///   Places N doors inside a single Transaction. Delegates to
///   <see cref="CreateDoorCommand.CreateDoorCore"/> for lockstep parity with
///   the single-door path. Atomic on <c>stop_on_error=true</c>.
/// </summary>
internal sealed class BatchCreateDoorsCommand : IDjpCommand
{
    public string Name => "Batch.CreateDoors";

    public string Description =>
        "Creates N doors in ONE Revit Transaction. Params: doors[], stop_on_error?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<BatchDoorsParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for BatchCreateDoors.");
        if (args.Doors is null || args.Doors.Count == 0)
        {
            throw new InvalidOperationException("'doors' array is required and non-empty.");
        }

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                count = args.Doors.Count,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        var results = new List<object>(args.Doors.Count);
        IReadOnlyList<string> warnings;
        int okCount = 0, errCount = 0;

        using (var tx = TxHelper.Start(doc, $"Pascore: BatchCreateDoors ({args.Doors.Count})"))
        {
            try
            {
                for (int i = 0; i < args.Doors.Count; i++)
                {
                    var spec = args.Doors[i];
                    try
                    {
                        var wall = doc.GetElement(new ElementId(spec.WallId)) as Wall
                            ?? throw new InvalidOperationException(
                                $"Element {spec.WallId} is not a Wall or does not exist.");
                        var locCurve = wall.Location as LocationCurve
                            ?? throw new InvalidOperationException(
                                $"Wall {spec.WallId} has no LocationCurve.");
                        double offsetFt = CreateDoorCommand.ToFeetShared(spec.OffsetM);
                        var curve = locCurve.Curve;
                        double wallLenFt = curve.Length;
                        if (offsetFt < 0 || offsetFt > wallLenFt)
                        {
                            double wallLenM = UnitUtils.ConvertFromInternalUnits(wallLenFt, UnitTypeId.Meters);
                            throw new InvalidOperationException(
                                $"offset_m={spec.OffsetM} outside wall length ({wallLenM:F2} m).");
                        }
                        double t = wallLenFt == 0 ? 0 : offsetFt / wallLenFt;
                        var point = curve.Evaluate(t, true);
                        var symbol = CreateDoorCommand.ResolveDoorSymbolShared(doc, spec.TypeName)
                            ?? throw new InvalidOperationException(
                                spec.TypeName is null
                                    ? "No door FamilySymbol loaded."
                                    : $"Door type '{spec.TypeName}' not found.");
                        var level = doc.GetElement(wall.LevelId) as Level;

                        var id = CreateDoorCommand.CreateDoorCore(doc, point, symbol, wall, level);

                        // optional flip as part of the same batch slot — useful when
                        // replicating a model where each original door had its own
                        // facing_flipped/hand_flipped state.
                        if (doc.GetElement(new ElementId(id)) is FamilyInstance inst)
                        {
                            if (spec.FlipFacing) inst.flipFacing();
                            if (spec.FlipHand) inst.flipHand();
                        }

                        results.Add(new
                        {
                            index = i,
                            ok = true,
                            element_id = id,
                            wall_id = spec.WallId,
                            offset_m = spec.OffsetM,
                            door_type = symbol.Name,
                        });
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
                    throw new InvalidOperationException(
                        $"Transaction did not commit: status={status}. " +
                        $"Captured warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        var uniqueWarnings = warnings.Distinct().ToList();
        Logger.Info(
            $"BatchCreateDoors committed: ok={okCount} err={errCount} warnings={uniqueWarnings.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            count = args.Doors.Count,
            ok_count = okCount,
            err_count = errCount,
            results,
            warnings = uniqueWarnings,
        }, Json.Options);
    }

    private sealed class BatchDoorsParams
    {
        [JsonPropertyName("doors")] public List<DoorSpec>? Doors { get; set; }
        [JsonPropertyName("stop_on_error")] public bool StopOnError { get; set; } = false;
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class DoorSpec
    {
        [JsonPropertyName("wall_id")] public long WallId { get; set; }
        [JsonPropertyName("offset_m")] public double OffsetM { get; set; }
        [JsonPropertyName("type_name")] public string? TypeName { get; set; }
        [JsonPropertyName("flip_facing")] public bool FlipFacing { get; set; } = false;
        [JsonPropertyName("flip_hand")] public bool FlipHand { get; set; } = false;
    }
}
