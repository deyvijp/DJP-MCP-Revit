using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Ribbon;

/// <summary>
///   Dimensions the current selection: one horizontal chain and one vertical
///   chain, both anchored on the real wall faces.
///
///   A wall's location line is not a valid dimension reference — Revit returns
///   null for it on walls created through the API. The stable handle is a
///   planar face obtained with <c>ComputeReferences</c>, which is also what
///   makes the dimension associative: move the wall and the number follows.
///
///   Chains are built per view axis rather than per world axis, so the command
///   behaves correctly in a rotated crop: what the user sees as "horizontal"
///   is the view's right direction, not world X.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class AcotarSeleccionCommand : IExternalCommand
{
    /// <summary>Separation between the drawing and the dimension line, in mm on paper.</summary>
    private const double OffsetPaperMm = 10.0;

    /// <summary>Two faces closer than this along the measured axis are the same reference.</summary>
    private const double DedupeToleranceFt = 0.03;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }

        var doc = uidoc.Document;
        var view = doc.ActiveView;

        if (view is not ViewPlan)
        {
            Aviso("Vista no válida",
                "Acotar selección trabaja sobre una planta. Abre una vista de planta y vuelve a intentarlo.");
            return Result.Cancelled;
        }

        var walls = uidoc.Selection.GetElementIds()
            .Select(doc.GetElement)
            .OfType<Wall>()
            .ToList();

        if (walls.Count == 0)
        {
            Aviso("Nada que acotar",
                "Selecciona los muros que quieres acotar y vuelve a pulsar el botón.\n\n" +
                "Si tenías algo seleccionado, no había ningún muro entre los elementos.");
            return Result.Cancelled;
        }

        // The view axes, so a rotated crop still reads as horizontal / vertical.
        var right = view.RightDirection.Normalize();
        var up = view.UpDirection.Normalize();

        var faces = CollectFaces(walls, view);
        if (faces.Count == 0)
        {
            Aviso("Sin caras utilizables",
                "No pude obtener las caras de los muros seleccionados. " +
                "Comprueba que son muros visibles en esta vista.");
            return Result.Cancelled;
        }

        var bbox = Bounds(walls, right, up);
        double offset = OffsetPaperMm / 1000.0 * view.Scale;
        offset = UnitUtils.ConvertToInternalUnits(offset, UnitTypeId.Meters);

        var chains = new List<(XYZ dir, XYZ along, double offsetAxis)>
        {
            // Horizontal chain: measures along `right`, sits below the selection.
            (right, up, bbox.minUp - offset),
            // Vertical chain: measures along `up`, sits to the left.
            (up, right, bbox.minRight - offset),
        };

        int created = 0;
        int totalRefs = 0;
        var problemas = new List<string>();

        using var tx = new Transaction(doc, "PASCORE: acotar selección");
        tx.Start();
        try
        {
            foreach (var (dir, perp, axisPos) in chains)
            {
                var picked = FacesPerpendicularTo(faces, dir);
                if (picked.Count < 2)
                {
                    problemas.Add(picked.Count == 0
                        ? "no había caras en uno de los ejes"
                        : "solo había una cara en uno de los ejes");
                    continue;
                }

                var origin = XYZ.Zero;
                double from = picked.First().position;
                double to = picked.Last().position;

                var start = origin + dir.Multiply(from) + perp.Multiply(axisPos);
                var end = origin + dir.Multiply(to) + perp.Multiply(axisPos);
                if (start.DistanceTo(end) < 1e-6)
                {
                    continue;
                }

                var refs = new ReferenceArray();
                foreach (var f in picked)
                {
                    refs.Append(f.reference);
                }

                var dim = doc.Create.NewDimension(view, Line.CreateBound(start, end), refs);
                if (dim is not null)
                {
                    created++;
                    totalRefs += picked.Count;
                }
            }

            if (created == 0)
            {
                tx.RollBack();
                Aviso("No se pudo acotar",
                    "Hacen falta al menos dos caras de muro enfrentadas en un mismo eje.\n\n" +
                    "Selecciona muros paralelos entre sí, o amplía la selección.");
                return Result.Cancelled;
            }

            tx.Commit();
        }
        catch (Exception ex)
        {
            tx.RollBack();
            message = $"No se pudo acotar la selección: {ex.Message}";
            return Result.Failed;
        }

        Logger.Info($"PASCORE acotar: {created} cadenas, {totalRefs} referencias, {walls.Count} muros.");

        var resumen = $"{created} cadena(s) de cota sobre {walls.Count} muro(s), " +
                      $"{totalRefs} referencias.";
        if (problemas.Count > 0)
        {
            resumen += $"\n\nNo se pudo completar un eje porque {string.Join(" y ", problemas.Distinct())}.";
        }
        Aviso("Selección acotada", resumen);

        return Result.Succeeded;
    }

    /// <summary>
    ///   Planar, vertical faces of the selected walls, with their reference and
    ///   a point on the face. Only faces with a usable reference are kept.
    /// </summary>
    private static List<(Reference reference, XYZ normal, XYZ point)> CollectFaces(
        IEnumerable<Wall> walls, Autodesk.Revit.DB.View view)
    {
        var options = new Options
        {
            ComputeReferences = true,
            IncludeNonVisibleObjects = false,
            View = view,
        };

        var found = new List<(Reference, XYZ, XYZ)>();
        foreach (var wall in walls)
        {
            GeometryElement? geometry;
            try
            {
                geometry = wall.get_Geometry(options);
            }
            catch (Exception)
            {
                continue;
            }
            if (geometry is null)
            {
                continue;
            }

            foreach (var obj in geometry)
            {
                if (obj is not Solid solid || solid.Faces.Size == 0)
                {
                    continue;
                }
                foreach (Face face in solid.Faces)
                {
                    if (face is not PlanarFace planar || face.Reference is null)
                    {
                        continue;
                    }
                    // Skip top and bottom faces: they carry no plan dimension.
                    if (Math.Abs(planar.FaceNormal.Z) > 0.01)
                    {
                        continue;
                    }
                    found.Add((face.Reference, planar.FaceNormal, planar.Origin));
                }
            }
        }
        return found;
    }

    /// <summary>
    ///   Faces whose normal runs along <paramref name="dir"/>, ordered along it
    ///   and collapsed so two coincident faces do not produce a zero segment.
    /// </summary>
    private static List<(Reference reference, double position)> FacesPerpendicularTo(
        List<(Reference reference, XYZ normal, XYZ point)> faces, XYZ dir)
    {
        var aligned = faces
            .Where(f => Math.Abs(f.normal.DotProduct(dir)) > 0.99)
            .Select(f => (f.reference, position: f.point.DotProduct(dir)))
            .OrderBy(f => f.position)
            .ToList();

        var unique = new List<(Reference reference, double position)>();
        foreach (var f in aligned)
        {
            // Index-from-end ([^1]) needs System.Index, absent on net48 (Revit 2024).
            if (unique.Count == 0 ||
                Math.Abs(f.position - unique[unique.Count - 1].position) > DedupeToleranceFt)
            {
                unique.Add(f);
            }
        }
        return unique;
    }

    /// <summary>Extent of the selection measured on the view axes.</summary>
    private static (double minRight, double minUp) Bounds(
        IEnumerable<Wall> walls, XYZ right, XYZ up)
    {
        double minRight = double.MaxValue;
        double minUp = double.MaxValue;

        foreach (var wall in walls)
        {
            var box = wall.get_BoundingBox(null);
            if (box is null)
            {
                continue;
            }
            foreach (var corner in Corners(box))
            {
                minRight = Math.Min(minRight, corner.DotProduct(right));
                minUp = Math.Min(minUp, corner.DotProduct(up));
            }
        }

        if (minRight == double.MaxValue)
        {
            minRight = 0;
            minUp = 0;
        }
        return (minRight, minUp);
    }

    private static IEnumerable<XYZ> Corners(BoundingBoxXYZ box)
    {
        foreach (var x in new[] { box.Min.X, box.Max.X })
        foreach (var y in new[] { box.Min.Y, box.Max.Y })
        {
            yield return new XYZ(x, y, box.Min.Z);
        }
    }

    private static void Aviso(string titulo, string texto)
    {
        var dialog = new TaskDialog("PASCORE")
        {
            MainInstruction = titulo,
            MainContent = texto,
        };
        dialog.Show();
    }
}
