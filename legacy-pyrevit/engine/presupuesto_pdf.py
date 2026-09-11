# -*- coding: utf-8 -*-
"""Presupuesto en PDF con el formato del cliente (ejemplo-presupuesto.pdf de PLANTA CASA 32 ITALIANO).

Uso: python3 presupuesto_pdf.py <slug> <carpeta_salida> [--sin-ajuste]
Lee built/presupuesto_spec_<slug>.json (generado por cubicar_<slug>.py) con encabezado, capitulos,
partidas (cant, ud, precio_ref), objetivo_directo, indirectos, medidas, fuentes y notas.

- Si hay objetivo_directo: escala todos los precios unitarios por un factor unico (objetivo / total de
  referencia), los redondea a RD$ 5 (o 100 en partidas alzadas) y absorbe el residuo en la partida
  'ajuste_en' para que el subtotal de gastos directos sea exactamente el objetivo.
- Pagina 1: tabla ITEM / DESCRIPCION / CANT. / UND. / P.A. / VALOR / SUB-TOTAL, barras azules,
  capitulos en gris, indirectos en % y total general (identico al ejemplo).
- Paginas siguientes: memoria de cantidades (magnitud, valor, criterio), fuentes de precios y notas.
Salida: Presupuesto_<slug>.pdf y built/presupuesto_<slug>.json (lo lee memoria.py).
"""
import sys, os, io, json, math
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT

HERE = os.path.dirname(os.path.abspath(__file__))
AZUL = colors.HexColor("#2E5C8A"); GRIS = colors.HexColor("#D9D9D9"); NEGRO = colors.black

def fmt(v): return "{:,.2f}".format(v)
def rd(v): return "RD$ " + fmt(v)

def round_price(p, ud):
    if ud == "PA" or p >= 20000: return round(p / 100.0) * 100.0
    if p >= 1000: return round(p / 5.0) * 5.0
    return float(round(p))

def ajustar(spec, con_ajuste=True):
    caps = spec["capitulos"]
    ref = sum(p["cant"] * p["precio_ref"] for c in caps for p in c["partidas"])
    obj = spec.get("objetivo_directo") if con_ajuste else None
    f = (obj / ref) if obj else 1.0
    for c in caps:
        for p in c["partidas"]:
            p["precio"] = round_price(p["precio_ref"] * f, p["ud"])
            p["valor"] = round(p["cant"] * p["precio"], 2)
    if obj:
        tot = sum(p["valor"] for c in caps for p in c["partidas"])
        resid = round(obj - tot, 2)
        for c in caps:
            for p in c["partidas"]:
                if p["cod"] == spec.get("ajuste_en"):
                    p["precio"] = round(p["precio"] + resid / p["cant"], 2); p["valor"] = round(p["cant"] * p["precio"], 2)
    for c in caps: c["subtotal"] = round(sum(p["valor"] for p in c["partidas"]), 2)
    spec["total_referencia"] = round(ref, 2); spec["factor"] = round(f, 4)
    spec["directo"] = round(sum(c["subtotal"] for c in caps), 2)
    spec["indirectos_calc"] = [(cod, nom, pct, round(spec["directo"] * pct / 100.0, 2)) for cod, nom, pct in spec["indirectos"]]
    spec["indirecto"] = round(sum(x[3] for x in spec["indirectos_calc"]), 2)
    spec["total"] = round(spec["directo"] + spec["indirecto"], 2)
    return spec

