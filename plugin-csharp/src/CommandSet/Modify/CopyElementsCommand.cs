using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Modify;

/// <summary>
///   Copies N elements with a (dx, dy, dz) translation in ONE Revit
///   Transaction, using the canonical <c>ElementTransformUtils.CopyElements</c>
///   overload that takes (doc, ids, XYZ translation).
///   This is the same API that <c>Ctrl+C / Ctrl+V</c> uses in the Revit UI,
///   so families, hosted elements (doors hosted on walls), annotations,
///   dimensions, stairs, floors — anything that can be selected — get
///   duplicated with their dependencies intact.
///
///   Use this (not <c>Batch.CreateWalls</c>) when you want a faithful
///   replica: it preserves types, parameters, host relationships, and
///   visual CAD content that isn't in the BIM layer (detail lines, text).
/// </summary>
internal sealed class CopyElementsCommand : IDjpCommand
{
    public string Name => "Modify.CopyElements";

    public string Description =>
        "Copy N elements with (dx, dy, dz) translation in one Transaction. " +
        "Params: element_ids[], dx_m?, dy_m?, dz_m?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<CopyParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CopyElements.");
        if (args.ElementIds is null || args.ElementIds.Count == 0)
        {
            throw new InvalidOperationException("'element_ids' is required and non-empty.");
        }

        // Resolve and validate source ids
        var sourceIds = new List<ElementId>(args.ElementIds.Count);
        var missing = new List<long>();
        foreach (var id in args.ElementIds)
        {
            var elId = new ElementId(id);
            if (doc.GetElement(elId) == null) missing.Add(id);
            else sourceIds.Add(elId);
        }

        double dxFt = UnitUtils.ConvertToInternalUnits(args.DxM, UnitTypeId.Meters);
        double dyFt = UnitUtils.ConvertToInternalUnits(args.DyM, UnitTypeId.Meters);
        double dzFt = UnitUtils.ConvertToInternalUnits(args.DzM, UnitTypeId.Meters);
        var translate = new XYZ(dxFt, dyFt, dzFt);

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                source_count = sourceIds.Count,
                missing_ids = missing,
                translation_m = new { x = args.DxM, y = args.DyM, z = args.DzM },
                note = "Preview only. Re-call with dry_run=false to commit.",
            }, Json.Options);
        }

        List<long> newIds;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, $"Pascore: CopyElements ({sourceIds.Count})"))
        {
            try
            {
                var copied = ElementTransformUtils.CopyElements(doc, sourceIds, translate);
                newIds = copied.Select(id => id.Value).ToList();
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"CopyElements commit returned {status}. Warnings={warnings.Count}.");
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
            $"CopyElements committed: source={sourceIds.Count} copied={newIds.Count} " +
            $"dx={args.DxM:F2}m dy={args.DyM:F2}m dz={args.DzM:F2}m warnings={uniqueWarnings.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            source_count = sourceIds.Count,
            copied_count = newIds.Count,
            missing_ids = missing,
            new_element_ids = newIds,
            translation_m = new { x = args.DxM, y = args.DyM, z = args.DzM },
            warnings = uniqueWarnings,
        }, Json.Options);
    }

    private sealed class CopyParams
    {
        [JsonPropertyName("element_ids")] public List<long>? ElementIds { get; set; }
        [JsonPropertyName("dx_m")] public double DxM { get; set; } = 0.0;
        [JsonPropertyName("dy_m")] public double DyM { get; set; } = 0.0;
        [JsonPropertyName("dz_m")] public double DzM { get; set; } = 0.0;
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
