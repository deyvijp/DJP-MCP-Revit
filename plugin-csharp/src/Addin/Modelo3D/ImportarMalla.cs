using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Visual;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   Una malla (GLB) dentro de Revit: forma directa (DirectShape) con un tipo
///   con nombre, un material por color y la escala de la altura pedida.
///
///   glTF es Y hacia arriba y en metros; Revit, Z hacia arriba y en pies. La
///   pieza queda centrada en el punto elegido y apoyada en su cota.
/// </summary>
internal static class ImportarMalla
{
    private const double Pie = 0.3048;

    /// <summary>Triángulos que Revit mueve con soltura en una vista realista.</summary>
    public const int MaxTriangulos = 20000;

    /// <summary>Crea la pieza. Dentro de una transacción.</summary>
    public static DirectShape Crear(Document doc, ModeloGlb modelo, string nombre, XYZ puntoBase, double alturaM)
    {
        var tris = Simplificar.AMaximo(modelo.Triangulos, MaxTriangulos);
        if (tris.Count == 0)
        {
            throw new InvalidOperationException("El modelo no tiene triángulos.");
        }

        // Y arriba a Z arriba: (x, y, z) del archivo es (x, -z, y) en Revit.
        static V3 Girar(V3 p) => new(p.X, -p.Z, p.Y);
        double minX = double.MaxValue, minY = double.MaxValue, minZ = double.MaxValue;
        double maxX = double.MinValue, maxY = double.MinValue, maxZ = double.MinValue;
        foreach (var t in tris)
        {
            foreach (var p in new[] { Girar(t.A), Girar(t.B), Girar(t.C) })
            {
                minX = Math.Min(minX, p.X);
                minY = Math.Min(minY, p.Y);
                minZ = Math.Min(minZ, p.Z);
                maxX = Math.Max(maxX, p.X);
                maxY = Math.Max(maxY, p.Y);
                maxZ = Math.Max(maxZ, p.Z);
            }
        }
        var alto = maxZ - minZ;
        var escala = alturaM > 0 && alto > 1e-9 ? alturaM / alto : 1.0;
        var f = escala / Pie;
        var cx = (minX + maxX) / 2;
        var cy = (minY + maxY) / 2;
        XYZ AFt(V3 p)
        {
            var q = Girar(p);
            return new XYZ(puntoBase.X + (q.X - cx) * f, puntoBase.Y + (q.Y - cy) * f, puntoBase.Z + (q.Z - minZ) * f);
        }

        var materiales = modelo.Colores.Select(c => MaterialDe(doc, c)).ToList();
        var tolerancia = doc.Application.ShortCurveTolerance;
        // Un constructor por color. Una malla de IA no cierra un sólido, así que sale
        // como Mesh, y una Mesh de Revit lleva UN solo material. Con un constructor,
        // aunque se abran conjuntos de caras distintos, Revit junta las mallas en una
        // y la pieza entera toma el color de su primera cara (visto: patas rojas).
        var geometria = new List<GeometryObject>();
        var caras = 0;
        foreach (var grupo in tris.GroupBy(t => Math.Max(0, Math.Min(t.Color, materiales.Count - 1))))
        {
            var material = materiales[grupo.Key];
            var constructor = new TessellatedShapeBuilder
            {
                Target = TessellatedShapeBuilderTarget.AnyGeometry,
                Fallback = TessellatedShapeBuilderFallback.Mesh,
            };
            constructor.OpenConnectedFaceSet(false);
            var enGrupo = 0;
            foreach (var t in grupo)
            {
                XYZ a = AFt(t.A), b = AFt(t.B), c = AFt(t.C);
                // Revit rechaza aristas por debajo de su tolerancia (unos 0.8 mm).
                if (a.DistanceTo(b) < tolerancia || b.DistanceTo(c) < tolerancia || a.DistanceTo(c) < tolerancia)
                {
                    continue;
                }
                constructor.AddFace(new TessellatedFace(new List<XYZ> { a, b, c }, material));
                enGrupo++;
            }
            constructor.CloseConnectedFaceSet();
            if (enGrupo == 0)
            {
                continue;
            }
            constructor.Build();
            geometria.AddRange(constructor.GetBuildResult().GetGeometricalObjects());
            caras += enGrupo;
        }
        if (caras == 0)
        {
            throw new InvalidOperationException("La pieza es demasiado pequeña para Revit con esa altura.");
        }

        var categoria = Categoria(doc);
        var tipo = DirectShapeType.Create(doc, NombreLibre(doc, nombre), categoria);
        var pieza = DirectShape.CreateElement(doc, categoria);
        pieza.ApplicationId = "Pascore";
        pieza.ApplicationDataId = Guid.NewGuid().ToString();
        pieza.SetShape(geometria);
        pieza.SetTypeId(tipo.Id);
        pieza.SetName(nombre);
        Logger.Info($"Modelo 3D: «{nombre}» con {caras} caras y {materiales.Count} materiales.");
        return pieza;
    }

