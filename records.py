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
              "Insurance", "Other"]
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
    cat = str(d.get("category", "")).strip() if direction == "expense" else ""
    return {"direction": direction, "date": parse_date(d.get("date")), "party": party,
            "number": str(d.get("number", "")).strip(), "amount": str(parse_amount(d.get("amount"))), "currency": cur,
            "category": cat, "project_id": pid, "everyday": bool(d.get("everyday")) and not pid,
            "description": str(d.get("description", "")).strip()}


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
