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

using Grid = System.Windows.Controls.Grid;
using ComboBox = System.Windows.Controls.ComboBox;
using TextBox = System.Windows.Controls.TextBox;
using Visibility = System.Windows.Visibility;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Filtro: afina la selección (o lo que hay en la vista activa, si no hay
///   nada seleccionado) desde una ventana no modal. Dos maneras: un árbol
///   Categoría → Familia: Tipo → elemento con casillas, o un parámetro y un
///   texto que debe aparecer en su valor. «Seleccionar» encola la petición y
///   la atiende un evento externo en el hilo de Revit, porque desde la
///   ventana no se puede tocar la selección ni leer parámetros con garantías.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class FiltroCommand : IExternalCommand
{
    private static readonly SeleccionPendiente Manejador = new();
    private static ExternalEvent? _evento;
    private static VentanaFiltro? _ventana;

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

        _evento ??= ExternalEvent.Create(Manejador);

        var seleccion = uidoc.Selection.GetElementIds();
        var origen = seleccion.Count > 0
            ? seleccion.Select(doc.GetElement).Where(EsFiltrable).ToList()
            : new FilteredElementCollector(doc, vista.Id).WhereElementIsNotElementType().Where(EsFiltrable).ToList();
        if (origen.Count == 0)
        {
            TaskDialog.Show("Pascore · Filtro", "No hay elementos de modelo ni anotaciones que filtrar.");
            return Result.Cancelled;
        }

        var arbol = Arbol(doc, origen);
        var parametros = NombresDeParametros(doc, origen);
        var procedencia = seleccion.Count > 0 ? $"{origen.Count} elementos seleccionados" : $"{origen.Count} elementos en «{vista.Name}»";

        if (_ventana is not null && _ventana.IsLoaded)
        {
            _ventana.Close();
        }
        _ventana = new VentanaFiltro(procedencia, arbol, parametros, peticion =>
        {
            Manejador.Encolar(peticion);
            _evento.Raise();
        });
        Manejador.Ventana = _ventana;
        new WindowInteropHelper(_ventana).Owner = commandData.Application.MainWindowHandle;
        _ventana.Show();
        return Result.Succeeded;
    }

    private static bool EsFiltrable(Element? e) =>
        e is not null && e is not ElementType && e.Category is not null &&
        (e.Category.CategoryType == CategoryType.Model || e.Category.CategoryType == CategoryType.Annotation);

    /// <summary>Categoría → «Familia: Tipo» → elemento, ordenado por nombre en cada nivel.</summary>
    private static List<NodoFiltro> Arbol(Document doc, List<Element> origen)
    {
        var raiz = new List<NodoFiltro>();
        foreach (var categoria in origen.GroupBy(e => e.Category.Name).OrderBy(g => g.Key, StringComparer.CurrentCultureIgnoreCase))
        {
            var nodoCategoria = new NodoFiltro($"{categoria.Key} ({categoria.Count()})", ElementId.InvalidElementId);
            foreach (var tipo in categoria.GroupBy(e => e.GetTypeId()).OrderBy(g => RotuloTipo(doc, g.Key), StringComparer.CurrentCultureIgnoreCase))
            {
                var nodoTipo = new NodoFiltro($"{RotuloTipo(doc, tipo.Key)} ({tipo.Count()})", ElementId.InvalidElementId);
                foreach (var elemento in tipo.OrderBy(e => e.Id.Value))
                {
                    nodoTipo.Hijos.Add(new NodoFiltro(RotuloElemento(elemento), elemento.Id));
                }
                nodoCategoria.Hijos.Add(nodoTipo);
            }
            raiz.Add(nodoCategoria);
        }
        return raiz;
    }

    private static string RotuloTipo(Document doc, ElementId idTipo)
    {
        if (doc.GetElement(idTipo) is not ElementType tipo)
        {
            return "Sin tipo";
        }
        var familia = tipo.FamilyName;
        var nombre = Recintos.NombreTipo(tipo);
        return string.IsNullOrWhiteSpace(familia) ? nombre : $"{familia}: {nombre}";
    }

    private static string RotuloElemento(Element e)
    {
        var nombre = e.Name;
        return string.IsNullOrWhiteSpace(nombre) ? $"Id {e.Id.Value}" : $"{nombre} ({e.Id.Value})";
    }

    /// <summary>
    ///   Los nombres de parámetro de ejemplar y de tipo que aparecen en los
    ///   elementos, con los de uso diario (comentarios, marca, tipo, familia)
    ///   al principio y el resto por orden alfabético.
    /// </summary>
    private static List<string> NombresDeParametros(Document doc, List<Element> origen)
    {
        var nombres = new HashSet<string>();
        var tiposVistos = new HashSet<ElementId>();
        foreach (var elemento in origen)
        {
            foreach (Parameter p in elemento.Parameters)
            {
                if (p.Definition is not null)
                {
                    nombres.Add(p.Definition.Name);
                }
            }
            var idTipo = elemento.GetTypeId();
            if (idTipo == ElementId.InvalidElementId || !tiposVistos.Add(idTipo))
            {
                continue;
            }
            if (doc.GetElement(idTipo) is { } tipo)
            {
                foreach (Parameter p in tipo.Parameters)
                {
                    if (p.Definition is not null)
                    {
                        nombres.Add(p.Definition.Name);
                    }
                }
            }
        }

        var lista = new List<string>();
        foreach (var bip in new[]
                 {
                     BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS,
                     BuiltInParameter.ALL_MODEL_MARK,
                     BuiltInParameter.ALL_MODEL_TYPE_NAME,
                     BuiltInParameter.ALL_MODEL_FAMILY_NAME,
                     BuiltInParameter.ALL_MODEL_TYPE_COMMENTS,
                 })
        {
            string rotulo;
            try
            {
                rotulo = LabelUtils.GetLabelFor(bip);
            }
            catch (Exception)
            {
                continue;
            }
            if (nombres.Remove(rotulo))
            {
                lista.Add(rotulo);
            }
        }
        lista.AddRange(nombres.OrderBy(n => n, StringComparer.CurrentCultureIgnoreCase));
        return lista;
    }

    /// <summary>El valor de un parámetro por nombre, primero en el ejemplar y si no en su tipo; vacío si no lo tiene.</summary>
    internal static string ValorDe(Document doc, Element elemento, string nombre)
    {
        var p = elemento.LookupParameter(nombre);
        if (p is null || !p.HasValue)
        {
            p = doc.GetElement(elemento.GetTypeId())?.LookupParameter(nombre);
        }
        if (p is null || !p.HasValue)
        {
            return "";
        }
        if (p.StorageType == StorageType.ElementId)
        {
            return doc.GetElement(p.AsElementId())?.Name ?? p.AsElementId().Value.ToString();
        }
        var texto = p.StorageType == StorageType.String ? p.AsString() : p.AsValueString();
        return texto ?? "";
    }

    /// <summary>Lo que la ventana pide seleccionar; se atiende cuando Revit cede el hilo.</summary>
    private sealed class SeleccionPendiente : IExternalEventHandler
    {
        private readonly object _cerrojo = new();
        private readonly Queue<PeticionFiltro> _cola = new();

        public VentanaFiltro? Ventana { get; set; }

        public void Encolar(PeticionFiltro peticion)
        {
            lock (_cerrojo)
            {
                _cola.Enqueue(peticion);
            }
        }

        public string GetName() => "Pascore: filtro de selección";

        public void Execute(UIApplication app)
        {
            var uidoc = app.ActiveUIDocument;
            if (uidoc is null)
            {
                return;
            }
            var doc = uidoc.Document;
            while (true)
            {
                PeticionFiltro peticion;
                lock (_cerrojo)
                {
                    if (_cola.Count == 0)
                    {
                        return;
                    }
                    peticion = _cola.Dequeue();
                }

                List<ElementId> ids;
                if (peticion.Parametro is null)
                {
                    ids = peticion.Ids.Where(id => doc.GetElement(id) is not null).ToList();
                }
                else
                {
                    ids = peticion.Ids
                        .Select(doc.GetElement)
                        .Where(e => e is not null && Contiene(ValorDe(doc, e, peticion.Parametro), peticion.Texto))
                        .Select(e => e.Id)
                        .ToList();
                }

                try
                {
                    uidoc.Selection.SetElementIds(ids);
                    uidoc.RefreshActiveView();
                }
                catch (Exception ex)
                {
                    Logger.Warn($"Filtro: no se pudo fijar la selección: {ex.Message}");
                }
                Logger.Info(peticion.Parametro is null
                    ? $"Filtro: {ids.Count} elementos seleccionados desde el árbol."
                    : $"Filtro: {ids.Count} elementos con «{peticion.Parametro}» que contiene «{peticion.Texto}».");
                Ventana?.Informar(ids.Count);
            }
        }

        private static bool Contiene(string valor, string texto) =>
            texto.Length == 0 || valor.IndexOf(texto, StringComparison.CurrentCultureIgnoreCase) >= 0;
    }
}

