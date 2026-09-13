using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Autodesk.Revit.ApplicationServices;
using Autodesk.Revit.DB;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   La malla como familia cargable de Mobiliario: aparece en el navegador de
///   proyecto, se renombra, se duplica, se carga en otros proyectos y se coloca
///   varias veces. Es lo que un arquitecto espera de una pieza.
///
///   Camino: la malla se escribe como OBJ (con su MTL, un material por color)
///   ya girada a Z arriba, en metros y a la altura pedida; se importa en un
///   documento de familia nuevo; la familia se guarda en %APPDATA%\Pascore\familias
///   y se carga en el proyecto. Dentro de la familia la pieza es un bloque
///   importado: se mueve y se escala, no se remodela.
/// </summary>
internal static class FamiliaMalla
{
    private const double Pie = 0.3048;

    /// <summary>Plantillas de familia, por preferencia (Mobiliario primero) y en varios idiomas.</summary>
    private static readonly string[] Plantillas =
    {
        "Mobiliario métrico.rft", "Metric Furniture.rft", "Furniture.rft",
        "Modelo genérico métrico.rft", "Metric Generic Model.rft", "Generic Model.rft",
    };

    public static string Carpeta => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Pascore", "familias");

    /// <summary>Crea (o sustituye) la familia y devuelve su tipo, activado. Llamar FUERA de una transacción del proyecto.</summary>
    public static FamilySymbol Crear(Application app, Document doc, ModeloGlb modelo, string nombre, double alturaM)
    {
        var plantilla = Plantilla(app) ?? throw new InvalidOperationException(
            "No encuentro una plantilla de familia de Mobiliario ni de Modelo genérico en este equipo.");
        Directory.CreateDirectory(Carpeta);
        var carpetaObj = Path.Combine(Path.GetTempPath(), "pascore_obj_" + Guid.NewGuid().ToString("N").Substring(0, 8));
        Directory.CreateDirectory(carpetaObj);
        var rutaObj = Path.Combine(carpetaObj, "pieza.obj");
        var rutaRfa = Path.Combine(Carpeta, NombreArchivo(nombre) + ".rfa");

        Document? familia = null;
        try
        {
            EscribirObj(modelo, rutaObj, alturaM);
            familia = app.NewFamilyDocument(plantilla);
            using (var tx = new Transaction(familia, "Pascore: malla en familia"))
            {
                tx.Start();
                var vista = new FilteredElementCollector(familia).OfClass(typeof(View)).Cast<View>()
                    .FirstOrDefault(v => !v.IsTemplate && v.ViewType == ViewType.ThreeD)
                    ?? new FilteredElementCollector(familia).OfClass(typeof(View)).Cast<View>().First(v => !v.IsTemplate);
                // Revit no lee el OBJ en metros aunque se le diga (medido: con Meter o
                // Default la pieza sale 100 veces más pequeña; con Custom, CustomScale
                // multiplica lo escrito por 1/1000 m). Se importa con la escala medida y,
                // por si otra versión cambia la regla, se comprueba la altura y se repite
                // con la corrección exacta.
                var idImportado = Importar(familia, rutaObj, vista, EscalaObj);
                var alto = AltoZ(familia, idImportado);
                if (alturaM > 0 && alto > 1e-9 && Math.Abs(alto - alturaM) / alturaM > 0.02)
                {
                    Logger.Warn($"Familia de malla: la pieza salió de {alto:0.###} m en vez de {alturaM:0.###}; se reimporta corregida.");
                    familia.Delete(idImportado);
                    idImportado = Importar(familia, rutaObj, vista, EscalaObj * alturaM / alto);
                }
                if (familia.GetElement(idImportado) is { Pinned: true } importado)
                {
                    importado.Pinned = false;
                }
                var mobiliario = Category.GetCategory(familia, BuiltInCategory.OST_Furniture);
                if (mobiliario is not null && familia.OwnerFamily.FamilyCategory.Id != mobiliario.Id)
                {
                    try
                    {
                        familia.OwnerFamily.FamilyCategory = mobiliario;
                    }
                    catch (Exception ex)
                    {
                        Logger.Warn($"Familia de malla: no pude poner la categoría Mobiliario: {ex.Message}");
                    }
                }
                tx.Commit();
            }
            familia.SaveAs(rutaRfa, new SaveAsOptions { OverwriteExistingFile = true });
        }
        finally
        {
            familia?.Close(false);
            try
            {
                Directory.Delete(carpetaObj, true);
            }
            catch (Exception)
            {
                // Temporal: si no se pudo borrar, no pasa nada.
            }
        }

        Family? cargada;
        using (var tx = new Transaction(doc, "Pascore: cargar familia " + nombre))
        {
            tx.Start();
            if (!doc.LoadFamily(rutaRfa, new Sobrescribir(), out cargada) || cargada is null)
            {
                // Ya estaba cargada con el mismo contenido: se busca por nombre.
                cargada = new FilteredElementCollector(doc).OfClass(typeof(Family)).Cast<Family>()
                    .FirstOrDefault(f => f.Name == Path.GetFileNameWithoutExtension(rutaRfa));
            }
            if (cargada is null)
            {
                tx.RollBack();
                throw new InvalidOperationException("Revit no cargó la familia " + rutaRfa);
            }
            var simbolo = cargada.GetFamilySymbolIds().Select(doc.GetElement).OfType<FamilySymbol>().First();
            if (!simbolo.IsActive)
            {
                simbolo.Activate();
            }
            tx.Commit();
            Logger.Info($"Familia «{cargada.Name}» cargada desde {rutaRfa}.");
            return simbolo;
        }
    }

