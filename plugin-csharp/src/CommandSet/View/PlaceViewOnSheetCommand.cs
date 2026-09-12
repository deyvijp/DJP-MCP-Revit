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
///   Places an existing <see cref="Autodesk.Revit.DB.View"/> onto a
///   <see cref="ViewSheet"/> at a 2D location (meters from sheet origin) using
///   <c>Viewport.Create(doc, sheetId, viewId, location)</c>.
///
///   Validates that the view is not already placed on a sheet — Revit raises
///   <c>InvalidOperationException</c> in that case, and the message it
///   surfaces is opaque, so we pre-check via <c>Viewport.CanAddViewToSheet</c>.
/// </summary>
internal sealed class PlaceViewOnSheetCommand : IDjpCommand
{
    public string Name => "Annotation.PlaceViewOnSheet";

    public string Description =>
        "Places a view onto a sheet at (x, y) meters from the sheet origin. " +
        "Params: sheet_id, view_id, x, y (meters), dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<PlaceParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for PlaceViewOnSheet.");

        if (args.SheetId <= 0)
        {
            throw new InvalidOperationException("'sheet_id' is required.");
        }
        if (args.ViewId <= 0)
        {
            throw new InvalidOperationException("'view_id' is required.");
        }

        var sheetId = new ElementId(args.SheetId);
        var viewId = new ElementId(args.ViewId);

        if (doc.GetElement(sheetId) is not ViewSheet sheet)
        {
            throw new InvalidOperationException(
                $"sheet_id={args.SheetId} is not a ViewSheet.");
        }
        if (doc.GetElement(viewId) is not Autodesk.Revit.DB.View view)
        {
            throw new InvalidOperationException(
                $"view_id={args.ViewId} is not a View.");
        }

        // Pre-flight: Revit refuses if the view is already placed on any
        // sheet, or if the view kind cannot be put on a sheet at all.
        if (!Viewport.CanAddViewToSheet(doc, sheetId, viewId))
        {
            var existing = new FilteredElementCollector(doc)
                .OfClass(typeof(Viewport))
                .Cast<Viewport>()
                .FirstOrDefault(vp => vp.ViewId == viewId);
            var hint = existing is not null
                ? $"View '{view.Name}' is already placed on sheet element id {existing.SheetId.Value}."
                : $"View '{view.Name}' (kind={view.ViewType}) cannot be placed on a sheet.";
            throw new InvalidOperationException(hint);
        }

        var location = new XYZ(ToFeet(args.X), ToFeet(args.Y), 0);

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                sheet_id = args.SheetId,
                view_id = args.ViewId,
                x = args.X,
                y = args.Y,
                sheet_number = sheet.SheetNumber,
                view_name = view.Name,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long viewportId;
        using (var tx = new Transaction(doc, $"Pascore: PlaceViewOnSheet view={args.ViewId}"))
        {
            tx.Start();
            try
            {
                var vp = Viewport.Create(doc, sheetId, viewId, location)
                    ?? throw new InvalidOperationException(
                        "Revit refused to create the Viewport.");
                viewportId = vp.Id.Value;
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"PlaceViewOnSheet committed: viewport={viewportId} sheet={args.SheetId} view={args.ViewId} at ({args.X:F2},{args.Y:F2}) m");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            viewport_id = viewportId,
            sheet_id = args.SheetId,
            view_id = args.ViewId,
            x = args.X,
            y = args.Y,
        }, Json.Options);
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class PlaceParams
    {
        [JsonPropertyName("sheet_id")] public long SheetId { get; set; }
        [JsonPropertyName("view_id")] public long ViewId { get; set; }
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
