using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;

using Visibility = System.Windows.Visibility;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Mostrar ocultos: la lista de lo que está oculto por elemento en la vista
///   activa, agrupado por categoría, para volver a mostrar solo lo que se
///   marque. Revit solo ofrece «mostrar todo» desde el modo de elementos
///   ocultos, y ahí no se distingue un muro escondido a propósito de una
///   etiqueta que se ocultó sin querer.
///
///   La ventana no es modal, así que no puede tocar el modelo directamente:
///   «Mostrar» encola los ids y lanza un evento externo, que corre en el hilo
///   de Revit dentro de una transacción.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class MostrarOcultosCommand : IExternalCommand
{
    private static readonly MostrarPendientes Manejador = new();
    private static ExternalEvent? _evento;
    private static VentanaOcultos? _ventana;

    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        var vista = uidoc.ActiveView;
        if (vista.IsTemplate)
        {
            TaskDialog.Show("Pascore · Mostrar ocultos", "Abre una vista de trabajo, no una plantilla.");
            return Result.Cancelled;
        }

        // El evento solo se puede crear en contexto de la API: aquí, no en la ventana.
        _evento ??= ExternalEvent.Create(Manejador);

        var ocultos = Ocultos(doc, vista);
        if (ocultos.Count == 0)
        {
            TaskDialog.Show("Pascore · Mostrar ocultos", $"No hay elementos ocultos en «{vista.Name}».");
            return Result.Cancelled;
        }

        if (_ventana is not null && _ventana.IsLoaded)
        {
            _ventana.Close();
        }
        _ventana = new VentanaOcultos(vista.Name, ocultos, ids =>
        {
            Manejador.Encolar(vista.Id, ids);
            _evento.Raise();
        });
        new WindowInteropHelper(_ventana).Owner = commandData.Application.MainWindowHandle;
        _ventana.Show();
        return Result.Succeeded;
    }

    /// <summary>Los elementos ocultos por elemento en la vista, agrupados por categoría y ordenados.</summary>
    private static List<GrupoOculto> Ocultos(Document doc, View vista)
    {
        var elementos = new FilteredElementCollector(doc).WhereElementIsNotElementType()
            .Where(e => e.Category is not null && e.IsHidden(vista)).ToList();
        return elementos.GroupBy(e => e.Category.Name).OrderBy(g => g.Key, StringComparer.CurrentCultureIgnoreCase)
            .Select(g => new GrupoOculto(g.Key,
                g.OrderBy(e => e.Name, StringComparer.CurrentCultureIgnoreCase)
                    .Select(e => new ElementoOculto(e.Id, Rotulo(e))).ToList()))
            .ToList();
    }

    private static string Rotulo(Element e)
    {
        var nombre = e.Name;
        if (e is FamilyInstance fi && fi.Symbol is not null)
        {
            nombre = $"{fi.Symbol.FamilyName} · {nombre}";
        }
        return string.IsNullOrWhiteSpace(nombre) ? $"Id {e.Id.Value}" : $"{nombre} ({e.Id.Value})";
    }

    /// <summary>Lo que la ventana pide mostrar; se atiende cuando Revit cede el hilo.</summary>
    private sealed class MostrarPendientes : IExternalEventHandler
    {
        private readonly object _cerrojo = new();
        private readonly Queue<Peticion> _cola = new();

        public void Encolar(ElementId vista, List<ElementId> ids)
        {
            lock (_cerrojo)
            {
                _cola.Enqueue(new Peticion(vista, ids));
            }
        }

        public string GetName() => "Pascore: mostrar ocultos";

        public void Execute(UIApplication app)
        {
            var doc = app.ActiveUIDocument?.Document;
            if (doc is null)
            {
                return;
            }
            while (true)
            {
                Peticion peticion;
                lock (_cerrojo)
                {
                    if (_cola.Count == 0)
                    {
                        return;
                    }
                    peticion = _cola.Dequeue();
                }
                if (doc.GetElement(peticion.Vista) is not View vista)
                {
                    continue;
                }
                using var tx = new Transaction(doc, "Pascore: mostrar ocultos");
                tx.Start();
                Recintos.SinAvisos(tx);
                var mostrados = 0;
                try
                {
                    vista.UnhideElements(peticion.Ids);
                    mostrados = peticion.Ids.Count;
                }
                catch (Exception ex)
                {
                    // Alguno no se deja (oculto por filtro o por categoría): uno a uno, los que sí.
                    Logger.Warn($"Mostrar ocultos: en bloque no fue posible ({ex.Message}); uno a uno.");
                    foreach (var id in peticion.Ids)
                    {
                        try
                        {
                            vista.UnhideElements(new List<ElementId> { id });
                            mostrados++;
                        }
                        catch (Exception)
                        {
                            // Se queda oculto; el usuario lo verá seguir en la lista.
                        }
                    }
                }
                tx.Commit();
                Logger.Info($"Mostrar ocultos: {mostrados} de {peticion.Ids.Count} en «{vista.Name}».");
                if (mostrados < peticion.Ids.Count)
                {
                    TaskDialog.Show("Pascore · Mostrar ocultos",
                        $"Se mostraron {mostrados} de {peticion.Ids.Count}. El resto está oculto por categoría o por " +
                        "filtro, no por elemento: se cambia en Visibilidad/Gráficos.");
                }
            }
        }

        private sealed class Peticion
        {
            public Peticion(ElementId vista, List<ElementId> ids)
            {
                Vista = vista;
                Ids = ids;
            }

            public ElementId Vista { get; }
            public List<ElementId> Ids { get; }
        }
    }
}

