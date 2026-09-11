using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

internal sealed class ListRoomsCommand : IDjpCommand
{
    public string Name => "Query.ListRooms";

    public string Description =>
        "Lists placed rooms with name, number, area_m2 and location point. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var rooms = new FilteredElementCollector(doc)
            .OfCategory(BuiltInCategory.OST_Rooms)
            .WhereElementIsNotElementType()
            .Cast<Room>()
            .Where(r => r.Area > 0)
            .Select(r =>
            {
                var loc = r.Location as LocationPoint;
                var pt = loc?.Point;
                return new
                {
                    id = r.Id.Value,
                    name = r.Name,
                    number = r.Number,
                    area_m2 = UnitUtils.ConvertFromInternalUnits(r.Area, UnitTypeId.SquareMeters),
                    level_id = r.LevelId.Value,
                    x = pt is null ? (double?)null : UnitUtils.ConvertFromInternalUnits(pt.X, UnitTypeId.Meters),
                    y = pt is null ? (double?)null : UnitUtils.ConvertFromInternalUnits(pt.Y, UnitTypeId.Meters),
                };
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = rooms.Count, rooms }, Json.Options);
    }
}
