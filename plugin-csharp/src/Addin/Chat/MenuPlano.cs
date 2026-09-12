using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

// Autodesk.Revit.DB entra por using global y trae su propio Control; Revit 2025
// añade además ContextMenu en Autodesk.Revit.UI.
using Control = System.Windows.Controls.Control;
using ContextMenu = System.Windows.Controls.ContextMenu;
using MenuItem = System.Windows.Controls.MenuItem;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Menú contextual con los colores del panel.
///
///   El de WPF sale siempre claro y con su franja gris de iconos: sobre el panel
///   oscuro de Revit cantaba como una ventana de otro programa. Igual que en
///   <see cref="BotonPlano"/>, la plantilla es un borde y el resaltado lo pone
///   el acento del panel.
/// </summary>
internal static class MenuPlano
{
    private static ControlTemplate? _marco;
    private static Style? _opcion;

    public static ContextMenu Crear() => new()
    {
        Template = Marco(),
        Background = Paleta.Barra,
        BorderBrush = Paleta.Borde,
        BorderThickness = new Thickness(1),
        Padding = new Thickness(0, 3, 0, 3),
        FontFamily = Paleta.Tipografia,
        FontSize = 12,
        HasDropShadow = false,
    };

    public static MenuItem Opcion(string texto, Action alPulsar)
    {
        var opcion = new MenuItem { Header = texto, Style = EstiloOpcion() };
        opcion.Click += (_, _) => alPulsar();
        return opcion;
    }

    private static ControlTemplate Marco()
    {
        if (_marco is not null)
        {
            return _marco;
        }

        var borde = new FrameworkElementFactory(typeof(Border));
        borde.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(Control.BackgroundProperty));
        borde.SetValue(Border.BorderBrushProperty, new TemplateBindingExtension(Control.BorderBrushProperty));
        borde.SetValue(Border.BorderThicknessProperty, new TemplateBindingExtension(Control.BorderThicknessProperty));
        borde.SetValue(Border.PaddingProperty, new TemplateBindingExtension(Control.PaddingProperty));
        borde.SetValue(Border.CornerRadiusProperty, new CornerRadius(Paleta.Redondeo));
        borde.AppendChild(new FrameworkElementFactory(typeof(ItemsPresenter)));

        var plantilla = new ControlTemplate(typeof(ContextMenu)) { VisualTree = borde };
        plantilla.Seal();
        _marco = plantilla;
        return plantilla;
    }

    private static Style EstiloOpcion()
    {
        if (_opcion is not null)
        {
            return _opcion;
        }

        var borde = new FrameworkElementFactory(typeof(Border));
        borde.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(Control.BackgroundProperty));
        borde.SetValue(Border.PaddingProperty, new TemplateBindingExtension(Control.PaddingProperty));
        var contenido = new FrameworkElementFactory(typeof(ContentPresenter));
        contenido.SetValue(ContentPresenter.ContentProperty,
            new TemplateBindingExtension(HeaderedItemsControl.HeaderProperty));
        contenido.SetValue(ContentPresenter.RecognizesAccessKeyProperty, true);
        borde.AppendChild(contenido);

        var estilo = new Style(typeof(MenuItem));
        estilo.Setters.Add(new Setter(Control.TemplateProperty, new ControlTemplate(typeof(MenuItem)) { VisualTree = borde }));
        estilo.Setters.Add(new Setter(Control.BackgroundProperty, Brushes.Transparent));
        estilo.Setters.Add(new Setter(Control.ForegroundProperty, Paleta.Texto));
        estilo.Setters.Add(new Setter(Control.PaddingProperty, new Thickness(14, 5, 28, 5)));
        estilo.Setters.Add(new Setter(FrameworkElement.CursorProperty, Cursors.Hand));

        var resaltada = new Trigger { Property = MenuItem.IsHighlightedProperty, Value = true };
        resaltada.Setters.Add(new Setter(Control.BackgroundProperty, Paleta.Acento));
        resaltada.Setters.Add(new Setter(Control.ForegroundProperty, Brushes.White));
        estilo.Triggers.Add(resaltada);

        estilo.Seal();
        _opcion = estilo;
        return estilo;
    }
}
