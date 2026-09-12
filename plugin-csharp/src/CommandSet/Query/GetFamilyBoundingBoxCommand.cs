using System;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Returns the real bounding box of a FamilySymbol (type) in meters —
///   width (X), depth (Y), height (Z). Lets the orchestrator reason about
///   placement clearances WITHOUT parsing the type name ("King 2030x1670").
///
///   Activation: if the symbol isn't active yet (never placed in the doc),
///   we briefly activate it inside a sub-transaction to get a valid bbox,
///   then rollback so the document stays unchanged.
/// </summary>
internal sealed class GetFamilyBoundingBoxCommand : IDjpCommand
{
    public string Name => "Query.GetFamilyBoundingBox";

    public string Description =>
        "Return bounding box of a FamilySymbol (w, d, h in meters). " +
        "Params: type_id (long). Read-only (opens + rollbacks a sub-tx if symbol inactive).";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<BboxParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");
        if (!args.TypeId.HasValue)
            throw new InvalidOperationException("'type_id' is required.");

        var symbol = doc.GetElement(new ElementId(args.TypeId.Value)) as FamilySymbol
            ?? throw new InvalidOperationException(
                $"FamilySymbol {args.TypeId.Value} not found.");

        BoundingBoxXYZ? bbox = symbol.get_BoundingBox(null);
        if (bbox == null)
        {
            // Inactive symbol → activate inside sub-tx, read, rollback.
            using var tx = new Transaction(doc, "Pascore: bbox probe");
            tx.Start();
            try
            {
                if (!symbol.IsActive) symbol.Activate();
                doc.Regenerate();
                bbox = symbol.get_BoundingBox(null);
            }
            finally
            {
                tx.RollBack();
            }
        }

        if (bbox == null)
        {
            return JsonSerializer.Serialize(new
            {
                type_id = args.TypeId.Value,
                family_name = symbol.FamilyName,
                type_name = symbol.Name,
                has_bbox = false,
                note = "Symbol has no bounding box (possibly system family or not placeable).",
            }, Json.Options);
        }

        double widthFt  = bbox.Max.X - bbox.Min.X;
        double depthFt  = bbox.Max.Y - bbox.Min.Y;
        double heightFt = bbox.Max.Z - bbox.Min.Z;

        return JsonSerializer.Serialize(new
        {
            type_id = args.TypeId.Value,
            family_name = symbol.FamilyName,
            type_name = symbol.Name,
            has_bbox = true,
            width_m  = UnitUtils.ConvertFromInternalUnits(widthFt,  UnitTypeId.Meters),
            depth_m  = UnitUtils.ConvertFromInternalUnits(depthFt,  UnitTypeId.Meters),
            height_m = UnitUtils.ConvertFromInternalUnits(heightFt, UnitTypeId.Meters),
            min = new
            {
                x = UnitUtils.ConvertFromInternalUnits(bbox.Min.X, UnitTypeId.Meters),
                y = UnitUtils.ConvertFromInternalUnits(bbox.Min.Y, UnitTypeId.Meters),
                z = UnitUtils.ConvertFromInternalUnits(bbox.Min.Z, UnitTypeId.Meters),
            },
            max = new
            {
                x = UnitUtils.ConvertFromInternalUnits(bbox.Max.X, UnitTypeId.Meters),
                y = UnitUtils.ConvertFromInternalUnits(bbox.Max.Y, UnitTypeId.Meters),
                z = UnitUtils.ConvertFromInternalUnits(bbox.Max.Z, UnitTypeId.Meters),
            },
        }, Json.Options);
    }

    private sealed class BboxParams
    {
        [JsonPropertyName("type_id")] public long? TypeId { get; set; }
    }
}