    /// <summary>Mobiliario si el proyecto lo admite como forma directa; si no, modelo genérico.</summary>
    private static ElementId Categoria(Document doc)
    {
        var mobiliario = new ElementId(BuiltInCategory.OST_Furniture);
        return DirectShape.IsValidCategoryId(mobiliario, doc) ? mobiliario : new ElementId(BuiltInCategory.OST_GenericModel);
    }

    private static string NombreLibre(Document doc, string base_)
    {
        var usados = new HashSet<string>(new FilteredElementCollector(doc).OfClass(typeof(DirectShapeType))
            .Select(t => t.Name), StringComparer.OrdinalIgnoreCase);
        if (!usados.Contains(base_))
        {
            return base_;
        }
        for (var i = 2; i < 1000; i++)
        {
            if (!usados.Contains($"{base_} ({i})"))
            {
                return $"{base_} ({i})";
            }
        }
        return base_ + " " + Guid.NewGuid().ToString("N").Substring(0, 6);
    }

    private static AppearanceAssetElement? _base;

    /// <summary>
    ///   Apariencia de partida: de tipo genérico (tiene generic_diffuse) y sin
    ///   textura conectada a ese color. Si se copia una con textura, o una de
    ///   madera o cerámica, el color nuevo se ignora en Realista y todas las
    ///   piezas salen del mismo tono (visto: patas de madera oscura en rojo).
    /// </summary>
    private static AppearanceAssetElement? BaseGenerica(Document doc)
    {
        if (_base is { IsValidObject: true } && _base.Document.Equals(doc))
        {
            return _base;
        }
        _base = null;
        foreach (var candidata in new FilteredElementCollector(doc).OfClass(typeof(AppearanceAssetElement))
                     .Cast<AppearanceAssetElement>())
        {
            try
            {
                if (candidata.GetRenderingAsset()?.FindByName("generic_diffuse") is { NumberOfConnectedProperties: 0 })
                {
                    _base = candidata;
                    break;
                }
            }
            catch (Exception)
            {
                // Apariencia ilegible: se prueba la siguiente.
            }
        }
        return _base;
    }

    /// <summary>Material «Pascore IA RRGGBB»: color para sombreado y apariencia para Realista.</summary>
    private static ElementId MaterialDe(Document doc, (byte R, byte G, byte B) c)
    {
        var nombre = $"Pascore IA {c.R:X2}{c.G:X2}{c.B:X2}";
        var existente = new FilteredElementCollector(doc).OfClass(typeof(Material)).Cast<Material>()
            .FirstOrDefault(m => m.Name == nombre);
        if (existente is not null)
        {
            return existente.Id;
        }
        var id = Material.Create(doc, nombre);
        var material = (Material)doc.GetElement(id);
        material.Color = new Color(c.R, c.G, c.B);
        material.UseRenderAppearanceForShading = false;
        try
        {
            var base_ = BaseGenerica(doc);
            if (base_ is not null)
            {
                var copia = base_.Duplicate(nombre);
                material.AppearanceAssetId = copia.Id;
                using var edicion = new AppearanceAssetEditScope(doc);
                var asset = edicion.Start(copia.Id);
                if (asset.FindByName("generic_diffuse") is AssetPropertyDoubleArray4d difuso)
                {
                    difuso.SetValueAsColor(material.Color);
                }
                edicion.Commit(true);
            }
        }
        catch (Exception ex)
        {
            Logger.Warn($"Modelo 3D: apariencia de {nombre} sin color: {ex.Message}");
        }
        return id;
    }
}
