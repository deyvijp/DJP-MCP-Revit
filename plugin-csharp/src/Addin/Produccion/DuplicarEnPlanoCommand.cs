using System;
using System.Collections.Generic;
using System.Linq;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DJPMCP.Plugin.Addin.Produccion;

/// <summary>
///   Duplicar en plano: copia dentro del mismo plano lo que esté seleccionado
///   —ventanas de vista, tablas, textos, imágenes— desplazado el vector que se
///   marca con dos clics. Una vista no puede estar dos veces en un plano, así
///   que cada ventana de vista lleva un duplicado con detalle de su vista y un
///   número de detalle libre; las tablas van con una tabla duplicada; el resto
///   se copia tal cual.
/// </summary>
[Transaction(TransactionMode.Manual)]
public sealed class DuplicarEnPlanoCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var uidoc = commandData.Application.ActiveUIDocument;
        if (uidoc is null)
        {
            message = "No hay ningún documento abierto.";
            return Result.Failed;
        }
        var doc = uidoc.Document;
        if (uidoc.ActiveView is not ViewSheet plano)
        {
            TaskDialog.Show("Pascore · Duplicar en plano", "Abre el plano donde está lo que quieres duplicar.");
            return Result.Cancelled;
        }

        var seleccion = uidoc.Selection.GetElementIds().Select(doc.GetElement).Where(e => e is not null).ToList();
        var ventanas = seleccion.OfType<Viewport>().Where(v => v.SheetId == plano.Id).ToList();
        var tablas = seleccion.OfType<ScheduleSheetInstance>().Where(t => t.OwnerViewId == plano.Id).ToList();
        var sueltos = seleccion.Where(e => e is not Viewport && e is not ScheduleSheetInstance && EsCopiable(e, plano)).ToList();
        if (ventanas.Count == 0 && tablas.Count == 0 && sueltos.Count == 0)
        {
            TaskDialog.Show("Pascore · Duplicar en plano",
                "Selecciona en el plano ventanas de vista, tablas, textos o imágenes y vuelve a pulsar.");
            return Result.Cancelled;
        }

        XYZ desplazamiento;
        try
        {
            var origen = uidoc.Selection.PickPoint("Punto de partida (Esc para cancelar)");
            var destino = uidoc.Selection.PickPoint("Punto de llegada de la copia");
            desplazamiento = destino - origen;
        }
        catch (Autodesk.Revit.Exceptions.OperationCanceledException)
        {
            return Result.Cancelled;
        }
        if (desplazamiento.IsZeroLength())
        {
            TaskDialog.Show("Pascore · Duplicar en plano", "Los dos puntos coinciden: la copia quedaría encima del original.");
            return Result.Cancelled;
        }

        var fallos = new List<string>();
        var hechos = 0;
        using (var tx = new Transaction(doc, "Pascore: duplicar en plano"))
        {
            tx.Start();
            Recintos.SinAvisos(tx);

            var numeros = NumerosDeDetalle(doc, plano);
            foreach (var ventana in ventanas)
            {
                if (DuplicarVentana(doc, plano, ventana, desplazamiento, numeros, fallos))
                {
                    hechos++;
                }
            }
            foreach (var tabla in tablas)
            {
                if (DuplicarTabla(doc, plano, tabla, desplazamiento, fallos))
                {
                    hechos++;
                }
            }
            hechos += CopiarSueltos(doc, sueltos, desplazamiento, fallos);

            tx.Commit();
        }

        var total = ventanas.Count + tablas.Count + sueltos.Count;
        Logger.Info($"Duplicar en plano: {hechos} de {total} en «{plano.SheetNumber} - {plano.Name}».");
        if (fallos.Count > 0)
        {
            TaskDialog.Show("Pascore · Duplicar en plano",
                $"Se duplicaron {hechos} de {total}. No se pudo con:\n\n• " + string.Join("\n• ", fallos));
        }
        return hechos > 0 ? Result.Succeeded : Result.Cancelled;
    }

    /// <summary>Anotaciones del plano que se copian tal cual; el cajetín no, que ya está.</summary>
    private static bool EsCopiable(Element e, ViewSheet plano)
    {
        if (e.OwnerViewId != plano.Id || e.Category is null || e is ElementType)
        {
            return false;
        }
        return e.Category.Id.Value != (long)BuiltInCategory.OST_TitleBlocks;
    }

    /// <summary>Los números de detalle ya usados en el plano, para no repetir ninguno.</summary>
    private static HashSet<string> NumerosDeDetalle(Document doc, ViewSheet plano)
    {
        var usados = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var id in plano.GetAllViewports())
        {
            var numero = (doc.GetElement(id) as Viewport)?.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)?.AsString();
            if (numero is not null && numero.Length > 0)
            {
                usados.Add(numero);
            }
        }
        return usados;
    }

    private static bool DuplicarVentana(Document doc, ViewSheet plano, Viewport ventana, XYZ desplazamiento,
        HashSet<string> numeros, List<string> fallos)
    {
        if (doc.GetElement(ventana.ViewId) is not View vista)
        {
            fallos.Add($"Ventana de vista {ventana.Id.Value}: la vista ya no existe.");
            return false;
        }
        try
        {
            // Las leyendas pueden estar en varios planos: se coloca la misma.
            var idNueva = vista.ViewType == ViewType.Legend ? vista.Id : Duplicar(vista);
            var centro = ventana.GetBoxCenter() + desplazamiento;
            if (!Viewport.CanAddViewToSheet(doc, plano.Id, idNueva))
            {
                fallos.Add($"«{vista.Name}»: Revit no admite ese tipo de vista dos veces en el plano.");
                return false;
            }
            var copia = Viewport.Create(doc, plano.Id, idNueva, centro);
            if (copia is null)
            {
                fallos.Add($"«{vista.Name}»: no se pudo colocar la copia.");
                return false;
            }
            var tipo = ventana.GetTypeId();
            if (tipo != ElementId.InvalidElementId && copia.GetTypeId() != tipo)
            {
                copia.ChangeTypeId(tipo);
            }
            var numero = ventana.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)?.AsString();
            var libre = NumeroLibre(numero is null || numero.Length == 0 ? "1" : numero, numeros);
            copia.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)?.Set(libre);
            numeros.Add(libre);
            return true;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Duplicar en plano: la vista «{vista.Name}» no se pudo duplicar: {ex.Message}");
            fallos.Add($"«{vista.Name}»: {ex.Message}");
            return false;
        }
    }

    /// <summary>Con detalle si la vista lo permite; si no, sin él (vistas de dibujo con dependientes, etc.).</summary>
    private static ElementId Duplicar(View vista)
    {
        if (vista.CanViewBeDuplicated(ViewDuplicateOption.WithDetailing))
        {
            return vista.Duplicate(ViewDuplicateOption.WithDetailing);
        }
        return vista.Duplicate(ViewDuplicateOption.Duplicate);
    }

    /// <summary>«3» → «3_Copia», y si ya existe «3_Copia2», «3_Copia3»…</summary>
    private static string NumeroLibre(string base_, HashSet<string> usados)
    {
        var candidato = base_ + "_Copia";
        for (var n = 2; usados.Contains(candidato); n++)
        {
            candidato = $"{base_}_Copia{n}";
        }
        return candidato;
    }

    private static bool DuplicarTabla(Document doc, ViewSheet plano, ScheduleSheetInstance tabla, XYZ desplazamiento, List<string> fallos)
    {
        if (doc.GetElement(tabla.ScheduleId) is not ViewSchedule original)
        {
            fallos.Add($"Tabla {tabla.Id.Value}: la tabla de origen ya no existe.");
            return false;
        }
        if (original.IsTitleblockRevisionSchedule)
        {
            fallos.Add($"«{original.Name}»: la tabla de revisiones del cajetín no se duplica.");
            return false;
        }
        try
        {
            var idNueva = original.Duplicate(ViewDuplicateOption.Duplicate);
            if (doc.GetElement(idNueva) is ViewSchedule nueva)
            {
                Renombrar(nueva, original.Name);
            }
            ScheduleSheetInstance.Create(doc, plano.Id, idNueva, tabla.Point + desplazamiento);
            return true;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Duplicar en plano: la tabla «{original.Name}» no se pudo duplicar: {ex.Message}");
            fallos.Add($"«{original.Name}»: {ex.Message}");
            return false;
        }
    }

    /// <summary>«Nombre - Copia», o «Nombre - Copia 2»… si ya hay una; si ninguno vale, se queda el que puso Revit.</summary>
    private static void Renombrar(ViewSchedule tabla, string nombreOriginal)
    {
        var candidatos = new List<string> { nombreOriginal + " - Copia" };
        for (var n = 2; n <= 20; n++)
        {
            candidatos.Add($"{nombreOriginal} - Copia {n}");
        }
        foreach (var candidato in candidatos)
        {
            try
            {
                tabla.Name = candidato;
                return;
            }
            catch (Autodesk.Revit.Exceptions.ArgumentException)
            {
                // Nombre ocupado: se prueba el siguiente.
            }
        }
    }

    /// <summary>Textos, imágenes y demás anotaciones: en bloque, y si algo se resiste, uno a uno.</summary>
    private static int CopiarSueltos(Document doc, List<Element> sueltos, XYZ desplazamiento, List<string> fallos)
    {
        if (sueltos.Count == 0)
        {
            return 0;
        }
        try
        {
            ElementTransformUtils.CopyElements(doc, sueltos.Select(e => e.Id).ToList(), desplazamiento);
            return sueltos.Count;
        }
        catch (Exception ex)
        {
            Logger.Warn($"Duplicar en plano: la copia en bloque falló ({ex.Message}); uno a uno.");
        }
        var copiados = 0;
        foreach (var elemento in sueltos)
        {
            try
            {
                ElementTransformUtils.CopyElements(doc, new List<ElementId> { elemento.Id }, desplazamiento);
                copiados++;
            }
            catch (Exception ex)
            {
                fallos.Add($"{elemento.Category?.Name ?? "Elemento"} {elemento.Id.Value}: {ex.Message}");
            }
        }
        return copiados;
    }
}
