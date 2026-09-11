using System;
using System.Windows.Media;
using FontFamily = System.Windows.Media.FontFamily;
using Autodesk.Revit.UI;

// Autodesk.Revit.DB entra por using global e incluye su propio Color.
using Color = System.Windows.Media.Color;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Colores del panel, tomados del tema de Revit.
///
///   El panel vive acoplado junto al navegador de proyectos, así que si no
///   siguiera el tema cantaría como un cuerpo extraño. Revit compone la interfaz
///   al arrancar: el tema se resuelve una vez y cambiarlo exige reiniciar, igual
///   que con los iconos de la cinta.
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

    /// <summary>
    ///   La tipografía de la interfaz de Revit. Usar otra delata al instante que
    ///   el panel es de fuera.
    /// </summary>
    public static FontFamily Tipografia { get; } = new("Segoe UI");

    /// <summary>
    ///   Revit dibuja cajas, no burbujas. Un radio de 2 px lee como parte del
    ///   programa; uno de 6 px, como una app de mensajería incrustada.
    /// </summary>
    public const double Redondeo = 2.0;

    /// <summary>Ámbar de Pascore. El mismo de los iconos de la cinta.</summary>
    public static SolidColorBrush Acento { get; } = B("#E69128");

    public static SolidColorBrush Fondo => Oscuro ? B("#2B2B2B") : B("#FAFAFA");
    public static SolidColorBrush FondoEntrada => Oscuro ? B("#383838") : B("#FFFFFF");
    public static SolidColorBrush Texto => Oscuro ? B("#E8E8E8") : B("#1F1F1F");
    public static SolidColorBrush TextoTenue => Oscuro ? B("#9A9A9A") : B("#6E6E6E");
    public static SolidColorBrush Borde => Oscuro ? B("#4A4A4A") : B("#D6D6D6");

    /// <summary>Fondo de lo que escribe el usuario.</summary>
    public static SolidColorBrush BurbujaUsuario => Oscuro ? B("#353C46") : B("#ECF1F7");

    /// <summary>Fondo de la respuesta del agente.</summary>
    public static SolidColorBrush BurbujaAgente => Oscuro ? B("#323232") : B("#FFFFFF");

    /// <summary>Fondo de las cabeceras y el pie, un punto por debajo del cuerpo.</summary>
    public static SolidColorBrush Barra => Oscuro ? B("#262626") : B("#F0F0F0");
}
