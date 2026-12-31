"""Builds the production documents (.docx) with python-docx.
Header and footer are real Word header/footer parts, never body text."""
import io
import re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

TITLE, SUB, BODY, MONO = "Arial Black", "Trebuchet MS", "Arial", "Courier New"
RED, BLACK, GLACIER, WHITE, SHADOW = "FF0000", "000000", "B8B8B8", "FFFFFF", "4D4D4D"
ACCENT, DARK, PRICE = "FF0000", "111111", "2E9E5B"   # reset from Settings for every document

MONTHS = {
    "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
           "setembro", "outubro", "novembro", "dezembro"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"],
}


def fdate(iso, lang="en"):
    try:
        d = date.fromisoformat(iso)
    except Exception:
        return iso or ""
    if lang == "pt":
        return f"{d.day} de {MONTHS['pt'][d.month - 1]} de {d.year}"
    if lang == "fr":
        return f"{'1er' if d.day == 1 else d.day} {MONTHS['fr'][d.month - 1]} {d.year}"
    if lang == "es":
        return f"{d.day} de {MONTHS['es'][d.month - 1]} de {d.year}"
    return f"{d.day} {MONTHS['en'][d.month - 1]} {d.year}"


def num(x, default=0):
    try:
        return Decimal(str(x).replace("'", "").replace(" ", "").replace(",", "."))
    except Exception:
        return Decimal(default)


SYMBOLS = {"EUR": "€", "USD": "$", "GBP": "£"}


def money(x, cur="EUR", lang="en"):
    """1234.5 -> '€ 1.234,50' (pt, es), '€ 1 234,50' (fr), '€ 1,234.50' (en). Other currencies show their code."""
    v = num(x).quantize(Decimal("0.01"), ROUND_HALF_UP)
    s = f"{v:,.2f}"
    if lang in ("pt", "es"):
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    elif lang == "fr":
        s = s.replace(",", "\u202f").replace(".", ",")
    return f"{SYMBOLS.get(cur, cur)} {s}"


# ---------- low level helpers ----------
def setfont(run, name=None, size=None, bold=None, italic=None, color=None):
    name = name or BODY
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def fmt(p, align=None, before=0, after=4, line=1.0, left=None, hanging=None, keep=False):
    pf = p.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), line
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "r":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if left is not None:
        pf.left_indent = Cm(left)
    if hanging is not None:
        pf.first_line_indent = Cm(-hanging)
    if keep:
        pf.keep_with_next = True
    return p


def rich(p, text, font=None, size=10.5, color=BLACK, bold=False, italic=False):
    font = font or BODY
    """Writes text into paragraph p. **x** makes bold, \\n makes a line break."""
    lines = str(text or "").split("\n")
    for li, line in enumerate(lines):
        for i, part in enumerate(re.split(r"\*\*", line)):
            if part == "":
                continue
            r = p.add_run(part)
            setfont(r, font, size, bold or i % 2 == 1, italic, color)
        if li < len(lines) - 1:
            p.add_run().add_break()
    return p


def para(container, text="", font=None, size=10.5, color=BLACK, bold=False, italic=False, **kw):
    p = container.add_paragraph()
    rich(p, text, font, size, color, bold, italic)
    return fmt(p, **kw)


def cell_para(cell, text="", first=True, **kw):
    """Write into a cell; first=True reuses the empty paragraph Word always keeps."""
    style = {k: kw.pop(k) for k in ("align", "before", "after", "left", "hanging") if k in kw}
    p = cell.paragraphs[0] if first else cell.add_paragraph()
    rich(p, text, **kw)
    style.setdefault("after", 0)
    return fmt(p, **style)


def spacer(container, pts=4):
    p = container.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    rPr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "2")
    rPr.append(sz)
    pPr.append(rPr)
    return fmt(p, before=0, after=pts)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def cell_borders(cell, **edges):
    """edges: top/left/bottom/right = (size_eighths, hex) or None for none."""
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for edge, v in edges.items():
        e = OxmlElement(f"w:{edge}")
        if v:
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(v[0]))
            e.set(qn("w:color"), v[1])
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)


def table_grid(tbl, sz=4, color="BFBFBF", inside=True):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    names = ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if inside else [])
    for n in names:
        e = OxmlElement(f"w:{n}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def table_pad(tbl, top=60, bottom=60, left=100, right=100):
    tblPr = tbl._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for n, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{n}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def widths(tbl, cms):
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    grid = tbl._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), cms):
        gc.set(qn("w:w"), str(int(w * 567)))
    for row in tbl.rows:
        for c, w in zip(row.cells, cms):
            c.width = Cm(w)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:cantSplit")
    trPr.append(e)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    trPr.append(e)


def make_table(doc, rows, cols, cms):
    t = doc.add_table(rows=rows, cols=cols)
    widths(t, cms)
    table_pad(t)
    return t


def dropdown(cell, options, value, size=9, bold=True, color=BLACK):
    """Real Word dropdown (content control) so the shotlist keeps its choices."""
    p = cell.paragraphs[0]
    sdt = OxmlElement("w:sdt")
    pr = OxmlElement("w:sdtPr")
    dd = OxmlElement("w:dropDownList")
    for o in options:
        li = OxmlElement("w:listItem")
        li.set(qn("w:displayText"), o)
        li.set(qn("w:value"), o)
        dd.append(li)
    pr.append(dd)
    sdt.append(pr)
    content = OxmlElement("w:sdtContent")
    r = p.add_run(value or options[0])
    setfont(r, BODY, size, bold, None, color)
    content.append(r._r)
    sdt.append(content)
    p._p.append(sdt)
    fmt(p, after=0)


def add_field(p, instr, size=8, color=SHADOW):
    for kind, text in (("begin", None), (None, instr), ("end", None)):
        r = p.add_run()
        setfont(r, BODY, size, color=color)
        if kind:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = text
            r._r.append(it)


# ---------- page, header, footer ----------
# ---------------------------------------------------------------- brand kit and page styles (V4.6.0)
# Brand images are 8-bit masks (white = ink) recoloured for any brand colour. The program looks first in the user's own
# brand folder, then in the update folder, then in the built-in static/brand folder. BRAND_DIRS is set by studio.py.
import os as _os
from functools import lru_cache as _lru

BRAND_DIRS = []
INK = "000000"                       # text colour on the page: light on the dark styles
STYLES_LIGHT = ["Default", "Plain", "Brand", "Mountain", "Ridge"]
STYLES_ALL = STYLES_LIGHT + ["Slate", "Black"]
STYLE_DEFAULTS = {"PROP": "Brand", "LSA": "Brand", "RLS": "Brand", "PRPT": "Brand", "CLSHT": "Brand", "SHTLST": "Brand", "AUD": "Brand",
                  "PITCH": "Black", "STORY": "Slate"}
DARK_BG = {"Slate": "3A3A3A", "Black": "0B0B0B"}
DARK_OK = ("PITCH", "STORY")          # the documents built to be read on a dark page


def brand_file(name):
    for d in BRAND_DIRS:
        f = _os.path.join(d, name)
        if _os.path.exists(f):
            return f
    return None


@_lru(maxsize=64)
def _mask(name, mtime):
    from PIL import Image, ImageOps
    f = brand_file(name)
    if not f:
        return None
    im = Image.open(f)
    if im.mode == "L":
        return im.copy()
    im = im.convert("RGBA")
    a = im.getchannel("A")
    if a.getextrema()[0] < 250:                   # artwork on transparency: the alpha is the shape
        return a
    return ImageOps.invert(im.convert("L"))        # dark artwork on a plain background


def brand_mask(name):
    f = brand_file(name)
    return _mask(name, _os.path.getmtime(f) if f else 0)


def to_mask_png(raw, max_w=2400):
    """An uploaded pattern or mark (any PNG or JPG) as a stored mask: the shape, whatever its colour."""
    from PIL import Image, ImageOps
    im = Image.open(io.BytesIO(raw))
    im.load()
    im = im.convert("RGBA")
    a = im.getchannel("A")
    m = a if a.getextrema()[0] < 250 else ImageOps.invert(im.convert("L"))
    bb = m.point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb:
        m = m.crop(bb)
    if m.width > max_w:
        m = m.resize((max_w, round(m.height * max_w / m.width)), Image.LANCZOS)
    buf = io.BytesIO()
    m.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def tint_png(mask, hexcolor, opacity=1.0, width=None, crop_aspect=None):
    """A PNG of the mask in one colour at the given opacity. crop_aspect = width/height crops the mask from the top left."""
    from PIL import Image
    m = mask
    if crop_aspect:
        w, h = m.size
        if w / h > crop_aspect:
            m = m.crop((0, 0, round(h * crop_aspect), h))
        else:
            m = m.crop((0, 0, w, round(w / crop_aspect)))
    if width and m.width > width:
        m = m.resize((width, round(m.height * width / m.width)), Image.LANCZOS)
    hexcolor = (hexcolor or "B8B8B8").lstrip("#")
    col = tuple(int(hexcolor[i:i + 2], 16) for i in (0, 2, 4))
    im = Image.new("RGBA", m.size, col + (0,))
    im.putalpha(m.point(lambda v: int(v * max(0.0, min(1.0, opacity)))))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def flat_png(hexcolor, w=8, h=8):
    from PIL import Image
    hexcolor = hexcolor.lstrip("#")
    im = Image.new("RGB", (w, h), tuple(int(hexcolor[i:i + 2], 16) for i in (0, 2, 4)))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def style_of(s, code, d=None):
    """The page style of a document: its own choice, else the default set in Settings, else the built-in one."""
    v = (d or {}).get("doc_style") or "Default"
    if v == "Default":
        v = (s or {}).get("style_" + code) or STYLE_DEFAULTS.get(code, "Plain")
    if v not in STYLES_ALL or (v in DARK_BG and code not in DARK_OK):
        v = "Plain"
    return v


def page_art(style, s, pw, ph, accent=None):
    """The images behind the text of a page, in cm from the top left corner: [{png, x, y, w, h}], and whether the page is dark."""
    s = s or {}
    art = []
    accent = (accent or s.get("color_accent") or "FF0000").lstrip("#")
    grey = (s.get("wm_color") or GLACIER).lstrip("#")
    try:
        op = float(s.get("wm_opacity") or 7) / 100.0
    except ValueError:
        op = 0.07
    op = max(0.02, min(0.25, op))
    if style == "Mountain":
        m = brand_mask("mark.png")
        if m is not None:
            w = pw * 0.80
            h = w * m.height / m.width
            art.append({"png": tint_png(m, grey, op, width=1200), "x": (pw - w) / 2, "y": ph * 0.56 - h / 2, "w": w, "h": h})
    elif style == "Brand":                    # V4.7.9: as in the brand picture: dot grid top right, one red line down the right side, both inside the margins
        top_y, bot_y = 0.9, ph - 2.0
        dots = brand_mask("dots.png")
        if dots is not None:
            w = pw * 0.30
            h = 2.4
            art.append({"png": tint_png(dots, "4D4D4D", 0.6, width=900, crop_aspect=w / h), "x": pw - 1.55 - w, "y": top_y, "w": w, "h": h})
        art.append({"png": flat_png(accent), "x": pw - 1.3, "y": top_y, "w": 0.2, "h": bot_y - top_y})
    elif style == "Ridge":
        m = brand_mask("ridge.png")
        if m is not None:
            art.append({"png": tint_png(m, grey, op * 0.7, width=1400, crop_aspect=pw / ph), "x": 0, "y": 0, "w": pw, "h": ph})
        art.append({"png": flat_png(accent), "x": 1.05, "y": 4.0, "w": 0.07, "h": ph - 4.0 - 3.0})
    elif style in DARK_BG:
        art.append({"png": flat_png(DARK_BG[style]), "x": 0, "y": 0, "w": pw, "h": ph})
        dots = brand_mask("dots.png")
        if dots is not None:
            w = pw * 0.42
            h = w * dots.height / dots.width
            art.append({"png": tint_png(dots, "FFFFFF", 0.16, width=900), "x": pw - w - 0.8, "y": 0.8, "w": w, "h": h})
        if style == "Black":
            art.append({"png": flat_png(accent), "x": 0, "y": 0, "w": 1.5, "h": ph})
        else:
            art.append({"png": flat_png(accent), "x": 1.05, "y": 4.0, "w": 0.07, "h": ph - 4.0 - 3.0})
    return art, style in DARK_BG


_ZC = [0]


