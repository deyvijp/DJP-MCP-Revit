using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Ribbon;

/// <summary>
///   Carga los iconos de la cinta desde los recursos embebidos en el DLL.
///
///   Hay dos juegos, claro y oscuro, porque Revit 2024 en adelante tiene tema
///   oscuro y un icono gris sobre fondo gris no se ve. El tema se consulta al
///   arrancar; Revit compone la cinta una sola vez, así que cambiar de tema en
///   caliente exige reiniciar para que los iconos se recoloquen — igual que
///   ocurre con buena parte de los add-ins de Autodesk.
///
///   Los PNG van embebidos, no sueltos en disco, porque el paquete de
///   despliegue solo copia DLLs: un archivo al lado nunca llegaría al usuario.
/// </summary>
internal static class Iconos
{
    private const string Prefijo = "DJPMCP.Plugin.Iconos.";

    private static readonly Dictionary<string, ImageSource?> Cache = new();

    private static string? _tema;

    /// <summary>«dark» o «light», según el tema de la interfaz de Revit.</summary>
    private static string Tema
    {
        get
        {
            if (_tema is not null)
            {
                return _tema;
            }
            try
            {
                _tema = UIThemeManager.CurrentTheme == UITheme.Dark ? "dark" : "light";
            }
            catch (Exception)
            {
                // Versión sin API de tema: el claro es el que Revit trae de fábrica.
                _tema = "light";
            }
            return _tema;
        }
    }

    /// <summary>Icono de 32 px para los botones grandes.</summary>
    public static ImageSource? Grande(string nombre) => Cargar(nombre, 32);

    /// <summary>Icono de 16 px para los botones pequeños y los del desplegable.</summary>
    public static ImageSource? Pequeno(string nombre) => Cargar(nombre, 16);

    private static ImageSource? Cargar(string nombre, int lado)
    {
        var clave = $"{nombre}_{lado}_{Tema}";
        if (Cache.TryGetValue(clave, out var guardado))
        {
            return guardado;
        }

        ImageSource? imagen = null;
        try
        {
            var ensamblado = Assembly.GetExecutingAssembly();
            using var flujo = ensamblado.GetManifestResourceStream(Prefijo + clave + ".png");
            if (flujo is not null)
            {
                // OnLoad para poder cerrar el flujo, y Freeze para que el icono
                // se pueda usar desde cualquier hilo sin que WPF proteste.
                var mapa = new BitmapImage();
                mapa.BeginInit();
                mapa.StreamSource = flujo;
                mapa.CacheOption = BitmapCacheOption.OnLoad;
                mapa.EndInit();
                mapa.Freeze();
                imagen = mapa;
            }
            else
            {
                Logger.Info($"Icono no encontrado en los recursos: {clave}.png");
            }
        }
        catch (Exception ex)
        {
            // Un botón sin icono es feo pero funciona; que falle la carga no
            // puede impedir que se construya la cinta.
            Logger.Info($"No se pudo cargar el icono {clave}: {ex.Message}");
        }

        Cache[clave] = imagen;
        return imagen;
    }
}
