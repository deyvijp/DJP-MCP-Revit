using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Structure;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Architecture;

/// <summary>
///   Places a window hosted on a wall at a given offset (meters) from the
///   wall's start endpoint. Optionally sets sill height.
///   If <c>type_name</c> is omitted, the first window FamilySymbol in the
///   document is used.
/// </summary>
internal sealed class CreateWindowCommand : IDjpCommand
{
    public string Name => "Architecture.CreateWindow";

    public string Description =>
        "Places a window hosted on a wall at given offset from the wall's start. " +
        "Params: wall_id, offset_m, sill_height_m?=1.0, type_name?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<WindowParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateWindow.");

        var wall = doc.GetElement(new ElementId(args.WallId)) as Wall
            ?? throw new InvalidOperationException(
                $"Element {args.WallId} is not a Wall or does not exist.");

        var locCurve = wall.Location as LocationCurve
            ?? throw new InvalidOperationException(
                $"Wall {args.WallId} has no LocationCurve.");

        double offsetFt = ToFeet(args.OffsetM);
        var curve = locCurve.Curve;
        double wallLenFt = curve.Length;
        if (offsetFt < 0 || offsetFt > wallLenFt)
        {
            double wallLenM = UnitUtils.ConvertFromInternalUnits(wallLenFt, UnitTypeId.Meters);
            throw new InvalidOperationException(
                $"offset_m={args.OffsetM} outside wall length ({wallLenM:F2} m).");
        }

        double t = wallLenFt == 0 ? 0 : offsetFt / wallLenFt;
        var point = curve.Evaluate(t, true);

        var symbol = ResolveWindowSymbol(doc, args.TypeName)
            ?? throw new InvalidOperationException(
                args.TypeName is null
                    ? "No window FamilySymbol loaded. Load a window family first."
                    : $"Window type '{args.TypeName}' not found. Use Query.ListWindowTypes.");

        var level = doc.GetElement(wall.LevelId) as Level;

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                wall_id = args.WallId,
                offset_m = args.OffsetM,
                sill_height_m = args.SillHeightM,
                window_family = symbol.FamilyName,
                window_type = symbol.Name,
                level_name = level?.Name,
                x = UnitUtils.ConvertFromInternalUnits(point.X, UnitTypeId.Meters),
                y = UnitUtils.ConvertFromInternalUnits(point.Y, UnitTypeId.Meters),
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long createdId;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, "Pascore: CreateWindow"))
        {
            try
            {
                createdId = CreateWindowCore(doc, point, symbol, wall, level, args.SillHeightM);
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"Window commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateWindow committed: id={createdId} on wall={args.WallId} " +
            $"offset={args.OffsetM:F2}m sill={args.SillHeightM:F2}m type='{symbol.Name}' warnings={warnings.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            wall_id = args.WallId,
            offset_m = args.OffsetM,
            sill_height_m = args.SillHeightM,
            window_family = symbol.FamilyName,
            window_type = symbol.Name,
            level_name = level?.Name,
            warnings = warnings,
        }, Json.Options);
    }

    public static long CreateWindowCore(
        Document doc, XYZ point, FamilySymbol symbol, Wall host, Level? level, double sillHeightM)
    {
        if (!symbol.IsActive)
        {
            symbol.Activate();
            doc.Regenerate();
        }
        var win = doc.Create.NewFamilyInstance(
            point, symbol, host, level, StructuralType.NonStructural);

        if (sillHeightM > 0)
        {
            var sillParam = win.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM);
            if (sillParam != null && !sillParam.IsReadOnly)
            {
                sillParam.Set(UnitUtils.ConvertToInternalUnits(sillHeightM, UnitTypeId.Meters));
            }
        }

        return win.Id.Value;
    }

    private static FamilySymbol? ResolveWindowSymbol(Document doc, string? typeName)
    {
        var symbols = new FilteredElementCollector(doc)
            .OfClass(typeof(FamilySymbol))
            .OfCategory(BuiltInCategory.OST_Windows)
            .Cast<FamilySymbol>()
            .ToList();
        if (symbols.Count == 0) return null;
        if (string.IsNullOrWhiteSpace(typeName)) return symbols[0];
        return symbols.FirstOrDefault(s =>
            string.Equals(s.Name, typeName, StringComparison.OrdinalIgnoreCase));
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class WindowParams
    {
        [JsonPropertyName("wall_id")] public long WallId { get; set; }
        [JsonPropertyName("offset_m")] public double OffsetM { get; set; }
        [JsonPropertyName("sill_height_m")] public double SillHeightM { get; set; } = 1.0;
        [JsonPropertyName("type_name")] public string? TypeName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