    /// <summary>Coloca una instancia apoyada en el nivel más cercano por debajo del punto.</summary>
    public static FamilyInstance Colocar(Document doc, FamilySymbol simbolo, XYZ punto)
    {
        var nivel = new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>()
            .Where(l => l.ProjectElevation <= punto.Z + 0.01)
            .OrderByDescending(l => l.ProjectElevation).FirstOrDefault()
            ?? new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>()
                .OrderBy(l => l.ProjectElevation).First();
        using var tx = new Transaction(doc, "Pascore: colocar " + simbolo.FamilyName);
        tx.Start();
        var pieza = doc.Create.NewFamilyInstance(punto, simbolo, nivel, Autodesk.Revit.DB.Structure.StructuralType.NonStructural);
        // La familia nace apoyada en el origen; el punto lleva la cota del suelo tocado.
        var desfase = pieza.get_Parameter(BuiltInParameter.INSTANCE_ELEVATION_PARAM);
        if (desfase is { IsReadOnly: false })
        {
            desfase.Set(punto.Z - nivel.ProjectElevation);
        }
        tx.Commit();
        return pieza;
    }

    /// <summary>CustomScale con la que un OBJ escrito en metros llega a Revit a tamaño real (medido en 2025).</summary>
    private const double EscalaObj = 1000.0;

    private static ElementId Importar(Document familia, string rutaObj, View vista, double escala)
    {
        var opciones = new OBJImportOptions
        {
            Placement = ImportPlacement.Origin,
            Unit = ImportUnit.Custom,
            CustomScale = escala,
            ColorMode = ImportColorMode.Preserved,
        };
        return familia.Import(rutaObj, opciones, vista);
    }

    private static double AltoZ(Document familia, ElementId id)
    {
        familia.Regenerate();
        var caja = familia.GetElement(id)?.get_BoundingBox(null);
        return caja is null ? 0 : (caja.Max.Z - caja.Min.Z) * Pie;
    }

    private static string? Plantilla(Application app)
    {
        var raiz = app.FamilyTemplatePath;
        var carpetas = new List<string>();
        if (Directory.Exists(raiz))
        {
            carpetas.Add(raiz);
            carpetas.AddRange(Directory.GetDirectories(raiz));
        }
        foreach (var nombre in Plantillas)
        {
            foreach (var carpeta in carpetas)
            {
                var ruta = Path.Combine(carpeta, nombre);
                if (File.Exists(ruta))
                {
                    return ruta;
                }
            }
        }
        // Cualquier plantilla de modelo genérico o mobiliario, en el idioma que sea.
        return carpetas.SelectMany(c => Directory.GetFiles(c, "*.rft"))
            .FirstOrDefault(r =>
            {
                var n = Path.GetFileNameWithoutExtension(r).ToLowerInvariant();
                return (n.Contains("gen") || n.Contains("mobil") || n.Contains("furnit")) &&
                       !n.Contains("basado") && !n.Contains("based") && !n.Contains("adapt") && !n.Contains("patr");
            });
    }

