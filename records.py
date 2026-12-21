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
STATUSES = ["Open", "Done", "Archived", "Declined"]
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
    if not d.is_finite():
        raise RecordError("The amount is not a valid number.")
    if d < 0:
        raise RecordError("The amount cannot be negative.")
    if d >= Decimal("1000000000000"):
        raise RecordError("The amount is too large.")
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
# V3.0.0: the invoices live in the archive (arc_core). Production Studio sets this to read them there, so the Taxes
# tab (VAT worksheet, deadlines) keeps working on the new archive.
LIST_HOOK = None


def list_records():
    if LIST_HOOK:
        try:
            return LIST_HOOK()
        except Exception as e:
            print("archive invoices not readable, using the old list:", repr(e), flush=True)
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
    party = re.sub(r"\s+", " ", str(d.get("party", ""))).strip()[:150]
    if not party:
        raise RecordError("Enter the client." if direction == "income" else "Enter the supplier.")
    cur = str(d.get("currency", "")).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", cur):
        raise RecordError("Enter the currency (3 letters, for example EUR).")
    pid = str(d.get("project_id", "") or "")
    if pid and not get_project(pid):
        raise RecordError("Project not found.")
    cat = canonical_category(d.get("category", "")) if direction == "expense" else ""
    out = {"direction": direction, "date": parse_date(d.get("date")), "party": party,
           "number": str(d.get("number", "")).strip(), "amount": str(parse_amount(d.get("amount"))), "currency": cur,
           "category": cat, "project_id": pid, "everyday": bool(d.get("everyday")) and not pid,
           "description": str(d.get("description", "")).strip(), "vat": _vat(d.get("vat"), parse_amount(d.get("amount"))),
           "party_tax": re.sub(r"[\s.\-]", "", str(d.get("party_tax", "") or "")).upper()[:20]}
    if "paid" in d:                                   # paid (expense) or received (income); left alone when not sent
        out["paid"] = bool(d.get("paid"))
    if "atcud" in d:
        out["atcud"] = re.sub(r"\s", "", str(d.get("atcud", "") or "")).upper()[:40]
    return out


ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".xlsx", ".xls", ".csv", ".docx", ".doc", ".txt", ".xml", ".zip", ".odt", ".ods"}
_MAGIC = {".pdf": (b"%PDF",), ".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8",), ".jpeg": (b"\xff\xd8",)}


