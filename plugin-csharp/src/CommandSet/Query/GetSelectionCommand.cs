using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Returns what the user currently has selected in the active Revit view,
///   grouped by Category (Walls, Doors, Furniture, Stairs, …). The LLM uses
///   this to know what the user considers "the full plan" before replicating
///   or quantifying — avoiding category blind spots (e.g. forgetting to copy
///   furniture FamilyInstances).
/// </summary>
internal sealed class GetSelectionCommand : IDjpCommand
{
    public string Name => "Query.GetSelection";

    public string Description =>
        "Return elements currently selected in Revit, grouped by Category. Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");
        var uidoc = ctx.UiApp.ActiveUIDocument
            ?? throw new InvalidOperationException("No active UI document.");

        var ids = uidoc.Selection.GetElementIds();
        var elements = ids
            .Select(id => doc.GetElement(id))
            .Where(e => e != null)
            .ToList();

        var byCategory = elements
            .GroupBy(e => e.Category?.Name ?? "<sin categoría>")
            .OrderByDescending(g => g.Count())
            .Select(g => new
            {
                category = g.Key,
                built_in = BuiltInCategoryName(g.First()),
                count = g.Count(),
                element_ids = g.Select(e => e.Id.Value).ToList(),
                sample_types = g
                    .Select(GetTypeName)
                    .Where(s => !string.IsNullOrEmpty(s))
                    .Distinct()
                    .Take(5)
                    .ToList(),
            })
            .ToList();

        return JsonSerializer.Serialize(new
        {
            total = elements.Count,
            by_category = byCategory,
        }, Json.Options);
    }

    private static string? BuiltInCategoryName(Element e)
    {
        try
        {
            var cat = e.Category;
            if (cat == null) return null;
            var bic = (BuiltInCategory)cat.Id.Value;
            return bic.ToString();
        }
        catch
        {
            return null;
        }
    }

    private static string GetTypeName(Element e)
    {
        try
        {
            var typeId = e.GetTypeId();
            if (typeId == ElementId.InvalidElementId) return "";
            var type = e.Document.GetElement(typeId);
            return type?.Name ?? "";
        }
        catch
        {
            return "";
        }
    }
}
