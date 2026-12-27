"""Price lists, one per market. A market is a name (Portugal, Switzerland, UK...) plus its currency (EUR, CHF, GBP...).
The program keeps them in pricelist/pricelist.xlsx (edited in the Price list tab), and reads and rewrites that file in its own layout.
Excel, CSV and Word files from elsewhere can be imported: their columns are recognised or mapped, then rewritten in this layout.

In memory: {market name: {"currency": "EUR", "rows": [rows]}}, in the order of the sheets.
Excel layout: one sheet per market, sheet named with the market (a bare currency code such as EUR also works).
First row = headers, any order:  id | category | name | detail | unit | price_1 | price_2 | price_3 | internal | contents | currency
Optional translated columns: name_fr, detail_fr, name_es, name_pt... (any two-letter language code).
A single 'price' column is accepted and used for all three price levels.
A sheet may also carry a 'market' and a 'currency' column instead of using sheet names."""
import csv
import io
import os
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

BASE_COLS = ["id", "category", "name", "detail", "unit", "price_1", "price_2", "price_3", "internal", "contents", "currency"]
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
    "market": ["market", "mercado", "marché", "marche", "mkt", "country", "pais", "país", "pays", "region", "região"],
    "contents": ["contents", "contenu", "conteúdo", "conteudo", "components", "componentes", "bundle contents", "composition"],
}
MARKET_CUR = {"portugal": "EUR", "pt": "EUR", "switzerland": "CHF", "suisse": "CHF", "suíça": "CHF", "suica": "CHF", "schweiz": "CHF", "ch": "CHF",
              "france": "EUR", "fr": "EUR", "spain": "EUR", "espanha": "EUR", "es": "EUR", "germany": "EUR", "de": "EUR", "italy": "EUR", "it": "EUR",
              "uk": "GBP", "gb": "GBP", "united kingdom": "GBP", "usa": "USD", "us": "USD", "united states": "USD", "brazil": "BRL", "br": "BRL"}
MARKET_NAME = {"pt": "Portugal", "ch": "Switzerland", "fr": "France", "es": "Spain", "de": "Germany", "it": "Italy", "gb": "UK", "uk": "UK", "us": "USA", "br": "Brazil"}



def _r(i, cat, name, detail, unit, a, b, c, internal="", contents=""):
    return {"id": i, "category": cat, "name": name, "detail": detail, "unit": unit, "price_1": a, "price_2": b, "price_3": c, "internal": internal, "contents": contents}


def sample_lists(default_cur="EUR"):
    eur = [
        _r("S-01", "Service", "Shoot day", "Up to 8 hours on location, crew as agreed", "day", 600, 900, 1400),
        _r("S-02", "Service", "Edit day", "Video or photo editing and grading", "day", 400, 600, 900),
        _r("S-03", "Service", "Short video (up to 60 s)", "Shooting, editing, color, captions", "video", 700, 1000, 1500),
        _r("S-04", "Service", "Social reel", "Vertical format, full production", "reel", 200, 300, 450),
        _r("S-05", "Service", "Photo session", "Up to 15 edited images", "session", 300, 450, 700),
        _r("S-06", "Service", "Planning and meetings", "Admin time, not shooting", "hour", 40, 60, 90),
        _r("P-01", "Monthly pack", "Starter pack", "2 reels and 20 photos per month", "month", 600, 900, 1300, "", "2 x Social reel"),
        _r("P-02", "Monthly pack", "Growth pack", "4 reels and 40 photos per month", "month", 1100, 1600, 2300, "", "4 x Social reel"),
        _r("X-01", "Third party", "Second camera operator", "Cost for building quotes", "day", 200, 300, 450, "yes"),
    ]
    chf = [dict(r, price_1=round(r["price_1"] * 1.1 / 10) * 10, price_2=round(r["price_2"] * 1.1 / 10) * 10, price_3=round(r["price_3"] * 1.1 / 10) * 10) for r in eur]
    if default_cur in ("EUR", "CHF"):
        return {"Portugal": {"currency": "EUR", "rows": eur}, "Switzerland": {"currency": "CHF", "rows": chf}}
    return {default_cur: {"currency": default_cur, "rows": eur}}


