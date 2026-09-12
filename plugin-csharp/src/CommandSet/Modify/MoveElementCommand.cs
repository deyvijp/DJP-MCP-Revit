using System;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Modify;

/// <summary>
///   Moves an element by (dx, dy, dz) in meters. Used by the agent to
///   iteratively correct placements after an ExportPng comparison against
///   the reference image.
/// </summary>
internal sealed class MoveElementCommand : IDjpCommand
{
    public string Name => "Modify.MoveElement";

    public string Description =>
        "Translates an element by (dx, dy, dz) meters. " +
        "Params: element_id, dx_m, dy_m, dz_m?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<MoveParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        var elem = doc.GetElement(new ElementId(args.ElementId))
            ?? throw new InvalidOperationException(
                $"Element {args.ElementId} not found.");

        var dx = ToFeet(args.DxM);
        var dy = ToFeet(args.DyM);
        var dz = ToFeet(args.DzM ?? 0.0);
        var translation = new XYZ(dx, dy, dz);

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                element_id = args.ElementId,
                element_type = elem.GetType().Name,
                translation_m = new { dx = args.DxM, dy = args.DyM, dz = args.DzM ?? 0.0 },
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        using (var tx = TxHelper.Start(doc, "Pascore: MoveElement"))
        {
            try
            {
                ElementTransformUtils.MoveElement(doc, elem.Id, translation);
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"MoveElement: id={args.ElementId} by ({args.DxM},{args.DyM},{args.DzM ?? 0.0})m");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = args.ElementId,
            element_type = elem.GetType().Name,
            translation_m = new { dx = args.DxM, dy = args.DyM, dz = args.DzM ?? 0.0 },
        }, Json.Options);
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class MoveParams
    {
        [JsonPropertyName("element_id")] public long ElementId { get; set; }
        [JsonPropertyName("dx_m")] public double DxM { get; set; }
        [JsonPropertyName("dy_m")] public double DyM { get; set; }
        [JsonPropertyName("dz_m")] public double? DzM { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
