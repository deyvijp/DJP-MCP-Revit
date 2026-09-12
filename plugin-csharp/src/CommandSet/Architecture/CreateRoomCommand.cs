using System;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Architecture;

/// <summary>
///   Creates a Room at a 2D point and, when the active view is a ViewPlan at
///   the same level, adds a RoomTag so the name is visible in the plan.
///
///   The caller must pass a point that lies *inside* an enclosed area bounded
///   by room-bounding elements (walls placed with Architecture.CreateWall do
///   count as room-bounding by default). If Revit refuses to place a room,
///   the transaction rolls back and an informative error is surfaced.
/// </summary>
internal sealed class CreateRoomCommand : IDjpCommand
{
    public string Name => "Architecture.CreateRoom";

    public string Description =>
        "Creates a named Room + RoomTag at a 2D point. " +
        "Params: name, x, y (meters), number?, level_name?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<CreateRoomParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateRoom.");

        if (string.IsNullOrWhiteSpace(args.Name))
        {
            throw new InvalidOperationException("'name' is required.");
        }

        var level = ResolveLevel(doc, args.LevelName)
            ?? throw new InvalidOperationException(
                $"Level not found: '{args.LevelName ?? "<first>"}'.");

        var pt = new UV(ToFeet(args.X), ToFeet(args.Y));

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                name = args.Name,
                number = args.Number,
                level_name = level.Name,
                x = args.X,
                y = args.Y,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long roomId;
        long tagId = -1;
        using (var tx = new Transaction(doc, $"Pascore: CreateRoom '{args.Name}'"))
        {
            tx.Start();
            try
            {
                var room = doc.Create.NewRoom(level, pt)
                    ?? throw new InvalidOperationException(
                        $"Revit refused to place a Room at ({args.X:F2},{args.Y:F2}). " +
                        "The point must lie inside an enclosed area bounded by walls or other " +
                        "room-bounding elements.");

                room.Name = args.Name;
                if (!string.IsNullOrWhiteSpace(args.Number))
                {
                    room.Number = args.Number!;
                }
                roomId = room.Id.Value;

                if (doc.ActiveView is ViewPlan vp && vp.GenLevel?.Id == level.Id)
                {
                    var tag = doc.Create.NewRoomTag(new LinkElementId(room.Id), pt, vp.Id);
                    if (tag is not null)
                    {
                        tagId = tag.Id.Value;
                    }
                }

                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info($"CreateRoom committed: name='{args.Name}' room_id={roomId} tag_id={tagId}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            room_id = roomId,
            tag_id = tagId,
            name = args.Name,
            number = args.Number,
            level_name = level.Name,
            x = args.X,
            y = args.Y,
        }, Json.Options);
    }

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

    private sealed class CreateRoomParams
    {
        [JsonPropertyName("name")] public string Name { get; set; } = "";
        [JsonPropertyName("number")] public string? Number { get; set; }
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
