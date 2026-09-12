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
///   Generic FamilyInstance placer. Works for furniture, plumbing fixtures,
///   electrical equipment, windows — anything loaded as a FamilySymbol.
///   Window/door families require a host wall (pass <c>host_wall_id</c>);
///   non-hosted families (furniture, appliances) are placed free on the
///   given level.
///
///   Resolution order for the FamilySymbol:
///   1. If <c>type_id</c> is provided → direct lookup.
///   2. Else match by <c>type_name</c> (case-insensitive), optionally
///      narrowed by <c>category</c> (BuiltInCategory) and <c>family_name</c>.
/// </summary>
internal sealed class PlaceFamilyInstanceCommand : IDjpCommand
{
    public string Name => "Architecture.PlaceFamilyInstance";

    public string Description =>
        "Place a FamilyInstance (furniture, window, appliance…). " +
        "Params: (type_id OR type_name) + x, y, z?, level_name?, rotation_deg?, host_wall_id?, category?, family_name?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<PlaceParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");

        var symbol = ResolveSymbol(doc, args)
            ?? throw new InvalidOperationException(
                "FamilySymbol not found. Use Query.ListFamilySymbols to discover.");

        var level = ResolveLevel(doc, args.LevelName)
            ?? throw new InvalidOperationException(
                $"Level '{args.LevelName ?? "<first>"}' not found.");

        Wall? host = null;
        if (args.HostWallId.HasValue)
        {
            host = doc.GetElement(new ElementId(args.HostWallId.Value)) as Wall
                ?? throw new InvalidOperationException(
                    $"Host wall {args.HostWallId.Value} not found or not a Wall.");
        }

        double x = ToFeet(args.X);
        double y = ToFeet(args.Y);
        double z = args.Z.HasValue
            ? ToFeet(args.Z.Value)
            : level.Elevation;
        var point = new XYZ(x, y, z);

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                symbol_id = symbol.Id.Value,
                family_name = symbol.FamilyName,
                type_name = symbol.Name,
                x = args.X, y = args.Y, z = args.Z,
                level_name = level.Name,
                host_wall_id = args.HostWallId,
                rotation_deg = args.RotationDeg,
                note = "Preview only.",
            }, Json.Options);
        }

        long createdId;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, $"Pascore: PlaceFamilyInstance '{symbol.Name}'"))
        {
            try
            {
                if (!symbol.IsActive)
                {
                    symbol.Activate();
                    doc.Regenerate();
                }

                FamilyInstance inst;
                if (host != null)
                {
                    inst = doc.Create.NewFamilyInstance(
                        point, symbol, host, level, StructuralType.NonStructural);
                }
                else
                {
                    inst = doc.Create.NewFamilyInstance(
                        point, symbol, level, StructuralType.NonStructural);
                }
                createdId = inst.Id.Value;

                // Explicitly re-assign Level. Revit sometimes defaults the
                // FAMILY_LEVEL_PARAM to the lowest level regardless of the
                // overload used — happens consistently with furniture families.
                // Force it to the caller's requested level and zero the
                // elevation offset so the family sits on that level's floor.
                var levelParam = inst.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM)
                    ?? inst.get_Parameter(BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM)
                    ?? inst.get_Parameter(BuiltInParameter.SCHEDULE_LEVEL_PARAM);
                if (levelParam != null && !levelParam.IsReadOnly && levelParam.StorageType == StorageType.ElementId)
                {
                    levelParam.Set(level.Id);
                }
                var offsetParam = inst.get_Parameter(BuiltInParameter.INSTANCE_ELEVATION_PARAM)
                    ?? inst.get_Parameter(BuiltInParameter.INSTANCE_FREE_HOST_OFFSET_PARAM);
                if (offsetParam != null && !offsetParam.IsReadOnly && offsetParam.StorageType == StorageType.Double)
                {
                    offsetParam.Set(0.0);
                }

                // Optional Sill Height (for windows). Caller passes meters; Revit
                // stores feet. Some window families use INSTANCE_SILL_HEIGHT_PARAM,
                // others the generic FreeHostOffset — try the specific one first.
                if (args.SillHeightM.HasValue)
                {
                    double sillFt = ToFeet(args.SillHeightM.Value);
                    var sillParam = inst.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM);
                    if (sillParam != null && !sillParam.IsReadOnly)
                    {
                        sillParam.Set(sillFt);
                    }
                }

                // Optional rotation around vertical axis through the point.
                if (args.RotationDeg != 0.0)
                {
                    var axis = Line.CreateBound(point, point + XYZ.BasisZ);
                    double radians = args.RotationDeg * Math.PI / 180.0;
                    ElementTransformUtils.RotateElement(doc, inst.Id, axis, radians);
                }

                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"PlaceFamilyInstance commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"PlaceFamilyInstance: id={createdId} type='{symbol.Name}' " +
            $"at ({args.X:F2},{args.Y:F2}) rot={args.RotationDeg}°");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            symbol_id = symbol.Id.Value,
            family_name = symbol.FamilyName,
            type_name = symbol.Name,
            x = args.X, y = args.Y, z = args.Z,
            level_name = level.Name,
            host_wall_id = args.HostWallId,
            rotation_deg = args.RotationDeg,
            warnings = warnings.Distinct().ToList(),
        }, Json.Options);
    }

    private static FamilySymbol? ResolveSymbol(Document doc, PlaceParams args)
    {
        if (args.TypeId.HasValue)
        {
            return doc.GetElement(new ElementId(args.TypeId.Value)) as FamilySymbol;
        }
        if (string.IsNullOrWhiteSpace(args.TypeName))
            throw new InvalidOperationException("'type_id' or 'type_name' required.");

        var collector = new FilteredElementCollector(doc).OfClass(typeof(FamilySymbol));
        if (!string.IsNullOrWhiteSpace(args.Category)
            && Enum.TryParse<BuiltInCategory>(args.Category, out var bic))
        {
            collector = collector.OfCategory(bic);
        }
        var candidates = collector.Cast<FamilySymbol>().ToList();
        if (!string.IsNullOrWhiteSpace(args.FamilyName))
        {
            candidates = candidates.Where(s =>
                string.Equals(s.FamilyName, args.FamilyName, StringComparison.OrdinalIgnoreCase))
                .ToList();
        }
        return candidates.FirstOrDefault(s =>
            string.Equals(s.Name, args.TypeName, StringComparison.OrdinalIgnoreCase));
    }

    private static Level? ResolveLevel(Document doc, string? name)
    {
        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level)).Cast<Level>()
            .OrderBy(l => l.Elevation).ToList();
        if (levels.Count == 0) return null;
        if (string.IsNullOrWhiteSpace(name)) return levels[0];
        return levels.FirstOrDefault(l =>
            string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class PlaceParams
    {
        [JsonPropertyName("type_id")] public long? TypeId { get; set; }
        [JsonPropertyName("type_name")] public string? TypeName { get; set; }
        [JsonPropertyName("family_name")] public string? FamilyName { get; set; }
        [JsonPropertyName("category")] public string? Category { get; set; }
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("z")] public double? Z { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("rotation_deg")] public double RotationDeg { get; set; } = 0.0;
        [JsonPropertyName("host_wall_id")] public long? HostWallId { get; set; }
        [JsonPropertyName("sill_height_m")] public double? SillHeightM { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
