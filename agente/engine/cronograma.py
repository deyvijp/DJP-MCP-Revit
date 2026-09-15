# -*- coding: utf-8 -*-
"""Cronograma fisico-financiero a partir del presupuesto (built/presupuesto_spec_<slug>.json).

Uso: python3 cronograma.py <slug> <carpeta_salida> <inicio dd/mm/aaaa> <meses>

- Los precios salen de presupuesto_pdf.ajustar(), asi que el total coincide con el PDF del presupuesto
  (con o sin objetivo).
- PLAN da la duracion de cada partida en semanas sobre un plazo base de 17 semanas (4 meses) y se escala
  al plazo pedido. El costo de cada partida se reparte por igual entre los dias de su duracion; los
  indirectos, por igual en todo el plazo.
- Salida: Cronograma_<slug>.pdf (Gantt semanal + flujo mensual) y Cronograma_<slug>.xlsx (formulas vivas).
"""
import sys, os, io, json, datetime, calendar, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from presupuesto_pdf import ajustar, fmt, rd, AZUL, GRIS
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak

BASE = 17
# cod: (semana inicio, semana fin) sobre el plazo base
PLAN = {
    "1.01": (1, 1), "1.02": (1, 1), "1.03": (1, 1), "1.04": (1, 2), "1.05": (1, 1), "1.06": (1, 1), "1.07": (1, 2),
    "2.01": (2, 2), "2.02": (2, 3), "2.03": (3, 4), "2.04": (4, 4), "2.05": (2, 4),
    "3.01": (2, 3), "3.02": (2, 2), "3.03": (3, 4), "3.04": (5, 5), "3.05": (3, 3),
    "4.01": (4, 9), "4.02": (6, 11), "4.03": (6, 7), "4.04": (10, 11), "4.05": (7, 8), "4.06": (4, 11), "4.07": (5, 11),
    "5.01": (4, 10), "5.02": (5, 10), "5.03": (9, 14), "5.04": (11, 14), "5.05": (10, 14), "5.06": (12, 15), "5.07": (11, 12),
    "6.01": (13, 16), "6.02": (14, 16), "6.03": (13, 15), "6.04": (15, 15), "6.05": (12, 13), "6.06": (15, 17), "6.07": (16, 16),
    "6.08": (15, 16), "6.09": (15, 16), "6.10": (14, 15), "6.11": (15, 16), "6.12": (15, 16), "6.13": (16, 16), "6.14": (16, 16),
    "6.15": (16, 17), "6.16": (16, 17), "6.17": (16, 17), "6.18": (16, 17), "6.19": (15, 16), "6.20": (17, 17),
    "7.01": (4, 11), "7.02": (13, 15), "7.03": (14, 14), "7.04": (16, 17), "7.05": (16, 17),
    "8.01": (5, 12), "8.02": (3, 5), "8.03": (16, 17), "8.04": (17, 17), "8.05": (4, 7), "8.06": (12, 13),
    "9.01": (6, 6), "9.02": (7, 8), "9.03": (7, 7), "9.04": (13, 14), "9.05": (15, 15), "9.06": (16, 16),
}
HITOS = [(1, u"Inicio de obra y replanteo"), (5, u"Vaciado de la losa de piso"), (7, u"Vaciado de la losa de entrepiso"),
         (11, u"Vaciado de la losa de techo"), (None, u"Entrega de la obra")]
MESES = [u"ENE", u"FEB", u"MAR", u"ABR", u"MAY", u"JUN", u"JUL", u"AGO", u"SEP", u"OCT", u"NOV", u"DIC"]

def add_months(d, n):
    y = d.year + (d.month - 1 + n) // 12; m = (d.month - 1 + n) % 12 + 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))

def dmy(d): return d.strftime("%d/%m/%Y")

def repartir(valor, dias, periodos):
    """Reparte 'valor' uniforme entre la lista de dias y lo suma por periodo [(ini, fin)]; cuadra al centavo."""
    por_dia = valor / float(len(dias))
    out = [0.0] * len(periodos)
    for d in dias:
        for i, (a, b) in enumerate(periodos):
            if a <= d <= b: out[i] += por_dia; break
    out = [round(x, 2) for x in out]
    nz = [i for i, x in enumerate(out) if x] or [len(out) - 1]
    out[nz[-1]] = round(out[nz[-1]] + round(valor - sum(out), 2), 2)
    return out

