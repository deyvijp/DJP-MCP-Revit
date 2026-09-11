using System;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>Muestra el panel de chat de Pascore. Si ya está abierto, le da el foco.</summary>
[Transaction(TransactionMode.ReadOnly)]
public sealed class AbrirChatCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        try
        {
            var panel = commandData.Application.GetDockablePane(new DockablePaneId(PanelChat.Identificador));
            panel.Show();
            PanelChat.Instancia.Despertar();
            return Result.Succeeded;
        }
        catch (Exception ex)
        {
            var aviso = new TaskDialog("Pascore")
            {
                MainInstruction = "No se pudo abrir el chat",
                MainContent =
                    "El panel se registra al arrancar Revit. Si acabas de instalar o actualizar " +
                    "Pascore, reinicia Revit y vuelve a intentarlo.\n\n" + ex.Message,
            };
            aviso.Show();
            return Result.Failed;
        }
    }
}
