using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Addin;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.View;

/// <summary>
///   Creates the four cardinal facade elevations (norte/sur/este/oeste) for a
///   building footprint. Per RD residential workflow: every project must ship
///   the four "fachadas" along with plans — automating this saves the architect
///   the manual ElevationMarker placement + crop-region resizing every time.
///
///   Uses <c>ElevationMarker.CreateElevationMarker(doc, viewFamilyTypeId, location, scale)</c>
///   to drop a marker outside the bbox along each requested side, then
///   <c>marker.CreateElevation(...)</c> with the Revit-standard index
///   convention (0=N, 1=E, 2=S, 3=W). Each elevation view is renamed to its
///   Spanish label and its crop region is resized to encompass building height
///   plus 1 m of headroom.
/// </summary>
internal sealed class CreateElevationCommand : IDjpCommand
{
    public string Name => "View.CreateElevation";

    public string Description =>
        "Creates cardinal elevation views (N/S/E/W) around a building bbox. " +
        "Params: bbox{x_min,y_min,x_max,y_max}, level_name, " +
        "directions=['north','south','east','west'], view_family_type_name?, dry_run=true.";

    // Revit ElevationMarker index convention: 0=N, 1=E, 2=S, 3=W.
    private static readonly Dictionary<string, int> DirectionIndex = new(StringComparer.OrdinalIgnoreCase)
    {
        ["north"] = 0,
        ["east"] = 1,
        ["south"] = 2,
        ["west"] = 3,
    };

    private static readonly Dictionary<string, string> DirectionLabel = new(StringComparer.OrdinalIgnoreCase)
    {
        ["north"] = "Elevación Norte",
        ["east"] = "Elevación Este",
        ["south"] = "Elevación Sur",
        ["west"] = "Elevación Oeste",
    };

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<CreateElevationParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload for CreateElevation.");

        if (args.Bbox is null)
        {
            throw new InvalidOperationException("'bbox' is required.");
        }
        if (args.Bbox.XMax <= args.Bbox.XMin || args.Bbox.YMax <= args.Bbox.YMin)
        {
            throw new InvalidOperationException(
                "'bbox' must satisfy x_max > x_min and y_max > y_min (meters).");
        }

        var directions = (args.Directions is { Length: > 0 }
            ? args.Directions
            : new[] { "north", "south", "east", "west" })
            .Select(d => d.Trim().ToLowerInvariant())
            .Where(d => DirectionIndex.ContainsKey(d))
            .Distinct()
            .ToList();

        if (directions.Count == 0)
        {
            throw new InvalidOperationException(
                "'directions' must contain at least one of: north, south, east, west.");
        }

        var level = ResolveLevel(doc, args.LevelName)
            ?? throw new InvalidOperationException(
                $"Level not found: '{args.LevelName ?? "<first>"}'.");

        var vft = ResolveElevationViewFamilyType(doc, args.ViewFamilyTypeName)
            ?? throw new InvalidOperationException(
                $"Elevation ViewFamilyType not found: '{args.ViewFamilyTypeName ?? "<first>"}'.");

        const double offsetM = 2.0;
        var levelHeightM = ResolveLevelHeightM(doc, level);
        var headroomM = 1.0;

        if (args.DryRun)
        {
            return JsonSerializer.Serialize(new
            {
                dry_run = true,
                level_name = level.Name,
                view_family_type = vft.Name,
                directions,
                bbox = args.Bbox,
                offset_m = offsetM,
                note = "Preview only — no markers/views created.",
            }, Json.Options);
        }

        var markers = new List<MarkerInfo>();
        var views = new List<ViewInfo>();
        IReadOnlyList<string> warnings;