def norm_category(v):
    """A category written in the user's own words becomes one of the program's types when it clearly is one, otherwise it is kept as written."""
    t = re.sub(r"\s+", " ", str(v or "").strip().lower())
    if not t:
        return ""
    for typ in TYPES:
        if t == typ.lower():
            return typ
    for typ, pat in (("Quarterly pack", r"quarter|trimest|vierteljahr"), ("Monthly pack", r"month|mensal|mensuel|mensual|retainer"),
                     ("Third party", r"third|terceir|crew|equip[ae]|freelanc|tiers|sous-trait|extern|outsourc|supplier|fornecedor"),
                     ("Add-on", r"add.?on|extra|opcion|option|suppl[eé]ment|compl[eé]ment"), ("Service", r"servi|prestation")):
        if re.search(pat, t):
            return typ
    return str(v).strip()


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


def _header_row(grid):
    """The first row (of the first ten) that holds a name column, so a title above the table does not matter. Returns the row number, or -1."""
    for i, row in enumerate(grid[:10]):
        heads = [_norm(h) for h in row]
        if "name" in heads or any(re.fullmatch(r"name_[a-z]{2}", h) for h in heads):
            return i
    return -1


def _heads_for(row, columns=None):
    auto = [_norm(h) for h in row]
    if not columns:
        return auto
    rev = {str(v).strip().lower(): k for k, v in columns.items() if v}
    return [rev.get(str(h or "").strip().lower()) or (a if re.fullmatch(r"(name|detail)_[a-z]{2}", a) else "") for h, a in zip(row, auto)]


def _rows_from_grid(grid, columns=None):
    if not grid:
        return []
    hi = _header_row(grid) if not columns else next((i for i, r in enumerate(grid[:10]) if any(str(h or "").strip().lower() in {str(v).strip().lower() for v in columns.values() if v} for h in r)), -1)
    if hi < 0:
        raise ValueError("No column called name, service or item was found in the first row.")
    heads = _heads_for(grid[hi], columns)
    if "name" not in heads and not any(re.fullmatch(r"name_[a-z]{2}", h) for h in heads):
        raise ValueError("No column called name, service or item was found in the first row.")
    has_levels = any(h in ("price_1", "price_3") for h in heads)
    out = []
    for r in grid[hi + 1:]:
        d = {}
        for h, v in zip(heads, r):
            if h and h not in d:
                d[h] = v
        if not str(d.get("name") or "").strip():                      # a file with only translated names: the first one becomes the name
            for lg in ("en", "pt", "fr", "es"):
                if str(d.get(f"name_{lg}") or "").strip():
                    d["name"] = d[f"name_{lg}"]
                    if not str(d.get("detail") or "").strip() and str(d.get(f"detail_{lg}") or "").strip():
                        d["detail"] = d[f"detail_{lg}"]
                    break
            else:
                other = next((k for k in d if re.fullmatch(r"name_[a-z]{2}", k) and str(d[k] or "").strip()), None)
                if other:
                    d["name"] = d[other]
        if not str(d.get("name") or "").strip():
            continue
        if not has_levels and "price_2" in d:
            d["price_1"] = d["price_3"] = d["price_2"]
        out.append(d)
    return out


def _clean(d):
    row = {"id": str(d.get("id") or "").strip(), "category": str(d.get("category") or "").strip(), "name": str(d.get("name") or "").strip(),
           "detail": str(d.get("detail") or "").strip(), "unit": str(d.get("unit") or "").strip(),
           "internal": "yes" if str(d.get("internal") or "").strip().lower() in ("yes", "y", "1", "true", "sim", "oui", "si", "sí") else "",
           "contents": "; ".join(x for x in re.split(r"[;\n]+", str(d.get("contents") or "")) if x.strip()).strip()}
    for k in ("price_1", "price_2", "price_3"):
        row[k] = _num(d.get(k))
    for k, v in d.items():
        if re.fullmatch(r"(name|detail)_[a-z]{2}", str(k)) and str(v or "").strip():
            row[k] = str(v).strip()
    return row


def market_name_ok(name):
    n = str(name or "").strip()
    return bool(n) and len(n) <= 31 and not re.search(r"[\[\]:*?/\\]", n)


def _guess_cur(title, default_cur):
    t = str(title or "").strip()
    if re.fullmatch(r"[A-Z]{3}", t):
        return t
    return MARKET_CUR.get(t.lower(), (default_cur or "EUR").upper())


