using Autodesk.Revit.UI;
using Autodesk.Revit.ApplicationServices;

namespace DJPMCP.Plugin.Addin;

/// <summary>
///   Entry point of the DJP-MCP-Revit plugin.
///   On startup opens a WebSocket server so the FastMCP orchestrator can call into Revit.
/// </summary>
public sealed class DjpApplication : IExternalApplication
{
    public Result OnStartup(UIControlledApplication application)
    {
        // Fase 1 wires in WsServer.Start(). Keeping OnStartup thin so the first commit
        // is provably loadable by Revit without any runtime dependency on WS libs yet.
        return Result.Succeeded;
    }

    public Result OnShutdown(UIControlledApplication application)
    {
        return Result.Succeeded;
    }
}