def check_upload(file_bytes, filename):
    """A file kept in the archive must be a document type: the Open button would otherwise start whatever it is."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise RecordError("This kind of file cannot be filed (%s). Use PDF, a picture or an office document." % (ext or "no extension"))
    magic = _MAGIC.get(ext)
    if magic and not file_bytes.lstrip(b"\xef\xbb\xbf \r\n\t")[:8].startswith(magic):
        raise RecordError("This file is not really a %s file. Check that it is not damaged." % ext[1:].upper())


def add_record(d, file_bytes=None, filename="", force=False, source="upload", ref=""):
    meta = _clean(d)
    if file_bytes:
        check_upload(file_bytes, filename)
    meta.setdefault("paid", False)
    meta.setdefault("atcud", "")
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
        check_upload(file_bytes, filename)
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
    if not f and not clear_project and not (fields or {}).get("everyday") in (True, False) and not (fields or {}).get("paid") in (True, False):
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
        if (fields or {}).get("paid") in (True, False):
            d["paid"] = bool(fields["paid"])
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


def payment_candidates(amount="", party="", date_s="", limit=8):
    """Invoices a payment proof could settle: the open ones first, the closest amount and name at the top."""
    try:
        amt = parse_amount(amount) if str(amount or "").strip() else None
    except RecordError:
        amt = None
    pn = norm(party or "")
    out = []
    for r in list_records():
        score = 0
        if amt is not None and abs(Decimal(str(r.get("amount") or "0")) - amt) < Decimal("0.01"):
            score += 4
        rn = norm(r.get("party", ""))
        if pn and rn and (pn in rn or rn in pn):
            score += 3
        if not r.get("paid"):
            score += 2
        if date_s and r.get("date") and r["date"] <= date_s:
            score += 1
        out.append((score, r))
    out.sort(key=lambda x: (-x[0], x[1].get("date", "")), reverse=False)
    return [{"id": r["id"], "party": r["party"], "number": r.get("number", ""), "amount": r["amount"], "currency": r["currency"], "date": r["date"],
             "direction": r["direction"], "paid": bool(r.get("paid")), "score": sc} for sc, r in out[:limit] if sc >= 2]


def attach_payment(rid, file_bytes, filename, paid_date="", mark_paid=True):
    """Keeps a payment proof (bank transfer, receipt of payment) with the invoice it settles."""
    recs = list_records()
    rec = next((r for r in recs if r["id"] == rid), None)
    if not rec:
        raise RecordError("Invoice not found.")
    check_upload(file_bytes, filename)
    if len(file_bytes) > MAX_FILE:
        raise RecordError("That file is larger than 40 MB.")
    ext = os.path.splitext(filename or "")[1].lower()[:8]
    folder = "Payments/" + clean_name(rec["party"])
    name = _unique(folder, clean_name("%s_%s_%s" % (paid_date or rec["date"], rec.get("number") or "payment", rec["amount"]), 110) + ext)
    os.makedirs(archive_path(folder), exist_ok=True)
    with open(archive_path(folder + "/" + name), "wb") as f:
        f.write(file_bytes)
    if rec.get("payment_file"):
        _remove_file(rec["payment_file"])
    rec["payment_file"] = folder + "/" + name
    if paid_date:
        rec["paid_date"] = parse_date(paid_date)
    if mark_paid:
        rec["paid"] = True
    _save("records.json", recs)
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


CHECKS = ("no_amount", "no_tax", "no_number", "no_file", "unpaid", "repeated", "unassigned")


def _flags(rec, dupes):
    """What is missing or doubtful on one invoice. 'repeated': the same party and number twice."""
    f = []
    try:
        if float(rec.get("amount") or 0) == 0:
            f.append("no_amount")
    except ValueError:
        f.append("no_amount")
    if not rec.get("party_tax"):
        f.append("no_tax")
    if not str(rec.get("number") or "").strip():
        f.append("no_number")
    if not rec.get("file"):
        f.append("no_file")
    if not rec.get("paid"):
        f.append("unpaid")
    key = (norm(rec.get("party")), norm(rec.get("number")), rec.get("direction"))
    if key[1] and dupes.get(key, 0) > 1:
        f.append("repeated")
    if rec.get("direction") == "expense" and not rec.get("project_id") and not rec.get("everyday"):
        f.append("unassigned")
    return f


def _dupes(recs):
    d = {}
    for r in recs:
        k = (norm(r.get("party")), norm(r.get("number")), r.get("direction"))
        d[k] = d.get(k, 0) + 1
    return d


def check_counts():
    recs = list_records()
    dup = _dupes(recs)
    out = {k: 0 for k in CHECKS}
    for r in recs:
        for k in _flags(r, dup):
            out[k] += 1
    out["all"] = len(recs)
    return out


SORTS = ("date", "party", "number", "category", "project", "amount", "paid", "type")


def search(q="", typ="", party="", project="", category="", date_from="", date_to="", everyday=False,
           no_receipt=False, currency="", limit=2000, check="", sort="date", desc=True, ids=None, sent=""):
    """One list for invoices and generated documents. typ: '' (all), income, expense, invoices, documents, or a
    document code (PROP, CLSHT, ...). project: '' (any), 'none' (no project) or a project id."""
    labels = _cfg["labels"]
    projects = {p["id"]: p for p in list_projects()}
    words = norm(q).split()
    out = []
    want_inv = typ in ("", "income", "expense", "invoices")
    want_doc = typ in ("", "documents") or typ in labels
    if want_inv:
        all_recs = list_records()
        dup = _dupes(all_recs)
        for r in all_recs:
            if typ in ("income", "expense") and r["direction"] != typ:
                continue
            out.append({"kind": "invoice", "flags": _flags(r, dup), "paid": bool(r.get("paid")), "party_tax": r.get("party_tax", ""),
                        "atcud": r.get("atcud", ""), "sent": r.get("sent", ""), "has_payment": bool(r.get("payment_file")), "paid_date": r.get("paid_date", ""), "vat": r.get("vat", ""), "id": r["id"], "direction": r["direction"], "date": r["date"],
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
        if ids is not None and it["id"] not in ids:
            continue
        if check and (it["kind"] != "invoice" or check not in it["flags"]):
            continue
        if no_receipt and not (it["kind"] == "invoice" and it["direction"] == "expense" and not it["has_file"]):
            continue
        if sent and (it["kind"] != "invoice" or bool(it.get("sent")) != (sent == "sent")):
            continue
        if words:
            h = _haystack(it["party"], it["number"], it["description"], it["category"], it["project"], it["type"],
                          it["amount"], it["currency"], os.path.basename(it["file"]), it["date"])
            if not all(w in h for w in words):
                continue
        res.append(it)
    sort = sort if sort in SORTS else "date"
    keyf = {"date": lambda x: (x["date"], x["id"]), "party": lambda x: (norm(x["party"]), x["date"]),
            "number": lambda x: (norm(x["number"]), x["date"]), "category": lambda x: (norm(x["category"]), x["date"]),
            "project": lambda x: (norm(x["project"]), x["date"]), "type": lambda x: (x["type"], x["date"]),
            "paid": lambda x: (bool(x.get("paid")), x["date"]),
            "amount": lambda x: (float(x["amount"]) if str(x["amount"]).replace(".", "", 1).isdigit() else -1, x["date"])}[sort]
    res.sort(key=keyf, reverse=bool(desc))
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


COMPANY = ""                    # set by the program from Settings: printed on top of every list


def style_sheet(ws, header_row=1, money_cols=(), widths=None, title=None):
    """A clean document: company and title on top, no grid, a black header band, a thin line under each row, roomy rows, amounts to the right."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    if title and header_row == 1:
        ws.insert_rows(1, 3)
        header_row = 4
        ws["A1"] = COMPANY or ""
        ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="000000")
        ws["A2"] = title
        ws["A2"].font = Font(name="Calibri", size=11, bold=True, color="FF0000")
        ws["A3"] = datetime.now().strftime("%d/%m/%Y")
        ws["A3"].font = Font(name="Calibri", size=9, color="4D4D4D")
        ws.row_dimensions[1].height, ws.row_dimensions[2].height = 22, 18
    ws.sheet_view.showGridLines = False
    line = Side(style="thin", color="D9D9D9")
    last = ws.max_row
    ncol = ws.max_column
    for c in range(1, ncol + 1):
        h = ws.cell(header_row, c)
        h.fill = PatternFill("solid", fgColor="000000")
        h.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        h.alignment = Alignment(vertical="center", horizontal="right" if c in money_cols else "left")
    ws.row_dimensions[header_row].height = 24
    for r in range(header_row + 1, last + 1):
        ws.row_dimensions[r].height = 20
        for c in range(1, ncol + 1):
            cell = ws.cell(r, c)
            cell.border = Border(bottom=line)
            if cell.font is None or not cell.font.bold:
                cell.font = Font(name="Calibri", size=10, color=cell.font.color.rgb if cell.font and cell.font.color and isinstance(cell.font.color.rgb, str) else "000000")
            cell.alignment = Alignment(vertical="center", horizontal="right" if c in money_cols else "left")
            if c in money_cols and isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.00"
    for c in range(1, ncol + 1):
        letter = ws.cell(header_row, c).column_letter
        if widths and c <= len(widths):
            ws.column_dimensions[letter].width = widths[c - 1]
        else:
            mx = max((len(str(ws.cell(r, c).value or "")) for r in range(header_row, min(last, header_row + 60) + 1)), default=10)
            ws.column_dimensions[letter].width = max(12, min(48, mx + 3))
    ws.freeze_panes = ws.cell(header_row + 1, 1).coordinate
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr = ws.sheet_properties.pageSetUpPr or __import__("openpyxl").worksheet.properties.PageSetupProperties()
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


