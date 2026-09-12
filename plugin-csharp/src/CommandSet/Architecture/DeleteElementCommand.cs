using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Architecture;

/// <summary>
///   Deletes one or more elements by id. Central helper for the generative
///   workflow: "descartá esta variante y probá otra" reduces to a single
///   DeleteElement call with the ids the caller collected earlier.
///
///   Dry-run reports which ids exist vs are missing without touching the model.
///   Apply wraps <c>Document.Delete</c> in a Transaction with rollback so a
///   partial failure leaves the document unchanged.
/// </summary>
internal sealed class DeleteElementCommand : IDjpCommand
{
    public string Name => "Architecture.DeleteElement";

    public string Description =>
        "Deletes one or more elements by id. " +
        "Params: element_ids [long[]], dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<DeleteParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for DeleteElement.");

        if (args.ElementIds is null || args.ElementIds.Length == 0)
        {
            throw new InvalidOperationException("'element_ids' must be a non-empty array.");
        }

        var ids = args.ElementIds.Select(v => new ElementId(v)).ToList();
        var missing = ids
            .Where(id => doc.GetElement(id) is null)
            .Select(id => id.Value)
            .ToList();
        var existing = ids.Where(id => doc.GetElement(id) is not null).ToList();

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                to_delete = existing.Count,
                missing,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        int deletedCount;
        using (var tx = new Transaction(doc, "Pascore: DeleteElement"))
        {
            tx.Start();
            try
            {
                ICollection<ElementId>? deleted = doc.Delete(existing);
                deletedCount = deleted?.Count ?? 0;
                tx.Commit();
            }
            catch
            {
                tx.RollBack();
                throw;
            }
        }

        Logger.Info($"DeleteElement committed: deleted={deletedCount} missing={missing.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            deleted = deletedCount,
            missing,
        }, Json.Options);
    }

    private sealed class DeleteParams
    {
        [JsonPropertyName("element_ids")] public long[]? ElementIds { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
