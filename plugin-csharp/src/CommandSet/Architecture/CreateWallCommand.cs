using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Architecture;

/// <summary>
///   Creates a straight wall between two 2D points at a given level.
///   First real write command — establishes the Transaction + rollback pattern
///   that every subsequent write must follow (project rule #1).
///
///   Units are meters on the wire; converted to feet (Revit internal) inside.
///   Defaults to <c>dry_run=true</c> so the orchestrator can preview before
///   mutating the document (project rule #2).
/// </summary>
internal sealed class CreateWallCommand : IDjpCommand
{
    public string Name => "Architecture.CreateWall";

    public string Description =>
        "Creates a straight wall between two 2D points. " +
        "Params: start{x,y}, end{x,y} (meters), height_m, level_name?, wall_type_name?, dry_run=true. " +
        "Requires an active document.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document. Open a model before calling Architecture.CreateWall.");

        var args = JsonSerializer.Deserialize<CreateWallParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateWall.");

        if (args.Start is null || args.End is null)
        {
            throw new InvalidOperationException("'start' and 'end' are required.");
        }
        if (args.HeightM <= 0)
        {
            throw new InvalidOperationException("'height_m' must be > 0.");
        }

        var level = ResolveLevel(doc, args.LevelName)
            ?? throw new InvalidOperationException(
                $"Level not found: '{args.LevelName ?? "<first level>"}'. " +
                "Use System.ListCommands for available discovery commands.");

        var wallType = ResolveWallType(doc, args.WallTypeName)
            ?? throw new InvalidOperationException(
                $"Wall type not found: '{args.WallTypeName ?? "<first basic wall>"}'.");

        var p1 = new XYZ(ToFeet(args.Start.X), ToFeet(args.Start.Y), 0);
        var p2 = new XYZ(ToFeet(args.End.X), ToFeet(args.End.Y), 0);
        var heightFt = ToFeet(args.HeightM);

        var lengthM = args.Start.DistanceTo(args.End);
        if (lengthM < 0.001)
        {
            throw new InvalidOperationException("Wall length is effectively zero (start ≈ end).");
        }

        if (args.DryRun)
        {
            Logger.Info($"CreateWall dry-run: len={lengthM:F3}m level='{level.Name}' type='{wallType.Name}'");
            return Serialize(new CreateWallResult
            {
                DryRun = true,
                ElementId = null,
                LengthM = lengthM,
                HeightM = args.HeightM,
                LevelName = level.Name,
                WallTypeName = wallType.Name,
                Start = args.Start,
                End = args.End,
                Note = "Preview only — no transaction committed. Re-call with dry_run=false to apply.",
            });
        }

        long createdId;
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, "Pascore: CreateWall"))
        {
            try
            {
                createdId = CreateWallCore(doc, p1, p2, heightFt, level, wallType);
                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"Wall commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info($"CreateWall committed: id={createdId} len={lengthM:F3}m level='{level.Name}' warnings={warnings.Count}");

        return Serialize(new CreateWallResult
        {
            DryRun = false,
            ElementId = createdId,
            LengthM = lengthM,
            HeightM = args.HeightM,
            LevelName = level.Name,
            WallTypeName = wallType.Name,
            Start = args.Start,
            End = args.End,
            Warnings = warnings.ToList(),
        });
    }

    /// <summary>
    ///   Transaction-less core: creates the Revit Wall and returns its id.
    ///   Caller must already be in an active Transaction (e.g. through
    ///   <see cref="TxHelper"/>). Shared with <c>BatchCreateWallsCommand</c>
    ///   so batch and single-wall paths exercise identical logic.
    /// </summary>
    public static long CreateWallCore(
        Document doc, XYZ p1, XYZ p2, double heightFt, Level level, WallType wallType)
    {
        var curve = Line.CreateBound(p1, p2);
        var wall = Wall.Create(doc, curve, wallType.Id, level.Id, heightFt, 0.0, false, false);
        return wall.Id.Value;
    }

    /// <summary>Exposed for batch command so it can resolve the same way.</summary>
    public static Level? ResolveLevelShared(Document doc, string? name) => ResolveLevel(doc, name);

    /// <summary>Exposed for batch command.</summary>
    public static WallType? ResolveWallTypeShared(Document doc, string? name) => ResolveWallType(doc, name);

    /// <summary>Exposed for batch command.</summary>
    public static double ToFeetShared(double meters) => ToFeet(meters);

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private static Level? ResolveLevel(Document doc, string? name)
    {
        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level))
            .Cast<Level>()
            .OrderBy(l => l.Elevation)
            .ToList();
        if (levels.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return levels[0];
        }
        return levels.FirstOrDefault(l =>
            string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static WallType? ResolveWallType(Document doc, string? name)
    {
        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(WallType))
            .WhereElementIsElementType()
            .Cast<WallType>()
            .ToList();
        if (types.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return types.FirstOrDefault(t => t.Kind == WallKind.Basic) ?? types[0];
        }
        return types.FirstOrDefault(t =>
            string.Equals(t.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static string Serialize(CreateWallResult result) =>
        JsonSerializer.Serialize(result, Json.Options);

    private sealed class CreateWallParams
    {
        [JsonPropertyName("start")] public Point2D? Start { get; set; }
        [JsonPropertyName("end")] public Point2D? End { get; set; }
        [JsonPropertyName("height_m")] public double HeightM { get; set; } = 3.0;
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("wall_type_name")] public string? WallTypeName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class Point2D
    {
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }

        public double DistanceTo(Point2D other)
        {
            var dx = X - other.X;
            var dy = Y - other.Y;
            return Math.Sqrt(dx * dx + dy * dy);
        }
    }

    private sealed class CreateWallResult
    {
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; }
        [JsonPropertyName("element_id")] public long? ElementId { get; set; }
        [JsonPropertyName("length_m")] public double LengthM { get; set; }
        [JsonPropertyName("height_m")] public double HeightM { get; set; }
        [JsonPropertyName("level_name")] public string LevelName { get; set; } = "";
        [JsonPropertyName("wall_type_name")] public string WallTypeName { get; set; } = "";
        [JsonPropertyName("start")] public Point2D Start { get; set; } = new();
        [JsonPropertyName("end")] public Point2D End { get; set; } = new();
        [JsonPropertyName("note")] public string? Note { get; set; }
        [JsonPropertyName("warnings")] public List<string>? Warnings { get; set; }
    }
}
