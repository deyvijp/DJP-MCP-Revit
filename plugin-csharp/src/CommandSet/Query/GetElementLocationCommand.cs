using System;
using System.Text.Json;
using System.Text.Json.Serialization;
using Autodesk.Revit.DB;
using DJPMCP.Plugin.Shared;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.CommandSet.Query;

/// <summary>
///   Returns the actual placed location, rotation and bounding box of any
///   element — so the orchestrator can verify where a FamilyInstance ended
///   up after <c>PlaceFamilyInstance</c>, detect mis-rotations, and catch
///   families whose native orientation differs from what we assumed.
///
///   Without this, every bedroom iteration was guesswork because we had
///   no post-hoc visibility into rotation/bbox.
/// </summary>
internal sealed class GetElementLocationCommand : IDjpCommand
{
    public string Name => "Query.GetElementLocation";

    public string Description =>
        "Return placed location, facing/hand orientation, rotation and bbox " +
        "(in meters, world coords) of any element. Params: element_id.";

    public string Execute(CommandContext ctx, string payloadJson)
    {
        var doc = ctx.Document ?? throw new InvalidOperationException(
            "No active Revit document.");

        var args = JsonSerializer.Deserialize<LocParams>(payloadJson, Json.Options)
            ?? throw new InvalidOperationException("Invalid payload.");
        if (!args.ElementId.HasValue)
            throw new InvalidOperationException("'element_id' is required.");

        var el = doc.GetElement(new ElementId(args.ElementId.Value))
            ?? throw new InvalidOperationException(
                $"Element {args.ElementId.Value} not found.");

        var result = new System.Collections.Generic.Dictionary<string, object?>
        {
            ["element_id"] = el.Id.Value,
            ["class"] = el.GetType().Name,
            ["category"] = el.Category?.Name,
            ["name"] = el.Name,
        };

        // Location point / curve
        if (el.Location is LocationPoint lp)
        {
            result["location_point"] = new
            {
                x = M(lp.Point.X), y = M(lp.Point.Y), z = M(lp.Point.Z),
            };
            result["rotation_deg"] = lp.Rotation * 180.0 / Math.PI;
        }
        else if (el.Location is LocationCurve lc)
        {
            result["location_curve"] = new
            {
                start = new { x = M(lc.Curve.GetEndPoint(0).X), y = M(lc.Curve.GetEndPoint(0).Y), z = M(lc.Curve.GetEndPoint(0).Z) },
                end = new { x = M(lc.Curve.GetEndPoint(1).X), y = M(lc.Curve.GetEndPoint(1).Y), z = M(lc.Curve.GetEndPoint(1).Z) },
                length_m = M(lc.Curve.Length),
            };
        }

        // TextNote — annotation lacks Location/curve but has Coord + Width.
        // Compute a planar bbox so the LLM can detect labels overlapping
        // walls, fixtures or other annotations.
        if (el is TextNote tn)
        {
            var coord = tn.Coord;
            double widthFt = tn.Width;
            double heightFt = 0;
            try
            {
                heightFt = tn.Height;
            }
            catch
            {
                // Height may not be available on all TextNote subtypes.
                heightFt = widthFt * 0.05;  // fallback: assume ratio.
            }
            result["text"] = tn.Text;
            result["text_width_m"] = M(widthFt);
            result["text_height_m"] = M(heightFt);
            result["coord"] = new
            {
                x = M(coord.X), y = M(coord.Y), z = M(coord.Z),
            };
            result["bbox"] = new
            {
                min = new { x = M(coord.X), y = M(coord.Y - heightFt), z = M(coord.Z) },
                max = new { x = M(coord.X + widthFt), y = M(coord.Y), z = M(coord.Z) },
                width_m  = M(widthFt),
                depth_m  = M(heightFt),
                height_m = 0.0,
            };
        }

        // Bounding box (world coords) — for elements where Revit provides it.
        var bbox = el.get_BoundingBox(null);
        if (bbox != null && !result.ContainsKey("bbox"))
        {
            result["bbox"] = new
            {
                min = new { x = M(bbox.Min.X), y = M(bbox.Min.Y), z = M(bbox.Min.Z) },
                max = new { x = M(bbox.Max.X), y = M(bbox.Max.Y), z = M(bbox.Max.Z) },
                width_m  = M(bbox.Max.X - bbox.Min.X),
                depth_m  = M(bbox.Max.Y - bbox.Min.Y),
                height_m = M(bbox.Max.Z - bbox.Min.Z),
            };
        }

        // FamilyInstance orientation vectors
        if (el is FamilyInstance inst)
        {
            result["facing_orientation"] = Vec(inst.FacingOrientation);
            result["hand_orientation"]   = Vec(inst.HandOrientation);
            result["facing_flipped"] = inst.FacingFlipped;
            result["hand_flipped"]   = inst.HandFlipped;
            if (inst.Host != null)
            {
                result["host_id"] = inst.Host.Id.Value;
                result["host_category"] = inst.Host.Category?.Name;
            }
        }

        // Level associated
        var levelParam = el.get_Parameter(BuiltInParameter.FAMILY_LEVEL_PARAM)
            ?? el.get_Parameter(BuiltInParameter.SCHEDULE_LEVEL_PARAM)
            ?? el.get_Parameter(BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM);
        if (levelParam != null && levelParam.StorageType == StorageType.ElementId)
        {
            var lvlId = levelParam.AsElementId();
            var lvl = doc.GetElement(lvlId) as Level;
            if (lvl != null)
            {
                result["level_id"] = lvl.Id.Value;
                result["level_name"] = lvl.Name;
                result["level_elevation_m"] = M(lvl.Elevation);
            }
        }

        return JsonSerializer.Serialize(result, Json.Options);
    }

    private static double M(double feet) =>
        UnitUtils.ConvertFromInternalUnits(feet, UnitTypeId.Meters);

    private static object Vec(XYZ v) => new { x = v.X, y = v.Y, z = v.Z };

    private sealed class LocParams
    {
        [JsonPropertyName("element_id")] public long? ElementId { get; set; }
    }
}
