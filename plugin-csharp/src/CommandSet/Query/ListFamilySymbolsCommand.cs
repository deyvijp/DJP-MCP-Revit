using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Lists every FamilySymbol (family type) currently loaded in the
///   document, optionally filtered by Category (e.g. OST_Furniture,
///   OST_Windows, OST_PlumbingFixtures). The LLM uses this to pick real
///   family type names before calling <c>Architecture.PlaceFamilyInstance</c>
///   — avoids the temptation to invent placeholder rectangles.
///
///   Complements <see cref="ListDoorTypesCommand"/> and
///   <see cref="ListWallTypesCommand"/>, which are kept as thin aliases
///   for ergonomics.
/// </summary>
internal sealed class ListFamilySymbolsCommand : IDjpCommand
{
    public string Name => "Query.ListFamilySymbols";

    public string Description =>
        "List FamilySymbols loaded in the document. Optional category filter " +
        "(BuiltInCategory string, e.g. 'OST_Furniture'). Read-only.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        ListParams args;
        try
        {
            args = JsonSerializer.Deserialize<ListParams>(payloadJson, Json.Options)
                   ?? new ListParams();
        }
        catch
        {
            args = new ListParams();
        }

        var collector = new FilteredElementCollector(doc).OfClass(typeof(FamilySymbol));
        if (!string.IsNullOrWhiteSpace(args.Category))
        {
            if (Enum.TryParse<BuiltInCategory>(args.Category, out var bic))
            {
                collector = collector.OfCategory(bic);
            }
            else
            {
                throw new InvalidOperationException(
                    $"Unknown BuiltInCategory '{args.Category}'. " +
                    "Use 'OST_Furniture', 'OST_Windows', 'OST_Doors', " +
                    "'OST_PlumbingFixtures', etc.");
            }
        }

        var symbols = collector
            .Cast<FamilySymbol>()
            .OrderBy(s => s.Category?.Name)
            .ThenBy(s => s.FamilyName)
            .ThenBy(s => s.Name)
            .Select(s => new
            {
                id = s.Id.Value,
                category = s.Category?.Name,
                built_in = SafeBuiltIn(s.Category),
                family_name = s.FamilyName,
                type_name = s.Name,
                is_active = s.IsActive,
            })
            .ToList();

        return JsonSerializer.Serialize(new
        {
            count = symbols.Count,
            category_filter = args.Category,
            symbols,
        }, Json.Options);
    }

    private static string? SafeBuiltIn(Category? cat)
    {
        try
        {
            if (cat == null) return null;
            return ((BuiltInCategory)cat.Id.Value).ToString();
        }
        catch { return null; }
    }

    private sealed class ListParams
    {
        [JsonPropertyName("category")] public string? Category { get; set; }
    }
}
