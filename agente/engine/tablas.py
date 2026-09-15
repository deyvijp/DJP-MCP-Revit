# -*- coding: utf-8 -*-
"""Tablas de planificacion (IronPython, dentro de Revit): anchos de columna a medida.

Motivo: en la lamina de conjunto la tabla de puertas salio con "Cantida / d"
partido en dos lineas porque la columna venia estrecha del archivo. Toda tabla
que Pascore cree o coloque pasa por aqui: cada columna se ensancha hasta que
quepan el encabezado y el valor mas largo, en una sola linea.

Uso (dentro de una transaccion abierta sobre `doc`):
    import tablas; tablas.ajustar_anchos(doc, DB, tabla)          # una tabla
    tablas.ajustar_todas_en_lamina(doc, DB, lamina)               # las de una lamina
"""

PIE = 0.3048
# Ancho medio de un caracter respecto al tamano de letra (Arial/Segoe en Revit) y
# aire a cada lado, en metros de papel.
FACTOR_ANCHO = 0.80
MARGEN_M = 0.0030
ANCHO_MIN_M = 0.010


def _tamano_texto_m(doc, DB, tabla):
    """Tamano de letra del cuerpo, en metros de papel (2.4 mm si no se puede leer)."""
    try:
        tt = doc.GetElement(tabla.BodyTextTypeId)
        p = tt.get_Parameter(DB.BuiltInParameter.TEXT_SIZE)
        v = p.AsDouble() * PIE
        if v > 0:
            return v
    except Exception:
        pass
    return 0.0024


def _textos_columna(tabla, DB, col):
    """Encabezado y valores de una columna, tal como se imprimen.

    La fila del titulo (fusionada a lo ancho) devuelve el nombre de la tabla en
    la columna 0: no cuenta, o "Marca" se ensancha hasta 65 mm.
    """
    textos = []
    datos = tabla.GetTableData()
    titulo = tabla.Name
    for tipo in (DB.SectionType.Header, DB.SectionType.Body):
        try:
            sec = datos.GetSectionData(tipo)
            for r in range(sec.NumberOfRows):
                try:
                    # Celdas fusionadas a lo ancho (titulo, "Total general",
                    # cabeceras de grupo) no miden la columna.
                    try:
                        mc = sec.GetMergedCell(r, col)
                        if mc.Right != mc.Left:
                            continue
                    except Exception:
                        pass
                    t = tabla.GetCellText(tipo, r, col) or ""
                    if tipo == DB.SectionType.Header and t == titulo:
                        continue
                    textos.append(t)
                except Exception:
                    pass
        except Exception:
            pass
    return textos


def ajustar_anchos(doc, DB, tabla, minimo_m=ANCHO_MIN_M, exacto=False):
    """Ensancha cada columna visible hasta el texto mas largo. Devuelve [(encabezado, ancho_m)].

    Con exacto=True fija el ancho calculado aunque sea menor: para reponer una
    tabla que quedo demasiado ancha.
    """
    tam = _tamano_texto_m(doc, DB, tabla)
    definicion = tabla.Definition
    resultado = []
    visibles = [i for i in range(definicion.GetFieldCount()) if not definicion.GetField(i).IsHidden]
    for col, i in enumerate(visibles):
        campo = definicion.GetField(i)
        textos = _textos_columna(tabla, DB, col)
        try:
            textos.append(campo.ColumnHeading or "")
        except Exception:
            pass
        largo = max([len(t) for t in textos] + [1])
        ancho = max(minimo_m, largo * tam * FACTOR_ANCHO + 2 * MARGEN_M)
        try:
            actual = campo.GridColumnWidth * PIE
        except Exception:
            actual = 0.0
        # Solo se ensancha: una columna que el autor dejo mas ancha a proposito no se toca.
        if exacto or ancho > actual + 0.0005:
            campo.GridColumnWidth = ancho / PIE
            actual = ancho
        resultado.append((campo.ColumnHeading, round(actual, 4)))
    return resultado


def ajustar_todas_en_lamina(doc, DB, lamina, exacto=False):
    """Todas las tablas colocadas en una lamina."""
    hechas = []
    for ssi in DB.FilteredElementCollector(doc, lamina.Id).OfClass(DB.ScheduleSheetInstance):
        tabla = doc.GetElement(ssi.ScheduleId)
        if tabla is None or getattr(tabla, "IsTitleblockRevisionSchedule", False):
            continue
        hechas.append((tabla.Name, ajustar_anchos(doc, DB, tabla, exacto=exacto)))
    return hechas
