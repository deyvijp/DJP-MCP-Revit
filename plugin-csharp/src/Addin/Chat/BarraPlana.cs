using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Markup;
using System.Windows.Media;

// Autodesk.Revit.DB entra por using global y trae su propio Control.
using Control = System.Windows.Controls.Control;
using Orientation = System.Windows.Controls.Orientation;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Barra de desplazamiento del panel, como la de Revit y los editores
///   modernos: carril fino, píldora redondeada que se ensancha al pasar el
///   ratón y flechas de trazo en los extremos.
///
///   La de WPF es la de Windows clásico, gruesa y gris claro: sobre el panel
///   oscuro cantaba como otro programa. La plantilla se lee con XamlReader y no
///   con FrameworkElementFactory porque el Track necesita su Thumb y sus
///   RepeatButton como propiedades, y la fábrica no sabe asignarlas. No es XAML
///   compilado: funciona igual en net48 (Revit 2024) y net8 (2025+).
/// </summary>
internal static class BarraPlana
{
    /// <summary>Grosor de la barra: fina, pero con blanco suficiente para acertar con el ratón.</summary>
    public const double Grosor = 12.0;

    private static Style? _oscuro;
    private static Style? _claro;

    public static Style Estilo(bool oscuro)
    {
        if (oscuro && _oscuro is not null)
        {
            return _oscuro;
        }
        if (!oscuro && _claro is not null)
        {
            return _claro;
        }

        var colores = oscuro ? Oscuro : Claro;
        var estilo = new Style(typeof(ScrollBar));
        estilo.Setters.Add(new Setter(Control.BackgroundProperty, Brocha(colores.Pista)));
        estilo.Setters.Add(new Setter(Control.BorderBrushProperty, Brocha(colores.Borde)));
        estilo.Setters.Add(new Setter(FrameworkElement.WidthProperty, Grosor));
        estilo.Setters.Add(new Setter(FrameworkElement.MinWidthProperty, Grosor));
        estilo.Setters.Add(new Setter(Control.TemplateProperty, Plantilla(true, colores)));

        var horizontal = new Trigger { Property = ScrollBar.OrientationProperty, Value = Orientation.Horizontal };
        horizontal.Setters.Add(new Setter(FrameworkElement.WidthProperty, double.NaN));
        horizontal.Setters.Add(new Setter(FrameworkElement.MinWidthProperty, 0.0));
        horizontal.Setters.Add(new Setter(FrameworkElement.HeightProperty, Grosor));
        horizontal.Setters.Add(new Setter(FrameworkElement.MinHeightProperty, Grosor));
        horizontal.Setters.Add(new Setter(Control.TemplateProperty, Plantilla(false, colores)));
        estilo.Triggers.Add(horizontal);
        estilo.Seal();

        if (oscuro)
        {
            _oscuro = estilo;
        }
        else
        {
            _claro = estilo;
        }
        return estilo;
    }

    // Clase y no record: los record posicionales piden IsExternalInit, que net48 no trae.
    private sealed class Colores
    {
        public Colores(string pista, string borde, string flecha, string flechaEncima,
            string pildora, string pildoraEncima, string pildoraArrastre, string pulsado)
        {
            Pista = pista;
            Borde = borde;
            Flecha = flecha;
            FlechaEncima = flechaEncima;
            Pildora = pildora;
            PildoraEncima = pildoraEncima;
            PildoraArrastre = pildoraArrastre;
            Pulsado = pulsado;
        }

        public string Pista { get; }
        public string Borde { get; }
        public string Flecha { get; }
        public string FlechaEncima { get; }
        public string Pildora { get; }
        public string PildoraEncima { get; }
        public string PildoraArrastre { get; }
        public string Pulsado { get; }
    }

    private static readonly Colores Oscuro = new("#252A31", "#30353D", "#8C939D", "#ECEDEF",
        "#A9B0BA", "#CFD4DA", "#E6E9ED", "#3B7DDD");

    private static readonly Colores Claro = new("#EDEFF2", "#D9DCE1", "#6B7178", "#1F2328",
        "#A3AAB3", "#7E858F", "#5F6670", "#3B7DDD");

    private static SolidColorBrush Brocha(string hex)
    {
        var brocha = new SolidColorBrush((System.Windows.Media.Color)ColorConverter.ConvertFromString(hex));
        brocha.Freeze();
        return brocha;
    }

