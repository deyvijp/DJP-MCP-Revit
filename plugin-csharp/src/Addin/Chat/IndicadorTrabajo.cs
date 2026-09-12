using System;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Threading;

// Revit trae su propio Grid, y Ellipse y Point en Autodesk.Revit.DB.
using Grid = System.Windows.Controls.Grid;
using Shapes = System.Windows.Shapes;

namespace DJPMCP.Plugin.Addin.Chat;

/// <summary>
///   Lo que se ve mientras el asistente trabaja: un aro que gira, el paso en
///   curso con un reloj que corre, los pasos ya hechos y la respuesta a medida
///   que se escribe.
///
///   Antes era una sola línea que cambiaba cada segundo y medio («Revisando el
///   documento… (4 min 06 s)»): en una tarea de minutos no se distinguía si
///   seguía vivo o se había quedado colgado.
/// </summary>
internal sealed class IndicadorTrabajo : StackPanel
{
    private const int MaxHechos = 5;

    private readonly TextBlock _texto;
    private readonly TextBlock _paso;
    private readonly TextBlock _tiempo;
    private readonly TextBlock _pista;
    private readonly StackPanel _hechos = new() { Margin = new Thickness(22, 4, 0, 0) };
    private readonly RotateTransform _giro = new(0);
    private readonly DispatcherTimer _reloj;
    private readonly Stopwatch _cronometro = Stopwatch.StartNew();
    private string _pasoActual = "Pensando";

    public IndicadorTrabajo()
    {
        // La respuesta mientras se escribe, encima del estado.
        _texto = new TextBlock
        {
            Foreground = Paleta.Texto,
            FontSize = 12,
            LineHeight = 17,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 8),
            Visibility = System.Windows.Visibility.Collapsed,
        };

        // El aro: un anillo tenue y, encima, un arco ámbar que gira.
        var aro = new Grid
        {
            Width = 14,
            Height = 14,
            Margin = new Thickness(0, 0, 8, 0),
            VerticalAlignment = VerticalAlignment.Center,
        };
        aro.Children.Add(new Shapes.Ellipse { Stroke = Paleta.Borde, StrokeThickness = 2 });
        aro.Children.Add(new Shapes.Ellipse
        {
            Stroke = Paleta.Acento,
            StrokeThickness = 2,
            // En grosores de trazo: medio anillo de arco y el resto hueco.
            StrokeDashArray = new DoubleCollection { 9, 20 },
            StrokeDashCap = PenLineCap.Round,
            RenderTransformOrigin = new System.Windows.Point(0.5, 0.5),
            RenderTransform = _giro,
        });

        _paso = new TextBlock
        {
            Text = "Pensando…",
            Foreground = Paleta.Texto,
            FontSize = 12,
            VerticalAlignment = VerticalAlignment.Center,
            TextTrimming = TextTrimming.CharacterEllipsis,
        };
        _tiempo = new TextBlock
        {
            Text = "0 s",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            Margin = new Thickness(8, 0, 0, 0),
            VerticalAlignment = VerticalAlignment.Center,
        };

        var fila = new Grid();
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        Grid.SetColumn(aro, 0);
        Grid.SetColumn(_paso, 1);
        Grid.SetColumn(_tiempo, 2);
        fila.Children.Add(aro);
        fila.Children.Add(_paso);
        fila.Children.Add(_tiempo);

        _pista = new TextBlock
        {
            Text = "Si Revit tiene un comando activo (Alinear, Mover…) o un diálogo abierto, pulsa Esc: " +
                   "mientras tanto no puede atender al asistente.",
            Foreground = Paleta.Acento,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(22, 6, 0, 0),
            Visibility = System.Windows.Visibility.Collapsed,
        };

        Children.Add(_texto);
        Children.Add(fila);
        Children.Add(_hechos);
        Children.Add(_pista);

        _giro.BeginAnimation(RotateTransform.AngleProperty,
            new DoubleAnimation(0, 360, TimeSpan.FromSeconds(0.9)) { RepeatBehavior = RepeatBehavior.Forever });

        // El reloj corre por su cuenta: el agente se sondea cada segundo y medio
        // y el tiempo a saltos parecía otro indicio de que estaba colgado.
        _reloj = new DispatcherTimer(DispatcherPriority.Background) { Interval = TimeSpan.FromSeconds(1) };
        _reloj.Tick += (_, _) => PintarTiempo();
        _reloj.Start();
    }

    /// <summary>Paso en curso, texto escrito hasta ahora y si enseñar la pista de Revit ocupado.</summary>
    public void Actualizar(string? paso, string? texto, bool pistaRevit)
    {
        var limpio = string.IsNullOrWhiteSpace(paso) ? "Pensando" : paso!.Trim().TrimEnd('…', '.');
        if (limpio != _pasoActual)
        {
            if (_pasoActual != "Pensando")
            {
                AnotarHecho(_pasoActual);
            }
            _pasoActual = limpio;
            _paso.Text = limpio + "…";
        }
        if (!string.IsNullOrWhiteSpace(texto))
        {
            _texto.Text = texto!.Trim() + " ▍";
            _texto.Visibility = System.Windows.Visibility.Visible;
        }
        _pista.Visibility = pistaRevit ? System.Windows.Visibility.Visible : System.Windows.Visibility.Collapsed;
    }

    /// <summary>Para el aro y el reloj: la animación no puede quedarse viva al quitar el mensaje.</summary>
    public void Parar()
    {
        _reloj.Stop();
        _giro.BeginAnimation(RotateTransform.AngleProperty, null);
    }

    private void AnotarHecho(string paso)
    {
        _hechos.Children.Add(new TextBlock
        {
            Text = "✓  " + paso,
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            Margin = new Thickness(0, 1, 0, 1),
            TextTrimming = TextTrimming.CharacterEllipsis,
        });
        while (_hechos.Children.Count > MaxHechos)
        {
            _hechos.Children.RemoveAt(0);
        }
    }

    private void PintarTiempo()
    {
        var s = (int)_cronometro.Elapsed.TotalSeconds;
        _tiempo.Text = s < 60 ? $"{s} s" : $"{s / 60} min {s % 60:00} s";
    }
}