def add_floating(paragraph, png, x_cm, y_cm, w_cm, h_cm):
    """A picture anchored to the page, behind the text (a real Word floating picture, repeated by the header on every page)."""
    _ZC[0] += 1                      # later pictures sit above earlier ones (background, then pattern, then bands)
    run = paragraph.add_run()
    shape = run.add_picture(io.BytesIO(png), width=Cm(w_cm), height=Cm(h_cm))
    inline = shape._inline
    ns = {"wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}
    anchor = OxmlElement("wp:anchor")
    for k, v in (("distT", "0"), ("distB", "0"), ("distL", "0"), ("distR", "0"), ("simplePos", "0"), ("relativeHeight", str(1000 + _ZC[0])),
                 ("behindDoc", "1"), ("locked", "0"), ("layoutInCell", "1"), ("allowOverlap", "1")):
        anchor.set(k, v)
    sp = OxmlElement("wp:simplePos")
    sp.set("x", "0"); sp.set("y", "0")
    anchor.append(sp)
    for tag, val in (("wp:positionH", x_cm), ("wp:positionV", y_cm)):
        pos = OxmlElement(tag)
        pos.set("relativeFrom", "page")
        off = OxmlElement("wp:posOffset")
        off.text = str(int(val * 360000))
        pos.append(off)
        anchor.append(pos)
    ext = inline.find("wp:extent", ns)
    anchor.append(ext)
    ee = OxmlElement("wp:effectExtent")
    for k in ("l", "t", "r", "b"):
        ee.set(k, "0")
    anchor.append(ee)
    anchor.append(OxmlElement("wp:wrapNone"))
    anchor.append(inline.find("wp:docPr", ns))
    anchor.append(inline.find("wp:cNvGraphicFramePr", ns))
    anchor.append(inline.find("{http://schemas.openxmlformats.org/drawingml/2006/main}graphic"))
    drawing = inline.getparent()
    drawing.remove(inline)
    drawing.append(anchor)


def new_doc(s, ref, logo, landscape=False, top=3.4, style="Plain"):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = BODY
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.line_spacing = 1.0
    sec = doc.sections[0]
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    else:
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin, sec.bottom_margin = Cm(top), Cm(2.0)
    sec.header_distance, sec.footer_distance = Cm(0.9), Cm(0.8)
    usable = (sec.page_width - sec.left_margin - sec.right_margin) / 360000

    # header: logo left, address and contact right, red rule below
    h = sec.header
    hp = h.paragraphs[0]
    t = h.add_table(1, 2, Cm(usable))
    widths(t, [usable * 0.42, usable * 0.58])
    hp._p.addprevious(t._tbl)
    c0, c1 = t.rows[0].cells
    c0.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    art, dark = page_art(style, s, sec.page_width / 360000, sec.page_height / 360000)
    if dark and brand_file("logo_dark.png"):
        logo = brand_file("logo_dark.png")           # the light version of the logo on a dark page
    if logo:
        c0.paragraphs[0].add_run().add_picture(logo, width=Cm(5.0))
    fmt(c0.paragraphs[0], after=0)
    first = True
    if style != "Brand":                             # Brand: nothing next to the logo, the address goes to the foot of the page
        for line in s.get("header_lines", []):
            cell_para(c1, line, first=first, size=8.5, align="r", color=(GLACIER if dark else BLACK))
            first = False
        for line in s.get("header_red_lines", []):
            cell_para(c1, line, first=first, size=8.5, bold=True, color=RED, align="r")
            first = False
    pPr = hp._p.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    bt = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "12"), ("space", "1"), ("color", RED)):
        bt.set(qn(f"w:{k}"), v)
    bd.append(bt)
    if style != "Brand":
        pPr.append(bd)
    setfont(hp.add_run(""), BODY, 2)
    fmt(hp, after=0)
    for a in art:                                    # page style: pictures behind the text, on every page
        add_floating(hp, a["png"], a["x"], a["y"], a["w"], a["h"])

    # footer: company | phone | website | REF
    fp = sec.footer.paragraphs[0]
    phone = (s.get("header_red_lines") or [""])[0]
    web = next((x for x in s.get("header_red_lines", []) if "www" in x or "http" in x), "")
    rich(fp, (s.get("company_legal") or "").upper(), size=8, bold=True, color=(WHITE if dark else BLACK))
    rich(fp, "  |  " + "  |  ".join(x for x in (phone if phone != web else "", web, ref) if x) + "  |  ", size=8, color=(GLACIER if dark else SHADOW))
    add_field(fp, "PAGE", color=(GLACIER if dark else SHADOW))
    fmt(fp, align="c", after=0)
    if style == "Brand" and [x for x in s.get("header_lines", []) if x.strip()]:
        ap = sec.footer.add_paragraph()
        rich(ap, "  |  ".join(x.strip() for x in s["header_lines"] if x.strip()), size=7.5, color=SHADOW)
        fmt(ap, align="c", after=0)
    return doc, usable


def signature(doc, s, extra=None, before=10):
    lines = [x for x in s.get("sign_lines", []) if x.strip()]
    p = doc.add_paragraph()
    for i, line in enumerate(lines):
        rich(p, line, size=10.5, bold=(i == 0))
        if i < len(lines) - 1:
            p.add_run().add_break()
    if extra:
        p.add_run().add_break()
        rich(p, extra, size=10.5, color=SHADOW)
    return fmt(p, before=before, after=0)


def title_block(doc, text, sub=None):
    para(doc, text, TITLE, 16, BLACK, before=0, after=4)
    if sub:
        para(doc, sub, BODY, 10.5, SHADOW, after=8)


def heading(doc, text, before=10):
    return para(doc, text, SUB, 12, BLACK, bold=True, before=before, after=4, keep=True)


def box(doc, usable, title, text, fill="F2F2F2", accent=None, dark=False, size=10):
    accent = accent or RED
    t = make_table(doc, 1, 1, [usable])
    c = t.rows[0].cells[0]
    shade(c, BLACK if dark else fill)
    cell_borders(c, left=(36, accent), top=None, bottom=None, right=None)
    fg = WHITE if dark else BLACK
    cell_para(c, title, font=SUB, size=11, bold=True, color=RED if dark else BLACK, after=3)
    body(c, text, size=size, color=fg, first=False)
    return t


def body(container, text, size=10.5, color=BLACK, first=False):
    """Plain text with blank-line paragraphs and '- ' bullets; works for docs and cells."""
    chunks = [x for x in re.split(r"\n", str(text or "")) if x.strip() != ""]
    for ch in chunks:
        bullet = ch.lstrip().startswith("- ")
        if hasattr(container, "paragraphs") and first and not container.paragraphs[0].runs:
            p = container.paragraphs[0]
            first = False
        else:
            p = container.add_paragraph()
        if bullet:
            rich(p, "•  " + ch.lstrip()[2:], size=size, color=color)
            fmt(p, left=0.6, hanging=0.45, after=3)
        else:
            rich(p, ch, size=size, color=color)
            fmt(p, after=4)


# ---------- fixed texts in four languages (en, fr, pt, es) ----------
LANG = "en"
LI = {"en": 0, "fr": 1, "pt": 2, "es": 3}
TX = {
    "cs_title": ("CALL SHEET", "FEUILLE DE SERVICE", "FOLHA DE SERVIÇO", "HOJA DE CONVOCATORIA"),
    "day_of": ("DAY {i} OF {n}", "JOUR {i} SUR {n}", "DIA {i} DE {n}", "DÍA {i} DE {n}"),
    "general_call": ("General call", "Convocation générale", "Chamada geral", "Convocatoria general"),
    "shoot_call": ("Shoot call", "Début du tournage", "Início da filmagem", "Inicio del rodaje"),
    "wrap": ("Est. wrap", "Fin estimée", "Fim previsto", "Fin prevista"),
    "loc_emerg": ("Location and emergency", "Lieu et urgences", "Local e emergência", "Lugar y emergencias"),
    "set_location": ("SET LOCATION", "LIEU DE TOURNAGE", "LOCAL DE FILMAGEM", "LUGAR DE RODAJE"),
    "onsite": ("ON-SITE CONTACT", "CONTACT SUR PLACE", "CONTACTO NO LOCAL", "CONTACTO EN SITIO"),
    "hospital": ("NEAREST HOSPITAL", "HÔPITAL LE PLUS PROCHE", "HOSPITAL MAIS PRÓXIMO", "HOSPITAL MÁS CERCANO"),
    "crew": ("Crew", "Équipe", "Equipa", "Equipo"),
    "h_role": ("ROLE", "RÔLE", "FUNÇÃO", "ROL"), "h_name": ("NAME", "NOM", "NOME", "NOMBRE"),
    "h_contact": ("CONTACT", "CONTACT", "CONTACTO", "CONTACTO"), "h_call": ("CALL", "HEURE", "CHAMADA", "HORA"),
    "h_kit": ("KIT", "MATÉRIEL", "EQUIPAMENTO", "EQUIPO"),
    "schedule": ("Shooting schedule", "Plan de tournage", "Plano de filmagem", "Plan de rodaje"),
    "h_in": ("IN", "DÉBUT", "INÍCIO", "INICIO"), "h_out": ("OUT", "FIN", "FIM", "FIN"),
    "h_event": ("EVENT / SCENE", "ÉVÉNEMENT / SCÈNE", "EVENTO / CENA", "EVENTO / ESCENA"),
    "h_place": ("LOCATION / ROOM", "LIEU / SALLE", "LOCAL / SALA", "LUGAR / SALA"),
    "h_coverage": ("COVERAGE", "COUVERTURE", "COBERTURA", "COBERTURA"), "h_notes": ("NOTES", "NOTES", "NOTAS", "NOTAS"),
    "deliv_day": ("Deliverables - this day", "Livrables du jour", "Entregáveis do dia", "Entregables del día"),
    "special": ("Special instructions", "Instructions particulières", "Instruções especiais", "Instrucciones especiales"),
    "dept": ("DEPARTMENT", "SERVICE", "DEPARTAMENTO", "DEPARTAMENTO"),
    "gen_notes": ("GENERAL NOTES", "NOTES GÉNÉRALES", "NOTAS GERAIS", "NOTAS GENERALES"),
    "directions": ("Directions by public transport", "Itinéraire en transports publics", "Como chegar de transportes públicos", "Cómo llegar en transporte público"),
    "directions_hint": ("Scan the code for directions from where you are.", "Scannez le code pour obtenir l'itinéraire depuis votre position.",
                        "Leia o código para ver o trajeto a partir de onde está.", "Escanee el código para ver el trayecto desde donde está."),
    "backup_title": ("MEDIA BACKUP AND FILE MANAGEMENT WORKFLOW", "SAUVEGARDE DES MÉDIAS ET GESTION DES FICHIERS",
                     "CÓPIA DE SEGURANÇA DOS MÉDIA E GESTÃO DE FICHEIROS", "COPIA DE SEGURIDAD DE MEDIOS Y GESTIÓN DE ARCHIVOS"),
    "folder_structure": ("Folder structure", "Structure des dossiers", "Estrutura de pastas", "Estructura de carpetas"),
    "backup_wf": ("Post-shoot backup workflow, follow in order every day", "Sauvegarde après tournage, à suivre dans l'ordre chaque jour",
                  "Cópia após a filmagem, seguir por ordem todos os dias", "Copia tras el rodaje, seguir en orden cada día"),
    "h_step": ("STEP", "ÉTAPE", "PASSO", "PASO"), "h_action": ("ACTION", "ACTION", "AÇÃO", "ACCIÓN"), "h_detail": ("DETAIL", "DÉTAIL", "DETALHE", "DETALLE"),
    "card_mgmt": ("Card and storage management", "Gestion des cartes et du stockage", "Gestão de cartões e armazenamento", "Gestión de tarjetas y almacenamiento"),
    "h_rule": ("RULE", "RÈGLE", "REGRA", "REGLA"), "h_video": ("VIDEO", "VIDÉO", "VÍDEO", "VÍDEO"), "h_photo": ("PHOTO", "PHOTO", "FOTO", "FOTO"),
    "tracker": ("Delivery tracker", "Suivi des livraisons", "Controlo de entregas", "Seguimiento de entregas"),
    "h_deliverable": ("DELIVERABLE", "LIVRABLE", "ENTREGÁVEL", "ENTREGABLE"), "h_due": ("DUE", "ÉCHÉANCE", "PRAZO", "FECHA LÍMITE"),
    "h_sent": ("SENT TO", "ENVOYÉ À", "ENVIADO PARA", "ENVIADO A"), "h_method": ("METHOD", "MÉTHODE", "MÉTODO", "MÉTODO"),
    "h_conf": ("CONFIRMED", "CONFIRMÉ", "CONFIRMADO", "CONFIRMADO"),
    "reminders": ("CRITICAL REMINDERS", "RAPPELS CRITIQUES", "LEMBRETES CRÍTICOS", "RECORDATORIOS CRÍTICOS"),
    # shotlist
    "sl_title": ("Production Title:", "Titre de la production :", "Título da produção:", "Título de la producción:"),
    "sl_sheet": ("Sheet #", "Feuille n°", "Folha n.º", "Hoja n.º"), "sl_director": ("Director:", "Réalisateur :", "Realizador:", "Director:"),
    "sl_date": ("Date:", "Date :", "Data:", "Fecha:"), "sl_locations": ("Locations:", "Lieux :", "Locais:", "Localizaciones:"),
    "sl_scenes": ("Scenes #", "Scènes n°", "Cenas n.º", "Escenas n.º"),
    "sl_cols": (["Scene #", "Shot #", "Take #", "Shot Type", "Shot Size", "Movement", "Location", "INT EXT", "Notes", "Duration", "Sound"],
                ["Scène n°", "Plan n°", "Prise n°", "Type de plan", "Taille de plan", "Mouvement", "Lieu", "INT EXT", "Notes", "Durée", "Son"],
                ["Cena n.º", "Plano n.º", "Take n.º", "Tipo de plano", "Tamanho do plano", "Movimento", "Local", "INT EXT", "Notas", "Duração", "Som"],
                ["Escena n.º", "Plano n.º", "Toma n.º", "Tipo de plano", "Tamaño de plano", "Movimiento", "Lugar", "INT EXT", "Notas", "Duración", "Sonido"]),
    # report
    "r_to": ("Submitted to:", "Destinataire :", "Enviado a:", "Enviado a:"), "r_cc": ("CC:", "CC :", "CC:", "CC:"), "r_from": ("From:", "De :", "De:", "De:"),
    # release
    "rel_title": ("VIDEO / AUDIO / PHOTO RELEASE FORM", "AUTORISATION D'ENREGISTREMENT VIDÉO / AUDIO / PHOTO",
                  "AUTORIZAÇÃO DE VÍDEO / ÁUDIO / FOTOGRAFIA", "AUTORIZACIÓN DE VÍDEO / AUDIO / FOTO"),
    "rel_date": ("Date:", "Date :", "Data:", "Fecha:"),
    "rel_fields": (["Full Name", "Title / Role", "Organisation", "Country", "Email Address", "Signature"],
                   ["Nom complet", "Titre / Fonction", "Organisation", "Pays", "Adresse e-mail", "Signature"],
                   ["Nome completo", "Cargo / Função", "Organização", "País", "Endereço de e-mail", "Assinatura"],
                   ["Nombre completo", "Cargo / Función", "Organización", "País", "Correo electrónico", "Firma"]),
    # agreement
    "ag_title": ("LICENSE AND SERVICE AGREEMENT", "CONTRAT DE LICENCE ET DE PRESTATIONS", "CONTRATO DE LICENÇA E PRESTAÇÃO DE SERVIÇOS", "CONTRATO DE LICENCIA Y PRESTACIÓN DE SERVICIOS"),
    "ag_sub": ("Photography and videography services - {p}", "Prestations de photographie et de vidéo - {p}", "Serviços de fotografia e vídeo - {p}", "Servicios de fotografía y vídeo - {p}"),
    "ag_intro": ("This agreement is entered into as of {d} by and between:", "Le présent contrat est conclu le {d} entre :",
                 "O presente contrato é celebrado em {d} entre:", "El presente contrato se celebra el {d} entre:"),
    "ag_provider": ("Provider", "Prestataire", "Prestador", "Prestador"), "ag_sub_label": ("Subcontractor", "Sous-traitant", "Subcontratado", "Subcontratista"),
    "ag_client": ("Client", "Client", "Cliente", "Cliente"),
    "ag_subline": ("{s}, operating under the liability coverage of {c} for the duration of this engagement.",
                   "{s}, intervenant sous la couverture de responsabilité de {c} pendant la durée de cette mission.",
                   "{s}, a trabalhar sob a cobertura de responsabilidade da {c} durante este trabalho.",
                   "{s}, que trabaja bajo la cobertura de responsabilidad de {c} durante este encargo."),
    "ag_consid": ("In consideration of the mutual covenants and promises set forth herein, the parties agree as follows:",
                  "Au vu des engagements réciproques ci-après, les parties conviennent de ce qui suit :",
                  "Em consideração dos compromissos recíprocos abaixo, as partes acordam o seguinte:",
                  "En consideración de los compromisos recíprocos siguientes, las partes acuerdan lo siguiente:"),
    "ag_fee_cols": (["ITEM", "DETAILS", "FEE"], ["ÉLÉMENT", "DÉTAIL", "HONORAIRES"], ["ITEM", "DETALHE", "HONORÁRIOS"], ["CONCEPTO", "DETALLE", "HONORARIOS"]),
    "ag_total": ("TOTAL ENGAGEMENT FEE", "TOTAL DES HONORAIRES", "TOTAL DOS HONORÁRIOS", "TOTAL DE HONORARIOS"),
    "ag_sign": ("The parties agree to the terms and conditions set out above, as shown by their signatures below.",
                "Les parties acceptent les conditions ci-dessus, comme l'attestent leurs signatures ci-dessous.",
                "As partes aceitam os termos acima, conforme as assinaturas abaixo.",
                "Las partes aceptan los términos anteriores, como muestran sus firmas a continuación."),
    "date_line": ("Date:", "Date :", "Data:", "Fecha:"),
    # audio
    "aud_legend": ("LEGEND", "LÉGENDE", "LEGENDA", "LEYENDA"),
    "aud_leg": ({"SOUND NOTE": "Recording technique, mic placement, strategy", "ALERT": "Imminent risk, act before roll", "ATMO": "Ambient or room tone, capture separately",
                 "ATTENTION": "Wind, noise, actor movement, stay vigilant", "PEAK": "Major sound challenge or competing sources"},
                {"SOUND NOTE": "Technique d'enregistrement, placement des micros, stratégie", "ALERT": "Risque imminent, agir avant de tourner", "ATMO": "Ambiance ou silence de salle, à capter séparément",
                 "ATTENTION": "Vent, bruit, déplacement des acteurs, rester vigilant", "PEAK": "Difficulté sonore majeure ou sources concurrentes"},
                {"SOUND NOTE": "Técnica de gravação, posição dos microfones, estratégia", "ALERT": "Risco iminente, agir antes de gravar", "ATMO": "Som ambiente ou tom de sala, captar à parte",
                 "ATTENTION": "Vento, ruído, movimento dos atores, manter atenção", "PEAK": "Grande desafio sonoro ou fontes concorrentes"},
                {"SOUND NOTE": "Técnica de grabación, colocación de micrófonos, estrategia", "ALERT": "Riesgo inminente, actuar antes de grabar", "ATMO": "Sonido ambiente o tono de sala, captar aparte",
                 "ATTENTION": "Viento, ruido, movimiento de actores, mantenerse atento", "PEAK": "Gran dificultad sonora o fuentes en competencia"}),
    "aud_pre": ("PRE-PRODUCTION: GENERAL SOUND NOTES", "PRÉPRODUCTION : NOTES SONORES GÉNÉRALES", "PRÉ-PRODUÇÃO: NOTAS GERAIS DE SOM", "PREPRODUCCIÓN: NOTAS GENERALES DE SONIDO"),
    "aud_end": ("End of script. Update annotations on set as conditions change. Flag ADR needs to the director at the end of each day.",
                "Fin du script. Mettez à jour les annotations sur le plateau selon les conditions. Signalez les besoins de post-synchronisation au réalisateur en fin de journée.",
                "Fim do guião. Atualize as anotações em set conforme as condições mudam. Indique ao realizador as necessidades de pós-sincronização no fim de cada dia.",
                "Fin del guion. Actualice las anotaciones en el rodaje según cambien las condiciones. Comunique al director las necesidades de doblaje al final de cada día."),
}


