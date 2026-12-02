"""Price lists, one per currency. Stored by the program in data/pricelist.json (edited in the Price list tab).
Excel, CSV and Word files can be imported, and the lists can be exported to Excel.

Excel layout: one sheet per currency, sheet named with the currency code (EUR, CHF, USD...).
First row = headers, any order:  category | name | detail | unit | price_1 | price_2 | price_3 | internal | id
Optional translated columns: name_fr, detail_fr, name_es, name_pt... (any two-letter language code).
A single 'price' column is accepted and used for all three price levels.
A file with one sheet may also use a 'currency' column instead of sheet names."""
import csv
import io
import os
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

BASE_COLS = ["id", "category", "name", "detail", "unit", "price_1", "price_2", "price_3", "internal"]
TYPES = ["Service", "Monthly pack", "Quarterly pack", "Add-on", "Third party", "Other"]
PREFIX = {"Service": "S", "Monthly pack": "M", "Quarterly pack": "Q", "Add-on": "A", "Third party": "X", "Other": "O"}

ALIASES = {
    "id": ["id", "code", "ref", "reference", "sku"],
    "category": ["category", "categoria", "catégorie", "categorie", "group", "type", "familia", "família"],
    "name": ["name", "service", "item", "product", "title", "nome", "serviço", "servico", "nom", "prestation", "nombre", "servicio", "description"],
    "detail": ["detail", "details", "notes", "note", "detalhe", "détail", "detalle", "includes", "scope"],
    "unit": ["unit", "per", "unidade", "unité", "unidad", "billed", "unit type"],
    "price_1": ["price_1", "price1", "min", "minimum", "low", "from", "mínimo", "minimo"],
    "price_2": ["price_2", "price2", "regular", "standard", "mid", "price", "rate", "prix", "preço", "preco", "precio", "typical"],
    "price_3": ["price_3", "price3", "max", "maximum", "high", "ceiling", "to", "máximo"],
    "currency": ["currency", "moeda", "devise", "moneda", "cur"],
    "internal": ["internal", "hidden", "interno", "interne", "private"],
}


def _r(i, cat, name, detail, unit, a, b, c, internal=""):
    return {"id": i, "category": cat, "name": name, "detail": detail, "unit": unit, "price_1": a, "price_2": b, "price_3": c, "internal": internal}


def sample_lists():
    eur = [
        _r("S-01", "Service", "Shoot day", "Up to 8 hours on location, crew as agreed", "day", 600, 900, 1400),
        _r("S-02", "Service", "Edit day", "Video or photo editing and grading", "day", 400, 600, 900),
        _r("S-03", "Service", "Short video (up to 60 s)", "Shooting, editing, color, captions", "video", 700, 1000, 1500),
        _r("S-04", "Service", "Social reel", "Vertical format, full production", "reel", 200, 300, 450),
        _r("S-05", "Service", "Photo session", "Up to 15 edited images", "session", 300, 450, 700),
        _r("S-06", "Service", "Planning and meetings", "Admin time, not shooting", "hour", 40, 60, 90),
        _r("P-01", "Monthly pack", "Starter pack", "2 reels and 20 photos per month", "month", 600, 900, 1300),
        _r("P-02", "Monthly pack", "Growth pack", "4 reels and 40 photos per month", "month", 1100, 1600, 2300),
        _r("X-01", "Third party", "Second camera operator", "Cost for building quotes", "day", 200, 300, 450, "yes"),
    ]
    chf = [dict(r, price_1=round(r["price_1"] * 1.1 / 10) * 10, price_2=round(r["price_2"] * 1.1 / 10) * 10, price_3=round(r["price_3"] * 1.1 / 10) * 10) for r in eur]
    return {"EUR": eur, "CHF": chf}


def _norm(h):
    h = re.sub(r"\s+", " ", str(h or "").strip().lower())
    if re.fullmatch(r"(name|detail)_[a-z]{2}", h):
        return h
    for key, names in ALIASES.items():
        if h in names:
            return key
    return h


def _num(v):
    if v in (None, ""):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"[^\d,.\-]", "", str(v))
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return 0.0


def _rows_from_grid(grid):
    if not grid:
        return []
    heads = [_norm(h) for h in grid[0]]
    if "name" not in heads:
        raise ValueError("No column called name, service or item was found in the first row.")
    has_levels = any(h in ("price_1", "price_3") for h in heads)
    out = []
    for r in grid[1:]:
        d = {}
        for h, v in zip(heads, r):
            if h and h not in d:
                d[h] = v
        if not str(d.get("name") or "").strip():
            continue
        if not has_levels and "price_2" in d:
            d["price_1"] = d["price_3"] = d["price_2"]
        out.append(d)
    return out


