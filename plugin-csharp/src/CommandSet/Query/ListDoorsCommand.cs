using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

internal sealed class ListDoorsCommand : IDjpCommand
{
    public string Name => "Query.ListDoors";

    public string Description =>
        "Lists placed door instances with host wall id, type, and location. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var doors = new FilteredElementCollector(doc)
            .OfCategory(BuiltInCategory.OST_Doors)
            .OfClass(typeof(FamilyInstance))
            .Cast<FamilyInstance>()
            .Select(d =>
            {
                var loc = d.Location as LocationPoint;
                var pt = loc?.Point;
                var hostId = d.Host?.Id.Value;
                return new
                {
                    id = d.Id.Value,
                    type_name = d.Symbol.Name,
                    family_name = d.Symbol.FamilyName,
                    host_wall_id = hostId,
                    x = pt is null ? (double?)null : UnitUtils.ConvertFromInternalUnits(pt.X, UnitTypeId.Meters),
                    y = pt is null ? (double?)null : UnitUtils.ConvertFromInternalUnits(pt.Y, UnitTypeId.Meters),
                    facing_flipped = d.FacingFlipped,
                    hand_flipped = d.HandFlipped,
                };
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = doors.Count, doors }, Json.Options);
    }
}