def X(key, **kw):
    v = TX[key][LI.get(LANG, 0)]
    if kw and isinstance(v, str):
        v = v.format(**kw)
    return v


def maps_url(dest, origin=""):
    from urllib.parse import quote
    u = "https://www.google.com/maps/dir/?api=1&destination=" + quote(dest) + "&travelmode=transit"
    if origin:
        u += "&origin=" + quote(origin)
    return u


def qr_png(text, scale=5):
    import segno
    buf = io.BytesIO()
    segno.make(text, error="m").save(buf, kind="png", scale=scale, border=1)
    buf.seek(0)
    return buf


def disc_of(r):
    """The discount percent of a pricing line, between 0 and 100."""
    v = num(r.get("disc")) if str((r or {}).get("disc", "")).strip() else Decimal(0)
    return min(max(v, Decimal(0)), Decimal(100))


def proposal_amounts(d):
    """What a proposal comes to: the lines after their own discounts (or the general total typed by hand), the discount on the whole project, and the total to pay."""
    def line(r):
        q = num(r.get("qty")) if str(r.get("qty", "")).strip() else Decimal(1)
        q = q if q > 0 else Decimal(1)
        return q * num(r.get("price")) * (Decimal(100) - disc_of(r)) / Decimal(100)
    packs = [r for r in (d.get("pack") or []) if (r.get("name") or "").strip()]
    subtotal = num(d.get("total")) if str(d.get("total", "")).strip() else sum((line(r) for r in packs), Decimal(0))
    kind, val = str(d.get("proj_disc_type") or "None"), (num(d.get("proj_disc")) if str(d.get("proj_disc", "")).strip() else Decimal(0))
    if kind == "Percent":
        disc = subtotal * min(max(val, Decimal(0)), Decimal(100)) / Decimal(100)
    elif kind == "Amount":
        disc = min(max(val, Decimal(0)), subtotal)
    else:
        disc = Decimal(0)
    disc = disc.quantize(Decimal("0.01"))
    return {"subtotal": subtotal, "discount": disc, "total": subtotal - disc, "kind": kind, "value": val}


EUR_REC = {"en": "Equivalent for the record: {eur} (ECB reference rate of {date}, 1 {cur} = {rate} EUR). The price stays fixed in {cur}.",
           "fr": "Équivalent pour mémoire : {eur} (taux de référence BCE du {date}, 1 {cur} = {rate} EUR). Le prix reste fixé en {cur}.",
           "pt": "Equivalente para registo: {eur} (taxa de referência BCE de {date}, 1 {cur} = {rate} EUR). O preço mantém-se fixo em {cur}.",
           "es": "Equivalente a título informativo: {eur} (tipo de referencia BCE del {date}, 1 {cur} = {rate} EUR). El precio queda fijado en {cur}."}


def eur_record(d, total, cur, lang):
    """The line that shows what a price in another currency comes to in euros, for the record. Empty when it does not apply."""
    if cur == "EUR" or d.get("eur_note") is False or not str(d.get("eur_rate", "")).strip():
        return ""
    try:
        r = Decimal(str(d["eur_rate"]).replace(",", "."))
    except Exception:
        return ""
    if r <= 0:
        return ""
    eur = (total * r).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return EUR_REC.get(lang, EUR_REC["en"]).format(eur=money(eur, "EUR", lang), date=fdate(d.get("eur_rate_date") or d.get("date"), lang), cur=cur, rate=f"{r.normalize():f}")


# ---------- proposal ----------
PROP_T = {
    "pt": dict(title="PROPOSTA", ref="Réf.", cols1=("PRESTAÇÃO", "DETALHE", "VALOR"), cols2=("COMPROMISSO", "DESCONTO", "VALOR"),
               cols3=("PRESTAÇÃO", "DETALHE", "VALOR UNITÁRIO"), cold=("ENTREGÁVEL", "DETALHE", "QTD."), total="TOTAL", subtotal="SUBTOTAL", dcol="DESC.",
               sign=dict(client="CLIENTE", provider="PRESTADOR", name="Nome", role="Cargo", date="Data")),
    "fr": dict(title="PROPOSITION", ref="Réf.", cols1=("PRESTATION", "DÉTAIL", "MONTANT"), cols2=("ENGAGEMENT", "REMISE", "MONTANT"),
               cols3=("PRESTATION", "DÉTAIL", "PRIX UNITAIRE"), cold=("LIVRABLE", "DÉTAIL", "QTÉ"), total="TOTAL", subtotal="SOUS-TOTAL", dcol="REMISE",
               sign=dict(client="CLIENT", provider="PRESTATAIRE", name="Nom", role="Fonction", date="Date")),
    "en": dict(title="PROPOSAL", ref="Ref.", cols1=("SERVICE", "DETAILS", "AMOUNT"), cols2=("COMMITMENT", "DISCOUNT", "AMOUNT"),
               cols3=("SERVICE", "DETAILS", "UNIT PRICE"), cold=("DELIVERABLE", "DETAILS", "QTY"), total="TOTAL", subtotal="SUBTOTAL", dcol="DISC.",
               sign=dict(client="CLIENT", provider="PROVIDER", name="Name", role="Role", date="Date")),
    "es": dict(title="PROPUESTA", ref="Ref.", cols1=("SERVICIO", "DETALLE", "IMPORTE"), cols2=("COMPROMISO", "DESCUENTO", "IMPORTE"),
               cols3=("SERVICIO", "DETALLE", "PRECIO UNITARIO"), cold=("ENTREGABLE", "DETALLE", "CANT."), total="TOTAL", subtotal="SUBTOTAL", dcol="DESC.",
               sign=dict(client="CLIENTE", provider="PRESTADOR", name="Nombre", role="Cargo", date="Fecha")),
}


def note_box(doc, usable, text):
    """A note inside a section: italic text in a coloured box."""
    lines = [x for x in str(text or "").split("\n") if x.strip()]
    if not lines:
        return
    spacer(doc, 3)
    t = make_table(doc, 1, 1, [usable])
    c = t.rows[0].cells[0]
    shade(c, "FDECEA")
    cell_borders(c, left=(36, ACCENT), top=None, bottom=None, right=None)
    for i, ln in enumerate(lines):
        cell_para(c, ln, first=(i == 0), size=10, italic=True, after=2)
    spacer(doc, 3)


def valid_until_of(d):
    """The last day of a proposal: its date plus the days it is valid (empty = no limit)."""
    try:
        n = int(float(str(d.get("valid_days") or "").replace(",", ".")))
        if n <= 0:
            return ""
        return (date.fromisoformat((d.get("date") or "")[:10]) + timedelta(days=n)).isoformat()
    except Exception:
        return ""


