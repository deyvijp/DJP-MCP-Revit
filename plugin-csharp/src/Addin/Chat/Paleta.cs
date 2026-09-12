using System;
using System.Windows.Media;
using FontFamily = System.Windows.Media.FontFamily;
using Autodesk.Revit.UI;

// Autodesk.Revit.DB entra por using global e incluye su propio Color.
using Color = System.Windows.Media.Color;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Colores del panel: el estilo Pascore Chat, sobre el tema de Revit.
///
///   Fondo grafito, burbujas del usuario en azul a la derecha y del asistente
///   en gris a la izquierda, chips y tarjetas redondeadas. Revit compone la
///   interfaz al arrancar: el tema se resuelve una vez y cambiarlo exige
///   reiniciar, igual que con los iconos de la cinta.
/// </summary>
internal static class Paleta
{
    private static bool? _oscuro;

    public static bool Oscuro
    {
        get
        {
            if (_oscuro is null)
            {
                try
                {
                    _oscuro = UIThemeManager.CurrentTheme == UITheme.Dark;
                }
                catch (Exception)
                {
                    _oscuro = false;
                }
            }
            return _oscuro.Value;
        }
    }

    private static SolidColorBrush B(string hex)
    {
        var brocha = new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex));
        brocha.Freeze();
        return brocha;
    }

    /// <summary>La tipografía de la interfaz de Revit.</summary>
    public static FontFamily Tipografia { get; } = new("Segoe UI");

    /// <summary>Radio de los controles pequeños (botones, etiquetas).</summary>
    public const double Redondeo = 6.0;

    /// <summary>Radio de burbujas, tarjetas y caja de escribir.</summary>
    public const double RedondeoBurbuja = 12.0;

    /// <summary>Ámbar de Pascore: el aro de trabajo, los avisos y los enlaces.</summary>
    public static SolidColorBrush Acento { get; } = B("#E69128");

    /// <summary>Azul Pascore Chat: lo que escribe el usuario, enviar, la pestaña activa.</summary>
    public static SolidColorBrush Azul { get; } = B("#3B7DDD");
    public static SolidColorBrush AzulTexto { get; } = B("#7FB2FF");

    public static SolidColorBrush Fondo => Oscuro ? B("#1E2126") : B("#F5F6F8");
    public static SolidColorBrush FondoEntrada => Oscuro ? B("#2A2E35") : B("#FFFFFF");
    public static SolidColorBrush Texto => Oscuro ? B("#ECEDEF") : B("#1F2328");
    public static SolidColorBrush TextoTenue => Oscuro ? B("#9AA0A8") : B("#6B7178");
    public static SolidColorBrush Borde => Oscuro ? B("#3A3F47") : B("#D9DCE1");

    /// <summary>Fondo de lo que escribe el usuario.</summary>
    public static SolidColorBrush BurbujaUsuario => Oscuro ? B("#2C4A75") : B("#DCE9FA");

    /// <summary>Fondo de la respuesta del agente.</summary>
    public static SolidColorBrush BurbujaAgente => Oscuro ? B("#2A2E35") : B("#FFFFFF");

    /// <summary>Cabecera, pestañas y pie, un punto por debajo del cuerpo.</summary>
    public static SolidColorBrush Barra => Oscuro ? B("#1A1D21") : B("#EDEFF2");

    /// <summary>Chips de contexto y accesos rápidos.</summary>
    public static SolidColorBrush Chip => Oscuro ? B("#2F343C") : B("#E6E9EE");
}
