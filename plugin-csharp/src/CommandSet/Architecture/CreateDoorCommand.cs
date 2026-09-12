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
///   Places a door hosted on a wall at a given offset (meters) from the
///   wall's start endpoint. If <c>type_name</c> is omitted, the first
///   door FamilySymbol in the document is used (typical arquitectural
///   template ships with one).
///
///   The symbol is activated (and <see cref="Document.Regenerate"/>
///   called) inside the transaction — required the first time a loaded
///   family is instanced in a session.
/// </summary>
internal sealed class CreateDoorCommand : IDjpCommand
{
    public string Name => "Architecture.CreateDoor";

    public string Description =>
        "Places a door hosted on a wall at given offset from the wall's start. " +
        "Params: wall_id, offset_m, type_name?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<DoorParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateDoor.");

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

        var symbol = ResolveDoorSymbol(doc, args.TypeName)
            ?? throw new InvalidOperationException(
                args.TypeName is null
                    ? "No door FamilySymbol loaded. Use Insert.LoadFamily to load a door."
                    : $"Door type '{args.TypeName}' not found. Use Query.ListDoorTypes.");

        var level = doc.GetElement(wall.LevelId) as Level;

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                wall_id = args.WallId,
                offset_m = args.OffsetM,
                door_family = symbol.FamilyName,
                door_type = symbol.Name,
                level_name = level?.Name,
                x = UnitUtils.ConvertFromInternalUnits(point.X, UnitTypeId.Meters),
                y = UnitUtils.ConvertFromInternalUnits(point.Y, UnitTypeId.Meters),
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long createdId;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, "Pascore: CreateDoor"))
        {
            try
            {
                createdId = CreateDoorCore(doc, point, symbol, wall, level);
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"Door commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateDoor committed: id={createdId} on wall={args.WallId} " +
            $"offset={args.OffsetM:F2}m type='{symbol.Name}' warnings={warnings.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            wall_id = args.WallId,
            offset_m = args.OffsetM,
            door_family = symbol.FamilyName,
            door_type = symbol.Name,
            level_name = level?.Name,
            warnings = warnings,
        }, Json.Options);
    }

    /// <summary>
    ///   Transaction-less core: inserts the door FamilyInstance and returns
    ///   its id. Caller must already be in a Transaction. Activates the
    ///   symbol (and <see cref="Document.Regenerate"/>s) the first time a
    ///   family is instanced in a session. Shared with
    ///   <c>BatchCreateDoorsCommand</c>.
    /// </summary>
    public static long CreateDoorCore(
        Document doc, XYZ point, FamilySymbol symbol, Wall host, Level? level)
    {
        if (!symbol.IsActive)
        {
            symbol.Activate();
            doc.Regenerate();
        }
        var door = doc.Create.NewFamilyInstance(
            point, symbol, host, level, StructuralType.NonStructural);
        return door.Id.Value;
    }

    /// <summary>Exposed for batch command.</summary>
    public static FamilySymbol? ResolveDoorSymbolShared(Document doc, string? typeName) =>
        ResolveDoorSymbol(doc, typeName);

    /// <summary>Exposed for batch command.</summary>
    public static double ToFeetShared(double meters) => ToFeet(meters);

    private static FamilySymbol? ResolveDoorSymbol(Document doc, string? typeName)
    {
        var symbols = new FilteredElementCollector(doc)
            .OfClass(typeof(FamilySymbol))
            .OfCategory(BuiltInCategory.OST_Doors)
            .Cast<FamilySymbol>()
            .ToList();
        if (symbols.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(typeName))
        {
            return symbols[0];
        }
        return symbols.FirstOrDefault(s =>
            string.Equals(s.Name, typeName, StringComparison.OrdinalIgnoreCase));
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class DoorParams
    {
        [JsonPropertyName("wall_id")] public long WallId { get; set; }
        [JsonPropertyName("offset_m")] public double OffsetM { get; set; }
        [JsonPropertyName("type_name")] public string? TypeName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