    private static ControlTemplate Plantilla(bool vertical, Colores c)
    {
        // Flechas de trazo: un chevrón de 7 x 3.5 px, como el de la barra de Revit.
        var flechaAntes = vertical ? "M 0.5 4 L 4 0.5 L 7.5 4" : "M 4 0.5 L 0.5 4 L 4 7.5";
        var flechaDespues = vertical ? "M 0.5 0.5 L 4 4 L 7.5 0.5" : "M 0.5 0.5 L 4 4 L 0.5 7.5";
        var xaml = $@"
<ControlTemplate xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation'
                 xmlns:x='http://schemas.microsoft.com/winfx/2006/xaml'
                 TargetType='ScrollBar'>
  <Border Background='{{TemplateBinding Background}}' BorderBrush='{{TemplateBinding BorderBrush}}'
          BorderThickness='{(vertical ? "1,0,0,0" : "0,1,0,0")}' SnapsToDevicePixels='True'>
    <DockPanel LastChildFill='True'>
      {Flecha(vertical ? "Top" : "Left", vertical ? "LineUpCommand" : "LineLeftCommand", flechaAntes, vertical, c)}
      {Flecha(vertical ? "Bottom" : "Right", vertical ? "LineDownCommand" : "LineRightCommand", flechaDespues, vertical, c)}
      <Track x:Name='PART_Track' IsDirectionReversed='{(vertical ? "True" : "False")}' Focusable='False'>
        <Track.DecreaseRepeatButton>{Hueco(vertical ? "PageUpCommand" : "PageLeftCommand")}</Track.DecreaseRepeatButton>
        <Track.IncreaseRepeatButton>{Hueco(vertical ? "PageDownCommand" : "PageRightCommand")}</Track.IncreaseRepeatButton>
        <Track.Thumb>
          <Thumb Focusable='False'>
            <Thumb.Template>
              <ControlTemplate TargetType='Thumb'>
                <Border Background='Transparent'>
                  <Border x:Name='P' {(vertical ? "Width='6' Margin='0,2' HorizontalAlignment='Center'" : "Height='6' Margin='2,0' VerticalAlignment='Center'")}
                          CornerRadius='3' Background='{c.Pildora}'/>
                </Border>
                <ControlTemplate.Triggers>
                  <Trigger Property='IsMouseOver' Value='True'>
                    <Setter TargetName='P' Property='Background' Value='{c.PildoraEncima}'/>
                    <Setter TargetName='P' Property='{(vertical ? "Width" : "Height")}' Value='8'/>
                    <Setter TargetName='P' Property='CornerRadius' Value='4'/>
                  </Trigger>
                  <Trigger Property='IsDragging' Value='True'>
                    <Setter TargetName='P' Property='Background' Value='{c.PildoraArrastre}'/>
                    <Setter TargetName='P' Property='{(vertical ? "Width" : "Height")}' Value='8'/>
                    <Setter TargetName='P' Property='CornerRadius' Value='4'/>
                  </Trigger>
                </ControlTemplate.Triggers>
              </ControlTemplate>
            </Thumb.Template>
          </Thumb>
        </Track.Thumb>
      </Track>
    </DockPanel>
  </Border>
</ControlTemplate>";
        return (ControlTemplate)XamlReader.Parse(xaml);
    }

    private static string Flecha(string lado, string comando, string datos, bool vertical, Colores c) => $@"
      <RepeatButton DockPanel.Dock='{lado}' {(vertical ? "Height='16'" : "Width='16'")} Command='ScrollBar.{comando}'
                    Focusable='False' IsTabStop='False'>
        <RepeatButton.Template>
          <ControlTemplate TargetType='RepeatButton'>
            <Border Background='Transparent'>
              <Path x:Name='F' Data='{datos}' Stroke='{c.Flecha}' StrokeThickness='1.4'
                    StrokeStartLineCap='Round' StrokeEndLineCap='Round' StrokeLineJoin='Round'
                    HorizontalAlignment='Center' VerticalAlignment='Center'/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property='IsMouseOver' Value='True'><Setter TargetName='F' Property='Stroke' Value='{c.FlechaEncima}'/></Trigger>
              <Trigger Property='IsPressed' Value='True'><Setter TargetName='F' Property='Stroke' Value='{c.Pulsado}'/></Trigger>
              <Trigger Property='IsEnabled' Value='False'><Setter TargetName='F' Property='Opacity' Value='0.35'/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </RepeatButton.Template>
      </RepeatButton>";

    private static string Hueco(string comando) => $@"
          <RepeatButton Command='ScrollBar.{comando}' Focusable='False' IsTabStop='False'>
            <RepeatButton.Template>
              <ControlTemplate TargetType='RepeatButton'><Border Background='Transparent'/></ControlTemplate>
            </RepeatButton.Template>
          </RepeatButton>";
}