def build_prop(doc, usable, d, s):
    lang = d.get("lang", "en")
    T = PROP_T.get(lang, PROP_T["en"])
    cur = (d.get("currency") or "EUR").strip().upper()
    place = (d.get("place") or "").strip()
    client = (d.get("client") or "").strip()

    def notes(key):
        for nt in d.get(key) or []:
            note_box(doc, usable, nt.get("text", ""))

    para(doc, "", after=0)
    para(doc, f"{T['title']} - {client.upper()}", TITLE, 16, BLACK, after=4)
    vu = valid_until_of(d)
    vtxt = ({"pt": "Proposta válida até", "fr": "Proposition valable jusqu'au", "es": "Propuesta válida hasta"}.get(lang, "Proposal valid until") + " " + fdate(vu, lang)) if vu else ""
    para(doc, f"**{T['ref']} {d['number']}**\n{place + ', ' if place else ''}{fdate(d.get('date'), lang)}" + ("\n" + vtxt if vtxt else ""), size=10.5, after=8)
    body(doc, d.get("intro", ""))

    n = 0
    packs = [r for r in d.get("pack", []) if (r.get("name") or "").strip()]
    def qty_of(r):
        q = num(r.get("qty")) if str(r.get("qty", "")).strip() else Decimal(1)
        return q if q > 0 else Decimal(1)

    def line_of(r):
        return qty_of(r) * num(r.get("price")) * (Decimal(100) - disc_of(r)) / Decimal(100)

    amt = proposal_amounts(d)
    subtotal, pdisc, total = amt["subtotal"], amt["discount"], amt["total"]       # total = what the client pays, after every discount
    any_disc = any(disc_of(r) > 0 for r in packs)

    if d.get("show_proj", True) and ((d.get("proj_text") or "").strip() or d.get("notes_proj")):
        n += 1
        heading(doc, f"{n}. {d.get('proj_title', '')}")
        body(doc, d.get("proj_text", ""))
        notes("notes_proj")

    if d.get("show_deliv", True):
        n += 1
        heading(doc, f"{n}. {d.get('deliv_title', '')}")
        body(doc, d.get("deliv_text", ""))
        dl = [r for r in d.get("deliv", []) if (r.get("name") or "").strip()]
        if dl:
            qty = any(str(r.get("qty", "")).strip() for r in dl)
            cols = 3 if qty else 2
            cms = [usable * 0.32, usable * 0.56, usable * 0.12] if qty else [usable * 0.34, usable * 0.66]
            t = make_table(doc, 1 + len(dl), cols, cms)
            table_grid(t, 4, "BFBFBF")
            for i, label in enumerate(T["cold"][:cols]):
                c = t.rows[0].cells[i]
                shade(c, BLACK)
                cell_para(c, label, font=SUB, size=10, bold=True, color=WHITE, align="c" if i == 2 else None)
            for i, r in enumerate(dl, start=1):
                cs = t.rows[i].cells
                cell_para(cs[0], r["name"], size=10, bold=True)
                cell_para(cs[1], r.get("detail", ""), size=10)
                if qty:
                    cell_para(cs[2], r.get("qty", ""), size=10, align="c")
                no_split(t.rows[i])
        notes("notes_deliv")

    if d.get("show_s1", True):
        n += 1
        heading(doc, f"{n}. {d.get('s1_title', '')}")
        body(doc, d.get("s1_text", ""))
        itemized = str(d.get("price_mode", "")).startswith("Itemized")
        rows = packs or [{"name": "", "detail": "", "price": ""}]
        showq = any(str(r.get("qty", "")).strip() for r in rows)
        showdisc = itemized and any_disc                       # a discount column only when a line has a discount, and only where line prices are shown
        if itemized and (showq or showdisc) and showdisc:
            ncol, cms = 6, [usable * 0.20, usable * 0.25, usable * 0.07, usable * 0.17, usable * 0.10, usable * 0.21]
            heads = [T["cols1"][0], T["cols1"][1], T["cold"][2], T["cols3"][2] + f" ({cur})", T["dcol"], T["cols1"][2] + f" ({cur})"]
        elif itemized and showq:
            ncol, cms = 5, [usable * 0.22, usable * 0.30, usable * 0.08, usable * 0.20, usable * 0.20]
            heads = [T["cols1"][0], T["cols1"][1], T["cold"][2], T["cols3"][2] + f" ({cur})", T["cols1"][2] + f" ({cur})"]
        elif showq:
            ncol, cms = 4, [usable * 0.24, usable * 0.34, usable * 0.08, usable * 0.34]
            heads = [T["cols1"][0], T["cols1"][1], T["cold"][2], T["cols1"][2] + f" ({cur})"]
        else:
            ncol, cms = 3, [usable * 0.27, usable * 0.41, usable * 0.32]
            heads = [T["cols1"][0], T["cols1"][1], T["cols1"][2] + f" ({cur})"]
        last_i = ncol - 1
        dlabel = (d.get("proj_disc_label") or "").strip() or {"pt": "Desconto", "fr": "Remise", "es": "Descuento"}.get(lang, "Discount")
        if amt["kind"] == "Percent" and pdisc > 0:
            dlabel += f" (-{amt['value'].normalize():f}%)"
        sumrows = ((2 if pdisc > 0 else 0) + 1) if itemized else 0       # itemized: subtotal and discount lines, then the total; the one-total mode keeps them inside its merged cell
        t = make_table(doc, 1 + len(rows) + sumrows, ncol, cms)
        for i, label in enumerate(heads):
            c = t.rows[0].cells[i]
            shade(c, ACCENT)
            cell_para(c, label, font=SUB, size=10, bold=True, color=WHITE, align="c" if i >= 2 else None)
        for i, r in enumerate(rows, start=1):
            cs = t.rows[i].cells
            for c in cs:
                shade(c, DARK)
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell_para(cs[0], r.get("name", ""), size=10, bold=True, color=WHITE)
            cell_para(cs[1], r.get("detail", ""), size=10, color=WHITE)
            if showq or showdisc:
                q = qty_of(r)
                cell_para(cs[2], f"{q.normalize():f}", size=10, color=WHITE, align="c")
            if itemized:
                has = str(r.get("price", "")).strip() != ""
                if showq or showdisc:
                    cell_para(cs[3], money(r["price"], cur, lang) if has else "", size=10, color=WHITE, align="c")
                if showdisc:
                    dp = disc_of(r)
                    cell_para(cs[4], f"-{dp.normalize():f}%" if dp > 0 else "", size=10, bold=True, color=RED, align="c")
                cell_para(cs[last_i], money(line_of(r), cur, lang) if has else "", size=11, bold=True, color=PRICE, align="c")
            no_split(t.rows[i])
        base = len(rows) + 1
        if itemized:
            def sumrow(ix, label, value, vcolor, vsize, lcolor=WHITE):
                cs = t.rows[ix].cells
                for c in cs:
                    shade(c, DARK)
                cell_para(cs[0], label, font=SUB, size=10 if vsize < 13 else 11, bold=True, color=lcolor)
                cell_para(cs[last_i], value, size=vsize, bold=True, color=vcolor, align="c")
                no_split(t.rows[ix])
            if pdisc > 0:
                sumrow(base, T["subtotal"], money(subtotal, cur, lang), GLACIER, 11, GLACIER)
                sumrow(base + 1, dlabel, "-" + money(pdisc, cur, lang), RED, 11, RED)
                base += 2
            sumrow(base, T["total"], money(total, cur, lang), PRICE, 14)        # the price to pay is always green, red is kept for discounts
        else:
            top = t.rows[1].cells[last_i]
            if len(rows) > 1:
                top = top.merge(t.rows[len(rows)].cells[last_i])
            shade(top, DARK)
            top.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if pdisc > 0:
                cell_para(top, f"{T['subtotal']}  {money(subtotal, cur, lang)}", size=9, color=GLACIER, align="c", after=2)
                cell_para(top, f"{dlabel}  -{money(pdisc, cur, lang)}", first=False, size=10, bold=True, color=RED, align="c", after=4)
                cell_para(top, money(total, cur, lang), first=False, size=28, bold=True, color=PRICE, align="c")
            else:
                cell_para(top, money(total, cur, lang), size=28, bold=True, color=PRICE, align="c")

        rec = eur_record(d, total, cur, lang)
        if rec:
            para(doc, rec, size=9, color=GLACIER, before=4, after=4)
        disc = [r for r in d.get("discounts", []) if (r.get("label") or "").strip()]
        if d.get("show_s2", False) and disc:
            para(doc, d.get("s2_title", ""), SUB, 11, BLACK, bold=True, before=10, after=3, keep=True)
            t = make_table(doc, 1 + len(disc), 3, [usable * 0.50, usable * 0.20, usable * 0.30])
            for i, label in enumerate(T["cols2"]):
                c = t.rows[0].cells[i]
                shade(c, ACCENT)
                cell_para(c, label + (f" ({cur})" if i == 2 else ""), font=SUB, size=10, bold=True, color=WHITE, align="c" if i else None)
            for i, r in enumerate(disc, start=1):
                pct = num(r.get("pct"))
                val = (total * (Decimal(100) - pct) / Decimal(100))
                cs = t.rows[i].cells
                for c in cs:
                    shade(c, DARK)
                cell_para(cs[0], r["label"], size=10, bold=True, color=WHITE)
                cell_para(cs[1], f"-{pct.normalize():f}%", size=11, bold=True, color=RED, align="c")
                cell_para(cs[2], money(val, cur, lang), size=11, bold=True, color=PRICE, align="c")
        ex = [r for r in d.get("extras", []) if (r.get("name") or "").strip()]
        if d.get("show_s3", False) and ex:
            para(doc, d.get("s3_title", ""), SUB, 11, BLACK, bold=True, before=10, after=3, keep=True)
            t = make_table(doc, 1 + len(ex), 3, [usable * 0.32, usable * 0.42, usable * 0.26])
            table_grid(t, 4, "BFBFBF")
            for i, label in enumerate(T["cols3"]):
                c = t.rows[0].cells[i]
                shade(c, BLACK)
                cell_para(c, label, font=SUB, size=10, bold=True, color=WHITE, align="c" if i == 2 else None)
            for i, r in enumerate(ex, start=1):
                cs = t.rows[i].cells
                price = money(r["price"], cur, lang) if str(r.get("price", "")).strip() else ""
                if price and (r.get("unit") or "").strip():
                    price += f" / {r['unit'].strip()}"
                cell_para(cs[0], r["name"], size=10, bold=True)
                cell_para(cs[1], r.get("detail", ""), size=10)
                cell_para(cs[2], price, size=10, bold=True, align="c")
                no_split(t.rows[i])
        notes("notes_price")

    if d.get("show_terms", True) and (d.get("terms_text") or "").strip():
        n += 1
        heading(doc, f"{n}. {d.get('terms_title', '')}")
        body(doc, d["terms_text"])
        notes("notes_terms")

    if d.get("show_add", False) and ((d.get("add_text") or "").strip() or d.get("notes_add")):
        n += 1
        heading(doc, f"{n}. {d.get('add_title', '')}")
        body(doc, d.get("add_text", ""))
        notes("notes_add")

    closing = (d.get("closing") or "").strip()
    sl = [x for x in s.get("sign_lines", []) if x.strip()]
    if d.get("show_sign", True):
        n += 1
        heading(doc, f"{n}. {d.get('sign_title', '')}")
        body(doc, d.get("sign_text", ""))
        if closing:
            body(doc, closing)
        spacer(doc, 6)
        L = T["sign"]
        t = make_table(doc, 1, 2, [usable / 2, usable / 2])
        for ci, (who, name, role) in enumerate((
                (L["provider"], sl[0] if sl else "", sl[1] if len(sl) > 1 else ""),
                (L["client"], d.get("signer_name", ""), d.get("signer_role", "")))):
            c = t.rows[0].cells[ci]
            cell_para(c, f"**{who}**", size=10.5, after=4)
            cell_para(c, (client if ci else s.get("company_legal", "")), first=False, size=10, color=SHADOW, after=26)
            cell_para(c, "_" * 38, first=False, size=10.5, color=SHADOW, after=2)
            cell_para(c, f"{L['name']}: {name}\n{L['role']}: {role}\n{L['date']}: ____________________", first=False, size=10)
        no_split(t.rows[0])
    else:
        para(doc, "", after=0)
        p = doc.add_paragraph()
        if closing:
            rich(p, closing)
            p.add_run().add_break()
            p.add_run().add_break()
        for i, line in enumerate(sl):
            rich(p, line, bold=(i == 0))
            if i < len(sl) - 1:
                p.add_run().add_break()
        fmt(p, after=0)


# ---------- call sheet ----------
GREEN, DARK_BAND, DARKER = "39FF14", "1A1A1A", "000000"


def band(doc, usable, left, right, fill=DARKER):
    t = make_table(doc, 1, 2, [usable * 0.42, usable * 0.58])
    for c in t.rows[0].cells:
        shade(c, fill)
    cell_para(t.rows[0].cells[0], left, font=MONO, size=11, bold=True, color=GREEN)
    cell_para(t.rows[0].cells[1], right, font=MONO, size=9, color=GREEN, align="r")
    return t


def mono_table(doc, usable, header, rows, rel):
    t = make_table(doc, 1 + len(rows), len(header), [usable * r for r in rel])
    table_grid(t, 4, "808080")
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        shade(c, DARK_BAND)
        cell_para(c, h, font=MONO, size=8.5, bold=True, color=GREEN)
    repeat_header(t.rows[0])
    for ri, r in enumerate(rows, start=1):
        for ci in range(len(header)):
            c = t.rows[ri].cells[ci]
            cell_para(c, (r + [""] * len(header))[ci], font=MONO, size=8.5, bold=(ci == 0))
        no_split(t.rows[ri])
    return t


