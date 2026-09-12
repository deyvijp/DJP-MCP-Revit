using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Controls.Primitives;
using System.Windows.Media;

// Autodesk.Revit.DB entra por using global y trae su propio Control.
using Control = System.Windows.Controls.Control;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Botón plano al estilo de Revit.
///
///   El botón estándar de WPF pinta su propio resaltado al pasar el ratón y al
///   pulsar, ignorando el fondo que se le da: el Enviar ámbar se volvía
///   blanquecino y cantaba como un control genérico de Windows. Aquí la
///   plantilla es un borde con el contenido centrado, y el estado lo marca una
///   capa translúcida sobre el propio color.
/// </summary>
internal static class BotonPlano
{
    // Una plantilla por radio: los chips van redondos y los botones, apenas.
    private static readonly System.Collections.Generic.Dictionary<double, ControlTemplate> _plantillas = new();

    public static void Aplicar(Button boton) => Aplicar(boton, Paleta.Redondeo);

    public static void Aplicar(Button boton, double radio)
    {
        boton.Template = Plantilla(radio);
        boton.FocusVisualStyle = null;
        boton.Cursor = Cursors.Hand;
    }

    private static ControlTemplate Plantilla(double radio)
    {
        if (_plantillas.TryGetValue(radio, out var hecha))
        {
            return hecha;
        }

        var borde = new FrameworkElementFactory(typeof(Border), "Borde");
        borde.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(Control.BackgroundProperty));
        borde.SetValue(Border.BorderBrushProperty, new TemplateBindingExtension(Control.BorderBrushProperty));
        borde.SetValue(Border.BorderThicknessProperty, new TemplateBindingExtension(Control.BorderThicknessProperty));
        borde.SetValue(Border.CornerRadiusProperty, new CornerRadius(radio));
        borde.SetValue(Border.SnapsToDevicePixelsProperty, true);

        var capa = new FrameworkElementFactory(typeof(Border), "Capa");
        capa.SetValue(Border.BackgroundProperty, Brushes.Black);
        capa.SetValue(UIElement.OpacityProperty, 0.0);
        capa.SetValue(Border.CornerRadiusProperty, new CornerRadius(radio));

        var contenido = new FrameworkElementFactory(typeof(ContentPresenter));
        contenido.SetValue(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Center);
        contenido.SetValue(FrameworkElement.VerticalAlignmentProperty, VerticalAlignment.Center);
        contenido.SetValue(FrameworkElement.MarginProperty, new TemplateBindingExtension(Control.PaddingProperty));

        var rejilla = new FrameworkElementFactory(typeof(System.Windows.Controls.Grid));
        rejilla.AppendChild(capa);
        rejilla.AppendChild(contenido);
        borde.AppendChild(rejilla);

        var plantilla = new ControlTemplate(typeof(Button)) { VisualTree = borde };

        var encima = new Trigger { Property = UIElement.IsMouseOverProperty, Value = true };
        encima.Setters.Add(new Setter(UIElement.OpacityProperty, 0.12, "Capa"));
        var pulsado = new Trigger { Property = ButtonBase.IsPressedProperty, Value = true };
        pulsado.Setters.Add(new Setter(UIElement.OpacityProperty, 0.25, "Capa"));
        var inactivo = new Trigger { Property = UIElement.IsEnabledProperty, Value = false };
        inactivo.Setters.Add(new Setter(UIElement.OpacityProperty, 0.45, "Borde"));

        plantilla.Triggers.Add(encima);
        plantilla.Triggers.Add(pulsado);
        plantilla.Triggers.Add(inactivo);
        plantilla.Seal();
        _plantillas[radio] = plantilla;
        return plantilla;
    }
}
