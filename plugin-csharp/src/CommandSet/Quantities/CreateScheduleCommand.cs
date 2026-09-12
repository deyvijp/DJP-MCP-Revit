using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Quantities;

/// <summary>
///   Creates a <see cref="ViewSchedule"/> for the requested category and
///   appends the user-provided fields by parameter name.
///
///   This is the headless equivalent of the Revit ribbon's
///   "View » Schedules » Schedule/Quantities" workflow: pick a category,
///   pick fields, get a tabular construction-document deliverable that
///   stays live with the model.
///
///   Field names are matched against
///   <see cref="ScheduleDefinition.GetSchedulableFields"/> via
///   <c>SchedulableField.GetName(Document)</c> so the LLM can pass
///   user-visible labels (e.g. "Family", "Type", "Width") without having
///   to know parameter ids.
/// </summary>
internal sealed class CreateScheduleCommand : IDjpCommand
{
    public string Name => "Quantities.CreateSchedule";

    public string Description =>
        "Create a ViewSchedule for a category and append fields by parameter name. " +
        "Params: category_builtin (e.g. 'OST_Doors'), name, fields[], dry_run=true.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<CreateScheduleParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateSchedule.");

        if (string.IsNullOrWhiteSpace(args.CategoryBuiltin))
        {
            throw new InvalidOperationException("'category_builtin' is required.");
        }

        if (string.IsNullOrWhiteSpace(args.Name))
        {
            throw new InvalidOperationException("'name' is required.");
        }

        if (!Enum.TryParse<BuiltInCategory>(args.CategoryBuiltin, ignoreCase: false, out var bic))
        {
            throw new InvalidOperationException(
                $"Unknown BuiltInCategory: '{args.CategoryBuiltin}'. " +
                "Use Revit BuiltInCategory tokens, e.g. 'OST_Doors', 'OST_Windows', 'OST_Walls', 'OST_Rooms'.");
        }

        var categoryId = new ElementId(bic);
        var requestedFields = args.Fields ?? new List<string>();

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                category_builtin = args.CategoryBuiltin,
                name = args.Name,
                requested_fields = requestedFields,
                note = "Preview only — no transaction committed.",
            }, Json.Options);
        }

        long scheduleId;
        int matchedFieldCount;
        int rowCountEstimate;
        var unmatched = new List<string>();
        IReadOnlyList<string> warnings;
        using (var tx = TxHelper.Start(doc, $"Pascore: CreateSchedule '{args.Name}'"))
        {
            try
            {
                var schedule = ViewSchedule.CreateSchedule(doc, ElementId.InvalidElementId, categoryId)
                    ?? throw new InvalidOperationException(
                        $"Revit refused to create a ViewSchedule for category '{args.CategoryBuiltin}'.");

                schedule.Name = args.Name;

                var definition = schedule.Definition;
                var schedulable = definition.GetSchedulableFields();

                // Index by user-visible name for O(1) match per requested field.
                var byName = new Dictionary<string, SchedulableField>(StringComparer.OrdinalIgnoreCase);
                foreach (var sf in schedulable)
                {
                    var label = sf.GetName(doc);
                    if (!string.IsNullOrEmpty(label) && !byName.ContainsKey(label))
                    {
                        byName[label] = sf;
                    }
                }

                matchedFieldCount = 0;
                foreach (var requested in requestedFields)
                {
                    if (string.IsNullOrWhiteSpace(requested))
                    {
                        continue;
                    }
                    if (byName.TryGetValue(requested, out var sf))
                    {
                        definition.AddField(sf);
                        matchedFieldCount++;
                    }
                    else
                    {
                        unmatched.Add(requested);
                    }
                }

                scheduleId = schedule.Id.Value;

                // Columnas a medida del texto: sin esto "Cantidad" salía partido
                // en dos líneas en la lámina (visto en la tabla de puertas).
                doc.Regenerate();
                FitColumnWidths(doc, schedule);

                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"CreateSchedule commit returned {status}. Warnings={warnings.Count}.");
                }

                // Best-effort row count: the schedule's ScheduleData isn't
                // populated until regen, so we count instances of the category
                // as a stable, cheap estimate.
                rowCountEstimate = new FilteredElementCollector(doc)
                    .OfCategoryId(categoryId)
                    .WhereElementIsNotElementType()
                    .GetElementCount();
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info(
            $"CreateSchedule committed: id={scheduleId} name='{args.Name}' " +
            $"category='{args.CategoryBuiltin}' fields={matchedFieldCount}/{requestedFields.Count} " +
            $"rows~{rowCountEstimate}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            element_id = scheduleId,
            name = args.Name,
            category_builtin = args.CategoryBuiltin,
            field_count = matchedFieldCount,
            row_count_estimate = rowCountEstimate,
            unmatched_fields = unmatched,
            warnings = warnings.Distinct().ToList(),
        }, Json.Options);
    }

    /// <summary>
    ///   Ensancha cada columna visible hasta que quepan el encabezado y el
    ///   valor más largo en una línea. Solo ensancha: una columna que ya era
    ///   más ancha se respeta. Mismo criterio que engine/tablas.py.
    /// </summary>
    internal static void FitColumnWidths(Document doc, ViewSchedule schedule)
    {
        const double pie = 0.3048;
        const double factorAncho = 0.80;
        const double margenM = 0.0030;
        const double anchoMinM = 0.010;

        var tamano = 0.0024;
        try
        {
            if (doc.GetElement(schedule.BodyTextTypeId) is TextNoteType tt)
            {
                var v = tt.get_Parameter(BuiltInParameter.TEXT_SIZE)?.AsDouble() ?? 0;
                if (v > 0) tamano = v * pie;
            }
        }
        catch (Exception)
        {
            // Sin tipo de texto legible se usa 2.4 mm.
        }

        var definition = schedule.Definition;
        var visibles = new List<ScheduleField>();
        for (var i = 0; i < definition.GetFieldCount(); i++)
        {
            var f = definition.GetField(i);
            if (!f.IsHidden) visibles.Add(f);
        }

        var datos = schedule.GetTableData();
        for (var col = 0; col < visibles.Count; col++)
        {
            var campo = visibles[col];
            var largo = Math.Max(1, (campo.ColumnHeading ?? "").Length);
            foreach (var tipo in new[] { SectionType.Header, SectionType.Body })
            {
                try
                {
                    var sec = datos.GetSectionData(tipo);
                    for (var r = 0; r < sec.NumberOfRows; r++)
                    {
                        // Celdas fusionadas a lo ancho (título, "Total general",
                        // cabeceras de grupo) no miden la columna.
                        var fusion = sec.GetMergedCell(r, col);
                        if (fusion.Right != fusion.Left) continue;
                        var texto = schedule.GetCellText(tipo, r, col) ?? "";
                        if (tipo == SectionType.Header && texto == schedule.Name) continue;
                        if (texto.Length > largo) largo = texto.Length;
                    }
                }
                catch (Exception)
                {
                    // Una sección sin filas no cuenta.
                }
            }
            var ancho = Math.Max(anchoMinM, largo * tamano * factorAncho + 2 * margenM);
            var actual = campo.GridColumnWidth * pie;
            if (ancho > actual + 0.0005)
            {
                campo.GridColumnWidth = ancho / pie;
            }
        }
    }

    private sealed class CreateScheduleParams
    {
        [JsonPropertyName("category_builtin")] public string CategoryBuiltin { get; set; } = "";
        [JsonPropertyName("name")] public string Name { get; set; } = "";
        [JsonPropertyName("fields")] public List<string>? Fields { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }
}