def section_label(doc, usable, text):
    t = make_table(doc, 1, 1, [usable])
    c = t.rows[0].cells[0]
    shade(c, DARK_BAND)
    cell_borders(c, left=(36, ACCENT), top=None, bottom=None, right=None)
    cell_para(c, text.upper(), font=MONO, size=9.5, bold=True, color=GREEN)
    return t


def tree_lines(rows):
    """Folder rows [{uid,parent,name}] -> indented text lines, children under their parent."""
    rows = [r for r in (rows or []) if (r.get("name") or "").strip()]
    kids = {}
    for r in rows:
        kids.setdefault(str(r.get("parent") or ""), []).append(r)
    out = []

    def walk(parent, depth, seen):
        for r in kids.get(parent, []):
            if r["uid"] in seen:
                continue
            out.append("    " * depth + r["name"].strip() + "/")
            walk(str(r["uid"]), depth + 1, seen | {r["uid"]})
    walk("", 0, set())
    return out


def build_clsht(doc, usable, d, s):
    variant = d.get("variant") or "Full call sheet"
    from_rows = lambda tbl, keys: [[str(r.get(k, "")) for k in keys] for r in (tbl or [])
                                    if any(str(r.get(k, "")).strip() for k in keys)]
    days = d.get("days") or [{}]
    total = len(days)
    show_days = not variant.startswith("Media backup page only")
    show_backup = d.get("include_backup", True) and not variant.startswith("Without")
    printed = False
    if show_days:
        for i, day in enumerate(days, start=1):
            if i > 1:
                doc.add_page_break()
            spacer(doc, 0)
            label = day.get("day_label") or X("day_of", i=i, n=total)
            band(doc, usable, f"{d.get('client', '')} - {d.get('project_title', '')}".strip(" -"),
                 f"{X('cs_title')} - {label}  |  {day.get('date_text', '')}\n"
                 f"{X('general_call')} {day.get('general_call', '')}  |  {X('shoot_call')} {day.get('shoot_call', '')}  |  "
                 f"{X('wrap')} {day.get('wrap', '')}")
            spacer(doc, 6)
            section_label(doc, usable, X("loc_emerg"))
            mono_table(doc, usable, [X("set_location"), X("onsite"), X("hospital")],
                       [[day.get("location", ""), day.get("onsite_contact", ""), day.get("hospital", "")]], [0.36, 0.30, 0.34])
            if day.get("maps_on", True):
                dest = (day.get("maps_dest") or "").strip() or ", ".join(x.strip() for x in str(day.get("location", "")).splitlines() if x.strip())
                if dest:
                    url = maps_url(dest, (day.get("maps_origin") or "").strip())
                    spacer(doc, 6)
                    section_label(doc, usable, X("directions"))
                    t = make_table(doc, 1, 2, [usable * 0.78, usable * 0.22])
                    table_grid(t, 4, "808080")
                    cell_para(t.rows[0].cells[0], X("directions_hint"), size=9, after=3)
                    cell_para(t.rows[0].cells[0], url, first=False, font=MONO, size=7, color=SHADOW)
                    t.rows[0].cells[1].paragraphs[0].add_run().add_picture(qr_png(url), width=Cm(2.7))
                    t.rows[0].cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    no_split(t.rows[0])
            spacer(doc, 6)
            section_label(doc, usable, X("crew"))
            mono_table(doc, usable, [X("h_role"), X("h_name"), X("h_contact"), X("h_call"), X("h_kit")],
                       from_rows(day.get("crew"), ["role", "name", "contact", "call", "kit"]), [0.18, 0.20, 0.18, 0.09, 0.35])
            spacer(doc, 6)
            section_label(doc, usable, X("schedule"))
            mono_table(doc, usable, [X("h_in"), X("h_out"), X("h_event"), X("h_place"), X("h_coverage"), X("h_notes")],
                       from_rows(day.get("schedule"), ["tin", "tout", "event", "place", "coverage", "notes"]), [0.09, 0.09, 0.22, 0.17, 0.23, 0.20])
            if (day.get("deliverables") or "").strip():
                spacer(doc, 6)
                section_label(doc, usable, X("deliv_day"))
                t = make_table(doc, 1, 1, [usable])
                table_grid(t, 4, "808080")
                body(t.rows[0].cells[0], day["deliverables"], size=9, first=True)
            dn = from_rows(day.get("dept_notes"), ["dept", "notes"])
            if dn:
                spacer(doc, 6)
                section_label(doc, usable, X("special"))
                mono_table(doc, usable, [X("dept"), X("h_notes")], dn, [0.22, 0.78])
            if (day.get("general_notes") or "").strip():
                spacer(doc, 6)
                t = make_table(doc, 1, 1, [usable])
                c = t.rows[0].cells[0]
                shade(c, "FFF2CC")
                cell_borders(c, left=(36, "BF8F00"), top=None, bottom=None, right=None)
                cell_para(c, X("gen_notes"), font=MONO, size=9, bold=True, color="7F6000", after=2)
                body(c, day["general_notes"], size=9)
        printed = True

    if show_backup:
        if printed:
            doc.add_page_break()
        band(doc, usable, X("backup_title"), d.get("project_title", ""))
        tree = tree_lines(d.get("tree"))
        if tree:
            spacer(doc, 6)
            section_label(doc, usable, X("folder_structure"))
            t = make_table(doc, 1, 1, [usable])
            table_grid(t, 4, "808080")
            shade(t.rows[0].cells[0], "F2F2F2")
            for k, line in enumerate(tree):
                cell_para(t.rows[0].cells[0], line, first=(k == 0), font=MONO, size=8.5, after=0)
        steps = from_rows(d.get("backup_steps"), ["step", "action", "detail"])
        if steps:
            spacer(doc, 6)
            section_label(doc, usable, X("backup_wf"))
            mono_table(doc, usable, [X("h_step"), X("h_action"), X("h_detail")], steps, [0.08, 0.24, 0.68])
        rules = from_rows(d.get("card_rules"), ["rule", "video", "photo"])
        if rules:
            spacer(doc, 6)
            section_label(doc, usable, X("card_mgmt"))
            mono_table(doc, usable, [X("h_rule"), X("h_video"), X("h_photo")], rules, [0.22, 0.39, 0.39])
        trk = from_rows(d.get("tracker"), ["what", "due", "to", "method", "ok"])
        if trk:
            spacer(doc, 6)
            section_label(doc, usable, X("tracker"))
            mono_table(doc, usable, [X("h_deliverable"), X("h_due"), X("h_sent"), X("h_method"), X("h_conf")], trk, [0.34, 0.14, 0.22, 0.18, 0.12])
        if (d.get("reminders") or "").strip():
            spacer(doc, 6)
            t = make_table(doc, 1, 1, [usable])
            c = t.rows[0].cells[0]
            shade(c, "FFF2CC")
            cell_borders(c, left=(36, "BF8F00"), top=None, bottom=None, right=None)
            cell_para(c, X("reminders"), font=MONO, size=9, bold=True, color="7F6000", after=2)
            body(c, d["reminders"], size=9)


# ---------- shotlist ----------
SIZES = ["Medium CloseUp", "CloseUp", "Medium", "Macro", "Long Shot", "Dutch", "Wide"]
MOVES = ["Stationary", "Dolly", "Steadycam", "Handheld"]
STYPES = ["-", "Establishing", "Master", "Two-shot", "Over-the-shoulder", "POV", "Insert", "Cutaway", "Reaction", "Detail",
          "B-roll", "Interview", "Pick-up", "Aerial / drone", "Tracking", "Time-lapse", "Slow motion", "Transition"]


def build_shtlst(doc, usable, d, s):
    t = make_table(doc, 3, 4, [usable * x for x in (0.17, 0.43, 0.17, 0.23)])
    table_grid(t, 4, "808080")
    cells = [(X("sl_title"), d.get("production_title", ""), X("sl_sheet"), d.get("sheet_no", "")),
             (X("sl_director"), d.get("director", ""), X("sl_date"), fdate(d.get("date", ""), LANG)),
             (X("sl_locations"), d.get("locations", ""), X("sl_scenes"), d.get("scenes", ""))]
    for ri, row in enumerate(cells):
        for ci, v in enumerate(row):
            c = t.rows[ri].cells[ci]
            if ci in (0, 2):
                shade(c, "F2F2F2")
                cell_para(c, v, size=9.5, bold=True, italic=True)
            else:
                cell_para(c, v, size=9.5)
    if (d.get("deliverables") or "").strip():
        para(doc, "**" + {"pt": "Entregáveis", "fr": "Livrables", "es": "Entregables"}.get(LANG, "Deliverables") + ":** " + d["deliverables"].strip(), size=9.5, after=0)
    cam = [str(d.get(k) or "") for k in ("cam_fps", "cam_format", "cam_log")]
    if any(cam):
        multi = {"pt": "duas câmaras ou som separado: timecode à hora atual, Free Run", "fr": "deux caméras ou son séparé : timecode à l'heure actuelle, Free Run", "es": "dos cámaras o sonido aparte: código de tiempo a la hora actual, Free Run"}.get(LANG, "two cameras or separate sound: timecode at the current time, Free Run")
        spacer(doc, 6)
        para(doc, "**" + {"pt": "Câmara", "fr": "Caméra", "es": "Cámara"}.get(LANG, "Camera") + ":** " + ", ".join([x for x in cam if x] + ([multi] if d.get("cam_multi") else [])), size=9.5, after=0)
    spacer(doc, 8)
    cols = list(X("sl_cols"))
    rel = [0.05, 0.05, 0.05, 0.11, 0.10, 0.09, 0.13, 0.06, 0.21, 0.08, 0.07]
    rows = list(d.get("rows", []))
    thumbs = any(docimg_path(r.get("img")) for r in rows)
    rows += [{"stype": "-", "size": "Medium", "move": "Handheld", "intext": "INT", "sound": "NO"}] * int(num(d.get("blank_rows", 0)))
    if thumbs:                                   # V4.6.0: a frame column when the rows came from a storyboard
        cols = [{"pt": "Quadro", "fr": "Image", "es": "Cuadro"}.get(LANG, "Frame")] + cols
        rel = [0.14] + [x * 0.86 for x in rel]
    o = 1 if thumbs else 0
    t = make_table(doc, 1 + len(rows), len(cols), [usable * x for x in rel])
    table_grid(t, 4, "808080")
    for i, h in enumerate(cols):
        c = t.rows[0].cells[i]
        shade(c, BLACK)
        cell_para(c, h, size=9, bold=True, italic=True, color=WHITE, align="c")
    repeat_header(t.rows[0])
    for ri, r in enumerate(rows, start=1):
        cs = t.rows[ri].cells
        if thumbs:
            im = docimg_path(r.get("img"))
            if im:
                fit_picture(cs[0], im, usable * rel[0] / 1.0 - 0.5, 2.0)
        for ci, k in enumerate(["scene", "shot", "take"]):
            cell_para(cs[o + ci], r.get(k, ""), size=9, align="c")
        dropdown(cs[o + 3], STYPES, r.get("stype") or "-")
        dropdown(cs[o + 4], SIZES, r.get("size") or "Medium")
        dropdown(cs[o + 5], MOVES, r.get("move") or "Handheld")
        cell_para(cs[o + 6], r.get("location", ""), size=9)
        dropdown(cs[o + 7], ["INT", "EXT"], r.get("intext") or "INT")
        cell_para(cs[o + 8], "  ".join(x for x in (r.get("notes", ""), "" if (r.get("cam") or "-") == "-" else "[" + r["cam"] + "]") if x), size=9)
        cell_para(cs[o + 9], r.get("duration", ""), size=9, align="c")
        dropdown(cs[o + 10], ["YES", "NO"], r.get("sound") or "NO")
        no_split(t.rows[ri])


