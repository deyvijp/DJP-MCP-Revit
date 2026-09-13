using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>3D desde foto: se recorta la pieza, la IA la modela y Revit la coloca.</summary>
[Transaction(TransactionMode.Manual)]
public sealed class Foto3DCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        if (commandData.Application.ActiveUIDocument is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        Foto3D.Preparar();
        var clave = Meshy.Clave();
        if (clave is null)
        {
            var falta = new TaskDialog("Pascore · 3D desde foto")
            {
                MainInstruction = "Falta la clave del servicio de 3D (Meshy)",
                MainContent =
                    "Pascore usa Meshy para convertir la foto en un modelo 3D. Crea una clave de API en meshy.ai " +
                    "(un plan con acceso a la API) y ponla en una de estas dos:\n\n" +
                    $"• la variable de entorno {Meshy.Variable}\n" +
                    $"• el archivo Documentos\\RevitMCP\\.env, con la línea {Meshy.Variable}=tu_clave\n\n" +
                    "Pascore la lee de ahí y no la guarda en ningún otro sitio. Cada modelo cuesta unos 30 créditos de Meshy.",
            };
            falta.Show();
            return Result.Cancelled;
        }

        var ventana = new VentanaFoto3D();
        new WindowInteropHelper(ventana).Owner = commandData.Application.MainWindowHandle;
        if (ventana.ShowDialog() != true || ventana.Png is null)
        {
            return Result.Cancelled;
        }
        Foto3D.Lanzar(clave, ventana.Png, ventana.AlturaM, ventana.Nombre, ventana.ComoFamilia);
        return Result.Succeeded;
    }
}