def calcular(spec, inicio, meses):
    fin = add_months(inicio, meses) - datetime.timedelta(days=1)
    dias_tot = (fin - inicio).days + 1
    nsem = max(1, int(round(dias_tot / 7.0)))
    semanas = [(inicio + datetime.timedelta(days=7 * i), inicio + datetime.timedelta(days=7 * i + 6)) for i in range(nsem)]
    semanas[-1] = (semanas[-1][0], fin)
    periodos_mes = [(add_months(inicio, i), add_months(inicio, i + 1) - datetime.timedelta(days=1)) for i in range(meses)]
    k = nsem / float(BASE)
    def rango(s, e):
        a = int(round((s - 1) * k)) + 1; b = max(a, int(round(e * k)))
        return min(a, nsem), min(b, nsem)
    filas = []
    for c in spec["capitulos"]:
        items = []
        for p in c["partidas"]:
            s, e = PLAN.get(p["cod"], (1, BASE))
            a, b = rango(s, e)
            d0, d1 = semanas[a - 1][0], semanas[b - 1][1]
            dias = [d0 + datetime.timedelta(days=i) for i in range((d1 - d0).days + 1)]
            items.append(dict(cod=p["cod"], desc=p["desc"], valor=p["valor"], a=a, b=b, ini=d0, fin=d1,
                              sem=repartir(p["valor"], dias, semanas), mes=repartir(p["valor"], dias, periodos_mes)))
        filas.append(dict(num=c["num"], nombre=c["nombre"], subtotal=c["subtotal"], items=items,
                          a=min(i["a"] for i in items), b=max(i["b"] for i in items),
                          sem=[round(sum(i["sem"][w] for i in items), 2) for w in range(nsem)],
                          mes=[round(sum(i["mes"][m] for i in items), 2) for m in range(meses)]))
    todos = [inicio + datetime.timedelta(days=i) for i in range(dias_tot)]
    ind = dict(valor=spec["indirecto"], sem=repartir(spec["indirecto"], todos, semanas), mes=repartir(spec["indirecto"], todos, periodos_mes))
    tot_sem = [round(sum(f["sem"][w] for f in filas) + ind["sem"][w], 2) for w in range(nsem)]
    tot_mes = [round(sum(f["mes"][m] for f in filas) + ind["mes"][m], 2) for m in range(meses)]
    hitos = []
    for w, txt in HITOS:
        if w is None: hitos.append((dmy(fin), u"S%d" % nsem, txt))
        else:
            a, _ = rango(w, w); hitos.append((dmy(semanas[a - 1][0]), u"S%d" % a, txt))
    return dict(inicio=inicio, fin=fin, nsem=nsem, semanas=semanas, periodos_mes=periodos_mes, filas=filas, ind=ind,
                tot_sem=tot_sem, tot_mes=tot_mes, hitos=hitos, meses=meses)