# ---------- production report ----------
def build_prpt(doc, usable, d, s):
    title_block(doc, d.get("title", ""))
    if d.get("subtitle"):
        para(doc, d["subtitle"], BODY, 11, BLACK, bold=True, after=2)
    if d.get("meta"):
        para(doc, d["meta"], BODY, 10, SHADOW, after=8)
    t = make_table(doc, 1, 1, [usable])
    c = t.rows[0].cells[0]
    shade(c, "F2F2F2")
    cell_borders(c, left=(36, ACCENT), top=None, bottom=None, right=None)
    cell_para(c, f"**{X('r_to')}** {d.get('to', '')}", size=10, after=2)
    if d.get("cc"):
        cell_para(c, f"**{X('r_cc')}** {d['cc']}", first=False, size=10, after=2)
    cell_para(c, f"**{X('r_from')}** {d.get('from', '') or ' '.join(x for x in s.get('sign_lines', [])[:2])}", first=False, size=10, after=0)
    spacer(doc, 6)
    if (d.get("intro") or "").strip():
        para(doc, d["intro"], BODY, 10.5, BLACK, italic=True, after=6)
    KINDS = {"Legal notice": ("FDECEA", ACCENT, False), "Urgent action": (BLACK, ACCENT, True),
             "Position statement": ("F2F2F2", ACCENT, False), "Note": ("FFF2CC", "BF8F00", False),
             "Other notice": ("E7E6E6", SHADOW, False)}
    secs = [x for x in d.get("sections", []) if (x.get("heading") or x.get("body") or "").strip()]
    for si, sec in enumerate(secs, start=1):
        if (sec.get("heading") or "").strip():
            heading(doc, f"{si}. {sec['heading']}")
        body(doc, sec.get("body", ""))
        lines = [ln for ln in (sec.get("table") or "").split("\n") if ln.strip()]
        if lines:
            grid = [[x.strip() for x in ln.split("|")] for ln in lines]
            nc = max(len(r) for r in grid)
            t = make_table(doc, len(grid), nc, [usable / nc] * nc)
            table_grid(t, 4, "BFBFBF")
            for ri, r in enumerate(grid):
                for ci in range(nc):
                    c = t.rows[ri].cells[ci]
                    v = (r + [""] * nc)[ci]
                    if ri == 0:
                        shade(c, BLACK)
                        cell_para(c, v, font=SUB, size=9.5, bold=True, color=WHITE)
                    else:
                        cell_para(c, v, size=9.5, bold=(ci == 0))
                no_split(t.rows[ri])
            repeat_header(t.rows[0])
            spacer(doc, 4)
        sj = 0
        for sub in sec.get("subs", []):
            kind = sub.get("kind") or "Sub-section"
            head, txt = (sub.get("heading") or "").strip(), sub.get("body", "")
            if not (head or txt.strip()):
                continue
            if kind == "Sub-section":
                sj += 1
                para(doc, f"{si}.{sj} {head}".strip(), SUB, 11, BLACK, bold=True, before=6, after=3, keep=True)
                body(doc, txt)
            else:
                fill, accent, dark = KINDS.get(kind, KINDS["Other notice"])
                spacer(doc, 4)
                box(doc, usable, head or kind, txt, fill=fill, accent=accent, dark=dark)
                spacer(doc, 4)
    signature(doc, s, extra=fdate(d.get("date", ""), LANG), before=14)


# ---------- release form ----------
def build_rls(doc, usable, d, s):
    para(doc, X("rel_title"), TITLE, 16, BLACK, after=4)
    para(doc, d.get("event", ""), BODY, 11, SHADOW, after=2)
    para(doc, f"{X('rel_date')} {fdate(d.get('form_date', ''), LANG)}", BODY, 10.5, BLACK, bold=True, align="r", after=8)
    txt = (d.get("text") or "").replace("{company}", s.get("company_legal", "")).replace("{client}", d.get("client", ""))
    t = make_table(doc, 1, 1, [usable])
    table_grid(t, 6, BLACK, inside=False)
    c = t.rows[0].cells[0]
    table_pad(t, 200, 200, 220, 220)
    body(c, txt, size=10.5, first=True)
    line = "_" * 62
    for i, lab in enumerate(X("rel_fields")):
        p = c.add_paragraph()
        rich(p, f"**{lab}:** ", size=10.5)
        rich(p, line[:max(10, 70 - len(lab))], size=10.5, color=SHADOW)
        fmt(p, before=10 if i else 14, after=0)
    spacer(doc, 6)
    note = (d.get("note") or "").replace("{company}", s.get("company_legal", ""))
    para(doc, note, BODY, 9, SHADOW, italic=True, after=0)


# ---------- license and service agreement ----------
FIELD_NAMES = {"company": "Company name (Setup)", "client": "Client", "project": "Project title",
               "service_dates": "Service dates", "subcontractor": "Subcontractor name", "fee_total": "the Fee table (total is 0)",
               "ref": "Reference number", "place": "Place", "credit_line": "Credit line"}


def build_lsa(doc, usable, d, s):
    from docs_schema import CLAUSE_TITLES
    cur = (d.get("currency") or "EUR").strip().upper()
    clauses = [c for c in d.get("clauses", []) if (c.get("title") or "").strip()]
    nums = {c["id"]: i for i, c in enumerate(clauses, start=1) if c.get("id")}
    fees = [r for r in d.get("fees", []) if (r.get("item") or "").strip()]
    tot = sum((num(r.get("amount")) for r in fees), Decimal(0))
    sub = (d.get("subcontractor") or "").strip()
    client = (d.get("client") or "").strip()
    company = s.get("company_legal", "")
    ctx = {"company": company, "client": client, "project": (d.get("project_title") or "").strip(),
           "service_dates": (d.get("service_dates") or "").strip(), "subcontractor": sub,
           "fee_total": money(tot, cur, LANG) if tot > 0 else "", "ref": d["number"],
           "place": (d.get("place") or "").strip(),
           "credit_line": (d.get("credit_line") or "").strip() or f"{sub + ' / ' if sub else ''}{company} / {client}"}
    problems = []

    def fill(text, title):
        def one(m):
            key = m.group(1)
            if key.startswith("c:"):
                cid = key[2:]
                if cid in nums:
                    return str(nums[cid])
                problems.append(f"The clause '{title}' mentions the clause '{CLAUSE_TITLES.get(cid, cid)}', which is not in the list. "
                                f"Edit that sentence or add the clause back.")
                return "?"
            if key == "fee_table":
                return m.group(0)
            if key not in ctx:
                problems.append(f"The clause '{title}' has an unknown field {{{key}}}.")
                return ""
            if not str(ctx[key]).strip():
                problems.append(f"Fill in {FIELD_NAMES.get(key, key)}: the clause '{title}' uses it.")
                return ""
            return str(ctx[key])
        return re.sub(r"\{([a-z_:]+)\}", one, text or "")

    title_block(doc, X("ag_title"), X("ag_sub", p=ctx["project"]))
    para(doc, f"Ref. {d['number']}   |   {fdate(d.get('date', ''), LANG)}", BODY, 10.5, BLACK, bold=True, after=2)
    if (d.get("version_note") or "").strip():
        para(doc, d["version_note"], BODY, 9.5, SHADOW, italic=True, after=6)
    para(doc, X("ag_intro", d=fdate(d.get("date", ""), LANG)), BODY, 10.5, BLACK, before=6, after=4)
    t = make_table(doc, 1, 1, [usable])
    c = t.rows[0].cells[0]
    shade(c, "F2F2F2")
    cell_borders(c, left=(36, ACCENT), top=None, bottom=None, right=None)
    legal_addr = s.get("legal_address") or ""
    cell_para(c, f"**{X('ag_provider')}:** {company}, {legal_addr}.", size=10, after=4)
    if sub:
        cell_para(c, f"**{X('ag_sub_label')}:** {X('ag_subline', s=sub, c=company)}", first=False, size=10, after=4)
    cell_para(c, f"**{X('ag_client')}:** {client}, {d.get('client_address', '')}. {d.get('client_tax', '')}".strip(), first=False, size=10, after=0)
    para(doc, X("ag_consid"), BODY, 10.5, BLACK, before=8, after=2)

    for i, cl in enumerate(clauses, start=1):
        heading(doc, f"{i}. {cl['title'].upper()}")
        txt = fill(cl.get("text", ""), cl["title"])
        parts = txt.split("{fee_table}")
        body(doc, parts[0])
        if len(parts) > 1:
            if fees:
                fc = X("ag_fee_cols")
                t = make_table(doc, 2 + len(fees), 3, [usable * 0.30, usable * 0.45, usable * 0.25])
                table_grid(t, 4, "BFBFBF")
                for k, h in enumerate((fc[0], fc[1], f"{fc[2]} ({cur})")):
                    cc = t.rows[0].cells[k]
                    shade(cc, BLACK)
                    cell_para(cc, h, font=SUB, size=10, bold=True, color=WHITE, align="r" if k == 2 else None)
                for k, r in enumerate(fees, start=1):
                    cell_para(t.rows[k].cells[0], r["item"], size=10, bold=True)
                    cell_para(t.rows[k].cells[1], r.get("details", ""), size=10)
                    cell_para(t.rows[k].cells[2], money(r.get("amount"), cur, LANG) if str(r.get("amount", "")).strip() else "", size=10, align="r")
                last = t.rows[-1].cells
                for cc in last:
                    shade(cc, "F2F2F2")
                cell_para(last[0], X("ag_total") + " " + (d.get("vat_note") or ""), size=10, bold=True)
                cell_para(last[2], money(tot, cur, LANG), size=11, bold=True, align="r")
                spacer(doc, 4)
            else:
                problems.append("Fill in the Fee table: the Fees clause prints it.")
            body(doc, parts[1])
    if problems:
        raise ValueError("\n".join(dict.fromkeys(problems)))

    para(doc, X("ag_sign"), BODY, 10.5, BLACK, italic=True, before=10, after=8)
    sl = s.get("sign_lines") or ["", ""]
    t = make_table(doc, 1, 2, [usable / 2, usable / 2])
    for ci, (who, name, role) in enumerate((
            (company, sl[0], sl[1] if len(sl) > 1 else ""),
            (client, d.get("signer_name", ""), d.get("signer_role", "")))):
        cc = t.rows[0].cells[ci]
        cell_para(cc, f"**{who}**", size=10.5, after=26)
        cell_para(cc, "_" * 38, first=False, size=10.5, color=SHADOW, after=2)
        cell_para(cc, f"{name}\n{role}\n{X('date_line')} ____________________", first=False, size=10)
    no_split(t.rows[0])


# ---------- audio annotations ----------
CALL = {  # label fill, text fill, label colour
    "SOUND NOTE": ("1F4E79", "DEEAF6", WHITE), "ALERT": ("C00000", "FBE4E4", WHITE),
    "ATMO": ("375623", "E2EFDA", WHITE), "ATTENTION": ("BF8F00", "FFF2CC", WHITE),
    "PEAK": (BLACK, "E7E6E6", RED),
}
LEGEND_KEYS = ["SOUND NOTE", "ALERT", "ATMO", "ATTENTION", "PEAK"]


def callout(doc, usable, kind, text):
    lf, bf, lc = CALL[kind]
    t = make_table(doc, 1, 2, [usable * 0.16, usable * 0.84])
    shade(t.rows[0].cells[0], lf)
    shade(t.rows[0].cells[1], bf)
    cell_para(t.rows[0].cells[0], kind, font=SUB, size=8.5, bold=True, color=lc)
    cell_para(t.rows[0].cells[1], text, size=9.5)
    no_split(t.rows[0])
    spacer(doc, 3)


def build_aud(doc, usable, d, s):
    title_block(doc, d.get("title", ""), d.get("subtitle", ""))
    leg = X("aud_leg")
    t = make_table(doc, len(LEGEND_KEYS) + 1, 2, [usable * 0.22, usable * 0.78])
    table_grid(t, 4, "BFBFBF")
    shade(t.rows[0].cells[0], BLACK)
    shade(t.rows[0].cells[1], BLACK)
    cell_para(t.rows[0].cells[0], X("aud_legend"), font=SUB, size=9.5, bold=True, color=WHITE)
    for i, k in enumerate(LEGEND_KEYS, start=1):
        lf, bf, lc = CALL[k]
        shade(t.rows[i].cells[0], lf)
        cell_para(t.rows[i].cells[0], k, font=SUB, size=8.5, bold=True, color=lc)
        cell_para(t.rows[i].cells[1], leg[k], size=9)
    notes = [r for r in d.get("general", []) if (r.get("label") or "").strip()]
    if notes:
        heading(doc, X("aud_pre"))
        t = make_table(doc, len(notes), 2, [usable * 0.22, usable * 0.78])
        table_grid(t, 4, "BFBFBF")
        for i, r in enumerate(notes):
            shade(t.rows[i].cells[0], "F2F2F2")
            cell_para(t.rows[i].cells[0], r["label"].upper(), font=SUB, size=8.5, bold=True)
            cell_para(t.rows[i].cells[1], r.get("text", ""), size=9.5)
    for seq in d.get("sequences", []):
        spacer(doc, 6)
        t = make_table(doc, 1, 2, [usable * 0.16, usable * 0.84])
        shade(t.rows[0].cells[0], ACCENT)
        shade(t.rows[0].cells[1], BLACK)
        cell_para(t.rows[0].cells[0], seq.get("num", ""), font=SUB, size=10, bold=True, color=WHITE)
        cell_para(t.rows[0].cells[1], seq.get("slug", ""), font=SUB, size=10, bold=True, color=WHITE)
        spacer(doc, 3)
        for it in seq.get("items", []):
            kind, who, text = (it.get("type") or "").upper(), it.get("who", ""), it.get("text", "")
            if not (text or who).strip():
                continue
            if kind in CALL:
                callout(doc, usable, kind, text)
            elif kind == "DIALOGUE":
                para(doc, who.upper(), SUB, 10, BLACK, bold=True, before=4, after=0, left=3.0, keep=True)
                para(doc, text, BODY, 10.5, BLACK, italic=True, after=4, left=3.0)
            else:
                para(doc, text, BODY, 10.5, BLACK, after=4)
    para(doc, X("aud_end"), BODY, 9, SHADOW, italic=True, before=10)


# ---------- V4.6.0: creative documents (director's pitch, storyboard) ----------
DOCIMG_DIR = [_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "docimages")]    # studio.py points this at the data folder


def docimg_path(i):
    i = re.sub(r"[^0-9a-f]", "", str(i or ""))
    f = _os.path.join(DOCIMG_DIR[0], i + ".jpg")
    return f if i and _os.path.exists(f) else None