        using (var tx = TxHelper.Start(doc, "Pascore: CreateElevation"))
        {
            try
            {
                foreach (var dir in directions)
                {
                    var idx = DirectionIndex[dir];
                    var location = MarkerLocation(args.Bbox, dir, offsetM);

                    var marker = ElevationMarker.CreateElevationMarker(
                        doc, vft.Id, location, /*scale*/ 50);

                    var elevView = marker.CreateElevation(doc, doc.ActiveView?.Id ?? GetAnyViewPlanId(doc, level), idx);
                    if (elevView is null)
                    {
                        throw new InvalidOperationException(
                            $"Revit refused to create elevation for direction '{dir}'.");
                    }

                    var label = DirectionLabel[dir];
                    elevView.Name = EnsureUniqueViewName(doc, label);

                    ResizeElevationCrop(elevView, args.Bbox, level, levelHeightM, headroomM, dir);

                    markers.Add(new MarkerInfo
                    {
                        Id = marker.Id.Value,
                        Direction = dir,
                    });
                    views.Add(new ViewInfo
                    {
                        Id = elevView.Id.Value,
                        Name = elevView.Name,
                        Direction = dir,
                    });
                }

                var status = tx.Commit();
                warnings = TxHelper.GetWarnings(tx);
                if (status != TransactionStatus.Committed)
                {
                    throw new InvalidOperationException(
                        $"CreateElevation commit returned {status}. Warnings={warnings.Count}.");
                }
            }
            catch
            {
                if (tx.HasStarted() && !tx.HasEnded()) tx.RollBack();
                throw;
            }
        }

        Logger.Info($"CreateElevation committed: dirs=[{string.Join(",", directions)}] markers={markers.Count} warnings={warnings.Count}");

