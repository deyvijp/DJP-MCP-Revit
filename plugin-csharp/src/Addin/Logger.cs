using System;
using System.IO;
using System.Text;

namespace DJPMCP.Plugin.Addin;

/// <summary>
///   File logger used by the plugin when Revit's console is unavailable.
///   Writes thread-safe timestamped lines to
///   %LOCALAPPDATA%\DJPMCP\plugin.log. Never throws — logging must not
///   crash Revit startup.
/// </summary>
internal static class Logger
{
    private static readonly object _lock = new();
    private static readonly string _logPath;

    static Logger()
    {
        var dir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "DJPMCP");
        try
        {
            Directory.CreateDirectory(dir);
        }
        catch
        {
            // ignored
        }
        _logPath = Path.Combine(dir, "plugin.log");
    }

    public static string LogPath => _logPath;

    public static void Info(string msg) => Write("INFO", msg);

    public static void Warn(string msg) => Write("WARN", msg);

    public static void Error(string msg, Exception? ex = null) =>
        Write("ERROR", ex is null ? msg : $"{msg} | {ex.GetType().Name}: {ex.Message}");

    private static void Write(string level, string msg)
    {
        var line = $"{DateTime.UtcNow:yyyy-MM-dd HH:mm:ss.fff}Z [{level}] {msg}{Environment.NewLine}";
        lock (_lock)
        {
            try
            {
                File.AppendAllText(_logPath, line, Encoding.UTF8);
            }
            catch
            {
                // swallow: never let logging crash Revit startup
            }
        }
    }
}
