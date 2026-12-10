"""Projects, invoice records (income and expenses), filing, search and exports.

Every invoice is one record. A project is only a label on a record (or on a generated document), so moving an
invoice into or out of a project never moves a file. The one file of each record lives in
<archive>/Clients/<name>/<year>/ (income) or <archive>/Suppliers/<name>/<year>/ (expenses).
The accountant's by-month layout is built when exporting, not kept as a second copy.
"""
import hashlib
import io
import os
import re
import shutil
import unicodedata
import uuid
import zipfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

CATEGORIES = ["Equipment rental", "Crew and freelancers", "Travel", "Location", "Music and licences",
              "Post-production", "Software and subscriptions", "Fuel and transport", "Accounting and legal",
              "Insurance", "Meals and restaurants", "Accommodation", "Telecoms and internet", "Office and supplies",
              "Marketing and advertising", "Bank fees", "Taxes and charges", "Other"]
STATUSES = ["Open", "Done", "Archived"]
MAX_FILE = 40 * 1024 * 1024

_cfg = {}


def configure(load, save, archive_dir, docs_dir, out_dir, exports_dir, labels):
    """load(name, default) / save(name, obj) read and write the JSON files in the data folder."""
    _cfg.update(load=load, save=save, archive=archive_dir, docs=docs_dir, out=out_dir, exports=exports_dir, labels=labels)
    for d in (archive_dir, exports_dir):
        os.makedirs(d, exist_ok=True)


class RecordError(ValueError):
    pass


# ---------------------------------------------------------------- small helpers
def _load(name, default):
    return _cfg["load"](name, default)


def _save(name, obj):
    _cfg["save"](name, obj)


def norm(text):
    """Lowercase without accents, for searching."""
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t.lower()).strip()


def clean_name(text, limit=80):
    """A name that is safe as a file or folder name on Windows and Mac, accents kept."""
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(text or ""))
    t = re.sub(r"\s+", " ", t).strip(" .")
    return (t[:limit].strip(" .")) or "Unnamed"


def parse_amount(value):
    s = str(value if value is not None else "").strip().replace(" ", "").replace(" ", "").replace("'", "")
    if not s:
        raise RecordError("Enter the amount.")
    if "," in s and "." in s:                       # 1.234,50 or 1,234.50: the last separator is the decimal one
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise RecordError("The amount is not a valid number.")
    if d < 0:
        raise RecordError("The amount cannot be negative.")
    return d.quantize(Decimal("0.01"))


