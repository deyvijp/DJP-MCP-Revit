using System;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Modify;

/// <summary>
///   Flips a FamilyInstance (typically a door or window) along its
///   facing or hand axis. Equivalent to the double-arrow icons in Revit's
///   UI when a door/window is selected.
/// </summary>
internal sealed class FlipElementCommand : IDjpCommand
{
    public string Name => "Modify.FlipElement";

    public string Description =>
        "Flips a door/window FamilyInstance. " +
        "Params: element_id, axis ('facing'|'hand'|'both'), dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<FlipParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        var inst = doc.GetElement(new ElementId(args.ElementId)) as FamilyInstance
            ?? throw new InvalidOperationException(
                $"Element {args.ElementId} is not a FamilyInstance.");

        var axis = (args.Axis ?? "facing").ToLowerInvariant();
        if (axis != "facing" && axis != "hand" && axis != "both")
        {
            throw new InvalidOperationException("axis must be 'facing', 'hand' or 'both'.");
        }

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                element_id = args.ElementId,
                axis,
                current_facing_flipped = inst.FacingFlipped,
                current_hand_flipped = inst.HandFlipped,
                note = "Preview only.",
            }, Json.Options);
        }

        using (var tx = TxHelper.Start(doc, "Pascore: FlipElement"))
        {
            try
            {
                if (axis == "facing" || axis == "both")
                {
                    inst.flipFacing();
                }
                if (axis == "hand" || axis == "both")
                {
                    inst.flipHand();
                }
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info($"FlipElement: id={args.ElementId} axis={axis}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = args.ElementId,
            axis,
            new_facing_flipped = inst.FacingFlipped,
            new_hand_flipped = inst.HandFlipped,
        }, Json.Options);
    }

    private sealed class FlipParams
    {
        [JsonPropertyName("element_id")] public long ElementId { get; set; }
        [JsonPropertyName("axis")] public string? Axis { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