def fit_picture(cell_or_par, path, w_cm, h_cm, align="c"):
    """A picture scaled to fit inside w x h (cm), keeping its proportions."""
    from PIL import Image as _I
    with _I.open(path) as im:
        iw, ih = im.size
    k = min(w_cm / iw, h_cm / ih)
    if hasattr(cell_or_par, "paragraphs"):
        p = cell_or_par.paragraphs[0]
    else:
        p = cell_or_par
    p.add_run().add_picture(path, width=Cm(iw * k), height=Cm(ih * k))
    return fmt(p, align=align, after=0)


def frame_cell(cell, fill=None):
    """A viewfinder style frame: red corners at the top left, thin grey elsewhere."""
    cell_borders(cell, top=(12, RED), left=(12, RED), bottom=(4, SHADOW), right=(4, SHADOW))
    if fill:
        shade(cell, fill)


def sec_text(doc, text, size=10.5):
    for chunk in [c.strip() for c in re.split(r"\n\s*\n", str(text or "")) if c.strip()]:
        para(doc, chunk, BODY, size, INK, after=6)


def picture_grid(doc, usable, ids, per_row=3, ratio=0.5625, frame=True):
    ids = [i for i in ids if docimg_path(i)]
    if not ids:
        return
    gap = 0.3
    w = (usable - gap * (per_row - 1)) / per_row
    for n in range(0, len(ids), per_row):
        chunk = ids[n:n + per_row]
        t = make_table(doc, 1, per_row, [w] * per_row)
        for ci in range(per_row):
            c = t.rows[0].cells[ci]
            if ci < len(chunk):
                fit_picture(c, docimg_path(chunk[ci]), w - 0.7, (w - 0.7) * ratio)
                if frame:
                    frame_cell(c)
        no_split(t.rows[0])
        spacer(doc, 6)


def build_story(doc, usable, d, s):
    li = LI.get(LANG, 0)
    para(doc, "STORYBOARD", SUB, 10, RED, bold=True, before=0, after=2)
    para(doc, d.get("title", ""), TITLE, 24, INK, before=0, after=4)
    meta = "   |   ".join(x for x in (d.get("client", ""), d.get("director", ""), fdate(d.get("date", ""), LANG) if d.get("date") else "") if x)
    if meta:
        para(doc, meta, BODY, 10, GLACIER, after=8)
    per = max(2, min(4, int(num(d.get("per_row") or 3))))
    gap = 0.25
    w = (usable - gap * (per - 1)) / per
    act_w = {"en": "ACT", "fr": "ACTE", "pt": "ATO", "es": "ACTO"}.get(LANG, "ACT")
    scn_w = {"en": "Scene", "fr": "Scène", "pt": "Cena", "es": "Escena"}.get(LANG, "Scene")
    for ai, a in enumerate(d.get("acts") or [], start=1):
        p = para(doc, "", before=12, after=4, keep=True)
        rich(p, "%s %d   " % (act_w, ai), SUB, 13, RED, True)
        rich(p, (a.get("title") or "").upper(), SUB, 13, INK, True)
        for si, sc in enumerate(a.get("scenes") or [], start=1):
            p = para(doc, "", before=6, after=4, keep=True)
            rich(p, "%s %d.%d   " % (scn_w, ai, si), SUB, 10.5, INK, True)
            rich(p, "  |  ".join(x for x in (sc.get("title", ""), sc.get("location", "")) if x), BODY, 10, GLACIER)
            shots = sc.get("shots") or []
            for n0 in range(0, len(shots), per):
                chunk = shots[n0:n0 + per]
                t = make_table(doc, 1, per, [w] * per)
                for ci in range(per):
                    c = t.rows[0].cells[ci]
                    if ci >= len(chunk):
                        continue
                    sh = chunk[ci]
                    frame_cell(c)
                    img = docimg_path((sh.get("img") or [None])[0])
                    if img:
                        fit_picture(c, img, w - 0.7, (w - 0.7) * 0.5625)
                    else:
                        cell_para(c, " ", size=6, after=0)
                        for _ in range(max(2, int((w - 0.4) * 0.5625 * 2))):
                            cell_para(c, " ", first=False, size=6, after=0)
                    meta_l = " · ".join(x for x in (sh.get("size") if sh.get("size") not in (None, "-", "") else "", sh.get("move") if sh.get("move") not in (None, "-", "") else "", sh.get("sound", "")) if x)
                    cell_para(c, "**%d.%d.%d**" % (ai, si, n0 + ci + 1), first=False, size=9, bold=True, color=RED, before=3)
                    if (sh.get("desc") or "").strip():
                        cell_para(c, sh["desc"].strip(), first=False, size=9, color=INK)
                    if meta_l:
                        cell_para(c, meta_l, first=False, size=8, color=GLACIER, italic=True)
                no_split(t.rows[0])
                spacer(doc, 5)


# ---------- V4.6.1: the director's pitch is a slide deck (PowerPoint file and PDF) ----------
SW, SH = 1920, 1080                       # the slide is drawn in these units; 1 unit = 0.5 pt, 6350 EMU
FONT_FINDER = [None]                      # studio.py sets: (family, bold) -> path of a TrueType file or None
DECK_KINDS = ["Cover", "Text", "Act", "Visual reference", "Interviews", "Contact", "Thank you"]
DECK_T = {
    "by": ("DIRECTOR'S TREATMENT BY", "NOTE D'INTENTION DE", "DIRECTOR'S TREATMENT BY", "NOTA DEL DIRECTOR DE"),
    "touch": ("LET'S GET IN TOUCH", "PRENONS CONTACT", "FALEMOS", "HABLEMOS"),
    "addr": ("Our Address :", "Notre adresse :", "Morada :", "Dirección :"), "phone": ("Our Phone :", "Notre téléphone :", "Telefone :", "Teléfono :"),
    "soc": ("Our Socials :", "Nos réseaux :", "Redes :", "Redes :"), "rights": ("All Rights Reserved©", "Tous droits réservés©", "Todos os direitos reservados©", "Todos los derechos reservados©"),
    "thanks": ("THANK YOU!", "MERCI !", "OBRIGADO!", "¡GRACIAS!")}


def deck_fonts(d, s):
    return ((d.get("deck_title_font") or s.get("font_title") or "Arial Black").strip(), (d.get("deck_body_font") or s.get("font_body") or "Arial").strip())


def deck_credit(d, s):
    li = LI.get(LANG, 0)
    return (d.get("credit") or "").strip() or " ".join(x for x in ((s.get("company_legal") or "") + (" / " + d["director"] if d.get("director") else ""), fdate(d.get("date", ""), LANG) if d.get("date") else "", DECK_T["rights"][li]) if x)


def deck_layout(kind, sp, d, s):
    """One slide of a given kind as free elements in a 1920 x 1080 space: pictures (id empty = an empty slot), shapes, text boxes. The editor then moves them freely."""
    li = LI.get(LANG, 0)
    acc = (s.get("color_accent") or "FF0000").lstrip("#")
    title, sub, text = (sp.get("title") or "").strip(), (sp.get("sub") or "").strip(), (sp.get("text") or "").strip()
    n = int(sp.get("n") or 0)
    E = []
    IMG = lambda x, y, w, h, i="", fit=False: E.append({"t": "img", "id": i, "x": x, "y": y, "w": w, "h": h, "fit": fit})
    RECT = lambda x, y, w, h, c="000000", a=1.0: E.append({"t": "rect", "x": x, "y": y, "w": w, "h": h, "c": c, "a": a})
    T = lambda x, y, w, h, txt, size, c="FFFFFF", font="@body", b=False, al="l", ls=1.18, a=1.0: E.append({"t": "text", "x": x, "y": y, "w": w, "h": h, "txt": txt, "size": size, "c": c, "font": font, "b": b, "al": al, "ls": ls, "a": a})
    TT = lambda x, y, w, h, txt, size, al="l", c=None: T(x, y, w, h, txt, size, c or acc, "@title", False, al, 0.95)
    if kind == "Cover":
        IMG(0, 0, SW, SH); RECT(0, 0, SW, SH, "000000", 0.38)
        T(130, 430, 500, 40, DECK_T["by"][li], 26, "FFFFFF", "@body", False, "c")
        E.append({"t": "brand", "role": "logo_dark", "x": 215, "y": 490, "w": 330, "h": 120, "c": ""})
        tl = (d.get("title") or title).upper()
        TT(700, 250, 1100, 560, tl, 190 if len(tl) <= 12 else 150 if len(tl) <= 26 else 118)
        T(700, 800, 1100, 60, (d.get("tagline") or sub).upper(), 28)
    elif kind == "Act":
        IMG(0, 0, SW, SH); RECT(0, 0, SW, SH, "000000", 0.72)
        TT(90, 70, 640, 220, title.upper(), 130)
        lines = sub.split("\n")
        T(760, 100, 1060, 60, lines[0], 40, "FFFFFF", "@body", True)
        T(760, 165, 1060, 160, "\n".join(lines[1:]), 28)
        T(90, 380, 1740, 560, text, 30, ls=1.3)
    elif kind == "Visual reference":
        n = n or 4
        TT(70, 18, 1700, 140, title.upper(), 112)
        cols = 1 if n == 1 else 2 if n <= 4 else 3
        rows = (n + cols - 1) // cols
        cw, ch = SW / cols, (SH - 150) / rows
        for i in range(n):
            r, c_ = divmod(i, cols)
            IMG(round(c_ * cw), round(150 + r * ch), round(cw - 4), round(ch - 4))
    elif kind == "Interviews":
        n = n or 4
        TT(70, 60, 700, 200, title.upper(), 96)
        T(70, 300, 670, 640, text, 28, ls=1.3)
        cols = 2 if n > 1 else 1
        rows = (n + cols - 1) // cols
        cw, ch = (SW - 780) / cols, SH / rows
        for i in range(n):
            r, c_ = divmod(i, cols)
            IMG(round(780 + c_ * cw), round(r * ch), round(cw - 4), round(ch - 4))
    elif kind == "Contact":
        E.append({"t": "ell", "x": 810, "y": 330, "w": 300, "h": 300, "c": acc, "a": 1.0})
        E.append({"t": "brand", "role": "mark", "x": 680, "y": 360, "w": 560, "h": 390, "c": "FFFFFF"})
        TT(360, 120, 1200, 200, (title or DECK_T["touch"][li]).upper(), 110, "c", "FFFFFF")
        addr = "\n".join(x for x in s.get("header_lines", []) if x.strip())
        red = [x for x in s.get("header_red_lines", []) if x.strip()]
        web = "\n".join(x for x in red if "www" in x or "http" in x or x.startswith("@"))
        ph = "\n".join(x for x in red if x not in web.split("\n"))
        for i, (h, body) in enumerate([(DECK_T["addr"][li], sub or addr), (DECK_T["phone"][li], ph), (DECK_T["soc"][li], text or web)]):
            T(390 + i * 420, 800, 400, 40, h, 24, "FFFFFF", "@body", True)
            T(390 + i * 420, 845, 400, 180, body, 22)
    elif kind == "Thank you":
        TT(0, 380, SW, 320, (title or DECK_T["thanks"][li]).upper(), 260, "c")
    elif kind == "Blank":
        pass
    else:                                               # Text
        IMG(0, 0, SW, 560)
        TT(70, 470, 1780, 190, title.upper(), 130)
        T(70, 700, 1780, 60, sub, 34, "FFFFFF", "@body", True)
        T(70, 770, 1700, 220, text, 30, ls=1.3)
    if kind not in ("Thank you", "Blank"):
        T(1000, 1030, 880, 30, deck_credit(d, s), 15, "FFFFFF", "@body", False, "r", 1.0, 0.8)
    return {"bg": "000000", "els": E}


def deck_defaults(d, s):
    """The slides a new treatment starts with: the order of the Enoport deck."""
    li = LI.get(LANG, 0)
    P = {  # title / sub, per language
        "sum": ("FILM SUMMARY", "RÉSUMÉ DU FILM", "RESUMO DO FILME", "RESUMEN DE LA PELÍCULA"), "tone": ("FILM TONE", "TON DU FILM", "TOM DE FILME", "TONO DE LA PELÍCULA"),
        "act": ("ACT", "ACTE", "ACTO", "ACTO"), "vis": ("VISUAL REFERENCE", "RÉFÉRENCE VISUELLE", "REFERÊNCIA VISUAL", "REFERENCIA VISUAL"),
        "int": ("INTERVIEWS", "ENTRETIENS", "ENTREVISTAS", "ENTREVISTAS"),
        "a1": ("Setup & Desire:", "Situation & désir :", "Situação & Desejo:", "Situación y deseo:"), "a2": ("Conflict:", "Conflit :", "Conflito:", "Conflicto:"), "a3": ("Resolution:", "Résolution :", "Resolução:", "Resolución:")}
    specs = [("Cover", {}), ("Text", {"title": P["sum"][li]}), ("Text", {"title": P["tone"][li]}),
             ("Act", {"title": "%s 1" % P["act"][li], "sub": P["a1"][li]}), ("Act", {"title": "%s 2" % P["act"][li], "sub": P["a2"][li]}), ("Act", {"title": "%s 3" % P["act"][li], "sub": P["a3"][li]}),
             ("Visual reference", {"title": P["vis"][li], "n": 4}), ("Interviews", {"title": P["int"][li], "n": 4}), ("Contact", {}), ("Thank you", {})]
    return [deck_layout(k, sp, d, s) for k, sp in specs]