internal sealed class ElementoOculto
{
    public ElementoOculto(ElementId id, string rotulo)
    {
        Id = id;
        Rotulo = rotulo;
    }

    public ElementId Id { get; }
    public string Rotulo { get; }
}

internal sealed class GrupoOculto
{
    public GrupoOculto(string categoria, List<ElementoOculto> elementos)
    {
        Categoria = categoria;
        Elementos = elementos;
    }

    public string Categoria { get; }
    public List<ElementoOculto> Elementos { get; }
}

/// <summary>Lista de ocultos por categoría con casillas; «Mostrar» entrega los ids marcados.</summary>
internal sealed class VentanaOcultos : Window
{
    private readonly List<KeyValuePair<CheckBox, ElementId>> _casillas = new();
    private readonly Action<List<ElementId>> _alMostrar;

    public VentanaOcultos(string vista, List<GrupoOculto> grupos, Action<List<ElementId>> alMostrar)
    {
        _alMostrar = alMostrar;
        Title = "Pascore · Mostrar ocultos";
        Width = 420;
        Height = 520;
        MinWidth = 320;
        MinHeight = 300;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        var total = grupos.Sum(g => g.Elementos.Count);
        var raiz = new DockPanel { Margin = new Thickness(16) };
        var cabecera = new TextBlock
        {
            Text = $"{total} elementos ocultos en «{vista}». Marca los que quieres volver a ver.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 8),
        };
        DockPanel.SetDock(cabecera, Dock.Top);
        raiz.Children.Add(cabecera);

        var pie = new DockPanel { Margin = new Thickness(0, 10, 0, 0) };
        var todos = new CheckBox
        {
            Content = "Todos",
            Foreground = Paleta.Texto,
            VerticalAlignment = VerticalAlignment.Center,
        };
        todos.Checked += (_, _) => Marcar(true);
        todos.Unchecked += (_, _) => Marcar(false);
        DockPanel.SetDock(todos, Dock.Left);
        pie.Children.Add(todos);
        var mostrar = new Button
        {
            Content = "Mostrar",
            Background = Paleta.Azul,
            Foreground = System.Windows.Media.Brushes.White,
            Padding = new Thickness(16, 7, 16, 7),
            HorizontalAlignment = HorizontalAlignment.Right,
            IsDefault = true,
        };
        BotonPlano.Aplicar(mostrar);
        mostrar.Click += (_, _) => Mostrar();
        pie.Children.Add(mostrar);
        DockPanel.SetDock(pie, Dock.Bottom);
        raiz.Children.Add(pie);

        var lista = new StackPanel();
        foreach (var grupo in grupos)
        {
            lista.Children.Add(Categoria(grupo));
        }
        raiz.Children.Add(new ScrollViewer
        {
            Content = lista,
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            Background = Paleta.FondoEntrada,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(1),
            Padding = new Thickness(8),
        });
        Content = raiz;
    }

    /// <summary>Una categoría: casilla de cabecera que marca a sus hijos y los hijos sangrados.</summary>
    private UIElement Categoria(GrupoOculto grupo)
    {
        var hijos = new StackPanel { Margin = new Thickness(20, 0, 0, 6) };
        var casillasHijas = new List<CheckBox>();
        foreach (var elemento in grupo.Elementos)
        {
            var casilla = new CheckBox
            {
                Content = elemento.Rotulo,
                Foreground = Paleta.Texto,
                FontSize = 12,
                Margin = new Thickness(0, 2, 0, 2),
            };
            casillasHijas.Add(casilla);
            _casillas.Add(new KeyValuePair<CheckBox, ElementId>(casilla, elemento.Id));
            hijos.Children.Add(casilla);
        }

        var cabecera = new CheckBox
        {
            Content = $"{grupo.Categoria} ({grupo.Elementos.Count})",
            Foreground = Paleta.Texto,
            FontWeight = FontWeights.SemiBold,
            FontSize = 12.5,
            Margin = new Thickness(0, 6, 0, 2),
        };
        cabecera.Checked += (_, _) => casillasHijas.ForEach(c => c.IsChecked = true);
        cabecera.Unchecked += (_, _) => casillasHijas.ForEach(c => c.IsChecked = false);
        hijos.Visibility = Visibility.Visible;

        var bloque = new StackPanel();
        bloque.Children.Add(cabecera);
        bloque.Children.Add(hijos);
        return bloque;
    }

    private void Marcar(bool marcado)
    {
        foreach (var par in _casillas)
        {
            par.Key.IsChecked = marcado;
        }
    }

    private void Mostrar()
    {
        var ids = _casillas.Where(p => p.Key.IsChecked == true).Select(p => p.Value).ToList();
        if (ids.Count == 0)
        {
            MessageBox.Show(this, "Marca al menos un elemento.", "Pascore");
            return;
        }
        _alMostrar(ids);
        Close();
    }
}