DATE_FMT = "DD/MM/YYYY"          # set by the program from Settings > Date format
_XFMT = {"DD/MM/YYYY": "dd/mm/yyyy", "DD.MM.YYYY": "dd.mm.yyyy", "MM/DD/YYYY": "mm/dd/yyyy", "YYYY-MM-DD": "yyyy-mm-dd"}


def xl_date_format():
    return _XFMT.get(DATE_FMT, "dd/mm/yyyy")


def _sheet(wb, title, header, rows, heading=None):
    ws = wb.create_sheet(title)
    ws.append(header)
    datecols = [i for i, h in enumerate(header) if str(h).lower() == "date"]
    for r in rows:
        r = list(r)
        for i in datecols:
            try:
                r[i] = datetime.strptime(str(r[i]), "%Y-%m-%d")
            except ValueError:
                pass
        ws.append(r)
    for i in datecols:
        for row in range(2, ws.max_row + 1):
            ws.cell(row, i + 1).number_format = xl_date_format()
    money = tuple(i for i, h in enumerate(header, 1) if str(h).lower() in ("amount", "total", "vat"))
    return style_sheet(ws, 1, money_cols=money, title=heading or title)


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


# ---------------------------------------------------------------- lists, accountant zip, everything of one party (V2.8.0)
LIST_HEAD = ["Date", "Type", "Name", "Tax number", "Number", "ATCUD", "Amount", "VAT", "Currency", "Category", "Project", "Paid", "Description"]


def list_excel(ids=None, **filters):
    """The invoices on screen (or the ticked ones) as one clean Excel list."""
    from openpyxl import Workbook
    allitems = search(ids=set(ids) if ids else None, **filters)
    items = [x for x in allitems if x["kind"] == "invoice"]
    if not items and allitems:
        return _docs_excel(allitems, filters.get("typ", ""))
    if not items:
        raise RecordError("There is nothing to export.")
    items.sort(key=lambda x: (x["date"], x["party"]))
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoices"
    ws.append(LIST_HEAD)
    for x in items:
        try:
            amt = float(x["amount"])
        except ValueError:
            amt = None
        d = datetime.strptime(x["date"], "%Y-%m-%d")
        ws.append([d, x["type"], x["party"], x.get("party_tax", ""), x["number"], x.get("atcud", ""), amt,
                   float(x["vat"]) if str(x.get("vat") or "").strip() else None, x["currency"], x["category"], x["project"],
                   "Yes" if x.get("paid") else "No", x["description"]])
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 1).number_format = xl_date_format()
    style_sheet(ws, 1, money_cols=(7, 8), widths=(12, 10, 32, 14, 18, 18, 12, 10, 9, 24, 24, 7, 36), title="Invoices")
    return _wb_bytes(wb), "Invoices_%s.xlsx" % datetime.now().strftime("%Y%m%d-%H%M")


def _docs_excel(items, typ=""):
    """A register of documents (contracts when the type is LSA): number, date, client, project, file."""
    from openpyxl import Workbook
    items = sorted(items, key=lambda x: (x["date"], x["number"]))
    title = "Contracts" if typ == "LSA" else "Documents"
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(["Date", "Type", "Number", "Client", "Project", "File"])
    for x in items:
        try:
            d = datetime.strptime(x["date"], "%Y-%m-%d")
        except ValueError:
            d = x["date"]
        ws.append([d, x["type"], x["number"], x["party"], x["project"], x.get("file", "") or x.get("name", "")])
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 1).number_format = xl_date_format()
    style_sheet(ws, 1, money_cols=(), widths=(12, 16, 20, 32, 28, 40), title="Register of contracts" if typ == "LSA" else "Documents")
    return _wb_bytes(wb), "%s_%s.xlsx" % (title, datetime.now().strftime("%Y%m%d-%H%M"))


def mark_sent(ids, on=True):
    """Remembers which invoices went to the accountant, and when."""
    ids = set(ids or [])
    if not ids:
        return 0
    recs = list_records()
    n = 0
    for r in recs:
        if r["id"] in ids:
            if on:
                r["sent"] = datetime.now().strftime("%Y-%m-%d")
            else:
                r.pop("sent", None)
            n += 1
    _save("records.json", recs)
    return n


def accountant_zip(ids, reply_fn=None, label=""):
    """The files of the chosen invoices by month (Income or Expenses / year-month) plus one list. With the accountant's
    list open, that list is the answer (reply_fn builds it); otherwise it is the list of what was sent."""
    ids = list(dict.fromkeys(ids or []))
    recs = [r for r in (get_record(i) for i in ids) if r]
    if not recs:
        raise RecordError("Tick at least one invoice.")
    recs.sort(key=lambda r: (r["direction"], r["date"], r["party"]))
    path = _export_name("Accountant%s" % (("_" + clean_name(label, 30)) if label else ""))
    names, nofile, sent = {}, [], []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for r in recs:
            bad = _verify(r)
            if r["file"] and not bad:
                arc = ("Income" if r["direction"] == "income" else "Expenses") + "/" + r["date"][:7] + "/" + os.path.basename(r["file"])
                z.write(archive_path(r["file"]), arc)
                names[r["id"]] = arc
                sent.append(r["id"])
            else:
                nofile.append({"id": r["id"], "party": r["party"], "date": r["date"], "number": r["number"], "problem": bad or "no file"})
        if reply_fn:
            data, name = reply_fn(sent, names)
        else:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Sent"
            ws.append(["Date", "Type", "Name", "Tax number", "Number", "ATCUD", "Amount", "Currency", "File in the zip"])
            for r in recs:
                ws.append([datetime.strptime(r["date"], "%Y-%m-%d"), "Income" if r["direction"] == "income" else "Expense", r["party"],
                           r.get("party_tax", ""), r["number"], r.get("atcud", ""), float(r["amount"]), r["currency"], names.get(r["id"], "-")])
            for i in range(2, ws.max_row + 1):
                ws.cell(i, 1).number_format = xl_date_format()
            style_sheet(ws, 1, money_cols=(7,), widths=(12, 10, 32, 14, 18, 18, 12, 9, 50), title="Sent to the accountant")
            data, name = _wb_bytes(wb), "List.xlsx"
        z.writestr(name, data)
    mark_sent(sent)
    return {"path": path, "file": os.path.basename(path), "count": len(sent), "no_file": nofile, "folder": os.path.dirname(path)}


