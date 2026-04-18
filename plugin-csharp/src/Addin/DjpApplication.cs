using System;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.CommandSet.Access;
using DJPMCP.Plugin.CommandSet.Annotation;
using DJPMCP.Plugin.CommandSet.Architecture;
using DJPMCP.Plugin.WSServer;

namespace DJPMCP.Plugin.Addin;

/// <summary>
///   Entry point of the DJP-MCP-Revit plugin.
///   On startup: register commands, create the ExternalEvent-backed dispatcher,
///   and open a WebSocket server so the FastMCP orchestrator can call into Revit.
/// </summary>
public sealed class DjpApplication : IExternalApplication
{
    private const string UrlEnv = "DJP_REVIT_WS_URL";
    private const string TokenEnv = "DJP_REVIT_WS_TOKEN";

    private WsServer? _server;
    private RevitDispatcher? _dispatcher;

    public Result OnStartup(UIControlledApplication application)
    {
        try
        {
            RegisterCommands();

            _dispatcher = new RevitDispatcher();
            Logger.Info($"Dispatcher ready. Registered commands: {CommandRegistry.Count}");

            var url = Environment.GetEnvironmentVariable(UrlEnv);
            var token = Environment.GetEnvironmentVariable(TokenEnv);

            if (string.IsNullOrWhiteSpace(url) || string.IsNullOrWhiteSpace(token))
            {
                Logger.Warn(
                    $"WsServer not started: missing env vars ({UrlEnv}, {TokenEnv}). " +
                    "Plugin loaded read-only; set envs and restart Revit to enable bridge.");
                return Result.Succeeded;
            }

            if (token == "change-me-before-installing-plugin")
            {
                Logger.Warn($"WsServer not started: {TokenEnv} is still the placeholder default. Set a real token.");
                return Result.Succeeded;
            }

            _server = new WsServer(url, token)
            {
                OnCommandRequest = req => _dispatcher.EnqueueAsync(req),
            };
            _server.Start();
        }
        catch (Exception ex)
        {
            Logger.Error("Plugin startup failed; Revit will load without the bridge.", ex);
        }

        return Result.Succeeded;
    }

    public Result OnShutdown(UIControlledApplication application)
    {
        try
        {
            _server?.Stop();
        }
        catch (Exception ex)
        {
            Logger.Error("WsServer shutdown failed.", ex);
        }
        return Result.Succeeded;
    }

    private static void RegisterCommands()
    {
        CommandRegistry.Register(new PingCommand());
        CommandRegistry.Register(new ListCommandsCommand());
        CommandRegistry.Register(new CreateWallCommand());
        CommandRegistry.Register(new CreateRoomCommand());
        CommandRegistry.Register(new DeleteElementCommand());
        CommandRegistry.Register(new CreateTextNoteCommand());
        CommandRegistry.Register(new CreateLinearDimensionCommand());
    }
}