def parse_date(value):
    try:
        return datetime.strptime(str(value or "").strip()[:10], "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise RecordError("Enter a valid date.")


def now():
    return datetime.now().isoformat(timespec="seconds")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def archive_path(rel):
    return os.path.join(_cfg["archive"], *rel.split("/")) if rel else ""


# ---------------------------------------------------------------- projects
def list_projects():
    return _load("projects.json", [])


def get_project(pid):
    return next((p for p in list_projects() if p["id"] == pid), None)


def save_project(p):
    title = str(p.get("title", "")).strip()
    if not title:
        raise RecordError("Enter the project title.")
    status = p.get("status") if p.get("status") in STATUSES else "Open"
    budget = ""
    if str(p.get("budget", "")).strip():
        budget = str(parse_amount(p["budget"]))
    cur = str(p.get("currency", "")).strip().upper()
    if budget and not re.fullmatch(r"[A-Z]{3}", cur):
        raise RecordError("Enter the budget currency (3 letters, for example EUR).")
    projects = list_projects()
    rec = {"title": title, "client": str(p.get("client", "")).strip(), "status": status, "budget": budget,
           "currency": cur if budget else "", "notes": str(p.get("notes", "")).strip()}
    if p.get("id"):
        old = next((x for x in projects if x["id"] == p["id"]), None)
        if not old:
            raise RecordError("Project not found.")
        old.update(rec)
        rec = old
    else:
        rec.update(id=uuid.uuid4().hex[:10], created=now())
        projects.append(rec)
    projects.sort(key=lambda x: x["title"].lower())
    _save("projects.json", projects)
    return rec


def ensure_project(title, client=""):
    """Used when a proposal is generated: a project with this title and client, created once."""
    title = str(title or "").strip()
    if not title:
        return None
    for p in list_projects():
        if norm(p["title"]) == norm(title) and norm(p.get("client", "")) == norm(client):
            return p
    return save_project({"title": title, "client": client})


def delete_project(pid):
    """Deleting a project never deletes an invoice or a document: they just lose the label."""
    _save("projects.json", [p for p in list_projects() if p["id"] != pid])
    recs = _load("records.json", [])
    for r in recs:
        if r.get("project_id") == pid:
            r["project_id"] = ""
    _save("records.json", recs)
    docs = _load("docs.json", [])
    for d in docs:
        if d.get("project_id") == pid:
            d["project_id"] = ""
    _save("docs.json", docs)
    # uploaded files stay on disk and in the list, with no project
    fl = _load("project_files.json", [])
    for f in fl:
        if f["project_id"] == pid:
            f["project_id"] = ""
    _save("project_files.json", fl)


def link_document(number, pid):
    if pid and not get_project(pid):
        raise RecordError("Project not found.")
    docs = _load("docs.json", [])
    hit = False
    for d in docs:
        if d.get("number") == number:
            d["project_id"] = pid or ""
            hit = True
    if not hit:
        raise RecordError("Document not found.")
    _save("docs.json", docs)


# ---------------------------------------------------------------- records
def list_records():
    return _load("records.json", [])


def get_record(rid):
    return next((r for r in list_records() if r["id"] == rid), None)


def _target(rec, ext):
    kind = "Clients" if rec["direction"] == "income" else "Suppliers"
    base = clean_name("%s_%s_%s_%s%s" % (rec["date"], rec["party"], rec["number"] or "no-number", rec["amount"], rec["currency"]), 120)
    folder = "/".join([kind, clean_name(rec["party"]), rec["date"][:4]])
    return folder, base + ext


def _unique(folder, name, own=""):
    """A free name inside folder (own: the file that already has this name and may keep it)."""
    stem, ext = os.path.splitext(name)
    n, cand = 1, name
    while os.path.exists(archive_path(folder + "/" + cand)) and (folder + "/" + cand) != own:
        n += 1
        cand = "%s_%d%s" % (stem, n, ext)
    return cand


def _vat(value, total):
    """The VAT included in the total (optional), or an empty string."""
    if value is None or not str(value).strip():
        return ""
    v = parse_amount(value)
    if v > total:
        raise RecordError("The VAT is larger than the total.")
    return str(v)


def _clean(d, existing=None):
    direction = d.get("direction")
    if direction not in ("income", "expense"):
        raise RecordError("Choose income or expense.")
    party = str(d.get("party", "")).strip()
    if not party:
        raise RecordError("Enter the client." if direction == "income" else "Enter the supplier.")
    cur = str(d.get("currency", "")).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", cur):
        raise RecordError("Enter the currency (3 letters, for example EUR).")
    pid = str(d.get("project_id", "") or "")
    if pid and not get_project(pid):
        raise RecordError("Project not found.")
    cat = canonical_category(d.get("category", "")) if direction == "expense" else ""
    return {"direction": direction, "date": parse_date(d.get("date")), "party": party,
            "number": str(d.get("number", "")).strip(), "amount": str(parse_amount(d.get("amount"))), "currency": cur,
            "category": cat, "project_id": pid, "everyday": bool(d.get("everyday")) and not pid,
            "description": str(d.get("description", "")).strip(), "vat": _vat(d.get("vat"), parse_amount(d.get("amount"))),
            "party_tax": re.sub(r"[\s.\-]", "", str(d.get("party_tax", "") or "")).upper()[:20]}


def add_record(d, file_bytes=None, filename="", force=False, source="upload", ref=""):
    meta = _clean(d)
    digest, ext, rel = "", "", ""
    recs = list_records()
    if file_bytes:
        if len(file_bytes) > MAX_FILE:
            raise RecordError("That file is larger than 40 MB.")
        digest = sha256(file_bytes)
        dup = next((r for r in recs if r.get("sha256") == digest), None)
        if dup and not force:
            err = RecordError("This file is already filed (%s, %s)." % (dup["party"], dup["date"]))
            err.duplicate = dup["id"]
            raise err
        ext = os.path.splitext(filename or "")[1].lower()[:8]
    rec = dict(meta, id=uuid.uuid4().hex[:10], file="", original_name=os.path.basename(filename or ""), sha256=digest,
               source=source, ref=ref, created=now())
    if file_bytes:
        folder, name = _target(rec, ext)
        name = _unique(folder, name)
        os.makedirs(archive_path(folder), exist_ok=True)
        with open(archive_path(folder + "/" + name), "wb") as f:
            f.write(file_bytes)
        rec["file"] = folder + "/" + name
    recs.append(rec)
    _save("records.json", recs)
    return rec


def update_record(rid, d, file_bytes=None, filename=""):
    recs = list_records()
    rec = next((r for r in recs if r["id"] == rid), None)
    if not rec:
        raise RecordError("Invoice not found.")
    meta = _clean(d)
    if file_bytes:
        if len(file_bytes) > MAX_FILE:
            raise RecordError("That file is larger than 40 MB.")
        if rec["file"]:
            _remove_file(rec["file"])
        rec.update(file="", sha256=sha256(file_bytes), original_name=os.path.basename(filename or ""))
        ext = os.path.splitext(filename or "")[1].lower()[:8]
    else:
        ext = os.path.splitext(rec["file"])[1] if rec["file"] else ""
    old_rel = rec["file"]
    rec.update(meta)
    if file_bytes or old_rel:
        folder, name = _target(rec, ext)
        new_rel = folder + "/" + _unique(folder, name, own=old_rel)
        os.makedirs(archive_path(folder), exist_ok=True)
        if file_bytes:
            with open(archive_path(new_rel), "wb") as f:
                f.write(file_bytes)
        elif new_rel != old_rel and os.path.exists(archive_path(old_rel)):
            shutil.move(archive_path(old_rel), archive_path(new_rel))
            _prune(os.path.dirname(archive_path(old_rel)))
        rec["file"] = new_rel if (file_bytes or os.path.exists(archive_path(new_rel))) else old_rel
    _save("records.json", recs)
    return rec


def _prune(folder):
    """Remove folders left empty after a file moved, up to the archive root."""
    root = os.path.abspath(_cfg["archive"])
    folder = os.path.abspath(folder)
    while folder != root and folder.startswith(root) and os.path.isdir(folder) and not os.listdir(folder):
        os.rmdir(folder)
        folder = os.path.dirname(folder)


def _remove_file(rel):
    """Files are never deleted outright: they go to _Removed with the time of removal."""
    src = archive_path(rel)
    if not rel or not os.path.exists(src):
        return
    dest_dir = os.path.join(_cfg["archive"], "_Removed")
    os.makedirs(dest_dir, exist_ok=True)
    name = datetime.now().strftime("%Y%m%d-%H%M%S_") + os.path.basename(rel)
    shutil.move(src, os.path.join(dest_dir, name))
    _prune(os.path.dirname(src))


def delete_record(rid):
    recs = list_records()
    rec = next((r for r in recs if r["id"] == rid), None)
    if not rec:
        raise RecordError("Invoice not found.")
    if rec["file"]:
        _remove_file(rec["file"])
    _save("records.json", [r for r in recs if r["id"] != rid])


def register_generated(h, pdf_path):
    """An invoice or payment notice made by the Invoice tab becomes an income record (one per number)."""
    if not pdf_path or not os.path.exists(pdf_path):
        return None
    try:
        with open(pdf_path, "rb") as f:
            data = f.read()
        recs = list_records()
        old = next((r for r in recs if r.get("ref") == h["number"] and r.get("source") == "generated"), None)
        d = {"direction": "income", "date": h["date"], "party": h["client"], "number": h["number"],
             "amount": h["total"], "currency": h.get("currency", "") or "CHF", "project_id": h.get("project_id") or (old["project_id"] if old else ""),
             "everyday": old["everyday"] if old else False,
             "description": ("Payment notice, original invoice " + h["original_no"]) if h.get("original_no") else "Invoice"}
        if old:
            return update_record(old["id"], d, data, os.path.basename(pdf_path))
        return add_record(d, data, os.path.basename(pdf_path), force=True, source="generated", ref=h["number"])
    except (RecordError, OSError, KeyError):
        return None


def rename_party(kind, old, new):
    """Renames a client or supplier on every invoice and moves the files. If the new name exists, the two merge."""
    new = str(new or "").strip()
    if not new:
        raise RecordError("Enter the new name.")
    direction = "income" if kind == "client" else "expense"
    recs = list_records()
    n = 0
    for r in recs:
        if r["direction"] == direction and r["party"] == old:
            r["party"] = new
            n += 1
    _save("records.json", recs)
    for r in recs:
        if r["direction"] == direction and r["party"] == new and r["file"]:
            ext = os.path.splitext(r["file"])[1]
            folder, name = _target(r, ext)
            new_rel = folder + "/" + _unique(folder, name, own=r["file"])
            if new_rel != r["file"] and os.path.exists(archive_path(r["file"])):
                os.makedirs(archive_path(folder), exist_ok=True)
                shutil.move(archive_path(r["file"]), archive_path(new_rel))
                _prune(os.path.dirname(archive_path(r["file"])))
                r["file"] = new_rel
    _save("records.json", recs)
    return n


def parties(kind, client_names=()):
    direction = "income" if kind == "client" else "expense"
    names = {r["party"] for r in list_records() if r["direction"] == direction}
    if kind == "client":
        names |= {n for n in client_names if n}
    return sorted(names, key=str.lower)


# ---------------------------------------------------------------- categories you can type freely
def custom_categories():
    return [c for c in _load("categories.json", []) if str(c).strip()]


def all_categories():
    """Built-in list, then your own, then any category an invoice already uses. Spelling is not repeated."""
    out, seen = [], set()
    for c in CATEGORIES[:-1] + custom_categories() + sorted({r.get("category", "") for r in list_records()}, key=str.lower) + ["Other"]:
        c = str(c).strip()
        if c and norm(c) not in seen:
            seen.add(norm(c))
            out.append(c)
    return out


def canonical_category(cat):
    """The category as already spelled in the list; a new typed one is remembered and offered from then on."""
    cat = re.sub(r"\s+", " ", str(cat or "")).strip()[:60]
    if not cat:
        return ""
    for c in all_categories():
        if norm(c) == norm(cat):
            return c
    cc = custom_categories()
    cc.append(cat)
    _save("categories.json", cc)
    return cat


def category_counts():
    cnt = {}
    for r in list_records():
        if r.get("category"):
            cnt[r["category"]] = cnt.get(r["category"], 0) + 1
    custom = {norm(c) for c in custom_categories()}
    return [{"name": c, "count": cnt.get(c, 0), "builtin": norm(c) in {norm(x) for x in CATEGORIES}, "custom": norm(c) in custom} for c in all_categories()]


def category_edit(action, name="", new=""):
    name, new = str(name or "").strip(), re.sub(r"\s+", " ", str(new or "")).strip()[:60]
    cc = custom_categories()
    if action == "add":
        if not new:
            raise RecordError("Enter the category name.")
        canonical_category(new)
        return 0
    if action == "rename":
        if not name or not new:
            raise RecordError("Enter the new name.")
        recs, n = list_records(), 0
        for r in recs:
            if norm(r.get("category", "")) == norm(name):
                r["category"] = new
                n += 1
        _save("records.json", recs)
        cc = [c for c in cc if norm(c) != norm(name)]
        if norm(new) not in {norm(x) for x in CATEGORIES} | {norm(c) for c in cc}:
            cc.append(new)
        _save("categories.json", cc)
        return n
    if action == "remove":
        if any(norm(r.get("category", "")) == norm(name) for r in list_records()):
            raise RecordError("Invoices still use this category. Rename it instead.")
        if norm(name) in {norm(x) for x in CATEGORIES}:
            raise RecordError("Built-in categories cannot be removed.")
        _save("categories.json", [c for c in cc if norm(c) != norm(name)])
        return 0
    raise RecordError("Unknown action.")


def last_categories():
    """For every supplier, the category of the most recent invoice. Used to fill the field by itself."""
    best = {}
    for r in sorted(list_records(), key=lambda x: x["date"]):
        if r["direction"] == "expense" and r.get("category"):
            best[r["party"]] = r["category"]
    return best


# ---------------------------------------------------------------- supplier details (name, tax number, address)
def list_suppliers():
    return _load("suppliers.json", [])


def save_supplier(d):
    name = re.sub(r"\s+", " ", str(d.get("name", ""))).strip()
    if not name:
        raise RecordError("Enter the supplier name.")
    tax = re.sub(r"[\s.\-]", "", str(d.get("tax", "") or "")).upper()[:20]
    sup = list_suppliers()
    rec = next((x for x in sup if x.get("id") == d.get("id")), None) if d.get("id") else None
    if not rec:
        rec = next((x for x in sup if norm(x["name"]) == norm(name) or (tax and x.get("tax") == tax)), None)
    new = {"name": name, "tax": tax, "address": str(d.get("address", "")).strip(), "country": str(d.get("country", "")).strip().upper()[:2],
           "email": str(d.get("email", "")).strip(), "source": d.get("source", "")}
    if rec:
        rec.update({k: v for k, v in new.items() if v or k == "name"})
        out = rec
    else:
        out = dict(new, id=uuid.uuid4().hex[:10])
        sup.append(out)
    sup.sort(key=lambda x: x["name"].lower())
    _save("suppliers.json", sup)
    return out


# ---------------------------------------------------------------- change several invoices at once
def batch_update(ids, fields):
    """Applies the non-empty fields to every selected invoice. Files move to the new folder when the name changes."""
    ids = set(ids or [])
    if not ids:
        raise RecordError("Tick at least one invoice.")
    allowed = ("party", "category", "project_id", "direction", "currency", "date", "description")
    f = {k: v for k, v in (fields or {}).items() if k in allowed and str(v or "").strip() != ""}
    clear_project = bool((fields or {}).get("clear_project"))
    if not f and not clear_project and not (fields or {}).get("everyday") in (True, False):
        raise RecordError("Fill in at least one field to change.")
    if f.get("project_id") and not get_project(f["project_id"]):
        raise RecordError("Project not found.")
    n = 0
    for rid in ids:
        rec = get_record(rid)
        if not rec:
            continue
        d = dict(rec)
        for k, v in f.items():
            d[k] = v
        if clear_project:
            d["project_id"] = ""
        if "everyday" in (fields or {}) and (fields or {}).get("everyday") in (True, False):
            d["everyday"] = bool(fields["everyday"])
        update_record(rid, d)
        n += 1
    return n


# ---------------------------------------------------------------- check the archive
def check_archive():
    recs = list_records()
    problems, seen, dup = [], {}, []
    for r in recs:
        why = _verify(r)
        if why and not (why == "no file" and r["direction"] == "income"):
            problems.append({"id": r["id"], "party": r["party"], "date": r["date"], "number": r["number"], "problem": why})
        if r.get("sha256"):
            if r["sha256"] in seen:
                dup.append({"id": r["id"], "party": r["party"], "date": r["date"], "number": r["number"], "problem": "same file as %s %s" % (seen[r["sha256"]]["party"], seen[r["sha256"]]["date"])})
            seen[r["sha256"]] = r
    known = {r["file"] for r in recs if r.get("file")} | {f["file"] for f in list_files()}
    orphans = []
    for kind in ("Clients", "Suppliers", "Projects"):
        base = archive_path(kind)
        for b, _d, files in os.walk(base):
            for fn in files:
                rel = os.path.relpath(os.path.join(b, fn), _cfg["archive"]).replace("\\", "/")
                if rel not in known and not fn.startswith("."):
                    orphans.append(rel)
    return {"checked": len(recs), "problems": problems, "duplicates": dup, "orphans": orphans[:200], "orphan_count": len(orphans)}


# ---------------------------------------------------------------- files uploaded to a project (signed contracts and so on)
def list_files(pid=None):
    fl = _load("project_files.json", [])
    return [f for f in fl if not pid or f["project_id"] == pid]


def add_project_file(pid, file_bytes, filename, note=""):
    p = get_project(pid)
    if not p:
        raise RecordError("Project not found.")
    if not file_bytes:
        raise RecordError("Choose a file.")
    if len(file_bytes) > MAX_FILE:
        raise RecordError("That file is larger than 40 MB.")
    folder = "Projects/" + clean_name(p["title"])
    base = clean_name(os.path.splitext(os.path.basename(filename or "file"))[0], 100)
    ext = os.path.splitext(filename or "")[1].lower()[:8]
    name = _unique(folder, base + ext)
    os.makedirs(archive_path(folder), exist_ok=True)
    with open(archive_path(folder + "/" + name), "wb") as f:
        f.write(file_bytes)
    rec = {"id": uuid.uuid4().hex[:10], "project_id": pid, "name": os.path.basename(filename or name), "file": folder + "/" + name,
           "note": str(note or "").strip(), "added": now()}
    fl = _load("project_files.json", [])
    fl.append(rec)
    _save("project_files.json", fl)
    return rec


def delete_project_file(fid):
    fl = _load("project_files.json", [])
    rec = next((f for f in fl if f["id"] == fid), None)
    if not rec:
        raise RecordError("File not found.")
    _remove_file(rec["file"])
    _save("project_files.json", [f for f in fl if f["id"] != fid])


# ---------------------------------------------------------------- totals and search
def _sum(items):
    out = {}
    for r in items:
        out[r["currency"]] = out.get(r["currency"], Decimal("0")) + Decimal(r["amount"])
    return out


def project_summary(pid):
    p = get_project(pid)
    if not p:
        raise RecordError("Project not found.")
    recs = [r for r in list_records() if r.get("project_id") == pid]
    inc = _sum([r for r in recs if r["direction"] == "income"])
    exp = _sum([r for r in recs if r["direction"] == "expense"])
    cur = sorted(set(inc) | set(exp))
    margin = {c: inc.get(c, Decimal("0")) - exp.get(c, Decimal("0")) for c in cur}
    by_cat = {}
    for r in recs:
        if r["direction"] == "expense":
            k = (r.get("category") or "Other", r["currency"])
            by_cat[k] = by_cat.get(k, Decimal("0")) + Decimal(r["amount"])
    docs = [d for d in _load("docs.json", []) if d.get("project_id") == pid]
    s = lambda m: {k: str(v) for k, v in sorted(m.items())}
    return {"project": p, "income": s(inc), "expenses": s(exp), "margin": s(margin),
            "by_category": [{"category": k[0], "currency": k[1], "amount": str(v)} for k, v in sorted(by_cat.items())],
            "invoices": len(recs), "documents": len(docs) + len(list_files(pid)),
            "missing_receipts": sum(1 for r in recs if r["direction"] == "expense" and not r["file"])}


def _haystack(*parts):
    return norm(" ".join(str(p or "") for p in parts))


def search(q="", typ="", party="", project="", category="", date_from="", date_to="", everyday=False,
           no_receipt=False, currency="", limit=500):
    """One list for invoices and generated documents. typ: '' (all), income, expense, invoices, documents, or a
    document code (PROP, CLSHT, ...). project: '' (any), 'none' (no project) or a project id."""
    labels = _cfg["labels"]
    projects = {p["id"]: p for p in list_projects()}
    words = norm(q).split()
    out = []
    want_inv = typ in ("", "income", "expense", "invoices")
    want_doc = typ in ("", "documents") or typ in labels
    if want_inv:
        for r in list_records():
            if typ in ("income", "expense") and r["direction"] != typ:
                continue
            out.append({"kind": "invoice", "id": r["id"], "direction": r["direction"], "date": r["date"],
                        "type": "Income" if r["direction"] == "income" else "Expense", "party": r["party"],
                        "number": r["number"], "amount": r["amount"], "currency": r["currency"],
                        "category": r.get("category", ""), "project_id": r.get("project_id", ""),
                        "everyday": r.get("everyday", False), "file": r["file"], "has_file": bool(r["file"]),
                        "description": r.get("description", ""), "source": r.get("source", "")})
    if want_doc:
        for d in _load("docs.json", []):
            if typ in labels and d.get("code") != typ:
                continue
            f = d.get("form") or {}
            out.append({"kind": "document", "id": d["number"], "date": (d.get("saved") or "")[:10],
                        "type": labels.get(d.get("code"), d.get("code", "")), "code": d.get("code", ""),
                        "party": f.get("client") or d.get("label", ""), "number": d["number"], "amount": "", "currency": "",
                        "category": "", "project_id": d.get("project_id", ""), "everyday": False, "file": d.get("file", ""),
                        "has_file": bool(d.get("file")), "description": d.get("label", ""), "source": "generated"})
    if typ in ("", "documents", "files"):
        for f in _load("project_files.json", []):
            out.append({"kind": "file", "id": f["id"], "date": f["added"][:10], "type": "Uploaded file", "party": f["name"],
                        "number": "", "amount": "", "currency": "", "category": "", "project_id": f.get("project_id", ""),
                        "everyday": False, "file": f["file"], "has_file": True, "description": f.get("note", ""), "source": "upload"})
    res = []
    for it in out:
        it["project"] = projects.get(it["project_id"], {}).get("title", "")
        if project == "none" and it["project_id"]:
            continue
        if project and project != "none" and it["project_id"] != project:
            continue
        if party and norm(party) not in norm(it["party"]):
            continue
        if category and it["category"] != category:
            continue
        if currency and it["currency"] != currency.upper():
            continue
        if date_from and it["date"] < date_from:
            continue
        if date_to and it["date"] > date_to:
            continue
        if everyday and not it["everyday"]:
            continue
        if no_receipt and not (it["kind"] == "invoice" and it["direction"] == "expense" and not it["has_file"]):
            continue
        if words:
            h = _haystack(it["party"], it["number"], it["description"], it["category"], it["project"], it["type"],
                          it["amount"], it["currency"], os.path.basename(it["file"]), it["date"])
            if not all(w in h for w in words):
                continue
        res.append(it)
    res.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    return res[:limit]


# ---------------------------------------------------------------- exports
def _verify(rec):
    """None when the stored file is intact, else a short reason."""
    if not rec["file"]:
        return "no file"
    p = archive_path(rec["file"])
    if not os.path.exists(p):
        return "file missing"
    if rec.get("sha256"):
        with open(p, "rb") as f:
            if sha256(f.read()) != rec["sha256"]:
                return "file changed since it was filed"
    return None


def _export_name(prefix):
    return os.path.join(_cfg["exports"], "%s_%s.zip" % (prefix, datetime.now().strftime("%Y%m%d-%H%M%S")))


def _sheet(wb, title, header, rows):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows:
        ws.append(r)
    for i, h in enumerate(header, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = max(12, min(48, len(str(h)) + 6))
    ws.freeze_panes = "A2"
    return ws


def _wb_bytes(wb):
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def accounting_export(date_from, date_to, direction="both"):
    """A zip for the accounting firm: only invoices, income and expenses, by month, plus an Excel list."""
    from openpyxl import Workbook
    d1, d2 = parse_date(date_from), parse_date(date_to)
    if d2 < d1:
        raise RecordError("The end date is before the start date.")
    recs = [r for r in list_records() if d1 <= r["date"] <= d2 and (direction == "both" or r["direction"] == direction)]
    if not recs:
        raise RecordError("There are no invoices in that period.")
    recs.sort(key=lambda r: (r["direction"], r["date"], r["party"]))
    path = _export_name("Accounting_%s_to_%s" % (d1, d2))
    wb, problems, rows = Workbook(), [], {"income": [], "expense": []}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for r in recs:
            sub = ("Income" if r["direction"] == "income" else "Expenses") + "/" + r["date"][:7]
            zipped = ""
            bad = _verify(r)
            if r["file"] and not bad:
                zipped = sub + "/" + os.path.basename(r["file"])
                z.write(archive_path(r["file"]), zipped)
            elif r["file"] or r["direction"] == "income":
                problems.append([r["date"], r["party"], r["number"], bad or "no file"])
            rows[r["direction"]].append([r["date"], r["party"], r["number"], float(r["amount"]), r["currency"],
                                         r.get("category", ""), r.get("description", ""), zipped or "(no file)"])
        _sheet(wb, "Income", ["Date", "Client", "Invoice number", "Amount", "Currency", "Category", "Description", "File"], rows["income"])
        _sheet(wb, "Expenses", ["Date", "Supplier", "Invoice number", "Amount", "Currency", "Category", "Description", "File"], rows["expense"])
        if problems:
            _sheet(wb, "Check", ["Date", "Name", "Invoice number", "Problem"], problems)
        z.writestr("Index.xlsx", _wb_bytes(wb))
    return {"path": path, "file": os.path.basename(path), "count": len(recs), "problems": problems}


def project_export(pid, mode="internal", documents=True, income=True, expenses=True):
    """A zip for one project. internal: with costs and margin. external: documents and issued invoices only."""
    from openpyxl import Workbook
    p = get_project(pid)
    if not p:
        raise RecordError("Project not found.")
    external = mode == "external"
    recs = [r for r in list_records() if r.get("project_id") == pid]
    docs = [d for d in _load("docs.json", []) if d.get("project_id") == pid]
    path = _export_name("Project_%s" % clean_name(p["title"], 40).replace(" ", "_"))
    wb, problems = Workbook(), []
    info = [["Project", p["title"]], ["Client", p.get("client", "")], ["Status", p["status"]]]
    inv_rows = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        if documents:
            drows = []
            for d in sorted(docs, key=lambda x: x.get("saved", "")):
                src = os.path.join(_cfg["docs"], os.path.basename(d.get("file", "")))
                ok = d.get("file") and os.path.exists(src)
                if ok:
                    z.write(src, "Documents/" + os.path.basename(src))
                else:
                    problems.append([d.get("number", ""), "document file missing"])
                drows.append([(d.get("saved") or "")[:10], _cfg["labels"].get(d.get("code"), d.get("code", "")), d["number"],
                              d.get("label", ""), os.path.basename(d.get("file", ""))])
            for f in list_files(pid):
                if os.path.exists(archive_path(f["file"])):
                    z.write(archive_path(f["file"]), "Documents/Uploaded/" + os.path.basename(f["file"]))
                    drows.append([f["added"][:10], "Uploaded file", "", f.get("note", ""), os.path.basename(f["file"])])
                else:
                    problems.append([f["name"], "file missing"])
            _sheet(wb, "Documents", ["Date", "Type", "Number", "Label", "File"], drows)
        for r in sorted(recs, key=lambda x: (x["date"], x["party"])):
            if r["direction"] == "income" and not income:
                continue
            if r["direction"] == "expense" and (external or not expenses):
                continue
            folder = "Invoices/" + ("Income" if r["direction"] == "income" else "Expenses")
            bad = _verify(r)
            zipped = ""
            if r["file"] and not bad:
                zipped = folder + "/" + os.path.basename(r["file"])
                z.write(archive_path(r["file"]), zipped)
            elif r["file"]:
                problems.append([r["number"], bad])
            row = [r["date"], "Income" if r["direction"] == "income" else "Expense", r["party"], r["number"], float(r["amount"]),
                   r["currency"], zipped or "(no file)"]
            if not external:
                row.insert(6, r.get("category", ""))
            inv_rows.append(row)
        head = ["Date", "Type", "Name", "Invoice number", "Amount", "Currency", "File"]
        if not external:
            head.insert(6, "Category")
        _sheet(wb, "Invoices", head, inv_rows)
        if not external:
            s = project_summary(pid)
            rows = [["Budget", p["budget"] + " " + p["currency"] if p.get("budget") else ""]]
            for label, key in (("Income", "income"), ("Expenses", "expenses"), ("Margin", "margin")):
                for cur, amt in s[key].items():
                    rows.append([label + " " + cur, float(amt)])
            for c in s["by_category"]:
                rows.append(["Expenses: %s (%s)" % (c["category"], c["currency"]), float(c["amount"])])
            _sheet(wb, "Summary", ["Item", "Value"], info + rows)
        else:
            _sheet(wb, "Summary", ["Item", "Value"], info)
        if problems:
            _sheet(wb, "Check", ["Item", "Problem"], problems)
        z.writestr("Index.xlsx", _wb_bytes(wb))
    return {"path": path, "file": os.path.basename(path), "mode": mode, "problems": problems,
            "documents": (len(docs) + len(list_files(pid))) if documents else 0, "invoices": len(inv_rows)}


# ================================================================ taxes: regions, VAT rates, obligations (V2.1.0)
# Kept in this file on purpose: the update installer of V2.0.0 only accepts the files it already knows.
import calendar
import json as _json
import urllib.request as _urlreq

EU27 = {"AT": ("Austria", 20), "BE": ("Belgium", 21), "BG": ("Bulgaria", 20), "HR": ("Croatia", 25), "CY": ("Cyprus", 19),
        "CZ": ("Czechia", 21), "DK": ("Denmark", 25), "EE": ("Estonia", 24), "FI": ("Finland", 25.5), "FR": ("France", 20),
        "DE": ("Germany", 19), "GR": ("Greece", 24), "HU": ("Hungary", 27), "IE": ("Ireland", 23), "IT": ("Italy", 22),
        "LV": ("Latvia", 21), "LT": ("Lithuania", 21), "LU": ("Luxembourg", 17), "MT": ("Malta", 18), "NL": ("Netherlands", 21),
        "PL": ("Poland", 23), "PT": ("Portugal", 23), "RO": ("Romania", 21), "SK": ("Slovakia", 23), "SI": ("Slovenia", 22),
        "ES": ("Spain", 21), "SE": ("Sweden", 25)}
OTHER_KNOWN = {"NO": ("Norway", 25), "IS": ("Iceland", 24), "LI": ("Liechtenstein", 8.1), "CH": ("Switzerland", 8.1), "GB": ("United Kingdom", 20)}
EEA_EXTRA = {"NO", "IS", "LI"}
RATES_TABLE_DATE = "January 2026"


def region_of(code):
    c = str(code or "").strip().upper()
    if c in EU27:
        return "EU"
    if c in EEA_EXTRA:
        return "EEA"
    if c == "CH":
        return "CH"
    return "INTL" if c else ""


def country_list():
    live = _load("rates.json", {})
    out = []
    for code, (name, rate) in sorted({**EU27, **OTHER_KNOWN}.items(), key=lambda kv: kv[1][0]):
        lv = (live.get("rates") or {}).get(code)
        out.append({"code": code, "name": name, "region": region_of(code), "standard": lv if lv is not None else rate,
                    "live": lv is not None})
    out.append({"code": "XX", "name": "Another country", "region": "INTL", "standard": None, "live": False})
    return {"countries": out, "table_date": RATES_TABLE_DATE, "fetched": live.get("fetched", "")}


def refresh_rates(timeout=8):
    """Reads the standard VAT rates from the European Commission database (TEDB). Never raises: on any problem the
    shipped table stays in use. Not yet verified against the live service in V2.1.0."""
    import re as _re
    wsdl = "https://ec.europa.eu/taxation_customs/tedb/ws/VatRetrievalService.wsdl"
    try:
        w = _urlreq.urlopen(wsdl, timeout=timeout).read().decode("utf-8", "replace")
        m = _re.search(r'location="(https?://[^"]+)"', w)
        endpoint = m.group(1) if m else "https://ec.europa.eu/taxation_customs/tedb/ws/VatRetrievalService"
        isos = "".join("<urn1:isoCode>%s</urn1:isoCode>" % c for c in EU27)
        env = ('<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
               'xmlns:urn="urn:ec.europa.eu:taxud:tedb:services:v1:IVatRetrievalService" '
               'xmlns:urn1="urn:ec.europa.eu:taxud:tedb:services:v1:IVatRetrievalService:types"><soapenv:Header/><soapenv:Body>'
               '<urn:retrieveVatRatesReqMsg><urn1:memberStates>%s</urn1:memberStates><urn1:situationOn>%s</urn1:situationOn>'
               '</urn:retrieveVatRatesReqMsg></soapenv:Body></soapenv:Envelope>') % (isos, date.today().isoformat())
        req = _urlreq.Request(endpoint, data=env.encode("utf-8"), headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": ""})
        xml = _urlreq.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
    except Exception as e:
        return {"ok": False, "error": "Could not reach the EU database: %s" % str(e)[:120]}
    rates = parse_rates(xml)
    if len(rates) < 20:
        return {"ok": False, "error": "The EU database answered, but the rates could not be read."}
    _save("rates.json", {"rates": rates, "fetched": date.today().isoformat()})
    return {"ok": True, "count": len(rates)}


def parse_rates(xml):
    """Standard rates out of a TEDB answer: {ISO code: percent}."""
    import re as _re
    out = {}
    for block in _re.findall(r"<(?:\w+:)?vatRateResults>(.*?)</(?:\w+:)?vatRateResults>", xml, _re.S):
        ms = _re.search(r"<(?:\w+:)?memberState>\s*([A-Z]{2})\s*<", block)
        tp = _re.search(r"<(?:\w+:)?type>\s*STANDARD\s*<", block)
        val = _re.search(r"<(?:\w+:)?value>\s*([0-9]+(?:\.[0-9]+)?)\s*<", block)
        if ms and tp and val:
            out[ms.group(1)] = float(val.group(1))
    return out


TREATMENT_TEXT = {
    "reverse_charge": {"en": "Reverse charge: VAT to be accounted for by the customer.",
                       "fr": "Autoliquidation : la TVA est due par le preneur.",
                       "pt": "Autoliquidação do IVA: imposto devido pelo adquirente.",
                       "es": "Inversión del sujeto pasivo: el IVA debe ser declarado por el destinatario."},
    "outside_scope": {"en": "Not subject to VAT in %(country)s: service to a business customer established outside the EU.",
                      "fr": "Non soumis à la TVA en %(country)s : prestation à un client professionnel établi hors de l'UE.",
                      "pt": "Não sujeito a IVA em %(country)s: prestação de serviços a cliente empresarial estabelecido fora da UE.",
                      "es": "No sujeto a IVA en %(country)s: prestación de servicios a un cliente empresarial establecido fuera de la UE."},
    "not_registered": {"en": "VAT not charged: the issuer is not registered for VAT.",
                       "fr": "TVA non facturée : l'émetteur n'est pas assujetti à la TVA.",
                       "pt": "IVA não liquidado: o emitente não está registado para efeitos de IVA.",
                       "es": "IVA no repercutido: el emisor no está registrado a efectos de IVA."},
}


def vat_suggest(profile, client_country, business):
    """A suggestion, never a decision. profile: reg_country, vat_registered, vat_rates (text). Returns a dict with
    treatment, a short explanation key, optional rate, optional wording per language and an optional code."""
    ic = str(profile.get("reg_country", "")).upper()
    cc = str(client_country or "").upper()
    ir, cr = region_of(ic), region_of(cc)
    name = ({**EU27, **OTHER_KNOWN}.get(ic) or ("your country",))[0]
    cl = country_list()["countries"]
    std = next((c["standard"] for c in cl if c["code"] == ic), None)
    if not ic:
        return {"treatment": "unknown", "why": "Choose your country in Setup first."}
    if not profile.get("vat_registered"):
        return {"treatment": "not_registered", "why": "You are not registered for VAT.", "wording": TREATMENT_TEXT["not_registered"]}
    if cc == ic:
        return {"treatment": "domestic", "why": "Same country as you: your domestic VAT applies.", "rate": ("%g" % std) if std is not None else ""}
    if ir != "EU":
        return {"treatment": "confirm", "why": "Foreign client. The rule depends on your country and the service. Confirm with your accountant."}
    if cr == "EU" and business:
        return {"treatment": "eu_b2b", "why": "Business client in another EU country with a valid VAT number: the customer accounts for the VAT.",
                "wording": TREATMENT_TEXT["reverse_charge"]}
    if cr == "EU":
        return {"treatment": "eu_b2c", "why": "Private client in the EU. Your domestic VAT normally applies, with special rules for some services. Confirm with your accountant.",
                "rate": ("%g" % std) if std is not None else ""}
    if business:
        w = {k: v % {"country": name} for k, v in TREATMENT_TEXT["outside_scope"].items()}
        return {"treatment": "non_eu_b2b", "why": "Business client outside the EU: the service is normally taxed where the client is.", "wording": w,
                "code": "M40" if ic == "PT" else ""}
    return {"treatment": "non_eu_b2c", "why": "Private client outside the EU. The rule depends on the service. Confirm with your accountant."}


def vies_check(country, number, timeout=8):
    """Asks the EU VAT number service (VIES). Never raises. The answer is stored with its date as proof of the check."""
    import re as _re
    cc = str(country or "").upper()
    cc = "EL" if cc == "GR" else cc
    num = _re.sub(r"[^0-9A-Za-z]", "", str(number or ""))
    if num.upper().startswith(cc):
        num = num[len(cc):]
    if cc not in {("EL" if k == "GR" else k) for k in EU27} or not num:
        return {"ok": False, "error": "Enter an EU country and a VAT number."}
    url = "https://ec.europa.eu/taxation_customs/vies/rest-api/ms/%s/vat/%s" % (cc, num)
    try:
        d = _json.loads(_urlreq.urlopen(_urlreq.Request(url, headers={"Accept": "application/json"}), timeout=timeout).read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "error": "The VAT number service could not be reached (%s). Try again later." % str(e)[:80]}
    valid = d.get("isValid", d.get("valid"))
    if valid is None:
        return {"ok": False, "error": "The VAT number service gave an answer that could not be read."}
    rec = {"country": cc, "number": num, "valid": bool(valid), "name": str(d.get("name", "") or ""), "date": date.today().isoformat()}
    log = _load("vies.json", [])
    log.insert(0, rec)
    _save("vies.json", log[:500])
    return dict(rec, ok=True)


# ---------------------------------------------------------------- obligations calendar
def _add_months(y, m, n):
    t = (y * 12 + (m - 1)) + n
    return t // 12, t % 12 + 1


def _due(y, m, day):
    last = calendar.monthrange(y, m)[1]
    return date(y, m, last if not day or day > last else day)


def tax_profile_ok(s):
    return bool(str(s.get("reg_country", "")).strip())


def tax_items(s, year):
    """Every obligation for the periods of this year: built-in rules for Portugal plus the user's own lines."""
    out = []
    cc = str(s.get("reg_country", "")).upper()
    if cc == "PT" and s.get("vat_registered"):
        if s.get("vat_period") == "monthly":
            for m in range(1, 13):
                y2, m2 = _add_months(year, m, 2)
                out.append(("iva", "IVA periodic return (Portal das Finanças)", "%d-%02d" % (year, m), _due(y2, m2, 20), True))
        else:
            for q in range(1, 5):
                y2, m2 = _add_months(year, q * 3, 2)
                out.append(("iva", "IVA periodic return (Portal das Finanças)", "%d-Q%d" % (year, q), _due(y2, m2, 20), True))
    if cc == "PT" and s.get("entity_type") == "independent":
        for q in range(1, 5):
            y2, m2 = _add_months(year, q * 3, 1)
            out.append(("ss", "Segurança Social quarterly declaration (Segurança Social Direta)", "%d-Q%d" % (year, q), _due(y2, m2, 0), False))
    if cc == "PT" and s.get("tax_track_saft"):
        for m in range(1, 13):
            y2, m2 = _add_months(year, m, 1)
            out.append(("saft", "Invoices communicated to the AT (certified program)", "%d-%02d" % (year, m), _due(y2, m2, 5), True))
    for c in _load("tax_custom.json", []):
        freq = c.get("freq")
        off = int(c.get("offset", 1))
        day = int(c.get("day", 0))
        if freq == "monthly":
            for m in range(1, 13):
                y2, m2 = _add_months(year, m, off)
                out.append(("c" + c["id"], c["title"], "%d-%02d" % (year, m), _due(y2, m2, day), False))
        elif freq == "quarterly":
            for q in range(1, 5):
                y2, m2 = _add_months(year, q * 3, off)
                out.append(("c" + c["id"], c["title"], "%d-Q%d" % (year, q), _due(y2, m2, day), False))
        else:
            mm = min(12, max(1, int(c.get("month", 12))))
            y2, m2 = _add_months(year, mm, off)
            out.append(("c" + c["id"], c["title"], "%d" % year, _due(y2, m2, day), False))
    return out


def tax_list(s, year, today=None):
    today = today or date.today()
    state = _load("taxes.json", {})
    start = str(s.get("tax_start", "") or "")
    rows = []
    for tmpl, title, period, due, nominal in tax_items(s, year):
        key = "%s:%s" % (tmpl, period)
        st = state.get(key, {})
        d = st.get("due") or due.isoformat()
        if start and d < start and not st:
            continue
        status = st.get("status", "todo")
        left = (date.fromisoformat(d) - today).days
        rows.append({"key": key, "tmpl": tmpl, "title": title, "period": period, "due": d, "nominal": nominal and not st.get("due"),
                     "status": status, "filed_on": st.get("filed_on", ""), "amount": st.get("amount", ""), "note": st.get("note", ""),
                     "receipt": st.get("receipt", ""), "days": left, "overdue": status == "todo" and left < 0})
    rows.sort(key=lambda r: (r["due"], r["title"]))
    return rows


def tax_update(key, d):
    state = _load("taxes.json", {})
    st = state.get(key, {})
    if "status" in d:
        if d["status"] not in ("todo", "filed", "paid"):
            raise RecordError("Choose to do, filed or paid.")
        st["status"] = d["status"]
        if d["status"] != "todo" and not st.get("filed_on"):
            st["filed_on"] = date.today().isoformat()
    if "filed_on" in d:
        st["filed_on"] = parse_date(d["filed_on"]) if str(d["filed_on"]).strip() else ""
    if "due" in d and str(d["due"]).strip():
        st["due"] = parse_date(d["due"])
    if "amount" in d:
        st["amount"] = str(parse_amount(d["amount"])) if str(d["amount"]).strip() else ""
    if "note" in d:
        st["note"] = str(d["note"] or "").strip()
    st.setdefault("status", "todo")
    state[key] = st
    _save("taxes.json", state)
    return st


def tax_receipt(key, file_bytes, filename):
    if not file_bytes:
        raise RecordError("Choose a file.")
    if len(file_bytes) > MAX_FILE:
        raise RecordError("That file is larger than 40 MB.")
    state = _load("taxes.json", {})
    st = state.get(key, {"status": "todo"})
    year = key.split(":")[1][:4]
    if st.get("receipt"):
        _remove_file(st["receipt"])
    ext = os.path.splitext(filename or "")[1].lower()[:8]
    folder = "Taxes/" + year
    name = _unique(folder, clean_name(key.replace(":", "_"), 60) + ext)
    os.makedirs(archive_path(folder), exist_ok=True)
    with open(archive_path(folder + "/" + name), "wb") as f:
        f.write(file_bytes)
    st["receipt"] = folder + "/" + name
    state[key] = st
    _save("taxes.json", state)
    return st


def tax_receipt_remove(key):
    state = _load("taxes.json", {})
    st = state.get(key)
    if st and st.get("receipt"):
        _remove_file(st["receipt"])
        st["receipt"] = ""
        _save("taxes.json", state)


def tax_custom_save(c):
    title = str(c.get("title", "")).strip()
    if not title:
        raise RecordError("Enter a name for the obligation.")
    if c.get("freq") not in ("monthly", "quarterly", "yearly"):
        raise RecordError("Choose monthly, quarterly or yearly.")
    try:
        rec = {"title": title, "freq": c["freq"], "day": max(0, min(31, int(c.get("day", 0) or 0))),
               "offset": max(0, min(12, int(c.get("offset", 1) or 0))), "month": max(1, min(12, int(c.get("month", 12) or 12)))}
    except ValueError:
        raise RecordError("Day and months must be numbers.")
    lst = _load("tax_custom.json", [])
    old = next((x for x in lst if x["id"] == c.get("id")), None)
    if old:
        old.update(rec)
        rec = old
    else:
        rec["id"] = uuid.uuid4().hex[:8]
        lst.append(rec)
    _save("tax_custom.json", lst)
    return rec


def tax_custom_delete(cid):
    _save("tax_custom.json", [x for x in _load("tax_custom.json", []) if x["id"] != cid])


def tax_upcoming(s, days=14, today=None):
    today = today or date.today()
    rows = []
    for y in (today.year - 1, today.year, today.year + 1):
        rows += tax_list(s, y, today)
    return [r for r in rows if r["status"] == "todo" and r["days"] <= days][:8]


def vat_workpaper(date_from, date_to):
    """Invoices and expenses of a period with their VAT, as an Excel file. A help for the person filing the return."""
    from openpyxl import Workbook
    d1, d2 = parse_date(date_from), parse_date(date_to)
    if d2 < d1:
        raise RecordError("The end date is before the start date.")
    recs = sorted([r for r in list_records() if d1 <= r["date"] <= d2], key=lambda r: (r["direction"], r["date"]))
    if not recs:
        raise RecordError("There are no invoices in that period.")
    wb = Workbook()
    tot = {}
    for direction, title, who in (("income", "Sales", "Client"), ("expense", "Purchases", "Supplier")):
        rows = []
        for r in (x for x in recs if x["direction"] == direction):
            amt = Decimal(r["amount"])
            vat = Decimal(r["vat"]) if r.get("vat") else None
            rows.append([r["date"], r["party"], r["number"], r["currency"], float(amt), float(vat) if vat is not None else "",
                         float(amt - vat) if vat is not None else "", "(no VAT entered)" if vat is None else ""])
            if vat is not None:
                k = (direction, r["currency"])
                tot[k] = tot.get(k, Decimal("0")) + vat
        _sheet(wb, title, ["Date", who, "Invoice number", "Currency", "Total", "VAT included", "Net", "Check"], rows)
    summ = []
    for cur in sorted({k[1] for k in tot}):
        out_v, in_v = tot.get(("income", cur), Decimal("0")), tot.get(("expense", cur), Decimal("0"))
        summ.append([cur, float(out_v), float(in_v), float(out_v - in_v)])
    summ.append([])
    summ.append(["This is a worksheet, not the return. Only invoices with a VAT amount are counted. Amounts in a currency other than EUR must be converted with the rate of the original invoice."])
    _sheet(wb, "Summary", ["Currency", "VAT on sales", "VAT on purchases", "Difference"], summ)
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])
    path = _export_name("VAT_worksheet_%s_to_%s" % (d1, d2)).replace(".zip", ".xlsx")
    wb.save(path)
    return {"path": path, "file": os.path.basename(path), "count": len(recs)}
