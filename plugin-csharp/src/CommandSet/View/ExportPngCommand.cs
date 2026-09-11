using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.View;

/// <summary>
///   Renders a view to PNG and returns the bytes as base64 in the response
///   plus the file path. Read-only: no Transaction needed.
///
///   Used by the orchestrator to close the visual feedback loop — the
///   architect sees the plan inline in chat without opening Revit.
/// </summary>
internal sealed class ExportPngCommand : IDjpCommand
{
    public string Name => "View.ExportPng";

    public string Description =>
        "Exports a view (active by default) to PNG. " +
        "Params: view_name?, width_px=1600, output_dir?, dry_run=false.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<ExportParams>(payloadJson, Json.Options)
            ?? new ExportParams();

        var view = ResolveView(doc, args.ViewName)
            ?? throw new InvalidOperationException(
                args.ViewName is null
                    ? "No active view."
                    : $"View not found: '{args.ViewName}'.");

        if (view.CanBePrinted == false)
        {
            throw new InvalidOperationException($"View '{view.Name}' cannot be printed/exported.");
        }

        var dir = string.IsNullOrWhiteSpace(args.OutputDir)
            ? Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "DJPMCP", "exports")
            : args.OutputDir!;
        Directory.CreateDirectory(dir);
        var baseName = Sanitize($"{doc.Title}_{view.Name}_{DateTime.UtcNow:yyyyMMddHHmmss}");
        var outBase = Path.Combine(dir, baseName);

        var opts = new ImageExportOptions
        {
            ExportRange = ExportRange.SetOfViews,
            FilePath = outBase,
            FitDirection = FitDirectionType.Horizontal,
            HLRandWFViewsFileType = ImageFileType.PNG,
            ShadowViewsFileType = ImageFileType.PNG,
            ImageResolution = ImageResolution.DPI_150,
            PixelSize = args.WidthPx <= 0 ? 1600 : args.WidthPx,
            ZoomType = ZoomFitType.FitToPage,
        };
        opts.SetViewsAndSheets(new List<ElementId> { view.Id });

        doc.ExportImage(opts);

        // Revit appends suffixes + extensions; locate the actual file.
        var producedFile = Directory.GetFiles(dir, baseName + "*")
            .OrderByDescending(File.GetLastWriteTimeUtc)
            .FirstOrDefault()
            ?? throw new IOException(
                $"ExportImage did not produce a file at {outBase}*");

        var bytes = File.ReadAllBytes(producedFile);
        var base64 = Convert.ToBase64String(bytes);

        Logger.Info($"ExportPng: view='{view.Name}' → {producedFile} ({bytes.Length} bytes)");

        return JsonSerializer.Serialize(new
        {
            view_id = view.Id.Value,
            view_name = view.Name,
            file_path = producedFile,
            size_bytes = bytes.Length,
            width_px = opts.PixelSize,
            png_base64 = base64,
        }, Json.Options);
    }

    private static Autodesk.Revit.DB.View? ResolveView(Document doc, string? name)
    {
        if (string.IsNullOrWhiteSpace(name))
        {
            return doc.ActiveView;
        }
        return new FilteredElementCollector(doc)
            .OfClass(typeof(Autodesk.Revit.DB.View))
            .Cast<Autodesk.Revit.DB.View>()
            .FirstOrDefault(v =>
                string.Equals(v.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static string Sanitize(string name)
    {
        foreach (var c in Path.GetInvalidFileNameChars())
        {
            name = name.Replace(c, '_');
        }
        return name;
    }

    private sealed class ExportParams
    {
        [JsonPropertyName("view_name")] public string? ViewName { get; set; }
        [JsonPropertyName("output_dir")] public string? OutputDir { get; set; }
        [JsonPropertyName("width_px")] public int WidthPx { get; set; } = 1600;
    }
}
