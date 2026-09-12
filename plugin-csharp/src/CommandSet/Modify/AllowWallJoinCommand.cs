using System;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Modify;

/// <summary>
///   Re-enables automatic wall-join at one or both endpoints.
///   Counterpart to <c>Batch.CreateWalls</c>, which calls
///   <see cref="WallUtils.DisallowWallJoinAtEnd"/> on both ends to keep the
///   atomic batch from rolling back on a single "No es posible mantener unidos"
///   error. After the batch succeeds, callers can use this command (typically
///   wall-by-wall) to ask Revit to clean up the corners post-hoc.
/// </summary>
internal sealed class AllowWallJoinCommand : IDjpCommand
{
    public string Name => "Modify.AllowWallJoin";

    public string Description =>
        "Re-enable wall auto-join at endpoint(s). Params: wall_id, end (0|1|-1 for both, default -1), dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<AllowJoinParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");
        if (!args.WallId.HasValue)
            throw new InvalidOperationException("'wall_id' is required.");
        if (args.End != -1 && args.End != 0 && args.End != 1)
            throw new InvalidOperationException("'end' must be 0, 1, or -1 (both).");

        var wall = doc.GetElement(new ElementId(args.WallId.Value)) as Wall
            ?? throw new InvalidOperationException(
                $"Element {args.WallId.Value} is not a Wall.");

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                element_id = args.WallId.Value,
                end = args.End,
                note = "Preview only.",
            }, Json.Options);
        }

        using (var tx = TxHelper.Start(doc, "Pascore: AllowWallJoin"))
        {
            try
            {
                if (args.End == -1 || args.End == 0)
                    WallUtils.AllowWallJoinAtEnd(wall, 0);
                if (args.End == -1 || args.End == 1)
                    WallUtils.AllowWallJoinAtEnd(wall, 1);

                var status = tx.Commit();
                if (status != TransactionStatus.Committed)
                    throw new InvalidOperationException(
                        $"AllowWallJoin commit returned {status}.");
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info($"AllowWallJoin: id={args.WallId.Value} end={args.End}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = args.WallId.Value,
            end = args.End,
        }, Json.Options);
    }

    private sealed class AllowJoinParams
    {
        [JsonPropertyName("wall_id")] public long? WallId { get; set; }
        [JsonPropertyName("end")] public int End { get; set; } = -1;
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
