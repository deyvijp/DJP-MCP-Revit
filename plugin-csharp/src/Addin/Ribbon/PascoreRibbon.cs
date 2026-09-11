using System;
using System.Reflection;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Ribbon;

/// <summary>
///   Builds the PASCORE tab on the Revit ribbon.
///
///   Revit composes the ribbon once, during <c>OnStartup</c>: there is no API to
///   add a tab or a button to a running session. Anything that must appear
///   without restarting Revit therefore has to live *inside* a panel whose
///   content is refreshed at runtime, not as a new ribbon button.
///
///   That is why the tab stays deliberately small: a few stable entry points
///   here, and the catalogue of tools served from the orchestrator inside the
///   dockable panel.
/// </summary>
internal static class PascoreRibbon
{
    private const string TabName = "PASCORE";

    public static void Build(UIControlledApplication application)
    {
        try
        {
            application.CreateRibbonTab(TabName);
        }
        catch (Autodesk.Revit.Exceptions.ArgumentException)
        {
            // Tab already exists (another add-in instance, or a reload). Fine.
        }

        var assemblyPath = Assembly.GetExecutingAssembly().Location;
        var anotacion = application.CreateRibbonPanel(TabName, "Anotación");

        var acotar = new PushButtonData(
            "PascoreAcotarSeleccion",
            "Acotar\nselección",
            assemblyPath,
            typeof(AcotarSeleccionCommand).FullName)
        {
            ToolTip = "Acota los muros seleccionados",
            LongDescription =
                "Crea las cadenas de cotas de los muros que tengas seleccionados: " +
                "una horizontal y una vertical, apoyadas en las caras reales de los " +
                "muros, así que la cota se actualiza sola si mueves un muro.\n\n" +
                "Selecciona los muros y pulsa el botón. La cota se sitúa fuera del " +
                "conjunto, a una distancia proporcional a la escala de la vista.",
        };

        anotacion.AddItem(acotar);
        Logger.Info("PASCORE ribbon tab created.");
    }
}