def pdf(spec, out):
    enc = spec["encabezado"]
    doc = SimpleDocTemplate(out, pagesize=letter, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
                            title=enc["titulo"], author="RevitMCP presupuesto-obra")
    st_h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=7.5, leading=9)
    st_t = ParagraphStyle("t", fontName="Helvetica", fontSize=6.6, leading=7.8)
    st_tb = ParagraphStyle("tb", fontName="Helvetica-Bold", fontSize=6.6, leading=7.8)
    st_title = ParagraphStyle("ti", fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.white, alignment=TA_CENTER)
    st_bar = ParagraphStyle("bar", fontName="Helvetica-Bold", fontSize=7.2, textColor=colors.white, alignment=TA_CENTER)
    st_barr = ParagraphStyle("barr", fontName="Helvetica-Bold", fontSize=7.2, textColor=colors.white, alignment=TA_CENTER)
    st_p = ParagraphStyle("p", fontName="Helvetica", fontSize=8, leading=10.5)
    st_p2 = ParagraphStyle("p2", fontName="Helvetica-Bold", fontSize=9.5, leading=13, spaceBefore=6, spaceAfter=3)
    W = letter[0] - 28 * mm
    cw = [0.065 * W, 0.415 * W, 0.085 * W, 0.06 * W, 0.12 * W, 0.13 * W, 0.125 * W]
    rows = []; styles = []
    def r(i): return len(rows) - 1 + i
    rows.append([Paragraph("<b>PROYECTO:</b> %s<br/><b>PROVINCIA:</b> <u>%s</u><br/><b>MUNICIPIO:</b> %s<br/><b>SECTOR:</b> %s" % (enc.get("proyecto", ""), enc["provincia"], enc["municipio"], enc["sector"]), st_h), "", "", "", "", "", ""])
    styles += [("SPAN", (0, 0), (-1, 0)), ("BOTTOMPADDING", (0, 0), (-1, 0), 4)]
    rows.append([Paragraph(enc["titulo"], st_title), "", "", "", "", "", ""])
    styles += [("SPAN", (0, 1), (-1, 1)), ("BACKGROUND", (0, 1), (-1, 1), AZUL), ("TOPPADDING", (0, 1), (-1, 1), 4), ("BOTTOMPADDING", (0, 1), (-1, 1), 5)]
    rows.append(["", "", "", "", "", Paragraph("<b>FECHA:</b>", ParagraphStyle("f", fontName="Helvetica-Bold", fontSize=7, alignment=TA_CENTER)), Paragraph("<b>%s</b>" % enc["fecha"], ParagraphStyle("f2", fontName="Helvetica-Bold", fontSize=7, alignment=TA_CENTER))])
    hdr = ["ÍTEM", "DESCRIPCIÓN", "CANT.", "UND.", "P.A.", "VALOR", "SUB-TOTAL"]
    rows.append([Paragraph(h, st_bar) for h in hdr]); i_h = len(rows) - 1
    styles += [("BACKGROUND", (0, i_h), (-1, i_h), AZUL), ("BOX", (0, i_h), (-1, i_h), 0.6, NEGRO)]
    first = len(rows)
    for c in spec["capitulos"]:
        rows.append([Paragraph(c["num"], st_tb), Paragraph(c["nombre"], st_tb), "", "", "", "", Paragraph(rd(c["subtotal"]), ParagraphStyle("sb", fontName="Helvetica-Bold", fontSize=6.6, alignment=TA_CENTER))])
        i = len(rows) - 1; styles += [("BACKGROUND", (0, i), (-1, i), GRIS)]
        for p in c["partidas"]:
            rows.append([Paragraph(p["cod"], ParagraphStyle("c", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)), Paragraph(p["desc"], st_t),
                         Paragraph(fmt(p["cant"]), ParagraphStyle("n", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                         Paragraph(p["ud"], ParagraphStyle("u", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                         Paragraph(rd(p["precio"]), ParagraphStyle("pa", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                         Paragraph(rd(p["valor"]), ParagraphStyle("va", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)), ""])
    last = len(rows) - 1
    styles += [("GRID", (0, first), (-1, last), 0.4, NEGRO), ("VALIGN", (0, first), (-1, last), "MIDDLE"),
               ("TOPPADDING", (0, first), (-1, last), 1.2), ("BOTTOMPADDING", (0, first), (-1, last), 1.2)]
    def bar(texto, valor):
        rows.append([Paragraph(texto, st_bar), "", "", "", "", "", Paragraph(rd(valor), st_barr)])
        i = len(rows) - 1; styles.extend([("SPAN", (0, i), (5, i)), ("BACKGROUND", (0, i), (-1, i), AZUL), ("TOPPADDING", (0, i), (-1, i), 3), ("BOTTOMPADDING", (0, i), (-1, i), 4)])
    bar("SUB - TOTAL GASTOS DIRECTOS  --------- >", spec["directo"])
    rows.append(["", "", "", "", "", "", ""])
    rows.append([Paragraph("IX" if len(spec["capitulos"]) < 9 else "X", st_tb), Paragraph("GASTOS INDIRECTOS", st_tb), "", "", "", "", ""])
    i = len(rows) - 1; styles += [("BACKGROUND", (0, i), (-1, i), GRIS), ("GRID", (0, i), (-1, i), 0.4, NEGRO)]
    for cod, nom, pct, val in spec["indirectos_calc"]:
        rows.append([Paragraph(cod, ParagraphStyle("c2", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)), Paragraph(nom, st_t),
                     Paragraph("%.2f%%" % pct, ParagraphStyle("n2", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                     Paragraph("%", ParagraphStyle("u2", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                     Paragraph(fmt(spec["directo"]), ParagraphStyle("pa2", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)),
                     Paragraph(rd(val), ParagraphStyle("va2", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)), ""])
        j = len(rows) - 1; styles += [("GRID", (0, j), (-1, j), 0.4, NEGRO)]
    rows.append(["", "", "", "", "", "", ""])
    bar("SUB - TOTAL GASTOS INDIRECTOS  --------- >", spec["indirecto"])
    rows.append(["", "", "", "", "", "", ""])
    bar("TOTAL GENERAL DEL PRESUPUESTO  --------- >", spec["total"])
    n_u = spec.get("unidades", 1)
    if n_u > 1:
        bar("TOTAL GENERAL %d VIVIENDAS IGUALES (x %d)  --------- >" % (n_u, n_u), round(spec["total"] * n_u, 2))
    blank = [i for i, r_ in enumerate(rows) if all(x == "" for x in r_)]
    t = Table(rows, colWidths=cw, repeatRows=0, rowHeights=[6 if i in blank else None for i in range(len(rows))])
    t.setStyle(TableStyle(styles + [("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("BOX", (0, 0), (-1, -1), 0.8, NEGRO)]))
    story = [t]
    if not spec.get("mostrar_memoria", True):
        doc.build(story); return
    story.append(PageBreak())
    # ---- memoria de cantidades
    story.append(Paragraph("MEMORIA DE CANTIDADES Y CRITERIOS DE MEDICIÓN", ParagraphStyle("mt", fontName="Helvetica-Bold", fontSize=11, textColor=AZUL, spaceAfter=4)))
    story.append(Paragraph("Proyecto: <b>%s</b> · %s · %s, %s · Fecha %s" % (enc.get("proyecto", ""), enc["sector"], enc["municipio"], enc["provincia"], enc["fecha"]), st_p))
    rs = spec.get("resumen", {})
    if rs:
        story.append(Paragraph("Resumen", st_p2))
        story.append(Paragraph("Solar %s m² · huella N1 %s m² · losa N2 %s m² · área construida techada %s m² · losas de techo %s m² · pavimentos exteriores %s m² · %s columnas / %s zapatas (prediseño)." %
                               (fmt(rs["area_solar"]), fmt(rs["huella"]), fmt(rs["losa_n2"]), fmt(rs["area_construida"]), fmt(rs["techo"]), fmt(rs["pav_ext"]), rs["columnas"], rs["zapatas"]), st_p))
    story.append(Paragraph("Magnitudes medidas en el modelo", st_p2))
    mrows = [[Paragraph("<b>Magnitud</b>", st_t), Paragraph("<b>Valor</b>", st_t), Paragraph("<b>Criterio / origen</b>", st_t)]]
    for k, m in spec["medidas"].items():
        mrows.append([Paragraph(k.replace("_", " "), st_t), Paragraph(fmt(m["valor"]), ParagraphStyle("mv", fontName="Helvetica", fontSize=6.6, alignment=TA_CENTER)), Paragraph(m["nota"], st_t)])
    mt = Table(mrows, colWidths=[0.2 * W, 0.1 * W, 0.7 * W], repeatRows=1)
    mt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), GRIS), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    story.append(mt)
    if spec.get("fuentes") and spec.get("mostrar_fuentes", True):
        story.append(Paragraph("Fuentes de precios", st_p2))
        for f in spec["fuentes"]: story.append(Paragraph("• " + f, st_p))
    if spec.get("mostrar_ajuste", True) and spec.get("objetivo_directo"):
      story.append(Paragraph("Ajuste de precios", st_p2))
      story.append(Paragraph("Costo directo con precios unitarios de referencia 2026: <b>%s</b>. Factor aplicado a todos los unitarios para cerrar el subtotal de gastos directos en <b>%s</b>: <b>%.4f</b> (%+.1f %%)." %
                           (rd(spec["total_referencia"]), rd(spec["directo"]), spec["factor"], (spec["factor"] - 1) * 100), st_p))
    if spec.get("mostrar_notas", True):
        story.append(Paragraph("Notas y exclusiones", st_p2))
        for n in spec["notas"]: story.append(Paragraph("• " + n, st_p))
    doc.build(story)

def xlsx(spec, out):
    """Mismo presupuesto en Excel con formulas vivas (VALOR = CANT x P.A., subtotales, indirectos y totales)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    enc = spec["encabezado"]; wb = Workbook(); ws = wb.active; ws.title = "Presupuesto"
    azul = PatternFill("solid", fgColor="2E5C8A"); gris = PatternFill("solid", fgColor="D9D9D9")
    blanco = Font(name="Arial", bold=True, color="FFFFFF", size=10); neg = Font(name="Arial", bold=True, size=9); nor = Font(name="Arial", size=9)
    thin = Side(style="thin", color="000000"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
    cen = Alignment(horizontal="center", vertical="center", wrap_text=True); izq = Alignment(horizontal="left", vertical="center", wrap_text=True)
    money = '"RD$ "#,##0.00'; num = '#,##0.00'
    for col, w in zip("ABCDEFG", (7, 58, 11, 7, 16, 18, 18)): ws.column_dimensions[col].width = w
    r = 1
    for lab, val in (("PROYECTO:", enc.get("proyecto", "")), ("PROVINCIA:", enc["provincia"]), ("MUNICIPIO:", enc["municipio"]), ("SECTOR:", enc["sector"])):
        ws.cell(r, 1, lab + " " + val).font = neg; r += 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
    c = ws.cell(r, 1, enc["titulo"]); c.font = Font(name="Arial", bold=True, color="FFFFFF", size=13); c.fill = azul; c.alignment = cen
    ws.row_dimensions[r].height = 22; r += 1
    ws.cell(r, 6, "FECHA:").font = neg; ws.cell(r, 6).alignment = Alignment(horizontal="right"); ws.cell(r, 7, enc["fecha"]).font = neg; ws.cell(r, 7).alignment = cen; r += 1
    for i, h in enumerate(["ÍTEM", "DESCRIPCIÓN", "CANT.", "UND.", "P.A.", "VALOR", "SUB-TOTAL"], 1):
        c = ws.cell(r, i, h); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    r += 1
    sub_cells = []
    for cap in spec["capitulos"]:
        rc = r
        ws.cell(r, 1, cap["num"]); ws.cell(r, 2, cap["nombre"])
        for i in range(1, 8): ws.cell(r, i).fill = gris; ws.cell(r, i).border = box; ws.cell(r, i).font = neg
        ws.cell(r, 1).alignment = cen; r += 1
        r0 = r
        for p in cap["partidas"]:
            ws.cell(r, 1, p["cod"]).alignment = cen; ws.cell(r, 2, p["desc"]).alignment = izq
            ws.cell(r, 3, p["cant"]).number_format = num; ws.cell(r, 3).alignment = cen
            ws.cell(r, 4, p["ud"]).alignment = cen
            ws.cell(r, 5, p["precio"]).number_format = money; ws.cell(r, 5).alignment = cen
            ws.cell(r, 6, "=C%d*E%d" % (r, r)).number_format = money; ws.cell(r, 6).alignment = cen
            for i in range(1, 8): ws.cell(r, i).border = box; ws.cell(r, i).font = nor
            r += 1
        c = ws.cell(rc, 7, "=SUM(F%d:F%d)" % (r0, r - 1)); c.number_format = money; c.font = neg; c.alignment = cen; sub_cells.append("G%d" % rc)
    def bar(texto, formula):
        nonlocal r
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        c = ws.cell(r, 1, texto); c.font = blanco; c.fill = azul; c.alignment = cen
        c2 = ws.cell(r, 7, formula); c2.font = blanco; c2.fill = azul; c2.alignment = cen; c2.number_format = money
        ws.row_dimensions[r].height = 18; ref = "G%d" % r; r += 1; return ref
    r += 1
    directo = bar("SUB - TOTAL GASTOS DIRECTOS  --------- >", "=" + "+".join(sub_cells))
    r += 1
    ws.cell(r, 1, "X" if len(spec["capitulos"]) >= 9 else "IX"); ws.cell(r, 2, "GASTOS INDIRECTOS")
    for i in range(1, 8): ws.cell(r, i).fill = gris; ws.cell(r, i).border = box; ws.cell(r, i).font = neg
    r += 1; ind_cells = []
    for cod, nom, pct, val in spec["indirectos_calc"]:
        ws.cell(r, 1, cod).alignment = cen; ws.cell(r, 2, nom).alignment = izq
        ws.cell(r, 3, pct / 100.0).number_format = "0.00%"; ws.cell(r, 3).alignment = cen; ws.cell(r, 4, "%").alignment = cen
        ws.cell(r, 5, "=" + directo).number_format = num; ws.cell(r, 5).alignment = cen
        ws.cell(r, 6, "=E%d*C%d" % (r, r)).number_format = money; ws.cell(r, 6).alignment = cen
        for i in range(1, 8): ws.cell(r, i).border = box; ws.cell(r, i).font = nor
        ind_cells.append("F%d" % r); r += 1
    r += 1
    indirecto = bar("SUB - TOTAL GASTOS INDIRECTOS  --------- >", "=" + "+".join(ind_cells))
    r += 1
    total = bar("TOTAL GENERAL DEL PRESUPUESTO  --------- >", "=%s+%s" % (directo, indirecto))
    n_u = spec.get("unidades", 1)
    if n_u > 1: bar("TOTAL GENERAL %d VIVIENDAS IGUALES (x %d)  --------- >" % (n_u, n_u), "=%s*%d" % (total, n_u))
    ws.freeze_panes = "A%d" % (ws.max_row + 1 if False else 9)
    ws.page_setup.orientation = "portrait"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "8:8"
    wb.save(out)

def main():
    slug, outdir = sys.argv[1], sys.argv[2]
    con_ajuste = "--sin-ajuste" not in sys.argv
    spec = json.load(io.open(os.path.join(HERE, "built", "presupuesto_spec_%s.json" % slug), encoding="utf-8"))
    spec = ajustar(spec, con_ajuste)
    if not os.path.isdir(outdir): os.makedirs(outdir)
    out = os.path.join(outdir, "Presupuesto_%s.pdf" % slug)
    pdf(spec, out)
    xout = os.path.join(outdir, "Presupuesto_%s.xlsx" % slug); xlsx(spec, xout); print("XLSX ->", xout)
    res = {"slug": slug, "unidades": spec.get("unidades", 1), "total_conjunto": round(spec["total"] * spec.get("unidades", 1), 2), "directo": spec["directo"], "indirecto": spec["indirecto"], "total": spec["total"], "factor": spec["factor"],
           "total_referencia": spec["total_referencia"], "capitulos": [(c["num"], c["nombre"], c["subtotal"]) for c in spec["capitulos"]],
           "area_construida": spec.get("resumen", {}).get("area_construida")}
    io.open(os.path.join(HERE, "built", "presupuesto_%s.json" % slug), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    print("PDF ->", out)
    print("referencia {} | factor {:.4f} | directo {} | indirectos {} | TOTAL {}".format(rd(spec["total_referencia"]), spec["factor"], rd(spec["directo"]), rd(spec["indirecto"]), rd(spec["total"])))
    for c in spec["capitulos"]: print("  %-5s %-34s %s" % (c["num"], c["nombre"], rd(c["subtotal"])))

if __name__ == "__main__": main()