def _group(rows, title, default_cur, imp=None):
    """Splits the rows of a sheet into markets: by a market column, else a currency column, else the sheet itself."""
    out = {}
    for r in rows:
        mk = str(r.get("market") or "").strip()
        cur = str(r.get("currency") or "").strip().upper()
        name = MARKET_NAME.get(mk.lower(), mk) if mk else (title if not imp or not imp.get("market") else imp["market"])
        if not re.fullmatch(r"[A-Z]{3}", cur or ""):
            cur = (imp or {}).get("currency") or _guess_cur(name, default_cur)
        slot = out.setdefault(name, {"currency": cur, "rows": []})
        slot["rows"].append(_clean(dict(r, category=norm_category(r.get("category")))))
    return out


def _grids(filename, data):
    """[(sheet name, grid)] from an .xlsx, .csv or .docx file."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".xlsx":
        wb = load_workbook(io.BytesIO(data), data_only=True)
        return [(ws.title.strip(), [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
    if ext == ".csv":
        text = data.decode("utf-8-sig", errors="replace")
        try:
            dia = csv.Sniffer().sniff(text[:2000], delimiters=",;\t")
        except csv.Error:
            dia = csv.excel
        return [(os.path.splitext(os.path.basename(filename))[0] or "List", [r for r in csv.reader(io.StringIO(text), dia)])]
    if ext == ".docx":
        from docx import Document
        doc = Document(io.BytesIO(data))
        if not doc.tables:
            raise ValueError("The Word file has no table. Put the price list in a table with a header row.")
        return [("List", [[c.text.strip() for c in row.cells] for row in doc.tables[0].rows])]
    raise ValueError("Use an .xlsx, .csv or .docx file.")


META = "_markets"      # a hidden sheet of the program's own file: market, currency. It keeps a market that has no rows yet.


def parse_file(filename, data, default_cur="EUR", columns=None, sheets=None):
    """Returns {market: {"currency", "rows"}}. columns = {field: header text} from the mapping screen; sheets = {sheet name: {"use", "market", "currency"}}."""
    lists = {}
    grids = _grids(filename, data)
    meta = {}
    for title, grid in grids:
        if title == META:
            for r in grid[1:]:
                if r and r[0] and len(r) > 1 and re.fullmatch(r"[A-Za-z]{3}", str(r[1] or "").strip()):
                    meta[str(r[0]).strip()] = str(r[1]).strip().upper()
    for title, grid in grids:
        if title == META:
            continue
        imp = (sheets or {}).get(title) or {}
        if sheets is not None and not imp.get("use", False):
            continue
        if not imp.get("currency") and title in meta:
            imp = dict(imp, currency=meta[title])
        try:
            rows = _rows_from_grid(grid, columns)
        except ValueError:
            continue
        got = _group(rows, title, default_cur, imp)
        for name, m in got.items():
            slot = lists.setdefault(name, {"currency": m["currency"], "rows": []})
            slot["rows"].extend(m["rows"])
        if not got and sheets is None and title in meta:                      # a market of the program's own file with no rows yet
            lists.setdefault(title, {"currency": meta[title], "rows": []})
    if not lists:
        raise ValueError("The file has no rows with a name.")
    return lists


FIELDS = ["name", "category", "unit", "price_1", "price_2", "price_3", "detail", "id", "internal", "contents", "market", "currency"]


def inspect_file(filename, data, default_cur="EUR"):
    """What the mapping screen shows: for each sheet its columns, a few rows, what the program recognised and the market and currency it would use."""
    out = []
    for title, grid in _grids(filename, data):
        hi = _header_row(grid)
        if hi < 0:
            hi = 0 if grid else -1
        if hi < 0 or not grid:
            continue
        heads = [str(h).strip() if h is not None else "" for h in grid[hi]]
        found = {}
        for h, raw in zip(heads, grid[hi]):
            k = _norm(raw)
            if k in FIELDS and k not in found:
                found[k] = h
        if "name" not in found:
            by = {_norm(raw): h for h, raw in zip(heads, grid[hi]) if re.fullmatch(r"name_[a-z]{2}", _norm(raw))}
            nm = next((by[k] for k in ("name_en", "name_pt", "name_fr", "name_es") if k in by), next(iter(by.values()), ""))
            if nm:
                found["name"] = nm
        try:
            n = len(_rows_from_grid(grid)) if "name" in [_norm(h) for h in grid[hi]] or any(re.fullmatch(r"name_[a-z]{2}", _norm(h)) for h in grid[hi]) else 0
        except ValueError:
            n = 0
        sample = [["" if v is None else str(v) for v in r[:len(heads)]] for r in grid[hi + 1:hi + 6]]
        out.append({"name": title, "headers": heads, "found": found, "rows": n, "sample": sample,
                    "market": MARKET_NAME.get(title.lower(), title), "currency": _guess_cur(title, default_cur)})
    if not out:
        raise ValueError("The file has no table with a header row.")
    return {"sheets": out, "fields": FIELDS}


def contents_items(text):
    items = []
    for part in re.split(r"[;\n]+", str(text or "")):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^(\d+(?:[.,]\d+)?)\s*(?:x|×)\s*(.+)$", part, re.I)
        items.append((float(m.group(1).replace(",", ".")), m.group(2).strip()) if m else (1.0, part))
    return items


def contents_price(rows, text):
    """Adds up the lines of a pack ('2 x Shoot day; 6 x Social reel') with the prices of the same market. Lines that match no row are listed."""
    idx = {}
    for r in rows:
        if r.get("category") in ("Monthly pack", "Quarterly pack"):
            continue
        for k in ("name",) + tuple(k for k in r if re.fullmatch(r"name_[a-z]{2}", k)):
            if str(r.get(k) or "").strip():
                idx.setdefault(str(r[k]).strip().lower(), r)
    total = [0.0, 0.0, 0.0]
    missing, lines = [], []
    for qty, name in contents_items(text):
        r = idx.get(name.lower())
        if not r:
            missing.append(name)
            continue
        for i, k in enumerate(("price_1", "price_2", "price_3")):
            total[i] += qty * _num(r.get(k))
        lines.append({"qty": qty, "name": r["name"]})
    return {"price_1": round(total[0], 2), "price_2": round(total[1], 2), "price_3": round(total[2], 2), "missing": missing, "lines": lines}


def export_xlsx(path, lists, tiers=("Low", "Standard", "High")):
    wb = Workbook()
    wb.remove(wb.active)
    for name, m in lists.items():
        rows, cur = m["rows"], m["currency"]
        ws = wb.create_sheet(name[:31])
        langs = ["fr", "pt", "es"] + sorted({k[-2:] for r in rows for k in r if re.fullmatch(r"(name|detail)_[a-z]{2}", k)} - {"fr", "pt", "es"})
        extra = [f"{p}_{l}" for l in langs for p in ("name", "detail")]
        cols = BASE_COLS + extra
        ws.append(cols)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="000000")
        for r in rows:
            ws.append([cur if c == "currency" else r.get(c, "") for c in cols])
        for i, w in enumerate((8, 15, 32, 44, 10, 10, 10, 10, 9, 36, 9) + (30,) * len(extra)):
            ws.column_dimensions[get_column_letter(i + 1)].width = w
        ws.freeze_panes = "A2"
    mk = wb.create_sheet(META)
    mk.append(["market", "currency"])
    for name, m in lists.items():
        mk.append([name[:31], m["currency"]])
    mk.sheet_state = "hidden"
    note = wb.create_sheet("how to use")
    for line in [
        "One sheet per market. Name the sheet with the market (Portugal, Switzerland, UK...). The currency of the market is in the currency column.",
        "To add a market, copy a sheet, rename it, set the currency column and change the prices.",
        "Do not rename the first row: the program writes it in this standard form every time it saves.",
        "Both the program and this file are the same price list: edit in either one. Close the file in Excel before saving in the program.",
        f"price_1, price_2, price_3 are your three price levels ({', '.join(tiers)}).",
        "category groups the list: Service, Monthly pack, Quarterly pack, Add-on, Third party. internal: write yes to hide a row from proposals.",
        "contents (for packs): lines such as '2 x Shoot day; 6 x Social reel', separated by semicolons.",
        "Translations: add name_fr, detail_fr, name_es, name_pt... Empty cells fall back to name and detail.",
        "Sheets without a name column are ignored. Delete a sheet to delete that market.",
    ]:
        note.append([line])
    note.column_dimensions["A"].width = 110
    wb.save(path)


def flatten(lists):
    out = []
    for name, m in lists.items():
        for n, r in enumerate(m["rows"], start=1):
            row = dict(r)
            row["currency"] = m["currency"]
            row["market"] = name
            row["id"] = f"{name}:{r.get('id') or n}"
            row["internal"] = str(r.get("internal") or "").lower() in ("yes", "y", "1", "true")
            for k in ("price_1", "price_2", "price_3"):
                row[k] = _num(r.get(k))
            out.append(row)
    return out