# ------------------------------------------------------------------ PDF
def pdf(spec, C, out):
    enc = spec["encabezado"]
    doc = SimpleDocTemplate(out, pagesize=landscape(letter), leftMargin=10 * mm, rightMargin=10 * mm, topMargin=9 * mm, bottomMargin=9 * mm,
                            title=u"CRONOGRAMA FÍSICO-FINANCIERO", author="RevitMCP")
    W = landscape(letter)[0] - 20 * mm
    nsem = C["nsem"]
    def ps(n, sz=5.6, b=False, al=TA_CENTER, col=colors.black):
        return ParagraphStyle(n, fontName="Helvetica-Bold" if b else "Helvetica", fontSize=sz, leading=sz + 1.2, alignment=al, textColor=col)
    st_t, st_tb, st_c = ps("t", al=0), ps("tb", b=True, al=0), ps("c")
    st_w = ps("w", 5.6, True, col=colors.white)
    fixed = [0.035 * W, 0.235 * W, 0.08 * W, 0.075 * W]
    gw = (W - sum(fixed)) / nsem
    cw = fixed + [gw] * nsem
    ncol = len(cw); G0 = len(fixed)
    rows, sty = [], []
    rows.append([Paragraph(u"<b>PROYECTO:</b> %s<br/><b>PROVINCIA:</b> <u>%s</u><br/><b>MUNICIPIO:</b> %s<br/><b>SECTOR:</b> %s" %
                           (enc.get("proyecto", ""), enc["provincia"], enc["municipio"], enc["sector"]), ps("h", 7.2, al=0))] + [""] * (ncol - 1))
    sty += [("SPAN", (0, 0), (-1, 0))]
    rows.append([Paragraph(u"CRONOGRAMA FÍSICO-FINANCIERO · %s" % enc["titulo"], ps("ti", 10, True, col=colors.white))] + [""] * (ncol - 1))
    sty += [("SPAN", (0, 1), (-1, 1)), ("BACKGROUND", (0, 1), (-1, 1), AZUL), ("TOPPADDING", (0, 1), (-1, 1), 3), ("BOTTOMPADDING", (0, 1), (-1, 1), 4)]
    rows.append([Paragraph(u"<b>INICIO:</b> %s &nbsp;&nbsp; <b>TERMINACIÓN:</b> %s &nbsp;&nbsp; <b>PLAZO:</b> %d MESES (%d SEMANAS) &nbsp;&nbsp; <b>MONTO:</b> %s &nbsp;&nbsp; <b>FECHA:</b> %s" %
                           (dmy(C["inicio"]), dmy(C["fin"]), C["meses"], nsem, rd(spec["total"]), enc["fecha"]), ps("i", 6.8, al=0))] + [""] * (ncol - 1))
    sty += [("SPAN", (0, 2), (-1, 2))]
    # cabecera de meses
    mrow = ["", "", "", ""]; spans = []; prev = None; start = None
    for w, (a, _) in enumerate(C["semanas"]):
        lab = u"%s %s" % (MESES[a.month - 1], str(a.year)[2:])
        if lab != prev:
            if prev is not None: spans.append((start, w - 1, prev))
            prev, start = lab, w
    spans.append((start, nsem - 1, prev))
    for w in range(nsem): mrow.append("")
    for s, e, lab in spans: mrow[G0 + s] = Paragraph(lab, st_w)
    rows.append(mrow); ih = len(rows) - 1
    for s, e, lab in spans: sty.append(("SPAN", (G0 + s, ih), (G0 + e, ih)))
    rows.append([Paragraph(h, st_w) for h in (u"ÍTEM", u"DESCRIPCIÓN", u"VALOR RD$", u"SEMANAS")] +
                [Paragraph(u"S%d<br/>%s" % (w + 1, a.strftime("%d/%m")), ps("s", 4.8, True, col=colors.white)) for w, (a, _) in enumerate(C["semanas"])])
    sty += [("SPAN", (0, ih), (0, ih + 1)), ("SPAN", (1, ih), (1, ih + 1)), ("SPAN", (2, ih), (2, ih + 1)), ("SPAN", (3, ih), (3, ih + 1)),
            ("BACKGROUND", (0, ih), (-1, ih + 1), AZUL), ("VALIGN", (0, ih), (-1, ih + 1), "MIDDLE")]
    rows[ih][0] = rows[ih + 1][0]; rows[ih][1] = rows[ih + 1][1]; rows[ih][2] = rows[ih + 1][2]; rows[ih][3] = rows[ih + 1][3]
    first = len(rows)
    BARRA, BARRA_CAP = colors.HexColor("#4F81BD"), colors.HexColor("#595959")
    for f in C["filas"]:
        rows.append([Paragraph(f["num"], st_tb), Paragraph(f["nombre"], st_tb), Paragraph(fmt(f["subtotal"]), ps("v", b=True)),
                     Paragraph(u"S%d–S%d" % (f["a"], f["b"]), ps("r", b=True))] + [""] * nsem)
        i = len(rows) - 1; sty += [("BACKGROUND", (0, i), (G0 - 1, i), GRIS), ("BACKGROUND", (G0 + f["a"] - 1, i), (G0 + f["b"] - 1, i), BARRA_CAP)]
        for it in f["items"]:
            rows.append([Paragraph(it["cod"], st_c), Paragraph(it["desc"], st_t), Paragraph(fmt(it["valor"]), st_c),
                         Paragraph(u"S%d–S%d" % (it["a"], it["b"]) if it["b"] > it["a"] else u"S%d" % it["a"], st_c)] + [""] * nsem)
            i = len(rows) - 1; sty.append(("BACKGROUND", (G0 + it["a"] - 1, i), (G0 + it["b"] - 1, i), BARRA))
    rows.append([Paragraph(u"X", st_tb), Paragraph(u"GASTOS INDIRECTOS (repartidos en todo el plazo)", st_tb), Paragraph(fmt(C["ind"]["valor"]), ps("v2", b=True)),
                 Paragraph(u"S1–S%d" % nsem, ps("r2", b=True))] + [""] * nsem)
    i = len(rows) - 1; sty += [("BACKGROUND", (0, i), (G0 - 1, i), GRIS), ("BACKGROUND", (G0, i), (-1, i), colors.HexColor("#A6A6A6"))]
    last = len(rows) - 1
    sty += [("GRID", (0, first), (-1, last), 0.3, colors.HexColor("#7F7F7F")), ("VALIGN", (0, first), (-1, last), "MIDDLE"),
            ("TOPPADDING", (0, first), (-1, last), 0.6), ("BOTTOMPADDING", (0, first), (-1, last), 0.6)]
    acum = 0.0; ac = []
    for v in C["tot_sem"]: acum += v; ac.append(acum)
    rows.append([Paragraph(u"INVERSIÓN SEMANAL (RD$ miles)", st_w), "", Paragraph(fmt(spec["total"]), st_w), ""] +
                [Paragraph(u"%.0f" % (v / 1000.0), ps("iv", 4.8, True, col=colors.white)) for v in C["tot_sem"]])
    i = len(rows) - 1; sty += [("SPAN", (0, i), (1, i)), ("BACKGROUND", (0, i), (-1, i), AZUL)]
    rows.append([Paragraph(u"AVANCE FINANCIERO ACUMULADO", st_w), "", "", ""] +
                [Paragraph(u"%.0f%%" % (100.0 * a / spec["total"]), ps("pc", 4.8, True, col=colors.white)) for a in ac])
    i = len(rows) - 1; sty += [("SPAN", (0, i), (1, i)), ("BACKGROUND", (0, i), (-1, i), AZUL), ("GRID", (0, i - 1), (-1, i), 0.3, colors.white)]
    t = Table(rows, colWidths=cw, repeatRows=5)
    t.setStyle(TableStyle(sty + [("LEFTPADDING", (0, 0), (-1, -1), 1.5), ("RIGHTPADDING", (0, 0), (-1, -1), 1.5), ("BOX", (0, 0), (-1, -1), 0.8, colors.black)]))
    story = [t, PageBreak()]
    # ---- flujo mensual
    story.append(Paragraph(u"FLUJO DE INVERSIÓN MENSUAL", ps("ft", 11, True, al=0, col=AZUL)))
    story.append(Spacer(1, 3 * mm))
    st_n = ps("n", 7.2); st_nb = ps("nb", 7.2, True); st_nw = ps("nw", 7.2, True, col=colors.white)
    fr = [[Paragraph(h, st_nw) for h in (u"MES", u"PERÍODO", u"GASTOS DIRECTOS", u"GASTOS INDIRECTOS", u"TOTAL DEL MES", u"ACUMULADO", u"% DEL MES", u"% ACUMULADO")]]
    acum = 0.0
    for m, (a, b) in enumerate(C["periodos_mes"]):
        d = round(sum(f["mes"][m] for f in C["filas"]), 2); ii = C["ind"]["mes"][m]; tm = C["tot_mes"][m]; acum += tm
        fr.append([Paragraph(u"MES %d" % (m + 1), st_nb), Paragraph(u"%s – %s" % (dmy(a), dmy(b)), st_n), Paragraph(rd(d), st_n), Paragraph(rd(ii), st_n),
                   Paragraph(rd(tm), st_nb), Paragraph(rd(acum), st_n), Paragraph(u"%.1f%%" % (100 * tm / spec["total"]), st_n), Paragraph(u"%.1f%%" % (100 * acum / spec["total"]), st_nb)])
    fr.append([Paragraph(u"TOTAL", st_nw), "", Paragraph(rd(spec["directo"]), st_nw), Paragraph(rd(spec["indirecto"]), st_nw), Paragraph(rd(spec["total"]), st_nw), "", Paragraph(u"100.0%", st_nw), ""])
    ft = Table(fr, colWidths=[0.08 * W, 0.2 * W, 0.13 * W, 0.13 * W, 0.13 * W, 0.13 * W, 0.09 * W, 0.11 * W])
    ft.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZUL), ("BACKGROUND", (0, -1), (-1, -1), AZUL), ("SPAN", (0, -1), (1, -1)),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [ft, Spacer(1, 6 * mm), Paragraph(u"INVERSIÓN POR CAPÍTULO Y MES (gastos directos)", ps("ft2", 9.5, True, al=0, col=AZUL)), Spacer(1, 2 * mm)]
    cr = [[Paragraph(u"CAPÍTULO", st_nw), ""] + [Paragraph(u"MES %d" % (m + 1), st_nw) for m in range(C["meses"])] + [Paragraph(u"TOTAL", st_nw)]]
    for f in C["filas"]:
        cr.append([Paragraph(f["num"], st_nb), Paragraph(f["nombre"], ps("cn", 7.2, al=0))] + [Paragraph(rd(v) if v else u"—", st_n) for v in f["mes"]] + [Paragraph(rd(f["subtotal"]), st_nb)])
    cr.append([Paragraph(u"X", st_nb), Paragraph(u"GASTOS INDIRECTOS", ps("cn2", 7.2, al=0))] + [Paragraph(rd(v), st_n) for v in C["ind"]["mes"]] + [Paragraph(rd(spec["indirecto"]), st_nb)])
    cr.append([Paragraph(u"TOTAL", st_nw), ""] + [Paragraph(rd(v), st_nw) for v in C["tot_mes"]] + [Paragraph(rd(spec["total"]), st_nw)])
    rest = (W - 0.05 * W - 0.27 * W) / (C["meses"] + 1)
    ct = Table(cr, colWidths=[0.05 * W, 0.27 * W] + [rest] * (C["meses"] + 1))
    ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZUL), ("BACKGROUND", (0, -1), (-1, -1), AZUL), ("SPAN", (0, 0), (1, 0)), ("SPAN", (0, -1), (1, -1)),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [ct, Spacer(1, 6 * mm), Paragraph(u"HITOS", ps("ft3", 9.5, True, al=0, col=AZUL)), Spacer(1, 2 * mm)]
    hr = [[Paragraph(u"FECHA", st_nw), Paragraph(u"SEMANA", st_nw), Paragraph(u"HITO", st_nw)]] + [[Paragraph(f_, st_n), Paragraph(s_, st_n), Paragraph(t_, ps("ht", 7.2, al=0))] for f_, s_, t_ in C["hitos"]]
    ht = Table(hr, colWidths=[0.12 * W, 0.08 * W, 0.4 * W], hAlign="LEFT")
    ht.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZUL), ("GRID", (0, 0), (-1, -1), 0.4, colors.black), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [ht, Spacer(1, 4 * mm),
              Paragraph(u"Semanas calendario de 7 días a partir de la fecha de inicio. El costo de cada partida se reparte por igual dentro de su duración "
                        u"y los gastos indirectos, por igual en todo el plazo. Montos del presupuesto de la misma fecha.", ps("nt", 7, al=0))]
    doc.build(story)

