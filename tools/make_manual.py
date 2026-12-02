import os, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "/home/claude/work/final/ProductionStudio/static/fonts/"
pdfmetrics.registerFont(TTFont("B", F + "Carlito-Regular.ttf"))
pdfmetrics.registerFont(TTFont("BB", F + "Carlito-Bold.ttf"))
pdfmetrics.registerFont(TTFont("BI", F + "Carlito-Italic.ttf"))
pdfmetrics.registerFontFamily("B", normal="B", bold="BB", italic="BI", boldItalic="BB")

RED, BLACK, GREY, SHADOW = colors.HexColor("#FF0000"), colors.black, colors.HexColor("#B8B8B8"), colors.HexColor("#4D4D4D")
S_TITLE = ParagraphStyle("t", fontName="BB", fontSize=26, leading=30, textColor=BLACK, spaceAfter=4)
S_SUB = ParagraphStyle("s", fontName="B", fontSize=12, leading=16, textColor=SHADOW, spaceAfter=14)
S_H = ParagraphStyle("h", fontName="BB", fontSize=14, leading=18, textColor=BLACK, spaceBefore=14, spaceAfter=5, keepWithNext=1)
S_H2 = ParagraphStyle("h2", fontName="BB", fontSize=11.5, leading=15, textColor=RED, spaceBefore=8, spaceAfter=3, keepWithNext=1)
S_P = ParagraphStyle("p", fontName="B", fontSize=10.5, leading=14.5, textColor=BLACK, spaceAfter=5)
S_B = ParagraphStyle("b", parent=S_P, leftIndent=14, bulletIndent=3, spaceAfter=2.5)
S_N = ParagraphStyle("n", parent=S_P, leftIndent=18, bulletIndent=0, spaceAfter=3)
S_C = ParagraphStyle("c", fontName="B", fontSize=9.5, leading=12.5, textColor=BLACK)
S_CH = ParagraphStyle("ch", fontName="BB", fontSize=9.5, leading=12.5, textColor=colors.white)
S_NOTE = ParagraphStyle("note", parent=S_P, fontName="BI", textColor=SHADOW)


def build(lang, T, out):
    state = {"title": T["title"]}

    def deco(c, d):
        c.saveState()
        c.setFillColor(RED); c.rect(0, A4[1] - 8 * mm, A4[0], 8 * mm, stroke=0, fill=1)
        c.setFillColor(SHADOW); c.setFont("B", 8.5)
        c.drawString(20 * mm, 11 * mm, "EIGER VISUALS  |  Production Studio  |  " + T["title"])
        c.drawRightString(A4[0] - 20 * mm, 11 * mm, str(d.page))
        c.restoreState()

    doc = BaseDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                          title=T["title"], author="Eiger Visuals")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 20 * mm, A4[0] - 40 * mm, A4[1] - 40 * mm, id="f")], onPage=deco)])
    W = A4[0] - 40 * mm
    st = [Spacer(1, 30 * mm), Paragraph(T["title"], S_TITLE), Paragraph(T["subtitle"], S_SUB)]
    n = 0
    for kind, *rest in T["body"]:
        if kind == "h":
            n += 1; st.append(Paragraph(f"{n}. {rest[0]}", S_H))
        elif kind == "h2":
            st.append(Paragraph(rest[0], S_H2))
        elif kind == "p":
            st.append(Paragraph(rest[0], S_P))
        elif kind == "note":
            st.append(Paragraph(rest[0], S_NOTE))
        elif kind == "b":
            for x in rest[0]:
                st.append(Paragraph(x, S_B, bulletText="•"))
        elif kind == "n":
            for i, x in enumerate(rest[0], 1):
                st.append(Paragraph(x, S_N, bulletText=f"{i}."))
        elif kind == "t":
            rows, widths = rest
            data = [[Paragraph(c, S_CH if r == 0 else S_C) for c in row] for r, row in enumerate(rows)]
            t = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("GRID", (0, 0), (-1, -1), 0.4, GREY), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F4F4")])]))
            st += [t, Spacer(1, 6)]
    doc.build(st)


from content import CONTENT  # noqa: E402

os.makedirs("/home/claude/manual/out", exist_ok=True)
for lang, T in CONTENT.items():
    build(lang, T, f"/home/claude/manual/out/Production_Studio_Manual_{lang.upper()}.pdf")
print("ok")
