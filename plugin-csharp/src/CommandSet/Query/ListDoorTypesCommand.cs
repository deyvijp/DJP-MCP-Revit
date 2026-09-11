using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Lists every door FamilySymbol (type) currently loaded in the active
///   document. Read-only — no Transaction. Consumed by
///   <c>Architecture.CreateDoor</c> to let the agent pick a type by name
///   before placing a door (and to know what's available vs what needs
///   <c>Insert.LoadFamily</c>).
/// </summary>
internal sealed class ListDoorTypesCommand : IDjpCommand
{
    public string Name => "Query.ListDoorTypes";

    public string Description =>
        "Lists all door FamilySymbols (types) loaded in the active document. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(FamilySymbol))
            .OfCategory(BuiltInCategory.OST_Doors)
            .Cast<FamilySymbol>()
            .OrderBy(s => s.FamilyName)
            .ThenBy(s => s.Name)
            .Select(s => new
            {
                id = s.Id.Value,
                type_name = s.Name,
                family_name = s.FamilyName,
                is_active = s.IsActive,
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = types.Count, types }, Json.Options);
    }
}