# ------------------------------------------------------------------ Excel
def xlsx(spec, C, out):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter as L
    enc = spec["encabezado"]; wb = Workbook(); ws = wb.active; ws.title = "Cronograma"
    azul = PatternFill("solid", fgColor="2E5C8A"); gris = PatternFill("solid", fgColor="D9D9D9")
    barra = PatternFill("solid", fgColor="9DC3E6"); barra_cap = PatternFill("solid", fgColor="BFBFBF")
    blanco = Font(name="Arial", bold=True, color="FFFFFF", size=9); neg = Font(name="Arial", bold=True, size=8); nor = Font(name="Arial", size=8)
    thin = Side(style="thin", color="7F7F7F"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
    cen = Alignment(horizontal="center", vertical="center", wrap_text=True); izq = Alignment(horizontal="left", vertical="center", wrap_text=True)
    money = '"RD$ "#,##0.00'; num0 = '#,##0'
    nsem = C["nsem"]; G0 = 6; GL = G0 + nsem - 1; TC = GL + 1
    for col, w in zip("ABCDE", (6, 46, 15, 11, 11)): ws.column_dimensions[col].width = w
    for c in range(G0, GL + 1): ws.column_dimensions[L(c)].width = 9.5
    ws.column_dimensions[L(TC)].width = 15
    r = 1
    for lab, val in ((u"PROYECTO:", enc.get("proyecto", "")), (u"PROVINCIA:", enc["provincia"]), (u"MUNICIPIO:", enc["municipio"]), (u"SECTOR:", enc["sector"])):
        ws.cell(r, 1, lab + " " + val).font = neg; r += 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=TC)
    c = ws.cell(r, 1, u"CRONOGRAMA FÍSICO-FINANCIERO · " + enc["titulo"]); c.font = Font(name="Arial", bold=True, color="FFFFFF", size=12); c.fill = azul; c.alignment = cen
    ws.row_dimensions[r].height = 20; r += 1
    ws.cell(r, 1, u"INICIO: %s    TERMINACIÓN: %s    PLAZO: %d MESES (%d SEMANAS)    FECHA: %s" % (dmy(C["inicio"]), dmy(C["fin"]), C["meses"], nsem, enc["fecha"])).font = neg; r += 1
    hdr = r
    for i, h in enumerate([u"ÍTEM", u"DESCRIPCIÓN", u"VALOR", u"INICIO", u"FIN"], 1):
        c = ws.cell(r, i, h); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    for w, (a, b) in enumerate(C["semanas"]):
        c = ws.cell(r, G0 + w, u"S%d\n%s" % (w + 1, a.strftime("%d/%m/%y"))); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    c = ws.cell(r, TC, u"CONTROL (Σ semanas)"); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    ws.row_dimensions[r].height = 26; r += 1
    datos = []
    for f in C["filas"]:
        rc = r; r += 1; r0 = r
        for it in f["items"]:
            ws.cell(r, 1, it["cod"]).alignment = cen; ws.cell(r, 2, it["desc"]).alignment = izq
            ws.cell(r, 3, it["valor"]).number_format = money
            ws.cell(r, 4, it["ini"]).number_format = "dd/mm/yy"; ws.cell(r, 5, it["fin"]).number_format = "dd/mm/yy"
            for w in range(nsem):
                c = ws.cell(r, G0 + w)
                if it["sem"][w]: c.value = it["sem"][w]; c.fill = barra; c.number_format = num0
            ws.cell(r, TC, "=SUM(%s%d:%s%d)" % (L(G0), r, L(GL), r)).number_format = money
            for i in range(1, TC + 1): ws.cell(r, i).border = box; ws.cell(r, i).font = nor
            ws.cell(r, 4).alignment = cen; ws.cell(r, 5).alignment = cen
            datos.append(r); r += 1
        ws.cell(rc, 1, f["num"]).alignment = cen; ws.cell(rc, 2, f["nombre"])
        ws.cell(rc, 3, "=SUM(C%d:C%d)" % (r0, r - 1)).number_format = money
        for w in range(nsem):
            c = ws.cell(rc, G0 + w, "=SUM(%s%d:%s%d)" % (L(G0 + w), r0, L(G0 + w), r - 1)); c.number_format = num0
            if f["a"] - 1 <= w <= f["b"] - 1: c.fill = barra_cap
        ws.cell(rc, TC, "=SUM(%s%d:%s%d)" % (L(G0), rc, L(GL), rc)).number_format = money
        for i in range(1, TC + 1):
            ws.cell(rc, i).border = box; ws.cell(rc, i).font = neg
            if i < G0: ws.cell(rc, i).fill = gris
    ri = r
    ws.cell(r, 1, u"X").alignment = cen; ws.cell(r, 2, u"GASTOS INDIRECTOS (repartidos en todo el plazo)")
    ws.cell(r, 3, C["ind"]["valor"]).number_format = money
    for w in range(nsem):
        c = ws.cell(r, G0 + w, C["ind"]["sem"][w]); c.number_format = num0; c.fill = barra_cap
    ws.cell(r, TC, "=SUM(%s%d:%s%d)" % (L(G0), r, L(GL), r)).number_format = money
    for i in range(1, TC + 1):
        ws.cell(r, i).border = box; ws.cell(r, i).font = neg
        if i < G0: ws.cell(r, i).fill = gris
    r += 1
    lista = ",".join("%%s%d" % x for x in datos + [ri])
    def barra_tot(texto, fn):
        global_r = r
        ws.merge_cells(start_row=global_r, start_column=1, end_row=global_r, end_column=2)
        c = ws.cell(global_r, 1, texto); c.font = blanco; c.fill = azul; c.alignment = cen
        for i in range(3, TC + 1): ws.cell(global_r, i).fill = azul; ws.cell(global_r, i).font = blanco; ws.cell(global_r, i).alignment = cen
        fn(global_r)
    rs = r
    def f_sem(rr):
        ws.cell(rr, 3, "=SUM(%s)" % ",".join("C%d" % x for x in datos + [ri])).number_format = money
        for w in range(nsem):
            col = L(G0 + w); ws.cell(rr, G0 + w, "=SUM(%s)" % (lista % tuple([col] * (len(datos) + 1)))).number_format = num0
        ws.cell(rr, TC, "=SUM(%s%d:%s%d)" % (L(G0), rr, L(GL), rr)).number_format = money
    barra_tot(u"INVERSIÓN SEMANAL", f_sem); r += 1
    ra = r
    def f_acu(rr):
        for w in range(nsem):
            col = L(G0 + w); prev = L(G0 + w - 1)
            ws.cell(rr, G0 + w, ("=%s%d" % (col, rs)) if w == 0 else ("=%s%d+%s%d" % (prev, rr, col, rs))).number_format = num0
    barra_tot(u"INVERSIÓN ACUMULADA", f_acu); r += 1
    def f_pct(rr):
        for w in range(nsem):
            col = L(G0 + w); ws.cell(rr, G0 + w, "=%s%d/$C$%d" % (col, ra, rs)).number_format = "0.0%"
    barra_tot(u"AVANCE FINANCIERO ACUMULADO", f_pct); r += 1
    ws.freeze_panes = ws.cell(hdr + 1, G0)
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "%d:%d" % (hdr, hdr)
    # ---- flujo mensual
    wm = wb.create_sheet("Flujo mensual")
    for col, w in zip("ABCDEFGH", (8, 26, 18, 18, 18, 18, 11, 13)): wm.column_dimensions[col].width = w
    wm.cell(1, 1, u"FLUJO DE INVERSIÓN MENSUAL · " + enc.get("proyecto", "")).font = Font(name="Arial", bold=True, size=12, color="2E5C8A")
    for i, h in enumerate([u"MES", u"PERÍODO", u"GASTOS DIRECTOS", u"GASTOS INDIRECTOS", u"TOTAL DEL MES", u"ACUMULADO", u"% DEL MES", u"% ACUMULADO"], 1):
        c = wm.cell(3, i, h); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    r = 4; r0 = r
    for m, (a, b) in enumerate(C["periodos_mes"]):
        wm.cell(r, 1, u"MES %d" % (m + 1)); wm.cell(r, 2, u"%s – %s" % (dmy(a), dmy(b)))
        wm.cell(r, 3, round(sum(f["mes"][m] for f in C["filas"]), 2)); wm.cell(r, 4, C["ind"]["mes"][m])
        wm.cell(r, 5, "=C%d+D%d" % (r, r)); wm.cell(r, 6, ("=E%d" % r) if m == 0 else ("=F%d+E%d" % (r - 1, r)))
        wm.cell(r, 7, "=E%d/$E$%d" % (r, r0 + C["meses"])); wm.cell(r, 8, "=F%d/$E$%d" % (r, r0 + C["meses"]))
        for i in range(1, 9):
            c = wm.cell(r, i); c.border = box; c.font = nor; c.alignment = cen
            c.number_format = money if 3 <= i <= 6 else ("0.0%" if i >= 7 else "General")
        r += 1
    wm.cell(r, 1, u"TOTAL")
    for i, colx in ((3, "C"), (4, "D"), (5, "E")): wm.cell(r, i, "=SUM(%s%d:%s%d)" % (colx, r0, colx, r - 1)).number_format = money
    wm.cell(r, 7, "=SUM(G%d:G%d)" % (r0, r - 1)).number_format = "0.0%"
    for i in range(1, 9): c = wm.cell(r, i); c.fill = azul; c.font = blanco; c.alignment = cen; c.border = box
    r += 3
    wm.cell(r, 1, u"INVERSIÓN POR CAPÍTULO Y MES (gastos directos)").font = Font(name="Arial", bold=True, size=10, color="2E5C8A"); r += 1
    hdr2 = [u"CAP.", u"CAPÍTULO"] + [u"MES %d" % (m + 1) for m in range(C["meses"])] + [u"TOTAL"]
    for i, h in enumerate(hdr2, 1): c = wm.cell(r, i, h); c.font = blanco; c.fill = azul; c.alignment = cen; c.border = box
    r += 1; rc0 = r
    for f in C["filas"] + [dict(num=u"X", nombre=u"GASTOS INDIRECTOS", mes=C["ind"]["mes"])]:
        wm.cell(r, 1, f["num"]); wm.cell(r, 2, f["nombre"])
        for m in range(C["meses"]): wm.cell(r, 3 + m, f["mes"][m]).number_format = money
        lc = L(2 + C["meses"]); wm.cell(r, 3 + C["meses"], "=SUM(C%d:%s%d)" % (r, lc, r)).number_format = money
        for i in range(1, 4 + C["meses"]): wm.cell(r, i).border = box; wm.cell(r, i).font = nor
        r += 1
    wm.cell(r, 1, u"TOTAL")
    for m in range(C["meses"] + 1):
        col = L(3 + m); wm.cell(r, 3 + m, "=SUM(%s%d:%s%d)" % (col, rc0, col, r - 1)).number_format = money
    for i in range(1, 4 + C["meses"]): c = wm.cell(r, i); c.fill = azul; c.font = blanco; c.border = box
    wb.save(out)

