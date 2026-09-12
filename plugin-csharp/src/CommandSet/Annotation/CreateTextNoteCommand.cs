using System;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Annotation;

/// <summary>
///   Places a TextNote at a 2D point in the active plan view.
///
///   This is a pragmatic placeholder for labelled wall/room lengths until
///   Ola 2 ships a real <c>Annotation.CreateLinearDimension</c> backed by
///   Revit's associative Dimension element (requires Face reference
///   discovery — non-trivial and out of Fase 1 scope).
/// </summary>
internal sealed class CreateTextNoteCommand : IDjpCommand
{
    public string Name => "Annotation.CreateTextNote";

    public string Description =>
        "Places a TextNote at a 2D point in the active view. " +
        "Params: text, x, y (meters), dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<TextNoteParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateTextNote.");

        if (string.IsNullOrEmpty(args.Text))
        {
            throw new InvalidOperationException("'text' is required.");
        }

        var view = doc.ActiveView
            ?? throw new InvalidOperationException("No active view.");

        var textTypeId = new FilteredElementCollector(doc)
            .OfClass(typeof(TextNoteType))
            .FirstElementId();
        if (textTypeId == ElementId.InvalidElementId)
        {
            throw new InvalidOperationException("No TextNoteType found in the document.");
        }

        var pt = new XYZ(ToFeet(args.X), ToFeet(args.Y), 0);

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                text = args.Text,
                x = args.X,
                y = args.Y,
                view = view.Name,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long createdId;
        using (var tx = new Transaction(doc, $"Pascore: TextNote '{args.Text}'"))
        {
            tx.Start();
            try
            {
                var note = TextNote.Create(doc, view.Id, pt, args.Text, textTypeId);
                createdId = note.Id.Value;
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info($"CreateTextNote committed: id={createdId} text='{args.Text}'");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = createdId,
            text = args.Text,
            x = args.X,
            y = args.Y,
            view = view.Name,
        }, Json.Options);
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private sealed class TextNoteParams
    {
        [JsonPropertyName("text")] public string Text { get; set; } = "";
        [JsonPropertyName("x")] public double X { get; set; }
        [JsonPropertyName("y")] public double Y { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