def party_all(name="", tax="", kind=""):
    """Everything of one supplier or client: invoices, generated documents, totals, unpaid count."""
    n = norm(name)
    t = re.sub(r"[\s.\-]", "", str(tax or "")).upper()
    def same(r):
        rt = r.get("party_tax", "")
        return (t and rt and (rt == t or rt.replace("PT", "", 1) == t.replace("PT", "", 1))) or (n and norm(r["party"]) == n)
    recs = [r for r in list_records() if same(r) and (not kind or (kind == "client") == (r["direction"] == "income"))]
    recs.sort(key=lambda r: r["date"], reverse=True)
    projects = {p["id"]: p["title"] for p in list_projects()}
    tot = {}
    unpaid = 0
    for r in recs:
        c = tot.setdefault(r["currency"], {"income": 0.0, "expense": 0.0, "unpaid": 0.0})
        c[r["direction"]] += float(r["amount"] or 0)
        if not r.get("paid"):
            c["unpaid"] += float(r["amount"] or 0)
            unpaid += 1
    docs = []
    for d in _load("docs.json", []):
        f = d.get("form") or {}
        if n and norm(f.get("client") or d.get("label", "")) == n:
            docs.append({"number": d["number"], "type": _cfg["labels"].get(d.get("code"), d.get("code", "")), "date": (d.get("saved") or "")[:10],
                         "project": projects.get(d.get("project_id"), ""), "file": d.get("file", "")})
    docs.sort(key=lambda x: x["date"], reverse=True)
    return {"name": name, "tax": tax, "invoices": [dict(r, project=projects.get(r.get("project_id"), "")) for r in recs],
            "documents": docs, "totals": [dict(currency=k, **{a: round(b, 2) for a, b in v.items()}) for k, v in tot.items()], "unpaid": unpaid}


def party_zip(name="", tax="", kind=""):
    data = party_all(name, tax, kind)
    files = [r for r in data["invoices"] if r.get("file") and not _verify(r)]
    if not files:
        raise RecordError("There are no files to put in a zip.")
    path = _export_name("All_of_" + clean_name(name or tax, 30))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for r in files:
            z.write(archive_path(r["file"]), ("Income" if r["direction"] == "income" else "Expenses") + "/" + os.path.basename(r["file"]))
    return {"path": path, "file": os.path.basename(path), "count": len(files)}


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


def vies_check(country, number, timeout=8, log=True):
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
    if log:
        hist = _load("vies.json", [])
        hist.insert(0, rec)
        _save("vies.json", hist[:500])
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


# ---- the accountant's list reader (kept in this file so the update installer of older versions can carry it)
import sys as _sys
records = _sys.modules[__name__]
"""The accountant's list of invoices asked for (ported from Property Investor V1.5).

The accountant sends a list (Excel, a Google Sheet saved as Excel or CSV, a CSV, or lines pasted from an e-mail).
The list is read whatever its layout, every invoice in it is looked up in the archive, the ones found are ticked and
the ones missing are listed. The answer goes back as one clean Excel list inside the zip: sent or missing.
"""
import io
import os
import re
import secrets
import zipfile
from datetime import date, datetime


REQ = {}


def plain(t):
    return records.norm(t)


def _amt(t):
    try:
        return float(records.parse_amount(t))
    except Exception:
        return None


def _compact(t):
    return re.sub(r"[^A-Z0-9]", "", str(t or "").upper())


def _num(v):
    try:
        return abs(float(v))
    except (TypeError, ValueError):
        return None


_REQ_HDR = (
    ("atcud", ("atcud", "codigo unico", "cod unico", "codigo atcud", "unique code")),
    ("nif", ("nif", "nipc", "contribuinte", "n contribuinte", "vat", "tax id", "tax number", "num contrib")),
    ("date", ("data", "date", "emissao", "dt")),
    ("amount", ("valor", "total", "montante", "amount", "importancia", "debito", "credito", "liquido", "a pagar")),
    ("number", ("numero", "n doc", "n documento", "documento", "fatura", "factura", "invoice", "doc", "referencia", "ref", "n fatura", "no", "n")),
    ("name", ("fornecedor", "entidade", "nome", "supplier", "cliente", "descricao", "designacao", "terceiro", "empresa", "vendor", "name", "emitente")),
)
STATUS_WORDS = ("estado", "status")
# columns that look like a number or a name by their words but are not: the kind of document, the sector, the tax base
REQ_SKIP = ("tipo", "type", "situacao", "setor", "sector", "base", "comunicacao", "iva", "vat amount", "serie", "series")
REQ_KEYS = ("date", "nif", "number", "atcud", "name", "amount")
# ATCUD: the series' validation code (8 or more letters and digits) a hyphen and the invoice's sequence number
_ATCUD = re.compile(r"\b([A-Z0-9]{8,})-(\d+)\b")


def _split_atcud(t, any_code=False):
    """'FT 2026A1/1234 / JFB7X2KD-1234' gives ('FT 2026A1/1234', 'JFB7X2KD-1234'). A cell with only one of them gives
    that one. The code needs a letter, unless the cell is from the ATCUD column (any_code)."""
    t = (t or "").strip()
    for m in _ATCUD.finditer(t.upper()):
        if any_code or re.search(r"[A-Z]", m.group(1)):
            rest = (t[:m.start()] + " " + t[m.end():]).strip(" /|;,-–")
            return re.sub(r"\s+", " ", rest).strip(), m.group(0)
    return t, ""


