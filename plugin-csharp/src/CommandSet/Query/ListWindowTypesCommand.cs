using System;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Lists every window FamilySymbol (type) currently loaded in the active
///   document. Read-only — no Transaction. Consumed by
///   <c>Architecture.CreateWindow</c> to let the agent pick a type by name
///   before placing a window.
/// </summary>
internal sealed class ListWindowTypesCommand : IDjpCommand
{
    public string Name => "Query.ListWindowTypes";

    public string Description =>
        "Lists all window FamilySymbols (types) loaded in the active document. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(FamilySymbol))
            .OfCategory(BuiltInCategory.OST_Windows)
            .Cast<FamilySymbol>()
            .OrderBy(s => s.FamilyName)
            .ThenBy(s => s.Name)
            .Select(s =>
            {
                double? widthM = null;
                double? heightM = null;
                var wParam = s.get_Parameter(BuiltInParameter.WINDOW_WIDTH);
                if (wParam != null && wParam.StorageType == StorageType.Double)
                    widthM = Math.Round(UnitUtils.ConvertFromInternalUnits(wParam.AsDouble(), UnitTypeId.Meters), 3);
                var hParam = s.get_Parameter(BuiltInParameter.WINDOW_HEIGHT);
                if (hParam != null && hParam.StorageType == StorageType.Double)
                    heightM = Math.Round(UnitUtils.ConvertFromInternalUnits(hParam.AsDouble(), UnitTypeId.Meters), 3);
                return new
                {
                    id = s.Id.Value,
                    type_name = s.Name,
                    family_name = s.FamilyName,
                    width_m = widthM,
                    height_m = heightM,
                    is_active = s.IsActive,
                };
            })
            .ToList();

        return JsonSerializer.Serialize(new { count = types.Count, types }, Json.Options);
    }
}