def deck_resolve(slides, d, s):
    """Turns the saved elements into drawing instructions: picture ids become files, @title and @body become the chosen fonts, brand images are tinted."""
    tf, bf = deck_fonts(d, s)
    out = []
    for sl in slides or []:
        E = []
        for e in sl.get("els") or []:
            e = dict(e); t = e.get("t")
            if t == "img":
                pth = docimg_path(e.get("id"))
                if not pth:
                    continue                       # an empty slot prints nothing
                e["p"] = pth
            elif t == "brand":
                role = e.get("role")
                if role == "logo_dark":
                    pth = brand_file("logo_dark.png")
                    if not pth:
                        continue
                    e.update(t="img", p=pth, fit=True)
                else:
                    m = brand_mask({"mark": "mark.png", "ridge": "ridge.png", "dots": "dots.png", "cross": "cross.png"}.get(role, "mark.png"))
                    if m is None:
                        continue
                    e.update(t="png", data=tint_png(m, (e.get("c") or "FFFFFF").lstrip("#"), float(e.get("a", 1.0)), width=1200))
            elif t == "text":
                f = e.get("font") or "@body"
                e["font"] = tf if f == "@title" else bf if f == "@body" else f
                e.setdefault("ls", 1.18); e.setdefault("al", "l"); e.setdefault("b", False)
            E.append(e)
        out.append({"bg": (sl.get("bg") or "000000").lstrip("#"), "els": E})
    return out


def _x(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _crop(path, w, h):
    from PIL import Image as _I
    with _I.open(path) as im:
        iw, ih = im.size
    ar, tr = iw / ih, w / h
    if ar > tr:
        k = (1 - tr / ar) / 2
        return int(k * 100000), 0, int(k * 100000), 0
    k = (1 - ar / tr) / 2
    return 0, int(k * 100000), 0, int(k * 100000)


THEME_XML = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Eiger">'
             '<a:themeElements><a:clrScheme name="Eiger"><a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="4D4D4D"/></a:dk2><a:lt2><a:srgbClr val="B8B8B8"/></a:lt2>'
             '<a:accent1><a:srgbClr val="FF0000"/></a:accent1><a:accent2><a:srgbClr val="B8B8B8"/></a:accent2><a:accent3><a:srgbClr val="4D4D4D"/></a:accent3><a:accent4><a:srgbClr val="FF0000"/></a:accent4><a:accent5><a:srgbClr val="B8B8B8"/></a:accent5><a:accent6><a:srgbClr val="4D4D4D"/></a:accent6>'
             '<a:hlink><a:srgbClr val="FF0000"/></a:hlink><a:folHlink><a:srgbClr val="B8B8B8"/></a:folHlink></a:clrScheme>'
             '<a:fontScheme name="Eiger"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
             '<a:fmtScheme name="Eiger"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
             '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
             '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
             '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'


def build_deck_pptx(slides, out_path, title=""):
    """A real PowerPoint file written directly (no extra library): every picture, shape and text box is editable in PowerPoint, Keynote or Google Slides."""
    import zipfile
    E6 = 6350
    z = zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED)
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>',
          '<Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/>',
          '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
          '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
          '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
          '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>']
    for i in range(len(slides)):
        ct.append('<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' % (i + 1))
    ct.append("</Types>")
    z.writestr("[Content_Types].xml", "".join(ct))
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
    ids = "".join('<p:sldId id="%d" r:id="rId%d"/>' % (256 + i, 10 + i) for i in range(len(slides)))
    z.writestr("ppt/presentation.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation %s><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>' % (NS, ids))
    rel = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
           '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>']
    for i in range(len(slides)):
        rel.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide%d.xml"/>' % (10 + i, i + 1))
    rel.append("</Relationships>")
    z.writestr("ppt/_rels/presentation.xml.rels", "".join(rel))
    z.writestr("ppt/theme/theme1.xml", THEME_XML)
    z.writestr("ppt/slideMasters/slideMaster1.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster %s><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>' % NS)
    z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>')
    z.writestr("ppt/slideLayouts/slideLayout1.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout %s type="blank" preserve="1"><p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>' % NS)
    z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>')
    media = {}

    def add_media(key, data, ext):
        if key not in media:
            media[key] = "image%d.%s" % (len(media) + 1, ext)
            z.writestr("ppt/media/" + media[key], data)
        return media[key]
    for si, sl in enumerate(slides, start=1):
        rels, shapes, nid = [], [], [1]

        def nxt():
            nid[0] += 1
            return nid[0]

        def xfrm(e):
            return '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>' % (int(e["x"] * E6), int(e["y"] * E6), int(e["w"] * E6), int(e["h"] * E6))
        for e in sl["els"]:
            t = e["t"]
            if t in ("img", "png"):
                if t == "img":
                    p = e["p"]
                    ext = "png" if p.lower().endswith(".png") else "jpg"
                    name = add_media(p, open(p, "rb").read(), ext)
                    if e.get("fit"):
                        l_, t_, r_, b_ = 0, 0, 0, 0
                    else:
                        l_, t_, r_, b_ = _crop(p, e["w"], e["h"])
                else:
                    name = add_media(id(e["data"]), e["data"], "png"); l_ = t_ = r_ = b_ = 0
                rid = "rId%d" % (len(rels) + 2)
                rels.append((rid, name))
                shapes.append('<p:pic><p:nvPicPr><p:cNvPr id="%d" name="Picture %d"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="%s"/><a:srcRect l="%d" t="%d" r="%d" b="%d"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>%s<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>' % (nxt(), nid[0], rid, l_, t_, r_, b_, xfrm(e)))
            elif t in ("rect", "ell"):
                al = '<a:alpha val="%d"/>' % int(e.get("a", 1.0) * 100000) if e.get("a", 1.0) < 1 else ""
                shapes.append('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="Shape %d"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>%s<a:prstGeom prst="%s"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>' % (nxt(), nid[0], xfrm(e), "rect" if t == "rect" else "ellipse", e["c"], al))
            elif t == "text":
                paras = []
                for ln in str(e["txt"]).split("\n"):
                    rpr = 'lang="en-US" sz="%d" b="%d" dirty="0"' % (int(e["size"] * 50), 1 if e["b"] else 0)
                    fill = '<a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill><a:latin typeface="%s"/><a:cs typeface="%s"/>' % (e["c"], '<a:alpha val="%d"/>' % int(e.get("a", 1) * 100000) if e.get("a", 1) < 1 else "", _x(e["font"]), _x(e["font"]))
                    run = '<a:r><a:rPr %s>%s</a:rPr><a:t>%s</a:t></a:r>' % (rpr, fill, _x(ln)) if ln else '<a:endParaRPr %s>%s</a:endParaRPr>' % (rpr, fill)
                    paras.append('<a:p><a:pPr algn="%s"><a:lnSpc><a:spcPct val="%d"/></a:lnSpc></a:pPr>%s</a:p>' % ({"l": "l", "c": "ctr", "r": "r"}[e["al"]], int(e["ls"] * 100000), run))
                shapes.append('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="Text %d"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>%s<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"><a:noAutofit/></a:bodyPr><a:lstStyle/>%s</p:txBody></p:sp>' % (nxt(), nid[0], xfrm(e), "".join(paras)))
        z.writestr("ppt/slides/slide%d.xml" % si, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld %s><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>' % (NS, sl["bg"], "".join(shapes)))
        r = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>']
        for rid, name in rels:
            r.append('<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/%s"/>' % (rid, name))
        r.append("</Relationships>")
        z.writestr("ppt/slides/_rels/slide%d.xml.rels" % si, "".join(r))
    z.close()


_PDF_FONTS = {}


def _pdf_font(family, bold, fallback):
    """Registers the TrueType file of a font family found on the computer for the PDF; the bundled Carlito is the fallback."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    key = (family, bool(bold))
    if key in _PDF_FONTS:
        return _PDF_FONTS[key]
    name = fallback
    path = FONT_FINDER[0](family, bold) if FONT_FINDER[0] else None
    if path:
        try:
            name = "DK_%d" % len(_PDF_FONTS)
            pdfmetrics.registerFont(TTFont(name, path))
        except Exception:
            name = fallback
    _PDF_FONTS[key] = name
    return name


def build_deck_pdf(slides, out_path):
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader, simpleSplit
    from reportlab.pdfbase import pdfmetrics
    import invoice_pdf as ip
    K = 0.5
    c = canvas.Canvas(out_path, pagesize=(SW * K, SH * K))
    missing = set()
    for sl in slides:
        c.setFillColorRGB(0, 0, 0); c.rect(0, 0, SW * K, SH * K, stroke=0, fill=1)
        for e in sl["els"]:
            t = e["t"]
            y_ = lambda y, h: (SH - y - h) * K
            if t in ("img", "png"):
                src = ImageReader(e["p"] if t == "img" else __import__("io").BytesIO(e["data"]))
                iw, ih = src.getSize()
                if t == "img" and not e.get("fit"):
                    k = max(e["w"] / iw, e["h"] / ih)
                else:
                    k = min(e["w"] / iw, e["h"] / ih)
                dw, dh = iw * k, ih * k
                dx, dy = e["x"] + (e["w"] - dw) / 2, e["y"] + (e["h"] - dh) / 2
                c.saveState()
                pth = c.beginPath(); pth.rect(e["x"] * K, y_(e["y"], e["h"]), e["w"] * K, e["h"] * K); c.clipPath(pth, stroke=0, fill=0)
                c.drawImage(src, dx * K, (SH - dy - dh) * K, dw * K, dh * K, mask="auto")
                c.restoreState()
            elif t in ("rect", "ell"):
                c.saveState(); c.setFillColor(ip.hexrgb(e["c"], "000000") if False else __import__("reportlab.lib.colors", fromlist=["HexColor"]).HexColor("#" + e["c"]))
                c.setFillAlpha(e.get("a", 1.0))
                if t == "rect":
                    c.rect(e["x"] * K, y_(e["y"], e["h"]), e["w"] * K, e["h"] * K, stroke=0, fill=1)
                else:
                    c.ellipse(e["x"] * K, y_(e["y"], e["h"]), (e["x"] + e["w"]) * K, (e["y"] + e["h"]) * K, stroke=0, fill=1)
                c.restoreState()
            elif t == "text":
                fb = "BodyB" if e["b"] else "Body"
                fam = e["font"]
                fn = _pdf_font(fam, e["b"], fb)
                if fn == fb and FONT_FINDER[0]:
                    missing.add(fam)
                size = e["size"] * K
                lead = size * e["ls"] * 1.0
                lines = []
                for para_ in str(e["txt"]).split("\n"):
                    lines += simpleSplit(para_, fn, size, e["w"] * K) or [""]
                c.saveState()
                from reportlab.lib.colors import HexColor
                c.setFillColor(HexColor("#" + e["c"])); c.setFillAlpha(e.get("a", 1.0)); c.setFont(fn, size)
                y = (SH - e["y"]) * K - size * 0.92
                for ln in lines:
                    if e["al"] == "c":
                        c.drawCentredString((e["x"] + e["w"] / 2) * K, y, ln)
                    elif e["al"] == "r":
                        c.drawRightString((e["x"] + e["w"]) * K, y, ln)
                    else:
                        c.drawString(e["x"] * K, y, ln)
                    y -= lead
                c.restoreState()
        c.showPage()
    c.save()
    return sorted(missing)


def build_deck(d, s, pptx_path, pdf_path):
    """Both files from the saved slides. Returns the font families the PDF could not find on this computer."""
    global LANG
    LANG = d.get("lang") if d.get("lang") in LI else (s.get("ui_lang") if s.get("ui_lang") in LI else "en")
    slides = deck_resolve(d.get("slides") or [], d, s)
    if not slides:
        raise ValueError("Add at least one slide.")
    build_deck_pptx(slides, pptx_path, d.get("title", ""))
    return build_deck_pdf(slides, pdf_path)


BUILDERS = {"PROP": build_prop, "CLSHT": build_clsht, "SHTLST": build_shtlst, "PRPT": build_prpt,
            "RLS": build_rls, "LSA": build_lsa, "AUD": build_aud, "STORY": build_story}


def build_doc(code, d, s, logo, out_path):
    global LANG
    LANG = d.get("lang") if d.get("lang") in LI else (s.get("ui_lang") if s.get("ui_lang") in LI else "en")
    landscape = code in ("SHTLST", "STORY")
    global TITLE, SUB, BODY, RED, ACCENT, DARK, PRICE
    TITLE, SUB, BODY = s.get("font_title") or "Arial Black", s.get("font_sub") or "Trebuchet MS", s.get("font_body") or "Arial"
    ACCENT = RED = (s.get("color_accent") or "FF0000").lstrip("#")
    DARK, PRICE = (s.get("color_dark") or "111111").lstrip("#"), (s.get("color_price") or "2E9E5B").lstrip("#")
    global INK
    style = style_of(s, code, d)
    INK = "F2F2F2" if style in DARK_BG else BLACK
    doc, usable = new_doc(s, d["number"], logo, landscape=landscape, top=3.2 if landscape else 3.4, style=style)
    BUILDERS[code](doc, usable, d, s)
    doc.core_properties.title = d["number"]
    doc.core_properties.author = s.get("company_legal", "")
    doc.save(out_path)