def _req_name_nif(name, nif):
    """e-Fatura writes the supplier as '504499777 - GALP ENERGIA SA' in one cell: the NIF and the name are split."""
    m = re.match(r"^\s*(?:PT)?\s*(\d{9})\s*[-–:|]\s*(.+)$", name or "") or re.match(r"^(.+?)\s*[-–(|]\s*(?:PT)?\s*(\d{9})\)?\s*$", name or "")
    if not m:
        return name, nif
    a, b = m.group(1), m.group(2)
    num, nm = (a, b) if a.isdigit() else (b, a)
    return nm.strip(), nif or num
SENT_WORDS = ("enviada", "enviado", "sent", "tratada", "done before")
GREEN, RED = "C6EFCE", "FFC7CE"


def _req_cell_text(v):
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _req_rows(name, data, text):
    """Every sheet of the list as rows of cells: [([(sheet row number or None, [values], fill colour or '')], sheet name)]."""
    import csv as _csv
    ext = os.path.splitext(name or "")[1].lower()
    if data and ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(data), data_only=True)
        sheets = []
        for ws in wb.worksheets:
            if getattr(ws, "sheet_state", "visible") != "visible":
                continue
            out = []
            for row in ws.iter_rows():
                vals = [c.value for c in row]
                fill = ""
                for c in row:
                    try:
                        if c.fill is not None and c.fill.fill_type == "solid":
                            rgb = c.fill.fgColor.rgb if c.fill.fgColor is not None and c.fill.fgColor.type == "rgb" else ""
                            if isinstance(rgb, str) and len(rgb) >= 6 and rgb[-6:].upper() not in ("FFFFFF", "000000"):
                                fill = rgb[-6:].upper()
                                break
                    except Exception:
                        pass
                out.append((row[0].row if row else None, vals, fill))
            sheets.append((out, ws.title))
        return sheets
    if data and ext == ".xls":
        try:
            import xlrd
        except ImportError:
            raise ValueError("Old .xls lists are not supported here. Open it in Excel and save it as .xlsx or CSV.")
        book = xlrd.open_workbook(file_contents=data)
        sheets = []
        for sh in book.sheets():
            out = []
            for r in range(sh.nrows):
                vals = []
                for c in range(sh.ncols):
                    cell = sh.cell(r, c)
                    if cell.ctype == xlrd.XL_CELL_DATE:
                        try:
                            vals.append(xlrd.xldate_as_datetime(cell.value, book.datemode))
                            continue
                        except Exception:
                            pass
                    vals.append(cell.value)
                out.append((None, vals, ""))
            sheets.append((out, sh.name))
        return sheets
    if data and ext in (".ods", ".numbers"):
        raise ValueError("That format is not supported. Save the list as .xlsx or CSV.")
    if data:
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    lines = [ln for ln in text.split("\n")]
    sample = "\n".join(lines[:20])
    delim = max(("\t", ";", ",", "|"), key=lambda d: sample.count(d))
    if sample.count(delim) == 0:
        rows_ = [re.split(r"\s{2,}|\s+[-–]\s+", ln.strip()) for ln in lines]
    else:
        rows_ = list(_csv.reader(lines, delimiter=delim))
    return [([(None, r, "") for r in rows_], "")]


