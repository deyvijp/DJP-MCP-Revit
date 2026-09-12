using System;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;
using DJPMCP.Plugin.Addin.Ribbon;
using DJPMCP.Plugin.CommandSet.Access;
using DJPMCP.Plugin.CommandSet.Annotation;
using DJPMCP.Plugin.CommandSet.Architecture;
using DJPMCP.Plugin.CommandSet.Batch;
using DJPMCP.Plugin.CommandSet.Modify;
using DJPMCP.Plugin.CommandSet.Quantities;
using DJPMCP.Plugin.CommandSet.Query;
using DJPMCP.Plugin.CommandSet.View;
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
            PascoreRibbon.Build(application);

            // El panel acoplable SOLO se puede registrar aquí: Revit compone su
            // interfaz una vez y después no admite paneles nuevos.
            try
            {
                application.RegisterDockablePane(
                    new DockablePaneId(PanelChat.Identificador), "Pascore", PanelChat.Instancia);
                Logger.Info("Panel de chat registrado.");
                // Los chips de contexto (vista, nivel, selección) se leen en Idling.
                application.Idling += ContextoRevit.AlReposar;
            }
            catch (Exception ex)
            {
                // Con la cadena entera: el fallo real suele venir envuelto en
                // "The type initializer for ... threw an exception".
                Logger.Warn($"No se pudo registrar el panel de chat: {ex}");
            }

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
        CommandRegistry.Register(new CreateDoorCommand());
        CommandRegistry.Register(new ListDoorTypesCommand());
        CommandRegistry.Register(new ListWallTypesCommand());
        // Sprint 1 — self-correction toolkit
        CommandRegistry.Register(new ExportPngCommand());
        CommandRegistry.Register(new ListWallsCommand());
        CommandRegistry.Register(new ListRoomsCommand());
        CommandRegistry.Register(new ListDoorsCommand());
        CommandRegistry.Register(new GetElementAtCommand());
        CommandRegistry.Register(new GetDocumentInfoCommand());
        CommandRegistry.Register(new GetSelectionCommand());
        CommandRegistry.Register(new ListFamilySymbolsCommand());
        CommandRegistry.Register(new PlaceFamilyInstanceCommand());
        CommandRegistry.Register(new GetFamilyBoundingBoxCommand());
        CommandRegistry.Register(new ExtractPlanCommand());
        CommandRegistry.Register(new AnalyzeWallSegmentsCommand());
        CommandRegistry.Register(new GetRoomContextCommand());
        CommandRegistry.Register(new CreateFloorCommand());
        CommandRegistry.Register(new GetElementLocationCommand());
        CommandRegistry.Register(new IsZoneEmptyCommand());
        CommandRegistry.Register(new MoveElementCommand());
        CommandRegistry.Register(new FlipElementCommand());
        CommandRegistry.Register(new CopyElementsCommand());
        CommandRegistry.Register(new AllowWallJoinCommand());
        // Batch — N ops in one Transaction (Odoo-style atomicity).
        CommandRegistry.Register(new BatchCreateWallsCommand());
        CommandRegistry.Register(new BatchCreateDoorsCommand());
        // Windows
        CommandRegistry.Register(new CreateWindowCommand());
        CommandRegistry.Register(new ListWindowTypesCommand());

        // 10-agents merge: schedules, sheets, elevations, sections, roofs.
        CommandRegistry.Register(new CreateScheduleCommand());
        CommandRegistry.Register(new CreateSheetCommand());
        CommandRegistry.Register(new PlaceViewOnSheetCommand());
        CommandRegistry.Register(new ListSheetsCommand());
        CommandRegistry.Register(new CreateElevationCommand());
        CommandRegistry.Register(new CreateSectionCommand());
        CommandRegistry.Register(new CreateRoofCommand());
        CommandRegistry.Register(new ListRoofTypesCommand());
        // Stairs: API in Revit 2025 has breaking signature changes; deferred.
        // CommandRegistry.Register(new CreateStairCommand());
    }
}
