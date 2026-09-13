using System;
using System.IO;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   Importar un modelo 3D (GLB) como pieza de Revit: muebles de Sketchfab o
///   Poly Haven, o un modelo hecho con IA fuera de Pascore.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class Importar3DCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var abrir = new Microsoft.Win32.OpenFileDialog
        {
            Title = "Modelo 3D para Revit",
            Filter = "Modelo glTF binario (*.glb)|*.glb",
            CheckFileExists = true,
        };
        if (abrir.ShowDialog() != true)
        {
            return Result.Cancelled;
        }

        ModeloGlb modelo;
        try
        {
            modelo = Glb.Leer(abrir.FileName);
        }
        catch (Exception ex)
        {
            TaskDialog.Show("Pascore · Importar modelo 3D", "No se pudo leer el modelo: " + ex.Message);
            return Result.Cancelled;
        }

        var dialogo = new DialogoPieza(Path.GetFileNameWithoutExtension(abrir.FileName), AltoTexto(modelo));
        new WindowInteropHelper(dialogo).Owner = commandData.Application.MainWindowHandle;
        if (dialogo.ShowDialog() != true)
        {
            return Result.Cancelled;
        }
        return Colocacion.Ejecutar(uidoc, modelo, dialogo.Nombre, dialogo.AlturaM, dialogo.ComoFamilia);
    }

    private static string AltoTexto(ModeloGlb modelo)
    {
        double min = double.MaxValue, max = double.MinValue;
        foreach (var t in modelo.Triangulos)
        {
            min = Math.Min(min, Math.Min(t.A.Y, Math.Min(t.B.Y, t.C.Y)));
            max = Math.Max(max, Math.Max(t.A.Y, Math.Max(t.B.Y, t.C.Y)));
        }
        return $"{(max - min) * 1000:0} mm";
    }
}