def _req_kind_of(v):
    t = _req_cell_text(v)
    if not t:
        return ""
    if isinstance(v, (datetime, date)) or re.fullmatch(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d{2}-\d{2}", t):
        return "date"
    if re.fullmatch(r"(PT)?\d{9}", t.replace(" ", "")):
        return "nif"
    if re.fullmatch(r"[A-Z0-9]{8,}-\d+", t.upper()) and re.search(r"[A-Za-z]", t):
        return "atcud"
    if isinstance(v, (int, float)) or re.fullmatch(r"-?[\d.\s]*\d[,.]\d{2}\s*€?|€?\s*-?[\d.\s]*\d[,.]\d{2}", t):
        return "amount"
    if re.search(r"\d", t) and (re.search(r"[/\-]", t) or re.search(r"[A-Za-z]", t)) and len(t) <= 40:
        return "number"
    if re.search(r"[A-Za-zÀ-ÿ]{3}", t):
        return "name"
    return ""


def _req_date(v):
    t = _req_cell_text(v)
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", t[:10])
    if m:
        return t[:10]
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", t)
    if m:
        d_, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y = y + 2000 if y < 100 else y
        try:
            return date(y, mo, d_).isoformat()
        except ValueError:
            return ""
    return ""


def read_request_list(name="", data=b"", text="", cols=None, want_sheets=None):
    """Reads the accountant's list in any layout: finds the header row by its words (data, fornecedor, NIF, número,
    valor and their English names) or, without one, guesses each column from its values."""
    if not data and text and not re.search(r"[\t;|]", text[:3000]):
        items = [x for x in (_req_free_line(ln) for ln in text.replace("\r", "").split("\n")) if x]
        if not items:
            raise ValueError("No invoices were found in that list.")
        for it in items:
            it["cells"] = [it.pop("_line")]
        return {"items": items, "sheet": "", "columns": {"name": 0}, "header": [""], "header_row": None, "width": 1}
    parsed = []
    for rows_, sheet in _req_rows(name, data, text):
        try:
            parsed.append(_req_parse_sheet(rows_, sheet, cols))
        except ValueError:
            continue                           # an empty tab, or one with nothing that looks like an invoice
    if not parsed:
        raise ValueError("No invoices were found in that list.")
    # a tab is a list of invoices when its header names what identifies one (number, ATCUD or NIF) and something more;
    # all such tabs are read (lists split by month). A summary or notes tab is left out. With none, the fullest tab.
    ident = lambda p: sum(1 for it in p["items"] if it["number"] or it["atcud"] or it["nif"])
    good = [p for p in parsed if p["hdr_n"] >= 2 and any(k in p["hdr_keys"] for k in ("number", "atcud", "nif")) and ident(p)]
    keep = good or [max(parsed, key=lambda p: (ident(p), len(p["items"])))]
    if want_sheets:
        chosen = [p for p in parsed if p["sheet"] in want_sheets]
        keep = chosen or keep
    items = []
    for p in keep:
        for it in p["items"]:
            it["sheet"] = p["sheet"]
            items.append(it)
    main = max(keep, key=lambda p: len(p["items"]))
    return {"items": items, "sheet": main["sheet"], "columns": main["columns"], "header": main["header"], "header_row": main["header_row"],
            "width": main["width"],
            "sheets": [{"name": p["sheet"], "count": len(p["items"]), "used": any(p is q for q in keep), "columns": p["columns"], "header_row": p["header_row"],
                        "width": p["width"]} for p in parsed]}


def _req_parse_sheet(rows_, sheet, cols=None):
    """One tab of the list: its header row, which column is what, and its rows as items."""
    rows_ = [r for r in rows_ if any(_req_cell_text(x) for x in r[1])]
    if not rows_:
        raise ValueError("No invoices were found in that list.")
    width = max(len(r[1]) for r in rows_)
    best_h, best_n, best_map = None, 0, {}
    for i, (_, vals, _) in enumerate(rows_[:15]):
        cmap, n = {}, 0
        for ci, v in enumerate(vals):
            t = plain(_req_cell_text(v)).replace(".", " ").replace("º", "").replace("°", "")
            t = re.sub(r"\s+", " ", t).strip()
            if not t or len(t) > 40:
                continue
            if any(w in t for w in STATUS_WORDS):
                cmap.setdefault("status", ci)
                continue
            if "atcud" in t and ("fatura" in t or "factura" in t or "numero" in t or "n doc" in t):
                cmap.setdefault("number", ci)                  # one column with both: split cell by cell
                cmap.setdefault("atcud", ci)
                n += 2
                continue
            if any(t == w or t.startswith(w + " ") for w in REQ_SKIP):
                continue
            for key, words in _REQ_HDR:
                if key in cmap:
                    continue
                if any(t == w or t.startswith(w + " ") or (" " + w) in (" " + t) for w in words):
                    cmap[key] = ci
                    n += 1
                    break
        if n > best_n:
            best_h, best_n, best_map = i, n, cmap
    if best_n < 2:
        best_h, best_map = None, {}
    body = rows_[best_h + 1:] if best_h is not None else rows_
    hdr_keys = set(best_map) if best_h is not None else set()   # named by the header, not guessed from the values
    fixed = set()
    if cols:                                   # the user said which column is what: that wins, "-1" means none
        for k, v in cols.items():
            if k in REQ_KEYS:
                fixed.add(k)
                best_map.pop(k, None)
                if v not in (None, "", -1, "-1") and 0 <= int(v) < width:
                    best_map[k] = int(v)
    # columns the header did not name: guessed from their values
    for ci in range(width):
        if ci in best_map.values():
            continue
        kinds = {}
        for _, vals, _ in body[:40]:
            k = _req_kind_of(vals[ci]) if ci < len(vals) else ""
            if k:
                kinds[k] = kinds.get(k, 0) + 1
        if kinds:
            k = max(kinds, key=kinds.get)
            if k not in best_map and k not in fixed and kinds[k] >= max(1, len(body[:40]) // 3):
                best_map[k] = ci
    items = []
    for r, vals, fill in body:
        g = lambda k: vals[best_map[k]] if k in best_map and best_map[k] < len(vals) else None
        it = {"row": r, "date": _req_date(g("date")), "nif": re.sub(r"\D", "", _req_cell_text(g("nif")))[-9:],
              "number": _req_cell_text(g("number")), "name": _req_cell_text(g("name")),
              "amount": _amt(_req_cell_text(g("amount"))) if not isinstance(g("amount"), (int, float)) else abs(float(g("amount"))),
              "status": plain(_req_cell_text(g("status"))), "fill": fill, "cells": [_req_cell_text(x) for x in vals], "atcud": ""}
        num, a1 = _split_atcud(it["number"])
        rest, a2 = _split_atcud(_req_cell_text(g("atcud")), True) if best_map.get("atcud") != best_map.get("number") else ("", "")
        it["number"], it["atcud"] = (num if "number" in best_map else "") or ("" if a1 or a2 else rest), a1 or a2
        it["name"], it["nif"] = _req_name_nif(it["name"], it["nif"])
        it["nif"] = re.sub(r"\D", "", it["nif"])[-9:]
        if it["amount"] is not None:
            it["amount"] = abs(it["amount"])
        if not (it["number"] or it["atcud"] or it["nif"] or it["name"] or it["amount"]):
            continue
        if "total" in plain(it["name"]) and not (it["number"] or it["nif"] or it["atcud"]):
            continue
        items.append(it)
    if not items:
        raise ValueError("No invoices were found in that list.")
    header = [_req_cell_text(x) for x in rows_[best_h][1]] if best_h is not None else []
    return {"items": items, "sheet": sheet, "columns": best_map, "header": header, "header_row": rows_[best_h][0] if best_h is not None else None, "width": width,
            "hdr_n": best_n if best_h is not None else 0, "hdr_keys": sorted(hdr_keys)}


def _req_free_line(ln):
    """A line typed or pasted from an e-mail: 'Galp FT 2025/1234 60,00 14/03/2025'. Each part is found by its shape."""
    t = ln.strip()
    if not t:
        return None
    it = {"row": None, "date": "", "nif": "", "number": "", "name": "", "amount": None, "status": "", "fill": "", "_line": t, "atcud": ""}
    t, it["atcud"] = _split_atcud(t)
    t = re.sub(r"(?i)\batcud\b:?", " ", t)
    m = re.search(r"\b(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d{2}-\d{2})\b", t)
    if m:
        it["date"] = _req_date(m.group(1))
        t = t.replace(m.group(1), " ")
    m = re.search(r"\b(?:PT)?(\d{9})\b", t)
    if m:
        it["nif"] = m.group(1)
        t = t.replace(m.group(0), " ")
    m = re.search(r"\b([A-Z]{1,5}\s?[A-Z0-9]{0,6}\s?\d{0,4}\s?[/-]\s?\d+|[A-Z]{1,4}\s?\d{3,})\b", t)
    if m:
        it["number"] = m.group(1).strip()
        t = t.replace(m.group(1), " ")
    ms = re.findall(r"(?<![\d/])(\d{1,3}(?:[ .]\d{3})*,\d{2}|\d+\.\d{2})(?![\d/])\s*€?", t)
    if ms:
        it["amount"] = _amt(ms[-1])
        t = t.replace(ms[-1], " ")
    it["name"] = re.sub(r"\s{2,}", " ", re.sub(r"[€;:,|\-]+", " ", t)).strip()
    if not (it["number"] or it["nif"] or it["name"] or it["amount"] or it["atcud"]):
        return None
    return it


def _fill_state(rgb):
    if not rgb:
        return ""
    try:
        r, g, b = int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16)
    except ValueError:
        return ""
    if g > r + 25 and g > b + 10:
        return "done"
    if r > g + 25 or (r > 180 and g > 150 and b < 140):
        return "wanted"
    return ""


def _req_score(it, d):
    sc = 0
    la, da = _compact(it.get("atcud")), _compact(d.get("atcud"))
    if la and da:
        if la == da:
            sc += 8                                    # the ATCUD is unique: this is the invoice
        else:
            sc -= 6
    elif la and not it["number"] and d.get("number"):
        seq = re.sub(r"\D", "", (it.get("atcud") or "").rsplit("-", 1)[-1])
        if seq and re.sub(r"\D", "", str(d["number"])).endswith(seq):
            sc += 3                                    # the ATCUD ends with the invoice's sequence number
    cn, cd = _compact(it["number"]), _compact(d.get("number"))
    if cn and cd and (cn == cd or (len(cn) >= 4 and (cd.endswith(cn) or cn.endswith(cd)))):
        sc += 5
    elif cn and cd:
        dn, dd = re.sub(r"\D", "", cn), re.sub(r"\D", "", cd)
        if len(dn) >= 3 and (dn == dd or dd.endswith(dn)):
            sc += 3
    nd = re.sub(r"\D", "", str(d.get("party_tax") or ""))[-9:]
    if it["nif"] and nd:
        sc += 3 if it["nif"] == nd else -6
    amt = abs(d["amount"]) if d.get("amount") is not None else None
    if it["amount"] is not None and amt is not None:
        sc += 3 if abs(it["amount"] - amt) < 0.015 else -2
    if it["date"] and d.get("doc_date"):
        try:
            gap = abs((date.fromisoformat(it["date"]) - date.fromisoformat(d["doc_date"][:10])).days)
            sc += 2 if gap == 0 else 1 if gap <= 3 else -1 if gap > 40 else 0
        except ValueError:
            pass
    if it["name"] and d.get("party_name"):
        a = {w for w in plain(it["name"]).split() if len(w) >= 3 and w not in ("lda", "sa", "unipessoal", "com", "das", "dos")}
        b = {w for w in plain(d["party_name"]).split() if len(w) >= 3}
        if a & b:
            sc += 2
    return sc


def _docs():
    """The archive's invoices in the shape the matching expects."""
    out = []
    for r in records.list_records():
        try:
            amt = float(r.get("amount") or 0)
        except ValueError:
            amt = 0.0
        out.append({"id": r["id"], "doc_date": r["date"], "party_name": r["party"], "party_tax": r.get("party_tax", ""),
                    "number": r.get("number", ""), "atcud": r.get("atcud", ""), "amount": amt, "ref": r.get("currency", ""),
                    "file": r.get("file", ""), "direction": r["direction"], "currency": r.get("currency", "")})
    return out


def check_request(name="", data=b"", text="", cols=None, sheets=None):
    """Reads the list and looks for every invoice in it. Found ones are ticked in Faturas."""
    import secrets
    parsed = read_request_list(name, data, text, cols, sheets)
    docs = _docs()
    found, missing, skipped = [], [], {"sent": 0, "done": 0}
    for i, it in enumerate(parsed["items"]):
        it["i"] = i
        if any(w in it["status"] for w in SENT_WORDS):
            it["state"] = "sent_before"
            skipped["sent"] += 1
            continue
        if not it["status"] and _fill_state(it["fill"]) == "done":
            it["state"] = "done"
            skipped["done"] += 1
            continue
        best, bs, tie = None, 0, False
        for d in docs:
            sc = _req_score(it, d)
            if sc > bs:
                best, bs, tie = d, sc, False
            elif sc == bs and sc > 0:
                tie = True
        if best is not None and bs >= 5:
            it["state"], it["doc_id"], it["sure"] = "found", best["id"], not tie and bs >= 6
            found.append({"item": _req_pub(it), "doc": {k: best.get(k) for k in ("id", "doc_date", "party_name", "party_tax", "number", "atcud", "amount", "ref")}})
        else:
            it["state"] = "missing"
            missing.append({"item": _req_pub(it)})
    tok = secrets.token_hex(8)
    REQ.clear()
    REQ[tok] = dict(parsed, name=name or "Lista.xlsx", data=data, text=text)
    return {"token": tok, "name": name or "", "sheet": parsed["sheet"], "total": len(parsed["items"]),
            "sheets": [{k: x[k] for k in ("name", "count", "used")} for x in parsed.get("sheets") or []], "found": found, "missing": missing, "skipped": skipped,
            "columns": sorted(k for k in parsed["columns"] if k in REQ_KEYS), "colmap": {k: v for k, v in parsed["columns"].items() if k in REQ_KEYS},
            "header": parsed["header"] or [f"{_col_letter(i)}" for i in range(parsed["width"])], "width": parsed["width"],
            "sample": [it["cells"] for it in parsed["items"][:3]]}


def _col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _req_pub(it):
    return {k: it.get(k) for k in ("i", "row", "date", "nif", "number", "atcud", "name", "amount", "sure")}




# ---------------------------------------------------------------- the answer and the zip
_LABELS = {
    "en": dict(title="Reply to the accountant's list", list="List: ", sent="Sent", missing="Missing", before="Done before", extra="Sent, not on the list",
               n_sent="sent", n_missing="missing", n_before="done before", n_extra="not on the list",
               head=["Status", "Date", "Party", "Tax no.", "Invoice no.", "ATCUD", "Amount", "File in the zip"], sheet="Sheet", tab="Reply", reply=" - reply "),
    "pt": dict(title="Resposta à lista do contabilista", list="Lista: ", sent="Enviada", missing="Em falta", before="Já tratada antes", extra="Enviada, fora da lista",
               n_sent="enviadas", n_missing="em falta", n_before="já tratadas antes", n_extra="fora da lista",
               head=["Estado", "Data", "Entidade", "NIF", "Nº Fatura", "ATCUD", "Valor", "Ficheiro no zip"], sheet="Folha", tab="Resposta", reply=" - resposta "),
    "fr": dict(title="Réponse à la liste du comptable", list="Liste : ", sent="Envoyée", missing="Manquante", before="Déjà traitée", extra="Envoyée, hors liste",
               n_sent="envoyées", n_missing="manquantes", n_before="déjà traitées", n_extra="hors liste",
               head=["Statut", "Date", "Tiers", "N° fiscal", "N° facture", "ATCUD", "Montant", "Fichier dans le zip"], sheet="Feuille", tab="Réponse", reply=" - réponse "),
}
_LABELS["es"] = dict(_LABELS["en"], title="Respuesta a la lista del contable", sent="Enviada", missing="Falta", before="Ya tratada", extra="Enviada, fuera de la lista",
                     n_sent="enviadas", n_missing="faltan", n_before="ya tratadas", n_extra="fuera de la lista",
                     head=["Estado", "Fecha", "Tercero", "NIF", "N.º factura", "ATCUD", "Importe", "Archivo en el zip"], sheet="Hoja", tab="Respuesta", reply=" - respuesta ")


def request_reply(tok, sent_ids, names, extra=None, lang="en", date_format="DD/MM/YYYY", company=""):
    """The answer to the accountant's list as one clean .xlsx: every invoice asked for with its state (sent, with the file
    name in the zip; still missing; done before), the missing ones first, then the invoices sent that were not on the
    list. Returns (bytes, file name)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    rq = REQ.get(tok)
    if not rq:
        raise ValueError("The list is no longer in memory. Read it again.")
    L = _LABELS.get(lang) or _LABELS["en"]
    sent_ids = set(sent_ids)
    W = {"sent": (L["sent"], "E6F4EA", "00873C"), "missing": (L["missing"], "FDE7E7", "C00000"),
         "before": (L["before"], "F2F2F2", "4D4D4D"), "extra": (L["extra"], "E6F4EA", "00873C")}

    def state_of(it):
        if it.get("state") in ("sent_before", "done"):
            return "before"
        return "sent" if it.get("state") == "found" and it.get("doc_id") in sent_ids else "missing"
    by = {d["id"]: d for d in _docs()}
    many = len({it.get("sheet") or "" for it in rq["items"]}) > 1
    rows_ = []
    for it in rq["items"]:
        st = state_of(it)
        d = by.get(it.get("doc_id")) or {}
        rows_.append((st, [it.get("date") or d.get("doc_date", ""), it.get("name") or d.get("party_name") or "", it.get("nif") or d.get("party_tax") or "",
                           it.get("number") or d.get("number") or "", it.get("atcud") or d.get("atcud") or "",
                           it.get("amount") if it.get("amount") is not None else _num(d.get("amount")),
                           (names.get(it.get("doc_id")) or "") if st == "sent" else "-", it.get("sheet") or ""]))
    order = {"missing": 0, "sent": 1, "before": 2}
    rows_.sort(key=lambda x: order[x[0]])
    for d in extra or []:
        rows_.append(("extra", [d.get("doc_date", ""), d.get("party_name") or "", d.get("party_tax") or "", d.get("number") or "",
                                d.get("atcud") or "", _num(d.get("amount")), names.get(d["id"]) or "", ""]))
    wb = Workbook()
    ws = wb.active
    ws.title = L["tab"]
    n = {k: sum(1 for r in rows_ if r[0] == k) for k in W}
    head = list(L["head"]) + ([L["sheet"]] if many else [])
    ws["A1"] = L["title"]
    ws["A1"].font = Font(name="Calibri", size=16, bold=True)
    ws["A2"] = " | ".join(x for x in (company, (L["list"] + rq["name"]) if rq.get("name") else "", date.today().isoformat()) if x)
    ws["A2"].font = Font(name="Calibri", size=9, color="4D4D4D")
    summ = [("%d %s" % (n["sent"], L["n_sent"]), "00873C"), ("%d %s" % (n["missing"], L["n_missing"]), "C00000")]
    if n["before"]:
        summ.append(("%d %s" % (n["before"], L["n_before"]), "4D4D4D"))
    if n["extra"]:
        summ.append(("%d %s" % (n["extra"], L["n_extra"]), "00873C"))
    for i, (txt, col) in enumerate(summ):
        ws.cell(3, 1 + i * 2, txt).font = Font(name="Calibri", size=11, bold=True, color=col)
    ws.append([])
    ws.append(head)
    hr = ws.max_row
    dfmt = {"MM/DD/YYYY": "mm/dd/yyyy", "YYYY-MM-DD": "yyyy-mm-dd", "DD.MM.YYYY": "dd.mm.yyyy"}.get(date_format, "dd/mm/yyyy")
    for st, v in rows_:
        try:
            dv = datetime.strptime(str(v[0])[:10], "%Y-%m-%d")
        except ValueError:
            dv = v[0]
        lab, bg, fg = W[st]
        ws.append([lab, dv] + v[1:7] + ([v[7]] if many else []))
        r = ws.max_row
        ws.cell(r, 1).fill = PatternFill("solid", fgColor=bg)
        ws.cell(r, 1).font = Font(name="Calibri", size=10, bold=True, color=fg)
        ws.cell(r, 2).number_format = dfmt
    records.style_sheet(ws, hr, money_cols=(7,), widths=(22, 12, 34, 13, 20, 18, 12, 44, 16))
    out_name = os.path.splitext(rq["name"] or "List")[0] + L["reply"] + date.today().isoformat() + ".xlsx"
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue(), records.clean_name(out_name, 120)
