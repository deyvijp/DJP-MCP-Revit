using System;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>Abre la ventana de configuración del modelo.</summary>
[Transaction(TransactionMode.ReadOnly)]
public sealed class ConfigurarCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        try
        {
            var ventana = new VentanaConfiguracion(new AgenteCliente());
            // Colgar del handle de Revit para que la ventana sea modal respecto a
            // él y no se pierda por detrás.
            new WindowInteropHelper(ventana).Owner = commandData.Application.MainWindowHandle;
            ventana.Guardado += () => PanelChat.Instancia.Despertar();
            ventana.ShowDialog();
            return Result.Succeeded;
        }
        catch (Exception ex)
        {
            var aviso = new TaskDialog("Pascore")
            {
                MainInstruction = "No se pudo abrir la configuración",
                MainContent = ex.Message,
            };
            aviso.Show();
            return Result.Failed;
        }
    }
}