def main():
    slug, outdir, ini, meses = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    inicio = datetime.datetime.strptime(ini, "%d/%m/%Y").date()
    spec = json.load(io.open(os.path.join(HERE, "built", "presupuesto_spec_%s.json" % slug), encoding="utf-8"))
    spec = ajustar(spec, True)
    C = calcular(spec, inicio, meses)
    if not os.path.isdir(outdir): os.makedirs(outdir)
    out = os.path.join(outdir, "Cronograma_%s.pdf" % slug); xout = os.path.join(outdir, "Cronograma_%s.xlsx" % slug)
    for p in (out, xout):
        if os.path.exists(p): sys.exit("YA EXISTE: " + p)
    pdf(spec, C, out); xlsx(spec, C, xout)
    print("PDF ->", out); print("XLSX ->", xout)
    print("inicio %s fin %s semanas %d total %s" % (dmy(C["inicio"]), dmy(C["fin"]), C["nsem"], rd(spec["total"])))
    print("control semanas %s | meses %s" % (rd(sum(C["tot_sem"])), rd(sum(C["tot_mes"]))))
    acum = 0
    for m, v in enumerate(C["tot_mes"]): acum += v; print("  MES %d %s  acumulado %.1f%%" % (m + 1, rd(v), 100 * acum / spec["total"]))
    for h in C["hitos"]: print("  ", *h)

if __name__ == "__main__": main()