    /// <summary>OBJ + MTL en metros, Z arriba, centrado en XY, base en Z=0 y escalado a la altura pedida.</summary>
    internal static void EscribirObj(ModeloGlb modelo, string rutaObj, double alturaM)
    {
        var tris = Simplificar.AMaximo(modelo.Triangulos, ImportarMalla.MaxTriangulos);
        if (tris.Count == 0)
        {
            throw new InvalidOperationException("El modelo no tiene triángulos.");
        }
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
        var cx = (minX + maxX) / 2;
        var cy = (minY + maxY) / 2;
        var inv = CultureInfo.InvariantCulture;

        var mtl = new StringBuilder();
        for (var i = 0; i < modelo.Colores.Count; i++)
        {
            var (r, g, b) = modelo.Colores[i];
            mtl.Append("newmtl ").Append(NombreMaterial(i, modelo)).Append('\n');
            mtl.Append("Kd ").Append((r / 255.0).ToString("0.000", inv)).Append(' ')
                .Append((g / 255.0).ToString("0.000", inv)).Append(' ')
                .Append((b / 255.0).ToString("0.000", inv)).Append('\n');
            mtl.Append("Ka 0 0 0\nKs 0 0 0\nd 1\nillum 1\n");
        }
        File.WriteAllText(Path.ChangeExtension(rutaObj, ".mtl"), mtl.ToString());

        var obj = new StringBuilder();
        obj.Append("# Pascore\nmtllib ").Append(Path.GetFileName(Path.ChangeExtension(rutaObj, ".mtl"))).Append('\n');
        var indice = 0;
        foreach (var grupo in tris.GroupBy(t => Math.Max(0, Math.Min(t.Color, modelo.Colores.Count - 1))))
        {
            obj.Append("usemtl ").Append(NombreMaterial(grupo.Key, modelo)).Append('\n');
            foreach (var t in grupo)
            {
                foreach (var p in new[] { Girar(t.A), Girar(t.B), Girar(t.C) })
                {
                    obj.Append("v ").Append(((p.X - cx) * escala).ToString("0.#####", inv)).Append(' ')
                        .Append(((p.Y - cy) * escala).ToString("0.#####", inv)).Append(' ')
                        .Append(((p.Z - minZ) * escala).ToString("0.#####", inv)).Append('\n');
                }
                obj.Append("f ").Append(indice + 1).Append(' ').Append(indice + 2).Append(' ').Append(indice + 3).Append('\n');
                indice += 3;
            }
        }
        File.WriteAllText(rutaObj, obj.ToString());
    }

    private static string NombreMaterial(int i, ModeloGlb modelo)
    {
        var (r, g, b) = modelo.Colores[Math.Max(0, Math.Min(i, modelo.Colores.Count - 1))];
        return $"Pascore_IA_{r:X2}{g:X2}{b:X2}";
    }

    private static string NombreArchivo(string nombre)
    {
        foreach (var c in Path.GetInvalidFileNameChars())
        {
            nombre = nombre.Replace(c, '_');
        }
        nombre = nombre.Trim();
        return nombre.Length == 0 ? "Pieza IA" : nombre.Length > 60 ? nombre.Substring(0, 60) : nombre;
    }

    private sealed class Sobrescribir : IFamilyLoadOptions
    {
        public bool OnFamilyFound(bool familyInUse, out bool overwriteParameterValues)
        {
            overwriteParameterValues = true;
            return true;
        }

        public bool OnSharedFamilyFound(Family sharedFamily, bool familyInUse, out FamilySource source, out bool overwriteParameterValues)
        {
            source = FamilySource.Family;
            overwriteParameterValues = true;
            return true;
        }
    }
}