/// <summary>Ids sueltos (modo árbol) o un parámetro y un texto que buscar en su valor (modo parámetro).</summary>
internal sealed class PeticionFiltro
{
    public PeticionFiltro(List<ElementId> ids, string? parametro, string texto)
    {
        Ids = ids;
        Parametro = parametro;
        Texto = texto;
    }

    public List<ElementId> Ids { get; }
    public string? Parametro { get; }
    public string Texto { get; }
}

internal sealed class NodoFiltro
{
    public NodoFiltro(string rotulo, ElementId id)
    {
        Rotulo = rotulo;
        Id = id;
    }

    public string Rotulo { get; }
    public ElementId Id { get; }
    public List<NodoFiltro> Hijos { get; } = new();
}

/// <summary>Árbol con casillas o parámetro + texto; «Seleccionar» entrega la petición.</summary>
internal sealed class VentanaFiltro : Window
{
    private readonly List<ElementId> _todos = new();
    private readonly List<KeyValuePair<CheckBox, ElementId>> _hojas = new();
    private readonly Action<PeticionFiltro> _alSeleccionar;
    private readonly RadioButton _porArbol;
    private readonly ComboBox _parametros;
    private readonly TextBox _texto;
    private readonly TextBlock _estado;
    private readonly ScrollViewer _panelArbol;
    private readonly StackPanel _panelParametro;