        return JsonSerializer.Serialize(new
        {
            dry_run = false,
            level_name = level.Name,
            view_family_type = vft.Name,
            markers,
            views,
            warnings = warnings.ToList(),
        }, Json.Options);
    }

    private static XYZ MarkerLocation(BBox2D bbox, string direction, double offsetM)
    {
        var midX = (bbox.XMin + bbox.XMax) / 2.0;
        var midY = (bbox.YMin + bbox.YMax) / 2.0;
        return direction switch
        {
            "north" => new XYZ(ToFeet(midX), ToFeet(bbox.YMax + offsetM), 0),
            "south" => new XYZ(ToFeet(midX), ToFeet(bbox.YMin - offsetM), 0),
            "east" => new XYZ(ToFeet(bbox.XMax + offsetM), ToFeet(midY), 0),
            "west" => new XYZ(ToFeet(bbox.XMin - offsetM), ToFeet(midY), 0),
            _ => throw new InvalidOperationException($"Unknown direction '{direction}'."),
        };
    }

    private static void ResizeElevationCrop(
        Autodesk.Revit.DB.View view,
        BBox2D bbox,
        Level level,
        double levelHeightM,
        double headroomM,
        string direction)
    {
        view.CropBoxActive = true;
        view.CropBoxVisible = true;

        var widthM = direction is "north" or "south"
            ? (bbox.XMax - bbox.XMin)
            : (bbox.YMax - bbox.YMin);

        // Crop X is in elevation-local coords (horizontal along facade); crop Y
        // is vertical. Center horizontally on the building, span level base to
        // level top + headroom.
        var halfWidthFt = ToFeet(widthM / 2.0 + 0.5);
        var baseFt = level.Elevation - ToFeet(0.5); // small margin below floor
        var topFt = level.Elevation + ToFeet(levelHeightM + headroomM);

        var min = new XYZ(-halfWidthFt, baseFt, view.CropBox.Min.Z);
        var max = new XYZ(halfWidthFt, topFt, view.CropBox.Max.Z);
        view.CropBox = new BoundingBoxXYZ
        {
            Transform = view.CropBox.Transform,
            Min = min,
            Max = max,
        };
    }

    private static ElementId GetAnyViewPlanId(Document doc, Level level)
    {
        var vp = new FilteredElementCollector(doc)
            .OfClass(typeof(ViewPlan))
            .Cast<ViewPlan>()
            .FirstOrDefault(v => !v.IsTemplate && v.GenLevel?.Id == level.Id)
            ?? new FilteredElementCollector(doc)
                .OfClass(typeof(ViewPlan))
                .Cast<ViewPlan>()
                .FirstOrDefault(v => !v.IsTemplate);
        return vp?.Id ?? throw new InvalidOperationException(
            "No suitable ViewPlan found to host the elevation marker.");
    }

    private static double ResolveLevelHeightM(Document doc, Level level)
    {
        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level))
            .Cast<Level>()
            .OrderBy(l => l.Elevation)
            .ToList();
        var idx = levels.FindIndex(l => l.Id == level.Id);
        if (idx >= 0 && idx + 1 < levels.Count)
        {
            var diffFt = levels[idx + 1].Elevation - level.Elevation;
            return UnitUtils.ConvertFromInternalUnits(diffFt, UnitTypeId.Meters);
        }
        return 3.0; // fallback typical RD residential floor-to-floor
    }

    private static double ToFeet(double meters) =>
        UnitUtils.ConvertToInternalUnits(meters, UnitTypeId.Meters);

    private static Level? ResolveLevel(Document doc, string? name)
    {
        var levels = new FilteredElementCollector(doc)
            .OfClass(typeof(Level))
            .Cast<Level>()
            .OrderBy(l => l.Elevation)
            .ToList();
        if (levels.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return levels[0];
        }
        return levels.FirstOrDefault(l =>
            string.Equals(l.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static ViewFamilyType? ResolveElevationViewFamilyType(Document doc, string? name)
    {
        var types = new FilteredElementCollector(doc)
            .OfClass(typeof(ViewFamilyType))
            .Cast<ViewFamilyType>()
            .Where(t => t.ViewFamily == ViewFamily.Elevation)
            .ToList();
        if (types.Count == 0)
        {
            return null;
        }
        if (string.IsNullOrWhiteSpace(name))
        {
            return types[0];
        }
        return types.FirstOrDefault(t =>
            string.Equals(t.Name, name, StringComparison.OrdinalIgnoreCase));
    }

    private static string EnsureUniqueViewName(Document doc, string desired)
    {
        var existing = new HashSet<string>(
            new FilteredElementCollector(doc)
                .OfClass(typeof(Autodesk.Revit.DB.View))
                .Cast<Autodesk.Revit.DB.View>()
                .Select(v => v.Name),
            StringComparer.OrdinalIgnoreCase);
        if (!existing.Contains(desired))
        {
            return desired;
        }
        for (var i = 2; i < 1000; i++)
        {
            var candidate = $"{desired} ({i})";
            if (!existing.Contains(candidate))
            {
                return candidate;
            }
        }
        return $"{desired} {Guid.NewGuid():N}";
    }

    private sealed class CreateElevationParams
    {
        [JsonPropertyName("bbox")] public BBox2D? Bbox { get; set; }
        [JsonPropertyName("level_name")] public string? LevelName { get; set; }
        [JsonPropertyName("directions")] public string[]? Directions { get; set; }
        [JsonPropertyName("view_family_type_name")] public string? ViewFamilyTypeName { get; set; }
        [JsonPropertyName("dry_run")] public bool DryRun { get; set; } = true;
    }

    private sealed class BBox2D
    {
        [JsonPropertyName("x_min")] public double XMin { get; set; }
        [JsonPropertyName("y_min")] public double YMin { get; set; }
        [JsonPropertyName("x_max")] public double XMax { get; set; }
        [JsonPropertyName("y_max")] public double YMax { get; set; }
    }

    private sealed class MarkerInfo
    {
        [JsonPropertyName("id")] public long Id { get; set; }
        [JsonPropertyName("direction")] public string Direction { get; set; } = "";
    }

    private sealed class ViewInfo
    {
        [JsonPropertyName("id")] public long Id { get; set; }
        [JsonPropertyName("name")] public string Name { get; set; } = "";
        [JsonPropertyName("direction")] public string Direction { get; set; } = "";
    }
}
