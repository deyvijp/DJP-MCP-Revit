using System;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.View;

/// <summary>
///   Creates a <see cref="ViewSheet"/> (plano) using a TitleBlock FamilySymbol
///   discovered from <c>OST_TitleBlocks</c>. If <c>title_block_type_name</c>
///   is null/empty, the first available TitleBlock symbol in the document is
///   used. The symbol is activated automatically if not already active.
///
///   Sets the resulting sheet's <c>Name</c> and <c>SheetNumber</c> via the
///   built-in parameters so the value matches what the Project Browser shows.
/// </summary>
internal sealed class CreateSheetCommand : IDjpCommand
{
    public string Name => "Annotation.CreateSheet";

    public string Description =>
        "Creates a ViewSheet (plano) with a TitleBlock. " +
        "Params: name, number ('A-101'), title_block_type_name?, dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<CreateSheetParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateSheet.");

        if (string.IsNullOrWhiteSpace(args.Name))
        {
            throw new InvalidOperationException("'name' is required.");
        }
        if (string.IsNullOrWhiteSpace(args.Number))
        {
            throw new InvalidOperationException("'number' is required.");
        }

        var symbol = ResolveTitleBlock(doc, args.TitleBlockTypeName)
            ?? throw new InvalidOperationException(
                args.TitleBlockTypeName is null
                    ? "No TitleBlock FamilySymbol found in the document. Load a title block family first."
                    : $"TitleBlock type not found: '{args.TitleBlockTypeName}'.");

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                name = args.Name,
                number = args.Number,
                title_block_type_name = symbol.Name,
                title_block_id = symbol.Id.Value,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long sheetId;
        long titleBlockId = symbol.Id.Value;
        using (var tx = new Transaction(doc, $"Pascore: CreateSheet '{args.Number}'"))
        {
            tx.Start();
            try
            {
                if (!symbol.IsActive)
                {
                    symbol.Activate();
                    doc.Regenerate();
                }

                var sheet = ViewSheet.Create(doc, symbol.Id)
                    ?? throw new InvalidOperationException(
                        "Revit refused to create the ViewSheet.");

                var nameParam = sheet.get_Parameter(BuiltInParameter.SHEET_NAME);
                if (nameParam is not null && !nameParam.IsReadOnly)
                {
                    nameParam.Set(args.Name);
                }
                else
                {
                    sheet.Name = args.Name;
                }

                var numberParam = sheet.get_Parameter(BuiltInParameter.SHEET_NUMBER);
                if (numberParam is not null && !numberParam.IsReadOnly)
                {
                    numberParam.Set(args.Number);
                }
                else
                {
                    sheet.SheetNumber = args.Number;
                }

                sheetId = sheet.Id.Value;
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateSheet committed: id={sheetId} number='{args.Number}' name='{args.Name}' title_block={titleBlockId}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = sheetId,
            name = args.Name,
            number = args.Number,
            title_block_id = titleBlockId,
        }, Json.Options);
    }

    private static FamilySymbol? ResolveTitleBlock(Document doc, string? name)
    {
        var symbols = new FilteredElementCollector(doc)
            .OfCategory(BuiltInCategory.OST_TitleBlocks)
            .OfClass(typeof(FamilySymbol))
            .Cast<FamilySymbol>()
            .ToList();
        if (symbols.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return symbols[0];
        }
        return symbols.FirstOrDefault(s =>
            string.Equals(s.Name, name, StringComparison.OrdinalIgnoreCase)
            || string.Equals(
                $"{s.FamilyName} : {s.Name}", name, StringComparison.OrdinalIgnoreCase));
    }

    private sealed class CreateSheetParams
    {
        [JsonPropertyName("name")] public string Name { get; set; } = "";
        [JsonPropertyName("number")] public string Number { get; set; } = "";
        [JsonPropertyName("title_block_type_name")] public string? TitleBlockTypeName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