    public VentanaFiltro(string procedencia, List<NodoFiltro> arbol, List<string> parametros, Action<PeticionFiltro> alSeleccionar)
    {
        _alSeleccionar = alSeleccionar;
        Title = "Pascore · Filtro";
        Width = 440;
        Height = 560;
        MinWidth = 340;
        MinHeight = 320;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = Paleta.Fondo;
        FontFamily = Paleta.Tipografia;

        var raiz = new DockPanel { Margin = new Thickness(16) };

        var cabecera = new TextBlock
        {
            Text = procedencia + ". Marca lo que quieres dejar seleccionado.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 8),
        };
        DockPanel.SetDock(cabecera, Dock.Top);
        raiz.Children.Add(cabecera);

        _porArbol = new RadioButton { Content = "Por categoría y tipo", IsChecked = true, Foreground = Paleta.Texto, Margin = new Thickness(0, 0, 16, 0) };
        var porParametro = new RadioButton { Content = "Por parámetro", Foreground = Paleta.Texto };
        _porArbol.Checked += (_, _) => Modo();
        porParametro.Checked += (_, _) => Modo();
        var modos = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 8) };
        modos.Children.Add(_porArbol);
        modos.Children.Add(porParametro);
        DockPanel.SetDock(modos, Dock.Top);
        raiz.Children.Add(modos);

        var pie = new DockPanel { Margin = new Thickness(0, 10, 0, 0) };
        _estado = new TextBlock { Foreground = Paleta.TextoTenue, FontSize = 11, VerticalAlignment = VerticalAlignment.Center };
        DockPanel.SetDock(_estado, Dock.Left);
        pie.Children.Add(_estado);
        var seleccionar = new Button
        {
            Content = "Seleccionar",
            Background = Paleta.Azul,
            Foreground = System.Windows.Media.Brushes.White,
            Padding = new Thickness(16, 7, 16, 7),
            HorizontalAlignment = HorizontalAlignment.Right,
            IsDefault = true,
        };
        BotonPlano.Aplicar(seleccionar);
        seleccionar.Click += (_, _) => Seleccionar();
        pie.Children.Add(seleccionar);
        DockPanel.SetDock(pie, Dock.Bottom);
        raiz.Children.Add(pie);

        // Modo parámetro: combo + texto; el recuento llega desde Revit al pulsar.
        _parametros = new ComboBox { ItemsSource = parametros, SelectedIndex = parametros.Count > 0 ? 0 : -1, Margin = new Thickness(0, 4, 0, 8) };
        _texto = new TextBox { Padding = new Thickness(6, 5, 6, 5), Background = Paleta.FondoEntrada, Foreground = Paleta.Texto, BorderBrush = Paleta.Borde };
        _panelParametro = new StackPanel { Visibility = Visibility.Collapsed };
        _panelParametro.Children.Add(Rotulo("Parámetro"));
        _panelParametro.Children.Add(_parametros);
        _panelParametro.Children.Add(Rotulo("El valor contiene"));
        _panelParametro.Children.Add(_texto);
        _panelParametro.Children.Add(new TextBlock
        {
            Text = "Se mira primero en el ejemplar y, si no lo tiene, en su tipo. Vacío selecciona todos los del origen.",
            Foreground = Paleta.TextoTenue,
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 6, 0, 0),
        });

        // Modo árbol: tres niveles con casillas; marcar un padre marca a sus hijos.
        var vistaArbol = new TreeView { Background = Paleta.FondoEntrada, BorderThickness = new Thickness(0), Foreground = Paleta.Texto };
        foreach (var nodo in arbol)
        {
            vistaArbol.Items.Add(Rama(nodo, true));
        }
        _panelArbol = new ScrollViewer
        {
            Content = vistaArbol,
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Auto,
            Background = Paleta.FondoEntrada,
            BorderBrush = Paleta.Borde,
            BorderThickness = new Thickness(1),
            Padding = new Thickness(4),
        };

        var cuerpo = new Grid();
        cuerpo.Children.Add(_panelArbol);
        cuerpo.Children.Add(_panelParametro);
        raiz.Children.Add(cuerpo);
        Content = raiz;
        Modo();
    }

    /// <summary>Un nodo del árbol: casilla en la cabecera y sus hijos debajo. Las hojas guardan el id.</summary>
    private TreeViewItem Rama(NodoFiltro nodo, bool expandido)
    {
        var casilla = new CheckBox
        {
            Content = nodo.Rotulo,
            Foreground = Paleta.Texto,
            FontSize = 12,
            FontWeight = nodo.Hijos.Count > 0 ? FontWeights.SemiBold : FontWeights.Normal,
            Margin = new Thickness(0, 1, 0, 1),
        };
        var rama = new TreeViewItem { Header = casilla, IsExpanded = expandido };
        if (nodo.Id != ElementId.InvalidElementId)
        {
            _hojas.Add(new KeyValuePair<CheckBox, ElementId>(casilla, nodo.Id));
            _todos.Add(nodo.Id);
            return rama;
        }
        var hijas = new List<CheckBox>();
        foreach (var hijo in nodo.Hijos)
        {
            var subrama = Rama(hijo, false);
            hijas.Add((CheckBox)subrama.Header);
            rama.Items.Add(subrama);
        }
        casilla.Checked += (_, _) => hijas.ForEach(c => c.IsChecked = true);
        casilla.Unchecked += (_, _) => hijas.ForEach(c => c.IsChecked = false);
        return rama;
    }

    private bool ModoArbol => _porArbol.IsChecked == true;

    private void Modo()
    {
        if (_panelArbol is null || _panelParametro is null)
        {
            return;
        }
        _panelArbol.Visibility = ModoArbol ? Visibility.Visible : Visibility.Collapsed;
        _panelParametro.Visibility = ModoArbol ? Visibility.Collapsed : Visibility.Visible;
        _estado.Text = "";
        if (!ModoArbol)
        {
            _texto.Focus();
        }
    }

    private void Seleccionar()
    {
        if (ModoArbol)
        {
            var ids = _hojas.Where(p => p.Key.IsChecked == true).Select(p => p.Value).ToList();
            if (ids.Count == 0)
            {
                MessageBox.Show(this, "Marca al menos un elemento.", "Pascore");
                return;
            }
            _alSeleccionar(new PeticionFiltro(ids, null, ""));
            return;
        }
        if (_parametros.SelectedItem is not string parametro)
        {
            MessageBox.Show(this, "Elige un parámetro.", "Pascore");
            return;
        }
        _alSeleccionar(new PeticionFiltro(_todos.ToList(), parametro, _texto.Text.Trim()));
    }

    /// <summary>Lo que Revit acabó seleccionando, para verlo sin cerrar la ventana.</summary>
    public void Informar(int cuantos)
    {
        if (!IsLoaded)
        {
            return;
        }
        Dispatcher.Invoke(new Action(() =>
        {
            _estado.Text = cuantos == 1 ? "1 elemento seleccionado" : $"{cuantos} elementos seleccionados";
        }));
    }

    private static TextBlock Rotulo(string texto) => new()
    {
        Text = texto,
        Foreground = Paleta.Texto,
        FontSize = 12,
        Margin = new Thickness(0, 6, 0, 2),
    };
}