def _clean(d):
    row = {"id": str(d.get("id") or "").strip(), "category": str(d.get("category") or "").strip(), "name": str(d.get("name") or "").strip(),
           "detail": str(d.get("detail") or "").strip(), "unit": str(d.get("unit") or "").strip(),
           "internal": "yes" if str(d.get("internal") or "").strip().lower() in ("yes", "y", "1", "true", "sim", "oui", "si", "sí") else ""}
    for k in ("price_1", "price_2", "price_3"):
        row[k] = _num(d.get(k))
    for k, v in d.items():
        if re.fullmatch(r"(name|detail)_[a-z]{2}", str(k)) and str(v or "").strip():
            row[k] = str(v).strip()
    return row


def parse_file(filename, data, default_cur="EUR"):
    """Returns {currency: [rows]} from an .xlsx (one sheet per currency), .csv or .docx file."""
    ext = os.path.splitext(filename)[1].lower()
    lists = {}

    def put(cur, rows):
        cur = (cur or default_cur or "EUR").strip().upper()
        lists.setdefault(cur, []).extend(_clean(r) for r in rows)

    def split_by_column(rows):
        for cur in sorted({str(r.get("currency") or "").strip().upper() or default_cur for r in rows}):
            put(cur, [r for r in rows if (str(r.get("currency") or "").strip().upper() or default_cur) == cur])

    if ext == ".xlsx":
        wb = load_workbook(io.BytesIO(data), data_only=True)
        for ws in wb.worksheets:
            grid = [list(r) for r in ws.iter_rows(values_only=True)]
            title = ws.title.strip().upper()
            try:
                rows = _rows_from_grid(grid)
            except ValueError:
                continue
            if re.fullmatch(r"[A-Z]{3}", title):
                put(title, rows)
            else:
                split_by_column(rows)
    else:
        if ext == ".csv":
            text = data.decode("utf-8-sig", errors="replace")
            grid = [r for r in csv.reader(io.StringIO(text), csv.Sniffer().sniff(text[:2000], delimiters=",;\t"))]
        elif ext == ".docx":
            from docx import Document
            doc = Document(io.BytesIO(data))
            if not doc.tables:
                raise ValueError("The Word file has no table. Put the price list in a table with a header row.")
            grid = [[c.text.strip() for c in row.cells] for row in doc.tables[0].rows]
        else:
            raise ValueError("Use an .xlsx, .csv or .docx file.")
        split_by_column(_rows_from_grid(grid))
    if not any(lists.values()):
        raise ValueError("The file has no rows with a name.")
    return lists


def export_xlsx(path, lists, tiers=("Low", "Standard", "High")):
    wb = Workbook()
    wb.remove(wb.active)
    for cur, rows in lists.items():
        ws = wb.create_sheet(cur)
        langs = ["fr", "pt", "es"] + sorted({k[-2:] for r in rows for k in r if re.fullmatch(r"(name|detail)_[a-z]{2}", k)} - {"fr", "pt", "es"})
        extra = [f"{p}_{l}" for l in langs for p in ("name", "detail")]
        cols = BASE_COLS + extra
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="000000")
        for r in rows:
            ws.append([r.get(c, "") for c in cols])
        for i, w in enumerate((8, 15, 32, 44, 10, 10, 10, 10, 9) + (30,) * len(extra)):
            ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = "A2"
    note = wb.create_sheet("how to use")
    for line in [
        "One sheet per currency. Name the sheet with the currency code: EUR, CHF, USD...",
        "To add a currency, copy a sheet and rename it, then change the prices.",
        "Do not rename the first row: the program writes it in this standard form every time it saves.",
        "Both the program and this file are the same price list: edit in either one. Close the file in Excel before saving in the program.",
        f"price_1, price_2, price_3 are your three price levels ({', '.join(tiers)}).",
        "category groups the list in the picker. internal: write yes to hide a row from proposals.",
        "Translations: add name_fr, detail_fr, name_es, name_pt... Empty cells fall back to name and detail.",
        "Sheets that are not currency codes are ignored. Delete a sheet to delete that currency list.",
    ]:
        note.append([line])
    note.column_dimensions["A"].width = 110
    wb.save(path)


def flatten(lists):
    out = []
    for cur, rows in lists.items():
        for n, r in enumerate(rows, start=1):
            row = dict(r)
            row["currency"] = cur
            row["id"] = f"{cur}:{r.get('id') or n}"
            row["internal"] = str(r.get("internal") or "").lower() in ("yes", "y", "1", "true")
            for k in ("price_1", "price_2", "price_3"):
                row[k] = _num(r.get(k))
            out.append(row)
    return out
