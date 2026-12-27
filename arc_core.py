"""Archive engine: settings, database, tax numbers, file names, filing, export, backup, verification."""
import copy
import functools
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import stat
import sys
import threading
import time
import unicodedata
import zipfile
from datetime import date, datetime, timedelta

# Production Studio's archive: the same engine as Property Investor, with production projects in place of properties.
# It lives inside Production Studio: the program folder, the data folder and the archive folder are Production Studio's
# own (studio.py sets PS_HOME, PS_RES, PS_ARCHIVE and PS_INBOX before it starts this engine).
APP_DIR = os.environ.get("PS_HOME") or os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.environ.get("PS_RES") or os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(APP_DIR, "data")


def windows_home():
    """Where Property Investor installs itself. Inside Production Studio this is never used for an install; it
    answers the program's own folder so nothing that asks for it fails."""
    return APP_DIR
USER_FONTS = os.path.join(APP_DIR, "fonts")
for _d in (APP_DIR, DATA, USER_FONTS):
    os.makedirs(_d, exist_ok=True)

lock = threading.RLock()
FILE_TYPES = (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp")

try:                                   # V3.2: iPhone photos (HEIC) open like any other picture
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_OK = True
except Exception:
    HEIC_OK = False

# ---------------------------------------------------------------- settings

def documents_dir():
    """The real Documents folder. On Windows it can be moved (for example into OneDrive), so ask Windows."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD), ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]
            g = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
                path = p.value
                ctypes.windll.ole32.CoTaskMemFree(p)
                if path:
                    return path
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


DEFAULT_LIBRARY = os.environ.get("PS_ARCHIVE") or os.path.join(documents_dir(), "Production Studio", "Archive")

DEFAULT_SETTINGS = {
    "hourly_rate": "", "km_rate": "0.36", "followup_days": 7, "payment_days": 30,       # V3.11.0: time, mileage, leads, due dates
    "ui_lang": "",                  # empty: the program picks the computer language on first start
    "library": DEFAULT_LIBRARY,
    "inbox": "",                     # empty: <library>/_Inbox
    "export_dir": "",                # empty: Downloads
    "backup_dir": "",
    "last_backup": "",
    "name_pattern": "{name}_{number}_{date}",
    "replace_char": "-",
    "folder_lang": "",               # language of the folder names; changing it reorganizes the archive (reorganize_archive), nothing is lost
    "archive_layout": "",            # the folder structure the archive was last arranged by (layout_signature)
    "archive_reorg": {},             # what the last reorganization did: when, how many documents moved, how many could not
    "layout": 2,                     # 2 = Contabilidade + Fornecedores/Clientes
    "date_format": "DMY",            # DMY 31/12/2026, MDY 12/31/2026, YMD 2026-12-31: screen and file names
    "month_folder": "number_name",   # number_name: "11. Novembro" (calendar order); name: "Novembro"
    "month_folders_v": 2,            # Property Investor starts with numbered month folders, nothing to move
    "prop_name_pattern": "{type}_{ref}_{date}",
    "auto_file": True,               # V3: a document the program is sure about is filed at once
    "custom_types": [],
    "company": {},                   # V3.1: the agency's own data, entered once, used by every contract and form
    "project_types": None,           # V3.1: own types of project (None: Simple shoot, Multi-day production, Monthly retainer)
    "rounds_included": 2,            # V3.1: revision rounds a deliverable includes unless the agreement says otherwise
    "ref_prefix": "EV",              # letters of the process reference (MM-REVENDA-2026-001); empty: initials of the company name
    "biz_codes": {},                 # V3.2: the word of each kind of process in the reference ({"rent": "ARRENDAMENTO"})
    "report_header": True,           # V4.1: the agency header on the owner report (when the template has none of its own)
    "rental_code": "UNIDADE",        # the word in a unit reference (MM-UNIDADE-2026-001)
    "biz_custom": [],                # V3.2: kinds of process added in Settings: [{key, name, code, base}]
    "listing_portals": ["Idealista", "Imovirtual", "Casa Sapo", "Supercasa", "OLX", "Site próprio"],
    "video_warn_gb": 2,
    "templates": [],                 # contract and form templates uploaded in Settings (see contracts.py)
    "clause_library": [],            # the company's own clauses, offered when writing a lease or works contract (agreements.py)
    "starter_done": False,
    "cmi_done": True,                # Property Investor is not a mediator: the official mediation contract is never added
    "uses_mediator": False,          # a mediation company works on some stages (finding, negotiating, selling)
    "handlers_default": {},          # {stage: company|mediator|both}; empty: DEFAULT_HANDLERS (all "company" without a mediator)
    "imt_resale_months": 12,         # CIMT art. 7 and 11(5): resale term of a property bought for resale (Lei 56/2023: one year)
    "siba_days": 3,                  # alojamento local: days after check-in to report the guests (SIBA)
    "impic_quarter_alert": False,     # remind the quarterly IMPIC report
    "company_done": False,           # the company step was shown once              # kinds of document added by the user: [{"key": "c_...", "name": "...", "stage": ""}]
    "ui_scale": "auto",              # size of the screen: "auto" or a number (0.8 .. 1.4)
    "ia_inbox": "",                  # Invoice Archive's inbox (empty: found by itself)
    "ia_auto": False,                # copy every expense receipt to Invoice Archive when it is filed
    "ia_auto_income": False,         # V3.2: the same for commission invoices (income in Invoice Archive)
    "alert_days": 30,                # a document that expires within this many days is shown as "expires soon"
    "stage_docs": None,              # None: the default lists (STAGE_DOCS); else {stage: [document kinds]}
    "stage_tasks": None,             # None: the default starting tasks (STAGE_TASKS); else {stage: [titles]}
    "users": [],                     # the people who work in the program (same computer); empty: nobody is asked
    "current_user": "",
    "layout_v": 2,                   # 2: Processos / Arquivo folders. Set by migrate_v1 on the first start of V2
    "online_lookup": True,
    "nifpt_key": "",
    "setup_done": False,
    "backup_warn_hidden_until": "",
    "backup_reminder": True,
    "markets": ["PT"],               # where the company works (from the setup of Production Studio): PT, CH, EU
    "install_declined": False,       # Windows: the user said no to installing, do not ask again on start
}


def settings_path():
    return os.path.join(DATA, "archive_settings.json")


_SET_CACHE = {}


def get_settings():
    s = dict(DEFAULT_SETTINGS)
    path = settings_path()
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)       # V4.2.4: read again only when the file changed (the project list asked for it once per project)
        hit = _SET_CACHE.get("v")
        if hit and hit[0] == key:
            saved = copy.deepcopy(hit[1])
        else:
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            if saved.get("layout") != 2:          # settings from the first version: new naming defaults
                saved.update(name_pattern=DEFAULT_SETTINGS["name_pattern"], replace_char=DEFAULT_SETTINGS["replace_char"], layout=2)
            _SET_CACHE["v"] = (key, copy.deepcopy(saved))
        s.update(saved)
    except (OSError, json.JSONDecodeError):
        pass
    return s


def save_settings(s):
    tmp = settings_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    os.replace(tmp, settings_path())


def library(s=None):
    s = s or get_settings()
    return os.path.abspath(os.path.expanduser(s["library"] or DEFAULT_LIBRARY))


def inbox_dir(s=None):
    s = s or get_settings()
    if s["inbox"]:
        return os.path.abspath(os.path.expanduser(s["inbox"]))
    return os.environ.get("PS_INBOX") or os.path.join(library(s), "_Inbox")


def removed_dir(s=None):
    return os.path.join(library(s), "_Removed")


# ---- Entrada drafts: what was typed for a file not filed yet, kept on disk so it survives switching documents, tabs
# or closing the program. Tied to the file's name and modification time: a file replaced or changed starts clean.
_draft_lock = threading.Lock()


# ---- Entrada files already filed whose original could not be deleted (Windows keeps a file that is open in another
# program, or held by OneDrive or the antivirus for a moment). They are hidden from Entrada and deleted once free.
_pend_lock = threading.Lock()


def remove_retry(path, tries=6, wait=0.25):
    import time as _t
    for i in range(tries):
        try:
            if os.path.exists(path):
                make_writable(path)
                os.remove(path)
            return True
        except OSError:
            _t.sleep(wait)
    return not os.path.exists(path)


def _pend_path():
    return os.path.join(library(), "_archive", "pending_delete.json")


def pending_delete_add(path):
    with _pend_lock:
        d = _pend_load()
        try:
            st = os.stat(path)
            d[os.path.basename(path)] = {"size": st.st_size, "mtime": int(st.st_mtime)}
        except OSError:
            return
        _pend_save(d)


def _pend_load():
    try:
        with open(_pend_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _pend_save(d):
    p = _pend_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    os.replace(p + ".tmp", p)


def pending_delete_sweep():
    """Tries again to delete the filed originals still in Entrada; returns the names still waiting (hidden from Entrada).
    A file put back with other content (another size or date) is not touched: it is a new document."""
    with _pend_lock:
        d = _pend_load()
        if not d:
            return set()
        inbox = inbox_dir()
        left = {}
        for name, meta in d.items():
            p = os.path.join(inbox, name)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_size != meta.get("size") or int(st.st_mtime) != meta.get("mtime"):
                continue
            if not remove_retry(p, tries=1):
                left[name] = meta
        if left != d:
            _pend_save(left)
        return set(left)


def drafts_path(s=None):
    return os.path.join(library(s), "_archive", "inbox_drafts.json")


def drafts_load(s=None):
    try:
        with open(drafts_path(s), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _drafts_save(d, s=None):
    p = drafts_path(s)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, p)


def draft_set(name, modified, fields):
    """Saves (or with no fields, forgets) what was typed for one Entrada file. Returns the time it was saved."""
    name = os.path.basename(str(name or ""))
    if not name:
        raise ValueError("err_value")
    with _draft_lock:
        d = drafts_load()
        if fields:
            at = datetime.now().strftime("%Y-%m-%d %H:%M")
            d[name] = {"modified": int(modified or 0), "f": fields, "at": at}
        else:
            d.pop(name, None)
            at = ""
        _drafts_save(d)
    return at


def drafts_prune(live_names):
    """Drafts of files no longer in Entrada (filed, discarded, moved) are dropped."""
    with _draft_lock:
        d = drafts_load()
        gone = [k for k in d if k not in live_names]
        if gone:
            for k in gone:
                d.pop(k, None)
            _drafts_save(d)


def export_dir(s=None):
    s = s or get_settings()
    if s["export_dir"]:
        return os.path.abspath(os.path.expanduser(s["export_dir"]))
    d = os.path.join(os.path.expanduser("~"), "Downloads")
    return d if os.path.isdir(d) else library(s)


_LIBOK = {}


def library_problem(s=None):
    """'' when the archive folder can be written to, else the reason (for example Windows Controlled folder access)."""
    s = s or get_settings()
    key = library(s)
    if _LIBOK.get(key, 0) > time.time() - 60:          # V4.2.3: a write test on every screen update is slow on synced and scanned folders
        return ""
    try:
        ensure_dirs(s)
        test = os.path.join(library(s), "_archive", ".write_test")
        with open(test, "w") as f:
            f.write("ok")
        os.remove(test)
        _LIBOK[key] = time.time()
        return ""
    except OSError as e:
        return f"{e.strerror or e} ({getattr(e, 'filename', '') or library(s)})"


def ensure_dirs(s=None):
    s = s or get_settings()
    for d in (library(s), inbox_dir(s), os.path.join(library(s), "_archive")):
        os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------- database

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, short TEXT NOT NULL, tax_id TEXT, country TEXT,
  currency TEXT, accountant_name TEXT, accountant_email TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS suppliers(
  tax_key TEXT PRIMARY KEY, legal_name TEXT, short_name TEXT, address TEXT, country TEXT,
  source TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS documents(
  id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL, kind TEXT NOT NULL, doc_date TEXT NOT NULL,
  number TEXT, party_tax TEXT, party_name TEXT, total TEXT, currency TEXT, vat TEXT, category TEXT,
  paid INTEGER DEFAULT 0, note TEXT, rel_path TEXT NOT NULL, sha256 TEXT NOT NULL, original_name TEXT,
  source TEXT, atcud TEXT, filed_at TEXT, updated_at TEXT, removed INTEGER DEFAULT 0, rel_path2 TEXT);
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY, ts TEXT, doc_id INTEGER, action TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS ix_docs_company ON documents(company_id, doc_date);
CREATE TABLE IF NOT EXISTS properties(
  id INTEGER PRIMARY KEY, ref TEXT NOT NULL, address TEXT, place TEXT, business TEXT, status TEXT, typology TEXT,
  owner_name TEXT, owner_tax TEXT, artigo TEXT, descricao TEXT, price TEXT, note TEXT, na TEXT DEFAULT '[]',
  folder TEXT, created TEXT, updated TEXT, closed_at TEXT);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, property_id INTEGER, stage TEXT, title TEXT, due TEXT, done_at TEXT,
  done_by TEXT, created TEXT, sort INTEGER);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, property_id INTEGER, ts TEXT, user TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS people(id INTEGER PRIMARY KEY, name TEXT, tax TEXT, phone TEXT, email TEXT, address TEXT, note TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS process_people(property_id INTEGER, person_id INTEGER, role TEXT);
CREATE TABLE IF NOT EXISTS contracts(id INTEGER PRIMARY KEY, template_id TEXT, template_name TEXT, number INTEGER, year INTEGER,
  property_id INTEGER, doc_id INTEGER, parties TEXT, created TEXT, user TEXT);
CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY, property_id INTEGER, portal TEXT, code TEXT, url TEXT, published TEXT,
  active INTEGER DEFAULT 1, note TEXT, created TEXT, user TEXT, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS media_batches(id INTEGER PRIMARY KEY, property_id INTEGER, author TEXT, hired INTEGER DEFAULT 0,
  expense_id INTEGER, note TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS rentals(id INTEGER PRIMARY KEY, ref TEXT, property_id INTEGER, owner_id INTEGER, tenant_id INTEGER,
  address TEXT, place TEXT, rent TEXT, due_day INTEGER DEFAULT 8, start TEXT, end_date TEXT, notice_days INTEGER DEFAULT 120,
  deposit TEXT, fee_kind TEXT DEFAULT 'pct', fee_value TEXT, fee_vat TEXT DEFAULT '23', rent_to_me INTEGER DEFAULT 1,
  active INTEGER DEFAULT 1, note TEXT, folder TEXT, created TEXT, ended TEXT);
CREATE TABLE IF NOT EXISTS rental_months(rental_id INTEGER, period TEXT, due TEXT, paid TEXT, paid_date TEXT,
  receipt INTEGER DEFAULT 0, note TEXT, PRIMARY KEY(rental_id, period));
CREATE TABLE IF NOT EXISTS rental_moves(id INTEGER PRIMARY KEY, rental_id INTEGER, mdate TEXT, kind TEXT, category TEXT,
  description TEXT, amount TEXT, doc_id INTEGER, created TEXT, user TEXT, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS rental_reports(id INTEGER PRIMARY KEY, number INTEGER, year INTEGER, owner_id INTEGER,
  date_from TEXT, date_to TEXT, rel_docx TEXT, rel_pdf TEXT, totals TEXT, created TEXT, user TEXT);
CREATE TABLE IF NOT EXISTS budgets(property_id INTEGER, category TEXT, amount TEXT, PRIMARY KEY(property_id, category));
CREATE TABLE IF NOT EXISTS al_bookings(id INTEGER PRIMARY KEY, rental_id INTEGER, guest TEXT, nationality TEXT, guests INTEGER DEFAULT 1,
  checkin TEXT, checkout TEXT, channel TEXT, gross TEXT, fees TEXT, cleaning TEXT, tourist_tax TEXT, siba_done TEXT DEFAULT '',
  invoiced INTEGER DEFAULT 0, note TEXT, created TEXT, user TEXT, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS impic_reports(period TEXT PRIMARY KEY, sent_at TEXT, rel_path TEXT, user TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, property_id INTEGER, exp_date TEXT, category TEXT, supplier TEXT,
  supplier_tax TEXT, amount TEXT, note TEXT, doc_id INTEGER, sent_ia TEXT DEFAULT '', created TEXT, user TEXT, removed INTEGER DEFAULT 0);
"""


def db_path(s=None):
    return os.path.join(library(s), "_archive", "archive.db")


_MIG = threading.Lock()


def db(s=None):
    """A connection with the schema and every migration applied. One at a time: two threads opening the archive together must not both add the same column."""
    with _MIG:
        return _db_open(s)


_IDX_DONE = set()


def _speed_indexes(con, s=None):
    """V4.2.2: the project list asks every table for the rows of each project; without an index that is a full read per project and the
    start gets slower with every document. Made once per archive and per run, only where the table and column exist."""
    key = db_path(s)
    if key in _IDX_DONE:
        return
    try:
        have = {r[0]: [c[1] for c in con.execute("PRAGMA table_info(%s)" % r[0])] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t, cols in have.items():
            if "property_id" in cols and t not in ("properties",):
                con.execute("CREATE INDEX IF NOT EXISTS ix_%s_prop ON %s(property_id)" % (t, t))
        if "documents" in have:
            con.execute("CREATE INDEX IF NOT EXISTS ix_docs_sha ON documents(sha256)")
            con.execute("CREATE INDEX IF NOT EXISTS ix_docs_fam ON documents(family, removed, number)")
        con.commit()
        _IDX_DONE.add(key)
    except sqlite3.Error as e:
        print("indexes:", repr(e)[:120], flush=True)


_READY = set()


def _db_open(s=None):
    path = db_path(s)
    if path in _READY and os.path.exists(path):     # V4.2.3: schema, migrations and folder checks are done once per run, not on each of the hundreds of openings of a screen update
        con = sqlite3.connect(path, timeout=10)
        con.row_factory = sqlite3.Row
        con.create_function("plain", 1, lambda v: plain(v) if v is not None else "", deterministic=True)
        con.create_function("typename", 1, type_names_all, deterministic=True)
        return con
    ensure_dirs(s)
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    con.create_function("plain", 1, lambda v: plain(v) if v is not None else "", deterministic=True)
    con.create_function("typename", 1, type_names_all, deterministic=True)
    con.executescript(SCHEMA)
    con.executescript(PROD_SCHEMA)
    if "paid_at" not in [r[1] for r in con.execute("PRAGMA table_info(pay_plan)")]:      # V3.5: a payment line can be marked paid
        con.execute("ALTER TABLE pay_plan ADD COLUMN paid_at TEXT DEFAULT ''")
    if "shot_at" not in [r[1] for r in con.execute("PRAGMA table_info(shoot_days)")]:     # V3.5: a shoot day can be marked as shot
        con.execute("ALTER TABLE shoot_days ADD COLUMN shot_at TEXT DEFAULT ''")
    if "post" not in [r[1] for r in con.execute("PRAGMA table_info(shoot_days)")]:        # V4.2: where each shoot day stands in post-production
        con.execute("ALTER TABLE shoot_days ADD COLUMN post TEXT DEFAULT '{}'")
    con.executescript(CAL_SCHEMA)
    con.executescript(STUDIO_SCHEMA)
    studio_cols(con)
    cols = [r[1] for r in con.execute("PRAGMA table_info(documents)")]
    if "rel_path2" not in cols:                       # archive made by the first version
        con.execute("ALTER TABLE documents ADD COLUMN rel_path2 TEXT")
        con.commit()
    if "doc_type" not in cols:                        # invoice, credit note, receipt, bank transfer...
        con.execute("ALTER TABLE documents ADD COLUMN doc_type TEXT")
        con.commit()
    if "sent_at" not in cols:                         # when it went to the accountant (the accounting copy is then cleared)
        con.execute("ALTER TABLE documents ADD COLUMN sent_at TEXT")
        con.commit()
    if "family" not in cols:                          # invoice: expense or income; property: a document of a property
        con.execute("ALTER TABLE documents ADD COLUMN family TEXT DEFAULT 'invoice'")
        con.execute("ALTER TABLE documents ADD COLUMN property_id INTEGER")
        con.execute("ALTER TABLE documents ADD COLUMN expires TEXT")
        con.commit()
    if "stage" not in cols:                           # V2: the stage of the process a document belongs to
        con.execute("ALTER TABLE documents ADD COLUMN stage TEXT")
        con.commit()
    pcols = [r[1] for r in con.execute("PRAGMA table_info(properties)")]
    for c in ("stage", "state", "archived_year", "commission", "cpcv_date", "deed_date", "price_src", "source_folder") + INVEST_FIELDS:
        if c not in pcols:
            con.execute(f"ALTER TABLE properties ADD COLUMN {c} TEXT")
    tcols = [r[1] for r in con.execute("PRAGMA table_info(tasks)")]
    if "link_kind" not in tcols:                      # V3.5: a task can point at anything in the project
        con.execute("ALTER TABLE tasks ADD COLUMN link_kind TEXT DEFAULT ''")
        con.execute("ALTER TABLE tasks ADD COLUMN link_id INTEGER DEFAULT 0")
        tcols += ["link_kind", "link_id"]
    ecols = [r[1] for r in con.execute("PRAGMA table_info(expenses)")]
    if "paid_at" not in ecols:                        # V3.5: a cost can be planned and paid later; the old ones count as paid
        con.execute("ALTER TABLE expenses ADD COLUMN due TEXT DEFAULT ''")
        con.execute("ALTER TABLE expenses ADD COLUMN paid_at TEXT DEFAULT ''")
        con.execute("UPDATE expenses SET paid_at=COALESCE(NULLIF(exp_date,''), substr(created,1,10))")
    if "doc_type" not in tcols:                       # V2.1: the document a task waits for, and the key of automatic tasks
        con.execute("ALTER TABLE tasks ADD COLUMN doc_type TEXT DEFAULT ''")
        con.execute("ALTER TABLE tasks ADD COLUMN auto_key TEXT DEFAULT ''")
        for t in rows(con.execute("SELECT id, stage, title FROM tasks")):
            k = task_doc(t["stage"], t["title"])
            if k:
                con.execute("UPDATE tasks SET doc_type=? WHERE id=?", (k, t["id"]))
    pecols = [r[1] for r in con.execute("PRAGMA table_info(people)")]
    for c in PERSON_EXTRA:                            # V3.1: what a contract asks about a person
        if c not in pecols:
            con.execute(f"ALTER TABLE people ADD COLUMN {c} TEXT DEFAULT ''")
    dcols = [r[1] for r in con.execute("PRAGMA table_info(documents)")]
    if "body" not in dcols:                           # V2.2: the words of the document, for searching
        con.execute("ALTER TABLE documents ADD COLUMN body TEXT DEFAULT NULL")
    if "rental_id" not in dcols:                      # V4.1: a document or invoice of a managed rental
        con.execute("ALTER TABLE documents ADD COLUMN rental_id INTEGER")
    if "provider" not in dcols:                       # who handed the document to the company (mediator, notary...)
        con.execute("ALTER TABLE documents ADD COLUMN provider TEXT DEFAULT ''")
    rcols = [r[1] for r in con.execute("PRAGMA table_info(rentals)")]
    for c in ("unit_kind", "unit_name", "unit_fracao", "unit_artigo", "unit_descricao", "unit_lic"):   # a unit of a property; V1.5: its own registry data
        if c not in rcols:
            con.execute(f"ALTER TABLE rentals ADD COLUMN {c} TEXT DEFAULT ''")
    ccols = [r[1] for r in con.execute("PRAGMA table_info(contracts)")]
    if "rel_path" not in ccols:                       # V3.4: a contract made without a process lives in Contratos
        con.execute("ALTER TABLE contracts ADD COLUMN rel_path TEXT DEFAULT ''")
        con.execute("ALTER TABLE contracts ADD COLUMN title TEXT DEFAULT ''")
    if "data" not in ccols:                           # Property Investor V1.1: contracts written from the clause library
        con.execute("ALTER TABLE contracts ADD COLUMN data TEXT DEFAULT ''")
        con.execute("ALTER TABLE contracts ADD COLUMN rental_id INTEGER")
    if "sent_ia" not in dcols:                        # V3.2: a commission invoice copied to Invoice Archive; the batch of a photo or video
        con.execute("ALTER TABLE documents ADD COLUMN sent_ia TEXT DEFAULT ''")
        con.execute("ALTER TABLE documents ADD COLUMN media_id INTEGER")
    if "pays_id" not in dcols:                        # Property Investor V1.5.8: the invoice a payment receipt pays
        con.execute("ALTER TABLE documents ADD COLUMN pays_id INTEGER")
    if con.execute("PRAGMA user_version").fetchone()[0] < 2:      # V2.1.1: the "close and archive" task ticks itself
        for t in rows(con.execute("SELECT id, stage, title FROM tasks WHERE doc_type IS NULL OR doc_type=''")):
            k = task_doc(t["stage"], t["title"])
            if k:
                con.execute("UPDATE tasks SET doc_type=? WHERE id=?", (k, t["id"]))
        con.execute("PRAGMA user_version=2")
    con.executescript(STUDIO_SCHEMA)                  # V3.11.0: leads, time, mileage, recurring billing, crew, gear, templates
    studio_cols(con)
    con.commit()
    _speed_indexes(con, s)
    _READY.add(path)
    return con


def now():
    return datetime.now().isoformat(timespec="seconds")


def log(con, doc_id, action, detail):
    con.execute("INSERT INTO audit(ts, doc_id, action, detail) VALUES(?,?,?,?)",
                (now(), doc_id, action, json.dumps(detail, ensure_ascii=False) if not isinstance(detail, str) else detail))


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


# ---------------------------------------------------------------- tax numbers

def pt_nif_ok(n):
    if not re.fullmatch(r"\d{9}", n or ""):
        return False
    total = sum(int(n[i]) * (9 - i) for i in range(8))
    check = 11 - total % 11
    return (0 if check >= 10 else check) == int(n[8])


def ch_uid_ok(n):
    if not re.fullmatch(r"\d{9}", n or ""):
        return False
    w = (5, 4, 3, 2, 7, 6, 5, 4)
    check = 11 - sum(int(n[i]) * w[i] for i in range(8)) % 11
    if check == 11:
        check = 0
    return check != 10 and check == int(n[8])


def normalize_tax(raw, default_country="PT"):
    """Returns {key, country, number, display, valid} or None. key is what the supplier list is indexed by."""
    t = (raw or "").upper().strip()
    if not t:
        return None
    t = re.sub(r"\b(MWST|TVA|IVA|VAT|HR|RC)\b", "", t)
    m = re.search(r"CHE[\s.\-]*(\d{3})[\s.\-]*(\d{3})[\s.\-]*(\d{3})", t)
    if m:
        n = "".join(m.groups())
        return {"key": "CH" + n, "country": "CH", "number": n,
                "display": f"CHE-{n[:3]}.{n[3:6]}.{n[6:]}", "valid": ch_uid_ok(n)}
    t = re.sub(r"[\s.\-/]", "", t)
    m = re.fullmatch(r"([A-Z]{2})([0-9A-Z]{2,14})", t)
    if m and m.group(1) != "CH":
        cc, n = m.groups()
        cc = "EL" if cc == "GR" else cc
        return {"key": cc + n, "country": cc, "number": n, "display": cc + n,
                "valid": pt_nif_ok(n) if cc == "PT" else True}
    if re.fullmatch(r"\d{9}", t):
        cc = default_country if default_country in ("PT", "CH") else "PT"
        if cc == "CH":
            return {"key": "CH" + t, "country": "CH", "number": t, "display": f"CHE-{t[:3]}.{t[3:6]}.{t[6:]}", "valid": ch_uid_ok(t)}
        return {"key": "PT" + t, "country": "PT", "number": t, "display": t, "valid": pt_nif_ok(t)}
    if re.fullmatch(r"[0-9A-Z]{4,16}", t):
        return {"key": "XX" + t, "country": "", "number": t, "display": t, "valid": True}
    return None


def same_tax(a, b):
    na, nb = normalize_tax(a), normalize_tax(b)
    return bool(na and nb and na["number"] == nb["number"] and (na["country"] == nb["country"] or not na["country"] or not nb["country"]))


# ---------------------------------------------------------------- file names

WIN_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
BAD_CHARS = '<>:"/\\|?*'


def clean_part(text, rep=" "):
    """Makes one piece of a file or folder name safe on Windows and Mac."""
    rep = rep if rep in (" ", "-", "_", "") else " "
    t = unicodedata.normalize("NFC", str(text or ""))
    t = re.sub(r'[<>:"/\\|?*]+(?=\s)', "", t)          # "Lda: Lisboa" -> "Lda Lisboa", no stray separator
    t = "".join(rep if (c in BAD_CHARS or ord(c) < 32) else c for c in t)
    t = re.sub(r"\s+", " ", t)
    if rep and rep != " ":
        t = re.sub(re.escape(rep) + r"{2,}", rep, t)
    t = t.strip(" ." + (rep if rep else ""))
    if t.upper().split(".")[0] in WIN_RESERVED:
        t += "_"
    return t


def date_display(iso):
    return iso or ""


def format_date(iso, fmt="YMD", sep="-"):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso or ""):
        return iso or ""
    y, m, d = iso[:4], iso[5:7], iso[8:10]
    return sep.join({"DMY": (d, m, y), "MDY": (m, d, y)}.get(fmt, (y, m, d)))


def build_name(pattern, fields, rep=" ", max_len=140, date_fmt="YMD"):
    values = {
        "date": format_date(fields.get("doc_date", ""), date_fmt),
        "name": fields.get("party_short") or fields.get("party_name") or "",
        "number": fields.get("number", ""),
        "total": fields.get("total", ""),
        "currency": fields.get("currency", ""),
        "kind": fields.get("kind_label", ""),
        "category": fields.get("category", ""),
    }
    parts = re.split(r"(\{[a-z]+\})", pattern or "{date}_{name}_{number}")
    out = []
    for p in parts:
        m = re.fullmatch(r"\{([a-z]+)\}", p)
        if m:
            out.append(clean_part(values.get(m.group(1), ""), rep))
        else:
            out.append(p if re.fullmatch(r"[ _\-.]*", p) else clean_part(p, rep))
    name = "".join(out)
    name = re.sub(r"(^[_\- ]+|[_\- ]+$)", "", name)
    name = re.sub(r"([_\-])[_\- ]*\1+", r"\1", name)       # empty fields leave no double separators
    name = re.sub(r" {2,}", " ", name)
    name = clean_part(name, rep) or "invoice"
    return name[:max_len].rstrip(" .")


def unique_path(folder, base, ext, skip=None):
    p = os.path.join(folder, base + ext)
    n = 2
    while os.path.exists(p) and (skip is None or os.path.normcase(os.path.abspath(p)) != os.path.normcase(os.path.abspath(skip))):
        p = os.path.join(folder, f"{base} ({n}){ext}")
        n += 1
    return p


FOLDER_WORDS = {
    "pt": {"acc": "Contabilidade", "expense": "Despesas", "income": "Receitas", "suppliers": "Fornecedores", "clients": "Clientes",
           "months": ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]},
    "en": {"acc": "Accounting", "expense": "Expenses", "income": "Income", "suppliers": "Suppliers", "clients": "Clients",
           "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]},
    "es": {"acc": "Contabilidad", "expense": "Gastos", "income": "Ingresos", "suppliers": "Proveedores", "clients": "Clientes",
           "months": ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]},
    "fr": {"acc": "Comptabilité", "expense": "Dépenses", "income": "Recettes", "suppliers": "Fournisseurs", "clients": "Clients",
           "months": ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]},
}
KIND_FOLDERS = {k: {"expense": v["expense"], "income": v["income"]} for k, v in FOLDER_WORDS.items()}


def folder_words(s, lang=None):
    """Folder names stay in the language used at the first filing, so changing the screen language never moves folders."""
    lang = lang or s.get("folder_lang") or s.get("ui_lang") or "en"
    return FOLDER_WORDS.get(lang, FOLDER_WORDS["en"])


def fix_folder_lang(s):
    if not s.get("folder_lang"):
        s["folder_lang"] = s.get("ui_lang") if s.get("ui_lang") in FOLDER_WORDS else "en"
        save_settings(s)
    return s


def month_folder(w, doc_date, s=None):
    """One folder per month; every invoice dated in that month goes in it, whatever the day."""
    m = int(doc_date[5:7])
    if (s or {}).get("month_folder", "number_name") == "number_name":
        return f"{m:02d}. {w['months'][m - 1]}"          # 01. Janeiro ... 12. Dezembro: always in calendar order
    return w["months"][m - 1]


def company_root(s, company, con):
    """The first company files straight into the archive folder; any further company gets its own sub-folder."""
    first = con.execute("SELECT MIN(id) FROM companies").fetchone()[0]
    if company["id"] == first:
        return library(s)
    return os.path.join(library(s), clean_part(company["short"] or company["name"], " ") or f"Company {company['id']}")


def accounting_folder(s, company, kind, doc_date, con):
    w = folder_words(s)
    return os.path.join(company_root(s, company, con), w["acc"], doc_date[:4], month_folder(w, doc_date, s), w[kind])


# a document of a supplier, client or person that belongs to no process: Fornecedores, Clientes or Pessoas / name / Documentos / year
PARTY_DOC_WORDS = {"pt": ("Pessoas", "Documentos"), "en": ("People", "Documents"), "es": ("Personas", "Documentos"), "fr": ("Personnes", "Documents")}
PARTY_ROLES = ("supplier", "client", "person")


def party_doc_folder(s, company, role, party, doc_date, con):
    w = folder_words(s)
    pw = PARTY_DOC_WORDS.get(s.get("folder_lang") or "pt", PARTY_DOC_WORDS["pt"])
    group = {"supplier": w["suppliers"], "client": w["clients"]}.get(role, pw[0])
    return os.path.join(company_root(s, company, con), group, clean_part(party, " ") or "-", pw[1], doc_date[:4])


def party_folder(s, company, kind, party, doc_date, con):
    w = folder_words(s)
    group = w["suppliers"] if kind == "expense" else w["clients"]
    return os.path.join(company_root(s, company, con), group, clean_part(party, " ") or "-", doc_date[:4], month_folder(w, doc_date, s))


def target_folder(s, company, kind, doc_date):        # kept for older update files
    y, m = doc_date[:4], doc_date[5:7]
    return os.path.join(library(s), clean_part(company["short"] or company["name"], " "), y, m)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_readonly(p):
    try:
        os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    except OSError:
        pass


def make_writable(p):
    try:
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE | stat.S_IRGRP | stat.S_IROTH)
    except OSError:
        pass


def image_to_pdf(src, dst):
    from PIL import Image, ImageOps
    frames = []
    with Image.open(src) as im:
        i = 0
        while True:
            try:
                im.seek(i)
            except EOFError:
                break
            fr = ImageOps.exif_transpose(im.copy()).convert("RGB")
            frames.append(fr)
            i += 1
    if not frames:
        raise ValueError("The image could not be read.")
    frames[0].save(dst, "PDF", resolution=300.0, save_all=True, append_images=frames[1:])


# ---------------------------------------------------------------- companies and suppliers

def companies(con):
    return rows(con.execute("SELECT * FROM companies ORDER BY name COLLATE NOCASE"))


def save_company(con, c):
    name = str(c.get("name", "")).strip()
    if not name:
        raise ValueError("err_company_name")
    short = clean_part(c.get("short") or name, " ")
    vals = (name, short, str(c.get("tax_id", "")).strip(), str(c.get("country", "PT")).upper(),
            str(c.get("currency", "EUR")).upper(), str(c.get("accountant_name", "")).strip(),
            str(c.get("accountant_email", "")).strip())
    if c.get("id"):
        old = con.execute("SELECT * FROM companies WHERE id=?", (c["id"],)).fetchone()
        if not old:
            raise ValueError("err_not_found")
        con.execute("UPDATE companies SET name=?, short=?, tax_id=?, country=?, currency=?, accountant_name=?, accountant_email=? WHERE id=?",
                    vals + (c["id"],))
        return int(c["id"])
    cur = con.execute("INSERT INTO companies(name, short, tax_id, country, currency, accountant_name, accountant_email, created) VALUES(?,?,?,?,?,?,?,?)",
                      vals + (now(),))
    return cur.lastrowid


DEFAULT_COMPANY = {"pt": "A minha empresa", "en": "My business", "es": "Mi empresa", "fr": "Mon entreprise"}


def ensure_default_company(con, lang="en"):
    """The program works from the first start: one profile exists, the user can rename it and add the tax number later."""
    if con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]:
        return
    name = DEFAULT_COMPANY.get(lang, DEFAULT_COMPANY["en"])
    con.execute("INSERT INTO companies(name, short, tax_id, country, currency, accountant_name, accountant_email, created) VALUES(?,?,?,?,?,?,?,?)",
                (name, name, "", "PT" if lang in ("pt", "") else ("CH" if lang == "fr" else "PT"), "EUR" if lang != "fr" else "CHF", "", "", now()))
    con.commit()


def sync_company(con, s=None):
    """V4.1.1: one company. The agency's details (Settings > Your company) are the only place to type the name, the tax
    number and the accountant; the company that files the invoices follows them. Its folder never moves: the first
    company files straight into the archive folder."""
    s = s or get_settings()
    c = s.get("company") or {}
    row = con.execute("SELECT * FROM companies ORDER BY id LIMIT 1").fetchone()
    if not row:
        return
    row = dict(row)
    want = {}
    if str(c.get("name") or "").strip():
        want["name"] = c["name"].strip()
        if row["short"] == row["name"] or row["short"] in DEFAULT_COMPANY.values():
            want["short"] = c["name"].strip()
    if str(c.get("nipc") or "").strip():
        want["tax_id"] = c["nipc"].strip()
    for k_set, k_row in (("acc_name", "accountant_name"), ("acc_email", "accountant_email")):
        if k_set in c:
            want[k_row] = str(c.get(k_set) or "").strip()
    changed = {k: v for k, v in want.items() if (row.get(k) or "") != v}
    if changed:
        con.execute("UPDATE companies SET " + ", ".join(f"{k}=?" for k in changed) + " WHERE id=?", list(changed.values()) + [row["id"]])
        log(con, None, "company_synced", changed)
        con.commit()


def rename_company_folder(con, old, new_short):
    s = get_settings()
    a = os.path.join(library(s), old["short"])
    b = os.path.join(library(s), new_short)
    if os.path.isdir(a) and not os.path.exists(b):
        os.rename(a, b)
        prefix = old["short"] + "/"
        for d in rows(con.execute("SELECT id, rel_path FROM documents WHERE company_id=?", (old["id"],))):
            rp = d["rel_path"].replace("\\", "/")
            if rp.startswith(prefix):
                con.execute("UPDATE documents SET rel_path=? WHERE id=?", (new_short + "/" + rp[len(prefix):], d["id"]))
        log(con, None, "company_folder_renamed", {"from": old["short"], "to": new_short})


def supplier(con, tax_key):
    r = con.execute("SELECT * FROM suppliers WHERE tax_key=?", (tax_key,)).fetchone()
    return dict(r) if r else None


def save_supplier(con, tax_key, legal_name=None, short_name=None, address=None, country=None, source=None):
    old = supplier(con, tax_key) or {}
    con.execute("INSERT OR REPLACE INTO suppliers(tax_key, legal_name, short_name, address, country, source, updated) VALUES(?,?,?,?,?,?,?)",
                (tax_key,
                 legal_name if legal_name is not None else old.get("legal_name", ""),
                 short_name if short_name is not None else old.get("short_name", ""),
                 address if address is not None else old.get("address", ""),
                 country if country is not None else old.get("country", ""),
                 source if source is not None else old.get("source", ""),
                 now()))


def suggest_short(legal):
    """EDP COMERCIAL - COMERCIALIZACAO DE ENERGIA, S.A. -> EDP Comercial SA (only a first proposal, the user can change it)."""
    t = re.split(r"\s+[-–]\s+|,", legal or "")[0].strip()
    t = re.sub(r"\b(SOCIEDADE|UNIPESSOAL)\b.*$", "", t, flags=re.I).strip() or t
    tail = ""
    m = re.search(r"\b(S\.?\s?A\.?|LDA\.?|SÀRL|SARL|S\.?A\.?R\.?L\.?|AG|GMBH|SA)\s*$", legal or "", re.I)
    if m:
        tail = " " + m.group(1).replace(".", "").replace(" ", "").upper().replace("LDA", "Lda").replace("SÀRL", "Sàrl").replace("SARL", "Sàrl").replace("GMBH", "GmbH")
        t = re.sub(r"\b(S\.?\s?A\.?|LDA\.?|SÀRL|SARL|AG|GMBH)\s*$", "", t, flags=re.I).strip()
    words = []
    for w in t.split():
        words.append(w if (len(w) <= 4 and w.isupper()) else w.capitalize())
    out = " ".join(words) + tail
    return out.strip()[:60]


# ---------------------------------------------------------------- filing

KIND_LABELS = {"en": {"expense": "Expense", "income": "Income"},
               "pt": {"expense": "Despesa", "income": "Receita"},
               "es": {"expense": "Gasto", "income": "Ingreso"},
               "fr": {"expense": "Dépense", "income": "Recette"}}


def kind_label(s, kind):
    return KIND_LABELS.get(s.get("ui_lang"), KIND_LABELS["en"]).get(kind, kind)


# Kinds of document. Invoice-like ones have an invoice number; the others a document number or reference.
DOC_TYPES = ["invoice", "invoice_receipt", "simplified", "receipt", "credit_note", "debit_note", "sale_slip",
             "state_payment", "bank_transfer", "direct_debit", "bank_statement", "proforma", "contract", "other"]
AT_DOC_CODES = {"FT": "invoice", "FR": "invoice_receipt", "FS": "simplified", "NC": "credit_note", "ND": "debit_note",
                "RC": "receipt", "RG": "receipt", "VD": "sale_slip", "TV": "sale_slip", "TD": "sale_slip"}


# What each kind of accounting document needs, in one table that both the screens and the filing read.
#   g      group: "acc" an accounting document, "pay" proof of a payment, "oth" anything else
#   req    what must be filled before it can be filed (everything else is optional and never holds a document back)
#   num    which number it carries: inv, receipt, credit, debit, slip, ref (a reference), or "" for none
#   rel    "settles": it closes an invoice that was open, "corrects": it changes an invoice already issued, "": nothing
#   cat    "vat": counts for VAT and the accountant; "cash": money moving; "none": no fiscal effect (a quote, a contract)
#   mk     markets where it is used: PT Portugal, CH Switzerland, EU other European countries
DOC_SPEC = {
    "invoice":         {"g": "acc", "req": ["party", "date", "number"], "num": "inv", "rel": "", "cat": "vat", "mk": ["PT", "CH", "EU"]},
    "invoice_receipt": {"g": "acc", "req": ["party", "date", "number"], "num": "inv", "rel": "", "cat": "vat", "mk": ["PT", "EU"], "paid": True},
    "simplified":      {"g": "acc", "req": ["party", "date", "number"], "num": "inv", "rel": "", "cat": "vat", "mk": ["PT", "EU"], "paid": True},
    "receipt":         {"g": "acc", "req": ["party", "date"], "num": "receipt", "rel": "settles", "cat": "cash", "mk": ["PT", "CH", "EU"], "paid": True},
    "credit_note":     {"g": "acc", "req": ["party", "date", "number"], "num": "credit", "rel": "corrects", "cat": "vat", "mk": ["PT", "CH", "EU"]},
    "debit_note":      {"g": "acc", "req": ["party", "date", "number"], "num": "debit", "rel": "corrects", "cat": "vat", "mk": ["PT", "EU"]},
    "sale_slip":       {"g": "acc", "req": ["party", "date"], "num": "slip", "rel": "", "cat": "vat", "mk": ["PT", "CH", "EU"], "paid": True},
    "state_payment":   {"g": "pay", "req": ["date", "total"], "num": "ref", "rel": "", "cat": "cash", "mk": ["PT", "CH", "EU"]},
    "bank_transfer":   {"g": "pay", "req": ["party", "date", "total"], "num": "ref", "rel": "settles", "cat": "cash", "mk": ["PT", "CH", "EU"]},
    "direct_debit":    {"g": "pay", "req": ["party", "date", "total"], "num": "ref", "rel": "settles", "cat": "cash", "mk": ["PT", "CH", "EU"]},
    "bank_statement":  {"g": "pay", "req": ["date"], "num": "", "rel": "", "cat": "cash", "mk": ["PT", "CH", "EU"]},
    "proforma":        {"g": "oth", "req": ["party", "date"], "num": "ref", "rel": "", "cat": "none", "mk": ["PT", "CH", "EU"]},
    "contract":        {"g": "oth", "req": ["party", "date"], "num": "ref", "rel": "", "cat": "none", "mk": ["PT", "CH", "EU"]},
    "other":           {"g": "oth", "req": ["party", "date"], "num": "ref", "rel": "", "cat": "none", "mk": ["PT", "CH", "EU"]},
}


def doc_req(doc_type):
    """The fields a kind of accounting document must have before it is filed."""
    return DOC_SPEC.get(doc_type if doc_type in DOC_SPEC else "invoice")["req"]


def markets_of(s):
    """Where the company works, from the setup: ["PT"], ["CH"], ["PT", "CH"] or ["EU"]."""
    m = s.get("markets")
    return [x for x in m if x in ("PT", "CH", "EU")] if isinstance(m, list) and m else ["PT"]


def doc_types_for(s):
    """The kinds of accounting document offered for this company's markets (the ones that make no sense there are left out)."""
    mk = set(markets_of(s))
    return [t for t in DOC_TYPES if mk & set(DOC_SPEC[t]["mk"])]


def doc_type_of(code_or_type):
    c = (code_or_type or "").strip()
    if c in DOC_TYPES:
        return c
    return AT_DOC_CODES.get(c.upper()[:2], "invoice")


@functools.lru_cache(maxsize=20000)
def _plain_s(v):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", v) if not unicodedata.combining(c)).casefold()


def plain(v):
    """Lower case, without accents: Café -> cafe, São -> sao (for searching and comparing). V4.2.2: remembered, the project list asks for the same words thousands of times."""
    return _plain_s(v if isinstance(v, str) else str(v))


def name_key(n):
    """The same supplier written differently: 'STUDIO LIGHTS, LDA.' = 'Studio Lights Lda' = 'studio lights lda'."""
    t = plain(n)
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\b(s a r l|s a|s l|l d a)\b", lambda m: m.group(0).replace(" ", ""), t)
    return re.sub(r"\s+", " ", t).strip()


def best_spelling(names, prefer=""):
    """The spelling to keep: the name you set yourself (prefer) if it is one of them; otherwise normal capitals
    (Studio Lights Lda) before ALL CAPS before all small letters, then the one used most, then without stray dots."""
    from collections import Counter
    c = Counter(n.strip() for n in names if n and n.strip())
    if not c:
        return ""
    def style(n):
        has_up, has_low = any(ch.isupper() for ch in n), any(ch.islower() for ch in n)
        return 0 if has_up and has_low else (1 if has_up else 2)
    if prefer and prefer.strip() in c and style(prefer.strip()) == 0:
        return prefer.strip()
    return sorted(c.items(), key=lambda kv: (style(kv[0]), -kv[1], kv[0].endswith((".", ",")), len(kv[0])))[0][0]


def canonical_party(con, name, tax):
    """Before filing: if this supplier/client is already in the archive (same tax number, or the same name in other
    capitals or accents), use the spelling and tax number already there. Returns (name, tax)."""
    name, tax = (name or "").strip(), (tax or "").strip()
    docs = rows(con.execute("SELECT party_name, party_tax FROM documents WHERE removed=0 AND family='invoice' AND party_name<>''"))
    same = []
    if tax:
        same = [d for d in docs if d["party_tax"] and same_tax(d["party_tax"], tax)]
    if not same and name:
        k = name_key(name)
        same = [d for d in docs if name_key(d["party_name"]) == k]
        taxes = {d["party_tax"] for d in same if d["party_tax"]}
        if tax and taxes and not any(same_tax(t, tax) for t in taxes):
            return name, tax                                # same name but a different tax number: a different party
        if not tax and len(taxes) == 1:
            tax = taxes.pop()
    if same:
        pref = ""
        t2 = normalize_tax(tax, "PT") if tax else None
        if t2:
            pref = (supplier(con, t2["key"]) or {}).get("short_name") or ""
        name = best_spelling([d["party_name"] for d in same], pref) or name
    return name, tax


def numbered_month_folders():
    """Once: move every filed invoice into numbered month folders (11. Novembro), so months sort in calendar order.
    The files stay the same; only their folder changes, and each move is in the history."""
    s = get_settings()
    if s.get("month_folders_v") == 2:
        return 0
    s["month_folder"] = "number_name"
    save_settings(s)
    con = db(s)
    try:
        ids = [r[0] for r in con.execute("SELECT id FROM documents WHERE removed=0")]
    finally:
        con.close()
    moved = 0
    for i in ids:
        try:
            r = update_document(i, {})
            moved += 1 if r else 0
        except Exception as e:
            print("month folders: could not move", i, repr(e), flush=True)
    s = get_settings()
    s["month_folders_v"] = 2
    save_settings(s)
    return moved


# ---------------------------------------------------------------- the archive follows its folder structure
LAYOUT_VERSION = 3         # raise it whenever a new build changes where documents are kept: the archive reorganizes itself at the next start
REORG = {"running": False, "done": 0, "total": 0, "report": None}
_reorg_gate = threading.Lock()


def layout_signature(s):
    """Everything that decides where a document is kept and what its file is called."""
    return "|".join(str(x) for x in (LAYOUT_VERSION, s.get("folder_lang") or "", s.get("month_folder") or "", s.get("name_pattern") or "",
                                     s.get("prop_name_pattern") or "", s.get("replace_char") or "", s.get("date_format") or ""))


def reorganize_needed():
    s = fix_folder_lang(get_settings())
    return (s.get("archive_layout") or "") != layout_signature(s)


def _relocate_party_doc(s, con, d):
    """A supplier's, client's or person's own document goes to that party's folder as the structure now says."""
    company = con.execute("SELECT * FROM companies WHERE id=?", (d["company_id"],)).fetchone()
    src = doc_abs(s, d, 0)
    if not company or not (src and os.path.exists(src)):
        raise ValueError("err_file_missing")
    role = d["kind"] if d.get("kind") in PARTY_ROLES else "supplier"
    folder = party_doc_folder(s, dict(company), role, d["party_name"], d["doc_date"], con)
    base = build_prop_name(s.get("prop_name_pattern") or DEFAULT_SETTINGS["prop_name_pattern"],
                           {"type": prop_type_name(d.get("doc_type") or "prop_other", flang(s)), "ref": d["party_name"], "doc_date": d["doc_date"],
                            "number": d.get("number", ""), "address": "", "issuer": d["party_name"]},
                           s["replace_char"], date_fmt=s.get("date_format", "DMY"))
    rel = _rel(s, _move_locked(src, folder, base, library(s)))
    if rel != d.get("rel_path"):
        con.execute("UPDATE documents SET rel_path=?, updated_at=? WHERE id=?", (rel, now(), d["id"]))
        log(con, d["id"], "edited", {"file": [d.get("rel_path"), rel]})
        con.commit()
        return True
    return False


def reorganize_archive():
    """Puts every filed document where the current folder structure says, one document at a time through the same code as an edit,
    so each move is checked, locked and in the history. Nothing is deleted. The archive is checked before and after, and the new
    structure is only remembered when every copy is still whole. A document that cannot move stays where it is and is listed.
    Runs once at a time. Returns what happened."""
    if not _reorg_gate.acquire(blocking=False):
        return REORG.get("report") or {"running": True}
    try:
        s = fix_folder_lang(get_settings())
        sig = layout_signature(s)
        con = db(s)
        try:
            docs = rows(con.execute("SELECT id, family, rental_id, property_id, rel_path, rel_path2 FROM documents WHERE removed=0 ORDER BY id"))
        finally:
            con.close()
        REORG.update(running=True, done=0, total=len(docs), report=None)
        before = verify_all() if docs else {"ok": 0, "changed": [], "missing": []}
        moved, failed, kept = 0, [], 0
        for d in docs:
            try:
                if d["family"] in ("invoice", "payment"):
                    update_document(d["id"], {})
                elif d["family"] == "property" and not d.get("rental_id") and d.get("property_id"):
                    update_property_doc(d["id"], {})
                elif d["family"] == "partydoc":
                    con = db(s)
                    try:
                        row = con.execute("SELECT * FROM documents WHERE id=?", (d["id"],)).fetchone()
                        _relocate_party_doc(s, con, dict(row))
                    finally:
                        con.close()
                else:
                    kept += 1                              # a unit's own paper and the like: left where it is
            except Exception as e:
                failed.append({"id": d["id"], "why": str(e)[:160]})
            REORG["done"] += 1
        con = db(s)
        try:
            now_paths = {r["id"]: (r["rel_path"], r["rel_path2"]) for r in rows(con.execute("SELECT id, rel_path, rel_path2 FROM documents WHERE removed=0"))}
        finally:
            con.close()
        for d in docs:
            if now_paths.get(d["id"]) and now_paths[d["id"]] != (d["rel_path"], d["rel_path2"]):
                moved += 1
        after = verify_all() if docs else before
        whole = not after["changed"] and not after["missing"] and after["ok"] >= before["ok"]
        done = whole                                   # nothing lost: the structure is remembered (a document that could not move is listed, and tried again on request)
        s2 = get_settings()
        if done:
            s2["archive_layout"] = sig
        s2["archive_reorg"] = {"when": now(), "documents": len(docs), "moved": moved, "failed": len(failed), "whole": whole}
        save_settings(s2)
        report = {"documents": len(docs), "moved": moved, "kept": kept, "failed": failed, "whole": whole, "copies": after["ok"],
                  "changed": after["changed"][:20], "missing": after["missing"][:20], "done": done, "signature": sig}
        con = db(s)
        try:
            log(con, None, "reorganized", {k: report[k] for k in ("documents", "moved", "kept", "whole", "done")} | {"failed": len(failed)})
            con.commit()
        finally:
            con.close()
        REORG.update(running=False, report=report)
        return report
    finally:
        REORG["running"] = False
        _reorg_gate.release()


def unify_parties():
    """Merges suppliers/clients written in different ways (capitals, accents, dots) or found once with and once without
    their tax number: one name, one tax number, one folder. Every change goes through update_document, so files are
    renamed and moved properly and each change is in the history. Returns what was merged."""
    s = get_settings()
    con = db(s)
    try:
        docs = rows(con.execute("SELECT id, party_name, party_tax FROM documents WHERE removed=0 AND family='invoice' AND party_name<>''"))
    finally:
        con.close()
    groups, by_tax, by_name = [], {}, {}
    for d in docs:                                          # 1. by tax number
        k = normalize_tax(d["party_tax"], "PT")["key"] if d["party_tax"] and normalize_tax(d["party_tax"], "PT") else ""
        if k:
            by_tax.setdefault(k, []).append(d)
    name_to_tax = {}
    for k, ds in by_tax.items():
        for d in ds:
            name_to_tax.setdefault(name_key(d["party_name"]), set()).add(k)
    for d in docs:                                          # 2. no tax number: join the one tax group with that name
        if d["party_tax"] and normalize_tax(d["party_tax"], "PT"):
            continue
        nk = name_key(d["party_name"])
        ks = name_to_tax.get(nk, set())
        if len(ks) == 1:
            by_tax[next(iter(ks))].append(d)
        else:
            by_name.setdefault(nk, []).append(d)
    groups = list(by_tax.values()) + list(by_name.values())
    merged = []
    for g in groups:
        names = {d["party_name"] for d in g}
        taxes = [d["party_tax"] for d in g if d["party_tax"]]
        if len(names) < 2 and not (taxes and len(taxes) < len(g)):
            continue
        tax = max(set(taxes), key=taxes.count) if taxes else ""
        pref = ""
        if tax:
            t2 = normalize_tax(tax, "PT")
            con = db(s)
            try:
                sup = supplier(con, t2["key"]) if t2 else None
            finally:
                con.close()
            pref = (sup or {}).get("short_name") or ""
        name = best_spelling([d["party_name"] for d in g], pref)
        changed = 0
        for d in g:
            want = {}
            if d["party_name"] != name:
                want["party_name"] = name
            if tax and not d["party_tax"]:
                want["party_tax"] = tax
            if want:
                try:
                    update_document(d["id"], want)
                    changed += 1
                except Exception as e:
                    print("unify: could not change", d["id"], repr(e), flush=True)
        if changed:
            merged.append({"name": name, "tax": tax, "variants": sorted(names - {name}), "changed": changed})
            t2 = normalize_tax(tax, "PT") if tax else None
            if t2:
                con = db(s)
                try:
                    save_supplier(con, t2["key"], short_name=name)
                    con.commit()
                finally:
                    con.close()
    # categories written in other capitals or accents: one spelling (no files move, only the label)
    with lock:
        con = db(s)
        try:
            cats = {}
            for r in con.execute("SELECT category, COUNT(*) FROM documents WHERE removed=0 AND family='invoice' AND category<>'' GROUP BY category"):
                cats.setdefault(plain(r[0]).strip(), []).extend([r[0]] * r[1])
            for k, spellings in cats.items():
                if len(set(spellings)) > 1:
                    keep = best_spelling(spellings)
                    con.execute("UPDATE documents SET category=? WHERE removed=0 AND category<>? AND category IN (%s)"
                                % ",".join("?" * len(set(spellings))), (keep, keep, *set(spellings)))
            con.commit()
        finally:
            con.close()
    return merged


def parse_amount(v):
    """1.250,00 / 1 250,00 / 1'250.00 / 1250.5 / € 12,30 / -12,30 -> '1250.00' style text; None when it is not an amount."""
    t = re.sub(r"[^\d,.\-]", "", str(v).replace("\u2212", "-"))
    if not re.search(r"\d", t):
        return None
    neg = t.startswith("-")
    t = t.lstrip("-")
    if "," in t and "." in t:
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in t:
        t = t.replace(",", ".") if re.search(r",\d{1,2}$", t) or t.count(",") == 1 and not re.search(r",\d{3}$", t) else t.replace(",", "")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    if not re.fullmatch(r"\d+(\.\d{1,4})?", t):
        return None
    return ("-" if neg else "") + t


def validate_fields(f):
    if not f.get("company_id"):
        raise ValueError("err_company")
    if f.get("kind") not in ("expense", "income"):
        raise ValueError("err_kind")
    req = doc_req(f.get("doc_type") if f.get("family") != "payment" else (f.get("doc_type") or "bank_transfer"))
    try:
        date.fromisoformat(f.get("doc_date", ""))
    except ValueError:
        if "date" in req:
            raise ValueError("err_date")
        f["doc_date"] = date.today().isoformat()       # a document with no date of its own (a statement, a contract) is dated today
    if not str(f.get("party_name", "")).strip():
        if "party" in req:
            raise ValueError("err_party")
        f["party_name"] = f["party_short"] = DOC_TYPE_NAMES.get(get_settings().get("ui_lang") or "pt", DOC_TYPE_NAMES["pt"]).get(doc_type_of(f.get("doc_type")), "-")
    for k in ("total", "vat"):
        if f.get(k):
            t = parse_amount(f[k])
            if t is None:
                if k == "vat":
                    continue                                  # VAT may be a free note such as "isento"
                raise ValueError("err_total")
            f[k] = t


def _amt(v):
    try:
        return float(str(v).replace(" ", "").replace(",", ".")) if str(v or "").strip() else None
    except ValueError:
        return None


def find_duplicates(con, company_id, party_tax, number, digest, total=None, currency=""):
    """The same file (same fingerprint), or the same number from a compatible party. V4.2: a number shared with an invoice of a clearly
    different amount is not the same invoice (old invoices filed before the program keep their own numbering, so numbers can repeat)."""
    out = rows(con.execute("SELECT id, rel_path FROM documents WHERE removed=0 AND sha256=?", (digest,)))
    if number:
        mine = _amt(total)
        for r in rows(con.execute("SELECT id, rel_path, party_tax, number, total, currency FROM documents WHERE removed=0 AND family='invoice' AND company_id=? AND number=?",
                                  (company_id, number))):
            if r["id"] in [o["id"] for o in out]:
                continue
            if not (not party_tax or not r["party_tax"] or same_tax(party_tax, r["party_tax"])):
                continue
            other = _amt(r.get("total"))
            if mine and other and (abs(mine - other) > 0.005 or (currency and r.get("currency") and currency != r["currency"])):
                continue
            out.append({"id": r["id"], "rel_path": r["rel_path"]})
    return out


def _place_copy(source_file, folder, base, digest, skip=None, ext=".pdf"):
    """Copies (or keeps) one archived copy, checks it against the fingerprint and locks it. Returns the path."""
    os.makedirs(folder, exist_ok=True)
    dest = unique_path(folder, base, ext, skip=skip)
    if skip and os.path.normcase(os.path.abspath(dest)) == os.path.normcase(os.path.abspath(skip)):
        return dest
    shutil.copy2(source_file, dest)
    if sha256_file(dest) != digest:
        os.remove(dest)
        raise ValueError("err_copy_check")
    make_readonly(dest)
    return dest


def _rel(s, p):
    return os.path.relpath(p, library(s)).replace("\\", "/")


def invoice_property(f):
    """The property an invoice belongs to (commission, certificate fee...): its id, or None. Never required."""
    try:
        pid = int(f.get("property_id") or 0)
    except (TypeError, ValueError):
        return None
    if not pid:
        return None
    con = db()
    try:
        if not con.execute("SELECT 1 FROM properties WHERE id=?", (pid,)).fetchone():
            raise ValueError("err_prop_missing")
    finally:
        con.close()
    return pid


INVOICE_PROP_TYPES = ("despesa", "fatura_comissao", "comprovativo")    # chosen in Entrada, filed in the accountant's tree
# A payment or transfer receipt is kept as family "payment": filed with the invoices (accountant's tree, the person's or
# supplier's folder) but never counted in the totals, since the invoice it pays is already counted.


def acc_type_of(f):
    """The accounting kind of document a row is: the one chosen on screen, else the one read from the document.
    A payment proof can only be a payment kind and an invoice only an invoice-like kind."""
    fam, dt = f.get("family"), f.get("doc_type")
    if fam == "property" and dt in INVOICE_PROP_TYPES:
        pay = dt == "comprovativo"
        chosen = f.get("inv_doc_type") or f.get("inv_type_guess") or ""
        ok = chosen in DOC_SPEC and (DOC_SPEC[chosen]["g"] == "pay") == pay
        return chosen if ok else ("bank_transfer" if pay else "invoice")
    return dt if dt in DOC_SPEC else "invoice"


def row_need(f):
    """What a row still lacks before it can be filed, by what its kind of document needs (the same table as the screen)."""
    fam, dt = f.get("family"), f.get("doc_type")
    if not (fam in ("invoice", "payment") or (fam == "property" and dt in INVOICE_PROP_TYPES)):
        return []
    req = doc_req(acc_type_of(f))
    need = []
    if "party" in req and not (f.get("party_short") or f.get("party_name") or "").strip():
        need.append("party")
    if "date" in req and fam != "property" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.get("doc_date") or ""):
        need.append("date")
    if "number" in req and fam != "property" and not str(f.get("number") or "").strip():      # a cost chosen by hand may have no number
        need.append("number")
    if "total" in req and not parse_amount(f.get("total") or ""):
        need.append("total")
    return need


def as_invoice(f):
    """V4: an expense or an invoice issued by the agency, chosen in To identify, becomes an invoice: in the accountant's
    tree and the supplier or client tree, linked to its process when it has one (a general cost has none)."""
    g = dict(f)
    g["family"] = "invoice"
    g["kind"] = "income" if f.get("doc_type") == "fatura_comissao" else "expense"
    g["doc_type"] = acc_type_of(f)                 # the kind picked on screen, else the one read from the document
    if f.get("doc_type") == "comprovativo":
        g["family"] = "payment"
        g["kind"] = "income" if f.get("pay_dir") == "in" else "expense"
        g["category"] = ""
    if not g.get("company_id"):
        con = db()
        try:
            g["company_id"] = first_company_id(con)
        finally:
            con.close()
    g["party_name"] = g["party_short"] = str(f.get("party_short") or f.get("party_name") or "").strip()
    if g["kind"] == "expense" and f.get("exp_cat") and not f.get("category"):
        names = EXP_CAT_NAMES.get(get_settings().get("ui_lang") or "pt", EXP_CAT_NAMES["pt"])
        g["category"] = names.get(f["exp_cat"], f["exp_cat"])
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", g.get("doc_date") or ""):
        g["doc_date"] = date.today().isoformat()
    return g


def file_document(src_path, f, force=False):
    """Files one inbox file twice: in the accounting tree (by month) and in the supplier or client tree (by name).
    Both copies are checked against the original, locked and recorded; then the inbox file is removed.
    A document of a property (family "property") goes to that property's folder instead (file_property_doc)."""
    rid = _int(f.get("rental_id"))
    if rid and f.get("family") == "property" and f.get("doc_type") == "despesa":
        # an expense of a unit is the company's own cost: an invoice for the accountant, linked to the unit and its property
        con = db()
        try:
            r = con.execute("SELECT property_id FROM rentals WHERE id=?", (rid,)).fetchone()
        finally:
            con.close()
        f = dict(f, property_id=(r[0] if r else None) or f.get("property_id"))
    elif rid and f.get("family") == "property" and f.get("doc_type") != "fatura_comissao":
        return file_rental_doc(src_path, f, force)          # a document of a unit: lease, identification, inventory
    if f.get("family") == "property" and f.get("to_party") and f.get("doc_type") not in INVOICE_PROP_TYPES \
            and not _int(f.get("property_id")) and not rid:
        return file_party_doc(src_path, f, force)
    if f.get("family") == "property" and f.get("doc_type") in INVOICE_PROP_TYPES:
        f = as_invoice(f)
    if f.get("family") == "property":
        return file_property_doc(src_path, f, force)
    s = fix_folder_lang(get_settings())
    f["doc_type"] = doc_type_of(f.get("doc_type")) if f.get("family") != "payment" else (f.get("doc_type") if f.get("doc_type") in DOC_TYPES else "bank_transfer")
    validate_fields(f)
    if DOC_SPEC.get(f["doc_type"], {}).get("paid") and "paid" not in f:     # a receipt, an invoice-receipt, a simplified invoice or a sales slip is paid by nature
        f["paid"] = True
    pid = invoice_property(f)
    with lock:
        con = db(s)
        made = []
        tmp_pdf = None
        try:
            company = con.execute("SELECT * FROM companies WHERE id=?", (f["company_id"],)).fetchone()
            if not company:
                raise ValueError("err_company")
            company = dict(company)
            ext = os.path.splitext(src_path)[1].lower()
            if ext != ".pdf":
                tmp_pdf = src_path + ".converting.pdf"
                image_to_pdf(src_path, tmp_pdf)
                source_file = tmp_pdf
            else:
                source_file = src_path
            digest = sha256_file(source_file)
            cname, ctax = canonical_party(con, f.get("party_short") or f.get("party_name"), f.get("party_tax", ""))
            if cname:
                f["party_short"] = f["party_name"] = cname
            f["party_tax"] = ctax
            if f.get("category"):
                f["category"] = canonical_category(con, f["category"])
            tax = normalize_tax(f.get("party_tax", ""), company["country"])
            party_tax = tax["display"] if tax else str(f.get("party_tax", "")).strip()
            dups = find_duplicates(con, company["id"], party_tax, str(f.get("number", "")).strip(), digest, f.get("total"), str(f.get("currency") or ""))
            if dups and not force:
                return {"duplicate": dups}
            party = str(f.get("party_short") or f.get("party_name")).strip()
            if tax and party:
                save_supplier(con, tax["key"], legal_name=f.get("party_legal") or f.get("party_name"),
                              short_name=f.get("party_short") or None, country=tax["country"],
                              source=f.get("lookup_source") or None)
            base = build_name(s["name_pattern"], dict(f, party_short=party, kind_label=kind_label(s, f["kind"])), s["replace_char"],
                              date_fmt=s.get("date_format", "DMY"))
            p1 = _place_copy(source_file, accounting_folder(s, company, f["kind"], f["doc_date"], con), base, digest)
            made.append(p1)
            p2 = _place_copy(source_file, party_folder(s, company, f["kind"], party, f["doc_date"], con), base, digest)
            made.append(p2)
            rel, rel2 = _rel(s, p1), _rel(s, p2)
            cur = con.execute(
                "INSERT INTO documents(company_id, kind, doc_date, number, party_tax, party_name, total, currency, vat, category, paid, note, "
                "rel_path, sha256, original_name, source, atcud, filed_at, updated_at, rel_path2, doc_type, family, property_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (company["id"], f["kind"], f["doc_date"], str(f.get("number", "")).strip(), party_tax,
                 party, str(f.get("total", "")), str(f.get("currency", "")).upper(),
                 str(f.get("vat", "")).replace(",", "."), str(f.get("category", "")).strip(), 1 if f.get("paid") else 0,
                 str(f.get("note", "")).strip(), rel, digest, os.path.basename(src_path), f.get("source", "manual"),
                 f.get("atcud", ""), now(), now(), rel2, doc_type_of(f.get("doc_type")), "payment" if f.get("family") == "payment" else "invoice", pid))
            doc_id = cur.lastrowid
            pays = _int(f.get("pays_id"))
            relk = DOC_SPEC.get(doc_type_of(f.get("doc_type")), {}).get("rel", "")
            if pays and (f.get("family") == "payment" or relk):    # linked to the invoice it pays, settles or corrects
                con.execute("UPDATE documents SET pays_id=? WHERE id=?", (pays, doc_id))
                if f.get("family") == "payment" or relk == "settles":      # a payment or a receipt closes the invoice
                    con.execute("UPDATE documents SET paid=1, updated_at=? WHERE id=? AND family='invoice'", (now(), pays))
                    log(con, pays, "paid_by", {"proof": doc_id})
                else:
                    log(con, pays, "corrected_by", {"note": doc_id})
            if rid:                                        # the management fee invoice of a rental
                con.execute("UPDATE documents SET rental_id=? WHERE id=?", (rid, doc_id))
            log(con, doc_id, "filed", {"file": rel, "file2": rel2, "sha256": digest, "from": os.path.basename(src_path), "forced_duplicate": bool(dups)})
            if pid and f["kind"] == "income":                # the commission invoice of a process
                tick_tasks(con, pid, "fatura_comissao")
            con.commit()
        except Exception:
            for m in made:                                 # never leave half a filing behind
                try:
                    make_writable(m)
                    os.remove(m)
                except OSError:
                    pass
            raise
        finally:
            con.close()
            if tmp_pdf and os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)
        gone = remove_retry(src_path)
        if not gone:                       # open in another program (or synced): hidden now, deleted once it is free
            pending_delete_add(src_path)
        return {"id": doc_id, "rel_path": rel, "rel_path2": rel2, "pending_delete": not gone}


def doc_abs(s, d, which=1):
    """which=1: the file to open (the accounting copy, or the supplier/client copy once the accounting copy was
    cleared after sending). which=2: the supplier/client copy. which=0: only the accounting copy, '' when cleared."""
    if which == 2:
        rp = d.get("rel_path2") or ""
    elif which == 0:
        rp = d.get("rel_path") or ""
    else:
        rp = d.get("rel_path") or d.get("rel_path2") or ""
    return os.path.join(library(s), rp.replace("/", os.sep)) if rp else ""


def _move_locked(src, folder, base, stop):
    os.makedirs(folder, exist_ok=True)
    dest = unique_path(folder, base, os.path.splitext(src)[1] or ".pdf", skip=src)
    if os.path.normcase(os.path.abspath(dest)) != os.path.normcase(os.path.abspath(src)):
        make_writable(src)
        shutil.move(src, dest)
        make_readonly(dest)
        cleanup_empty(os.path.dirname(src), stop)
    return dest


def update_document(doc_id, f):
    """Changes the details of a filed document. File content never changes; both copies are renamed or moved if needed."""
    s = fix_folder_lang(get_settings())
    with lock:
        con = db(s)
        try:
            old = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
            if not old:
                raise ValueError("err_not_found")
            old = dict(old)
            if old.get("family") == "property":
                con.close()
                return update_property_doc(doc_id, f)
            if old.get("family") == "partydoc":            # a supplier's, client's or person's document: its details only, the file stays
                upd = {k: str(f[k]).strip() for k in ("doc_date", "number", "party_tax", "party_name", "note", "expires") if k in f and f[k] is not None}
                if "doc_type" in f and f["doc_type"] in PROP_TYPE_KEYS:
                    upd["doc_type"] = f["doc_type"]
                if upd.get("doc_date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", upd["doc_date"]):
                    raise ValueError("err_date")
                if upd:
                    con.execute("UPDATE documents SET " + ", ".join(k + "=?" for k in upd) + ", updated_at=? WHERE id=?", (*upd.values(), now(), doc_id))
                    log(con, doc_id, "edited", upd)
                    con.commit()
                return {"id": doc_id}
            merged = dict(old)
            merged.update({k: v for k, v in f.items() if k in ("company_id", "kind", "doc_date", "number", "party_tax", "party_name",
                                                                 "total", "currency", "vat", "category", "paid", "note", "doc_type", "property_id")})
            merged["doc_type"] = doc_type_of(merged.get("doc_type"))
            merged["property_id"] = invoice_property(merged)
            merged["party_short"] = merged["party_name"]
            validate_fields(merged)
            company = dict(con.execute("SELECT * FROM companies WHERE id=?", (merged["company_id"],)).fetchone())
            tax = normalize_tax(merged.get("party_tax", ""), company["country"])
            if tax:
                merged["party_tax"] = tax["display"]
                save_supplier(con, tax["key"], short_name=merged["party_name"], country=tax["country"])
            base = build_name(s["name_pattern"], dict(merged, kind_label=kind_label(s, merged["kind"])), s["replace_char"],
                              date_fmt=s.get("date_format", "DMY"))
            lib = library(s)
            folder2 = party_folder(s, company, merged["kind"], merged["party_name"], merged["doc_date"], con)
            src2 = doc_abs(s, old, 2)
            if not old.get("rel_path"):                     # already sent: the accounting copy was cleared on purpose
                if not (src2 and os.path.exists(src2)):
                    raise ValueError("err_file_missing")
                dest2 = _move_locked(src2, folder2, base, lib)
                rel, rel2 = "", _rel(s, dest2)
            else:
                src = doc_abs(s, old, 0)
                if not os.path.exists(src):
                    raise ValueError("err_file_missing")
                dest = _move_locked(src, accounting_folder(s, company, merged["kind"], merged["doc_date"], con), base, lib)
                if src2 and os.path.exists(src2):
                    dest2 = _move_locked(src2, folder2, base, lib)
                else:                                       # filed by the first version: make the second copy now
                    dest2 = _place_copy(dest, folder2, base, old["sha256"])
                rel, rel2 = _rel(s, dest), _rel(s, dest2)
            changes = {k: [old.get(k), merged.get(k)] for k in ("company_id", "kind", "doc_date", "number", "party_tax", "party_name", "total",
                                                                 "currency", "vat", "category", "paid", "note", "doc_type", "property_id") if str(old.get(k) or "") != str(merged.get(k) or "")}
            if rel != (old["rel_path"] or ""):
                changes["file"] = [old["rel_path"], rel]
            if rel2 != (old.get("rel_path2") or ""):
                changes["file2"] = [old.get("rel_path2") or "", rel2]
            con.execute("UPDATE documents SET company_id=?, kind=?, doc_date=?, number=?, party_tax=?, party_name=?, total=?, currency=?, vat=?, "
                        "category=?, paid=?, note=?, rel_path=?, rel_path2=?, updated_at=?, doc_type=?, property_id=? WHERE id=?",
                        (merged["company_id"], merged["kind"], merged["doc_date"], merged.get("number", ""), merged.get("party_tax", ""),
                         merged["party_name"], str(merged.get("total", "")), str(merged.get("currency", "")).upper(), str(merged.get("vat", "")),
                         merged.get("category", ""), 1 if merged.get("paid") else 0, merged.get("note", ""), rel, rel2, now(),
                         merged["doc_type"], merged["property_id"], doc_id))
            if changes:
                log(con, doc_id, "edited", changes)
            con.commit()
            return {"id": doc_id, "rel_path": rel, "rel_path2": rel2}
        finally:
            con.close()


def convert_document(doc_id, f):
    """A filed document turns out to be another kind of document (a cost read as a project paper, an income invoice read as a cost...).
    The same file is filed again as the new kind, everything that pointed to the old record (plan lines, tasks, receipts) is moved to the
    new one, and the old record goes to _Removed with the reason. Returns the new record."""
    import tempfile
    s = fix_folder_lang(get_settings())
    con = db(s)
    try:
        old = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
    finally:
        con.close()
    if not old:
        raise ValueError("err_not_found")
    old = dict(old)
    src = next((x for x in (doc_abs(s, old, 0), doc_abs(s, old, 2)) if x and os.path.exists(x)), "")
    if not src:
        raise ValueError("err_file_missing")
    tmpd = tempfile.mkdtemp(prefix="reclass_")
    try:
        name = old.get("original_name") or os.path.basename(src)
        if not os.path.splitext(name)[1]:
            name += os.path.splitext(src)[1]
        tmp = os.path.join(tmpd, name)
        shutil.copy2(src, tmp)
        make_writable(tmp)
        f = dict(f)
        if not f.get("company_id"):
            f["company_id"] = old["company_id"]
        r = file_document(tmp, f, force=True)
        new_id = r["id"]
        with lock:
            con = db(s)
            try:
                for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('audit','documents')").fetchall():
                    cols = [c[1] for c in con.execute('PRAGMA table_info("%s")' % t)]
                    if "doc_id" in cols:
                        con.execute('UPDATE "%s" SET doc_id=? WHERE doc_id=?' % t, (new_id, doc_id))
                    if t == "tasks" and "link_kind" in cols:
                        con.execute("UPDATE tasks SET link_id=? WHERE link_kind='doc' AND link_id=?", (new_id, doc_id))
                con.execute("UPDATE documents SET pays_id=? WHERE pays_id=?", (new_id, doc_id))
                dcols = [c[1] for c in con.execute("PRAGMA table_info(documents)")]
                if "signed_at" in dcols:
                    con.execute("UPDATE documents SET signed_at=(SELECT signed_at FROM documents WHERE id=?) WHERE id=? AND COALESCE(signed_at,'')=''", (doc_id, new_id))
                log(con, new_id, "edited", {"reclassified from": [doc_id, ""]})
                con.commit()
            finally:
                con.close()
        remove_document(doc_id, "reclassified as document %d" % new_id)
        try:
            purge_document(doc_id)           # the new record holds everything; the old copy would only pile up in the removed list
        except Exception:
            pass
        return r
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def cleanup_empty(folder, stop):
    folder, stop = os.path.abspath(folder), os.path.abspath(stop)
    while folder.startswith(stop) and folder != stop:
        try:
            if os.listdir(folder):
                return
            os.rmdir(folder)
        except OSError:
            return
        folder = os.path.dirname(folder)


def remove_document(doc_id, reason=""):
    """Nothing is deleted: both copies move to _Removed and the record stays, marked as removed."""
    s = get_settings()
    with lock:
        con = db(s)
        try:
            d = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
            if not d:
                raise ValueError("err_not_found")
            d = dict(d)
            out = []
            for which, key in ((0, "rel_path"), (2, "rel_path2")):
                src = doc_abs(s, d, which)
                rel = d.get(key) or ""
                if src and os.path.exists(src):
                    dest_dir = os.path.join(removed_dir(s), os.path.dirname(rel))
                    os.makedirs(dest_dir, exist_ok=True)
                    base, ext = os.path.splitext(os.path.basename(src))
                    dest = unique_path(dest_dir, base, ext)
                    make_writable(src)
                    shutil.move(src, dest)
                    make_readonly(dest)
                    cleanup_empty(os.path.dirname(src), library(s))
                    rel = _rel(s, dest)
                out.append(rel)
            con.execute("UPDATE documents SET removed=1, rel_path=?, rel_path2=?, updated_at=? WHERE id=?", (out[0], out[1], now(), doc_id))
            log(con, doc_id, "removed", {"moved_to": out, "reason": reason})
            con.commit()
        finally:
            con.close()


def purge_document(doc_id):
    """Deletes for good a document that was removed before: its files in _Removed and its record. Whatever pointed at it
    (a payment line, a task, a receipt that paid it) lets go. Returns the number of files deleted."""
    s = get_settings(); n = 0
    with lock:
        con = db(s)
        try:
            d = con.execute("SELECT * FROM documents WHERE id=? AND removed=1", (doc_id,)).fetchone()
            if not d:
                raise ValueError("err_not_found")
            d = dict(d)
            for which in (0, 2):
                p = doc_abs(s, d, which)
                if p and os.path.isfile(p) and os.path.abspath(p).startswith(os.path.abspath(removed_dir(s))):
                    make_writable(p)
                    os.remove(p); n += 1
                    cleanup_empty(os.path.dirname(p), removed_dir(s))
            for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('audit','documents')").fetchall():
                cols = [c[1] for c in con.execute('PRAGMA table_info("%s")' % t)]
                if "doc_id" in cols:
                    try:
                        con.execute('UPDATE "%s" SET doc_id=NULL WHERE doc_id=?' % t, (doc_id,))
                    except Exception:
                        con.execute('DELETE FROM "%s" WHERE doc_id=?' % t, (doc_id,))
                if t == "tasks" and "link_kind" in cols:
                    con.execute("UPDATE tasks SET link_kind='', link_id=NULL WHERE link_kind='doc' AND link_id=?", (doc_id,))
            con.execute("UPDATE documents SET pays_id=NULL WHERE pays_id=?", (doc_id,))
            log(con, None, "purged", {"id": doc_id, "number": d.get("number", ""), "party": d.get("party_name", ""), "files": n})
            con.execute("DELETE FROM documents WHERE id=?", (doc_id,))
            con.commit()
        finally:
            con.close()
    return n


def restore_document(doc_id):
    """Undo of Remove: the copies come back from _Removed to their folders and the record is active again."""
    s = fix_folder_lang(get_settings())
    with lock:
        con = db(s)
        try:
            d = con.execute("SELECT * FROM documents WHERE id=? AND removed=1", (doc_id,)).fetchone()
            if not d:
                raise ValueError("err_not_found")
            d = dict(d)
            if d.get("family") == "property":
                p = get_property(con, d["property_id"])
                if not p:
                    raise ValueError("err_prop_missing")
                src = doc_abs(s, d, 0)
                if not (src and os.path.exists(src)):
                    raise ValueError("err_file_missing")
                d["stage"] = d.get("stage") or type_stage(d["doc_type"], p)
                folder = doc_folder(s, p, d)
                base = photo_base(folder, p["ref"], s["replace_char"]) if d["doc_type"] == "photos" else prop_doc_name(s, p, d)
                rel = _rel(s, _move_locked(src, folder, base, library(s)))
                con.execute("UPDATE documents SET removed=0, rel_path=?, updated_at=? WHERE id=?", (rel, now(), doc_id))
                log(con, doc_id, "restored", {"file": rel})
                rel2 = sync_client_copy(s, con, doc_id)
                con.commit()
                return {"id": doc_id, "rel_path": rel, "rel_path2": rel2}
            company = dict(con.execute("SELECT * FROM companies WHERE id=?", (d["company_id"],)).fetchone())
            if d.get("family") == "partydoc":                # a supplier's, client's or person's document: one copy in that party's folder
                src = doc_abs(s, d, 0)
                if not (src and os.path.exists(src)):
                    raise ValueError("err_file_missing")
                role = d["kind"] if d.get("kind") in PARTY_ROLES else "supplier"
                folder = party_doc_folder(s, company, role, d["party_name"], d["doc_date"], con)
                base = build_prop_name(s.get("prop_name_pattern") or DEFAULT_SETTINGS["prop_name_pattern"],
                                       {"type": prop_type_name(d.get("doc_type") or "prop_other", flang(s)), "ref": d["party_name"], "doc_date": d["doc_date"],
                                        "number": d.get("number", ""), "address": "", "issuer": d["party_name"]},
                                       s["replace_char"], date_fmt=s.get("date_format", "DMY"))
                rel = _rel(s, _move_locked(src, folder, base, library(s)))
                con.execute("UPDATE documents SET removed=0, rel_path=?, updated_at=? WHERE id=?", (rel, now(), doc_id))
                log(con, doc_id, "restored", {"file": rel})
                con.commit()
                return {"id": doc_id, "rel_path": rel, "rel_path2": ""}
            base = build_name(s["name_pattern"], dict(d, party_short=d["party_name"], kind_label=kind_label(s, d["kind"])),
                              s["replace_char"], date_fmt=s.get("date_format", "DMY"))
            lib = library(s)
            rel = rel2 = ""
            p2 = doc_abs(s, d, 2)
            if p2 and os.path.exists(p2):
                rel2 = _rel(s, _move_locked(p2, party_folder(s, company, d["kind"], d["party_name"], d["doc_date"], con), base, lib))
            p1 = doc_abs(s, d, 0)
            if p1 and os.path.exists(p1) and not d.get("sent_at"):
                rel = _rel(s, _move_locked(p1, accounting_folder(s, company, d["kind"], d["doc_date"], con), base, lib))
            if not rel and not rel2:
                raise ValueError("err_file_missing")
            con.execute("UPDATE documents SET removed=0, rel_path=?, rel_path2=?, updated_at=? WHERE id=?", (rel, rel2, now(), doc_id))
            log(con, doc_id, "restored", {"file": rel, "file2": rel2})
            con.commit()
            return {"id": doc_id, "rel_path": rel, "rel_path2": rel2}
        finally:
            con.close()


EXTRA_PARTIES = {"fn": None}
PROJECT_HOOK = {"fn": None}


def known_parties(con):
    """Everyone already met: saved supplier names and every supplier/client in the archive, with the last category used."""
    out = {}
    def add(name, tax, cat=""):
        name, tax = (name or "").strip(), (tax or "").strip()
        if not name:
            return
        k = (normalize_tax(tax, "PT") or {}).get("key") or name_key(name)
        old = out.get(k, {})
        out[k] = {"name": name, "tax": tax or old.get("tax", ""), "category": cat or old.get("category", "")}
    # whoever was ever typed in somewhere else: process expenses, contracts (contractor, tenant, other party, guarantor)
    try:
        for r in con.execute("SELECT supplier, supplier_tax FROM expenses WHERE COALESCE(removed,0)=0 AND COALESCE(supplier,'')<>''"):
            add(r[0], r[1])
    except sqlite3.Error:
        pass
    try:
        for (data,) in con.execute("SELECT data FROM contracts WHERE COALESCE(data,'')<>''"):
            try:
                d = json.loads(data)
            except ValueError:
                continue
            for p in ("c", "t", "o", "g"):
                add(d.get(p + "_name"), d.get(p + "_tax"))
    except sqlite3.Error:
        pass
    # invoices, payment receipts and documents kept in someone's folder: the most recent name wins
    for r in rows(con.execute("SELECT party_name, party_tax, category, doc_date FROM documents WHERE removed=0 "
                              "AND family IN ('invoice','payment','partydoc') AND party_name<>'' ORDER BY doc_date")):
        add(r["party_name"], r["party_tax"], r["category"] if r.get("category") else "")
    for r in rows(con.execute("SELECT tax_key, short_name, legal_name FROM suppliers")):
        name = r["short_name"] or r["legal_name"] or ""
        if not name:
            continue
        hit = next((v for v in out.values() if v["tax"] and same_tax(v["tax"], r["tax_key"])), None)
        if hit:
            hit["name"] = name                        # the name saved in Fornecedores wins over the one on old invoices
        else:
            out[r["tax_key"].upper()] = {"name": name, "tax": r["tax_key"], "category": ""}
    try:                                   # the clients and suppliers saved in the Production Studio shell
        for x in (EXTRA_PARTIES["fn"]() if EXTRA_PARTIES["fn"] else []):
            add(x.get("name"), x.get("tax"), x.get("category", ""))
    except Exception:
        pass
    return sorted(out.values(), key=lambda x: x["name"].lower())


_NAME_STOP = {"lda", "sa", "unipessoal", "limitada", "sociedade", "de", "da", "do", "das", "dos", "e", "s", "a", "ltd", "sarl", "sl"}


def _name_words(n):
    return {w for w in re.sub(r"[^a-z0-9 ]+", " ", plain(n or "")).split() if len(w) >= 2 and w not in _NAME_STOP}


def match_party_name(con, name):
    """A name as a bank writes it ("RUI CANALIZACOES UNIPESSOAL LDA", "Joao M Ferreira") to a saved supplier, client or
    person: all the important words of the shorter name in the longer one. One clear match, or nothing."""
    w = _name_words(name)
    if not w:
        return None
    cands = list(known_parties(con))
    for r in con.execute("SELECT name, tax FROM people WHERE COALESCE(name,'')<>''"):
        cands.append({"name": r[0], "tax": r[1] or "", "category": ""})
    hits = {}
    for c in cands:
        cw = _name_words(c["name"])
        if not cw:
            continue
        small, big = (w, cw) if len(w) <= len(cw) else (cw, w)
        if small <= big and len(small) >= min(2, len(big)):
            hits[(normalize_tax(c["tax"], "PT") or {}).get("key") or name_key(c["name"])] = c
    return next(iter(hits.values())) if len(hits) == 1 else None


def invoices_for_payment(con, amount, tax="", name="", kind="expense"):
    """Invoices a payment of this amount may pay: not paid yet, same direction (paid out pays an expense), same amount;
    those of the same supplier or client first."""
    try:
        amount = round(float(amount), 2)
    except (TypeError, ValueError):
        return []
    tkey = (normalize_tax(tax or "", "PT") or {}).get("key")
    nw = _name_words(name)
    out = []
    for d in rows(con.execute("SELECT id, party_name, party_tax, number, doc_date, total, kind, paid FROM documents "
                              "WHERE removed=0 AND family='invoice' AND kind=? AND COALESCE(paid,0)=0", (kind,))):
        if _num(d.get("total")) is None or abs(round(_num(d["total"]), 2) - amount) > 0.005:
            continue
        same = (tkey and (normalize_tax(d.get("party_tax") or "", "PT") or {}).get("key") == tkey) or \
               (nw and _name_words(d.get("party_name")) and (nw <= _name_words(d["party_name"]) or _name_words(d["party_name"]) <= nw))
        d["same_party"] = bool(same)
        out.append(d)
    out.sort(key=lambda d: (not d["same_party"], d.get("doc_date") or ""))
    return out


def link_payment(proof_id, invoice_id):
    """A receipt already filed says which invoice it pays (or none): the invoice is marked paid."""
    con = db()
    try:
        p = con.execute("SELECT id, family, pays_id, doc_type FROM documents WHERE id=? AND removed=0", (int(proof_id),)).fetchone()
        relk = DOC_SPEC.get(doc_type_of(p["doc_type"]), {}).get("rel", "") if p else ""
        if not p or not (p["family"] == "payment" or (p["family"] == "invoice" and relk)):
            raise ValueError("err_value")
        settles = p["family"] == "payment" or relk == "settles"          # a payment or a receipt closes the invoice; a credit or debit note only corrects it
        inv = _int(invoice_id)
        old = p["pays_id"]
        if old and old != inv and settles and not con.execute("SELECT 1 FROM documents WHERE removed=0 AND (family='payment' OR doc_type IN ('receipt')) AND pays_id=? AND id<>?", (old, p["id"])).fetchone():
            con.execute("UPDATE documents SET paid=0, updated_at=? WHERE id=?", (now(), old))     # it was paid by this receipt only
            log(con, old, "unpaid", {"proof": p["id"]})
        if inv:
            d = con.execute("SELECT id, family FROM documents WHERE id=? AND removed=0", (inv,)).fetchone()
            if not d or d["family"] != "invoice" or d["id"] == p["id"]:
                raise ValueError("err_value")
            con.execute("UPDATE documents SET pays_id=?, updated_at=? WHERE id=?", (inv, now(), p["id"]))
            if settles:
                con.execute("UPDATE documents SET paid=1, updated_at=? WHERE id=?", (now(), inv))
                log(con, inv, "paid_by", {"proof": p["id"]})
            else:
                log(con, inv, "corrected_by", {"note": p["id"]})
        else:
            con.execute("UPDATE documents SET pays_id=NULL, updated_at=? WHERE id=?", (now(), p["id"]))
        log(con, p["id"], "edited", {"pays_id": inv or None})
        con.commit()
        return {"ok": True}
    finally:
        con.close()


def related_docs(tax="", name=""):
    """Everything about one supplier, client or person: invoices, payment receipts, documents in their folder, the
    documents of the processes they are part of, and any filed document whose text has their NIF."""
    tkey = (normalize_tax(tax or "", "PT") or {}).get("key")
    digits = re.sub(r"\D", "", tax or "")[-9:]
    nw = _name_words(name)
    con = db()
    try:
        docs = rows(con.execute("SELECT d.id, d.family, d.kind, d.doc_type, d.doc_date, d.number, d.party_name, d.party_tax, d.total, d.paid, "
                                "d.pays_id, d.property_id, d.rel_path, d.expires, p.ref AS prop_ref, COALESCE(d.body,'') AS body FROM documents d "
                                "LEFT JOIN properties p ON p.id=d.property_id WHERE d.removed=0"))
        procs = set()
        if len(digits) == 9 or nw:
            for r in con.execute("SELECT pp.property_id, pe.name, pe.tax FROM process_people pp JOIN people pe ON pe.id=pp.person_id"):
                if (len(digits) == 9 and re.sub(r"\D", "", r[2] or "")[-9:] == digits) or (nw and _name_words(r[1]) == nw):
                    procs.add(r[0])
        refs = {r[0]: r[1] for r in con.execute("SELECT id, ref FROM properties")}
    finally:
        con.close()
    out = []
    for d in docs:
        mine = (tkey and (normalize_tax(d.get("party_tax") or "", "PT") or {}).get("key") == tkey) or \
               (not tkey and nw and _name_words(d.get("party_name")) == nw)
        why = "party" if mine else ""
        if not why and d.get("property_id") in procs:
            why = "process"
        if not why and len(digits) == 9 and digits in re.sub(r"[\s.]", "", d.get("body") or ""):
            why = "text"
        if why:
            d.pop("body", None)
            d["why"] = why
            d["amount"] = _num(d.get("total"))
            out.append(d)
    out.sort(key=lambda d: d.get("doc_date") or "", reverse=True)
    return {"docs": out, "processes": [{"id": i, "ref": refs.get(i, "")} for i in sorted(procs)]}


def canonical_category(con, cat):
    """'electricity' when 'Electricity' already exists -> 'Electricity'."""
    k = plain(cat).strip()
    same = [c for c in known_categories(con) if plain(c).strip() == k]
    return best_spelling(same) if same else cat.strip()


def known_categories(con):
    return [r[0] for r in con.execute("SELECT category, COUNT(*) n FROM documents WHERE removed=0 AND category<>'' GROUP BY category ORDER BY n DESC")]


def type_names_all(k):
    """Every language's name of a kind of document, so a search for "CPCV", "certidão" or "photos" finds it."""
    if not k:
        return ""
    return " ".join(PROP_TYPE_NAMES.get(l, {}).get(k, "") for l in PROP_TYPE_NAMES) + " " + k.replace("_", " ")


def get_document_full(doc_id):
    """One filed document with the same fields list_documents gives, removed or not. None when there is no such document."""
    s = get_settings(); con = db(s)
    try:
        r = con.execute("SELECT d.*, c.short AS company_short, p.ref AS prop_ref, p.address AS prop_address FROM documents d "
                        "JOIN companies c ON c.id=d.company_id LEFT JOIN properties p ON p.id=d.property_id WHERE d.id=?", (int(doc_id),)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


def list_documents(company_id=None, year="", month="", kind="", q="", removed=False, family="", property_id=None, person_id=None,
                   date_from="", date_to=""):
    s = get_settings()
    sql = ("SELECT d.*, c.short AS company_short, p.ref AS prop_ref, p.address AS prop_address FROM documents d "
           "JOIN companies c ON c.id=d.company_id LEFT JOIN properties p ON p.id=d.property_id WHERE d.removed=?")
    args = [1 if removed else 0]
    if company_id:
        sql += " AND d.company_id=?"
        args.append(int(company_id))
    if family in ("invoice", "property"):
        sql += " AND d.family=?"
        args.append(family)
    if property_id:
        sql += " AND d.property_id=?"
        args.append(int(property_id))
    if year:
        sql += " AND substr(d.doc_date,1,4)=?"
        args.append(str(year))
    if month:
        sql += " AND substr(d.doc_date,6,2)=?"
        args.append(f"{int(month):02d}")
    if kind in ("expense", "income"):
        sql += " AND d.kind=?"
        args.append(kind)
    elif kind in PROP_TYPE_KEYS:
        sql += " AND d.family='property' AND d.doc_type=?"
        args.append(kind)
    if person_id:
        # the person's processes, and documents in the person's name or NIF (a transfer made to them, for example)
        sql += (" AND (d.property_id IN (SELECT property_id FROM process_people WHERE person_id=?)"
                " OR (d.family IN ('invoice','payment','partydoc') AND EXISTS (SELECT 1 FROM people pe WHERE pe.id=? AND ("
                "(COALESCE(pe.tax,'')<>'' AND REPLACE(COALESCE(d.party_tax,''),' ','') LIKE '%' || REPLACE(pe.tax,' ','')) "
                "OR LOWER(TRIM(d.party_name))=LOWER(TRIM(pe.name))))))")
        args += [int(person_id), int(person_id)]
    if date_from:
        sql += " AND d.doc_date>=?"
        args.append(date_from)
    if date_to:
        sql += " AND d.doc_date<=?"
        args.append(date_to)
    if q:
        # Every word must be found somewhere: the kind of document (in any language), the process, its people,
        # the number, the issuer, the note, the file name, or the words inside the document.
        hay = ("plain(COALESCE(d.party_name,'') || ' ' || COALESCE(d.number,'') || ' ' || COALESCE(d.party_tax,'') || ' ' || COALESCE(d.category,'') || ' ' || "
               "COALESCE(d.note,'') || ' ' || COALESCE(p.ref,'') || ' ' || COALESCE(p.address,'') || ' ' || COALESCE(p.place,'') || ' ' || "
               "COALESCE(p.artigo,'') || ' ' || COALESCE(d.original_name,'') || ' ' || COALESCE(d.rel_path,'') || ' ' || typename(d.doc_type) || ' ' || "
               "COALESCE((SELECT group_concat(pe.name || ' ' || COALESCE(pe.tax,''), ' ') FROM process_people pp JOIN people pe ON pe.id=pp.person_id "
               "WHERE pp.property_id=d.property_id),'') || ' ' || COALESCE(d.body,''))")
        for w in plain(q).split():
            sql += f" AND {hay} LIKE ?"
            args.append(f"%{w}%")
    sql += " ORDER BY d.doc_date DESC, d.id DESC"
    con = db(s)
    try:
        out = rows(con.execute(sql, args))
        if person_id:
            # the documents about this person first: identification in their role, and every document naming them
            pe = con.execute("SELECT name, tax FROM people WHERE id=?", (int(person_id),)).fetchone()
            roles = {r[0]: r[1] for r in con.execute("SELECT property_id, role FROM process_people WHERE person_id=?", (int(person_id),))}
            name, tax = plain(pe["name"] if pe else ""), (pe["tax"] if pe else "") or ""
            for r in out:
                body = plain(r.get("body") or "") + " " + plain(r.get("party_name") or "")
                role = roles.get(r.get("property_id"), "")
                own_id = (r["doc_type"] == "id_owner" and role == "owner") or (r["doc_type"] == "id_client" and role in ("buyer", "tenant"))
                r["mine"] = bool(own_id or (name and name in body) or (tax and tax in body))
            out.sort(key=lambda r: not r["mine"])
        for r in out:
            r.pop("body", None)
        return out
    finally:
        con.close()


def years_available(con):
    return [r[0] for r in con.execute("SELECT DISTINCT substr(doc_date,1,4) FROM documents WHERE removed=0 ORDER BY 1 DESC")]


# ---------------------------------------------------------------- processes (V2): one mediation process per property

# The stages of a production project. Production Studio has one kind of project; its internal key stays "flip" (the
# key of the first kind of process in Property Investor, whose engine this is), so the engine needs no other change.
STAGES = {
    "flip": ["proposta", "confirmado", "preproducao", "rodagem", "posproducao", "entrega", "pagamento"],
    # V4.4.0: a production you fund yourself (spec ad, documentary, personal film): no proposal, no client, no payment stage
    "own": ["preproducao", "rodagem", "posproducao", "entrega"],
}
BUSINESSES = ["flip", "own"]
# the word in the reference: EV-PROJ-2026-001. Changed in Settings.
BIZ_CODES = {"flip": "PROJ", "own": "OWN"}
ALL_STAGES = ["proposta", "confirmado", "preproducao", "rodagem", "posproducao", "entrega", "pagamento"]
# documents of a stage that an own production does not have go to the nearest one it has
HOME_MAP = {"own": {"proposta": "preproducao", "confirmado": "preproducao", "pagamento": "entrega"}}
STATES = ["open", "done", "withdrawn", "declined"]

# Who works on a stage: in a production company always the company itself (the "mediator" of Property Investor does not exist here).
HANDLERS = ["company", "mediator", "both"]
INVEST_FIELDS = ("handlers", "client_contact", "shoot_from", "shoot_to", "delivery_date", "currency", "proposal_ref", "budget_total", "ptype", "footage")
DEFAULT_HANDLERS = {k: "company" for k in ALL_STAGES}
# Who handed a document to the company. The checklist says who to ask for what is missing.
PROVIDERS = ["company", "client", "supplier", "other"]

# Every kind of document of a project: (key, stage it belongs to, default validity in months, own folder or "").
# Photos (stills, behind the scenes) and videos (deliverables, references) have their own folders.
PROP_TYPES = [
    ("brief", "proposta", 0, ""), ("proposta", "proposta", 0, ""), ("orcamento_fornecedor", "proposta", 0, ""),
    ("contrato", "confirmado", 0, ""), ("adjudicacao", "confirmado", 0, ""), ("nda", "confirmado", 0, ""),
    ("guiao", "preproducao", 0, ""), ("shotlist", "preproducao", 0, ""), ("call_sheet", "preproducao", 0, ""),
    ("autorizacao_local", "preproducao", 0, ""), ("seguro", "preproducao", 12, ""), ("reserva_material", "preproducao", 0, ""),
    ("release", "rodagem", 0, ""), ("relatorio_producao", "rodagem", 0, ""), ("backup_log", "rodagem", 0, ""),
    ("notas_audio", "posproducao", 0, ""), ("licenca_musica", "posproducao", 0, ""), ("aprovacao", "posproducao", 0, ""),
    ("entrega", "entrega", 0, ""), ("photos", "", 0, "photos"), ("videos", "", 0, "videos"),
    ("fatura_comissao", "", 0, ""), ("despesa", "", 0, "expenses"), ("comprovativo", "", 0, ""),
    ("prop_other", "", 0, ""),
]
PROP_TYPE_KEYS = [t[0] for t in PROP_TYPES]
PROP_HOME = {t[0]: t[1] for t in PROP_TYPES}
PROP_VALIDITY = {t[0]: t[2] for t in PROP_TYPES}
PROP_SPECIAL = {t[0]: t[3] for t in PROP_TYPES}
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".avi", ".mkv", ".mts", ".m2ts", ".wmv", ".webm", ".3gp")
RAW_EXT = (".cr2", ".cr3", ".nef", ".arw", ".raf", ".dng", ".orf", ".rw2")
BUY_TWIN = {}

# What each stage needs before it can be called complete.
STAGE_DOCS = {
    "proposta": ["proposta"],
    "confirmado": ["contrato"],
    "preproducao": ["call_sheet"],
    "rodagem": [],
    "posproducao": [],
    "entrega": ["entrega"],
    "pagamento": [],
}
CHECK_KEYS = list(PROP_TYPE_KEYS)

STAGE_TASKS = {
    "pt": {"proposta": ["Receber o briefing", "Enviar a proposta", "Acompanhar a proposta"],
           "confirmado": ["Assinar o contrato", "Receber o sinal", "Reservar as datas"],
           "preproducao": ["Fazer o reconhecimento dos locais", "Reservar a equipa e o material", "Escrever a shotlist", "Enviar a folha de serviço",
                           "Preparar autorizações e releases"],
           "rodagem": ["Filmar", "Fazer o backup dos cartões", "Recolher as releases assinadas", "Escrever o relatório de produção"],
           "posproducao": ["Montagem", "Cor e som", "Enviar a primeira versão", "Aplicar as alterações do cliente"],
           "entrega": ["Exportar os ficheiros finais", "Enviar a entrega", "Receber a aprovação"],
           "pagamento": ["Emitir a fatura", "Receber o pagamento", "Fechar e arquivar o projeto"]},
    "en": {"proposta": ["Receive the brief", "Send the proposal", "Follow up the proposal"],
           "confirmado": ["Sign the agreement", "Receive the deposit", "Book the dates"],
           "preproducao": ["Scout the locations", "Book the crew and the gear", "Write the shotlist", "Send the call sheet",
                           "Get permits and releases ready"],
           "rodagem": ["Shoot", "Back up the cards", "Collect the signed releases", "Write the production report"],
           "posproducao": ["Edit", "Colour and sound", "Send the first version", "Apply the client's changes"],
           "entrega": ["Export the final files", "Send the delivery", "Get the approval"],
           "pagamento": ["Issue the invoice", "Receive the payment", "Close and archive the project"]},
}

PROP_TYPE_NAMES = {
    "pt": {"brief": "Briefing e referências do cliente", "proposta": "Proposta", "orcamento_fornecedor": "Orçamento de fornecedor",
           "contrato": "Contrato ou acordo", "adjudicacao": "Adjudicação ou nota de encomenda", "nda": "Acordo de confidencialidade",
           "guiao": "Guião, storyboard ou tratamento", "shotlist": "Shotlist", "call_sheet": "Folha de serviço (call sheet)",
           "autorizacao_local": "Autorização de local ou licença de filmagem", "seguro": "Apólice de seguro", "reserva_material": "Reserva ou aluguer de material",
           "release": "Release (imagem ou local)", "relatorio_producao": "Relatório de produção", "backup_log": "Registo de backup",
           "notas_audio": "Notas de áudio", "licenca_musica": "Licença de música", "aprovacao": "Aprovação ou comentários do cliente",
           "entrega": "Comprovativo de entrega", "photos": "Fotografias", "videos": "Vídeos",
           "fatura_comissao": "Fatura ou recibo emitido (receita)", "despesa": "Despesa (fatura ou recibo)",
           "prop_other": "Outro documento", "comprovativo": "Comprovativo de pagamento ou transferência"},
    "en": {"brief": "Client brief and references", "proposta": "Proposal", "orcamento_fornecedor": "Supplier quote",
           "contrato": "Agreement or contract", "adjudicacao": "Purchase order or confirmation", "nda": "Confidentiality agreement (NDA)",
           "guiao": "Script, storyboard or treatment", "shotlist": "Shotlist", "call_sheet": "Call sheet",
           "autorizacao_local": "Location agreement or filming permit", "seguro": "Insurance policy", "reserva_material": "Gear booking or rental",
           "release": "Release (talent or location)", "relatorio_producao": "Production report", "backup_log": "Backup log",
           "notas_audio": "Audio notes", "licenca_musica": "Music licence", "aprovacao": "Client approval or feedback",
           "entrega": "Delivery receipt", "photos": "Photos", "videos": "Videos",
           "fatura_comissao": "Invoice or receipt issued (income)", "despesa": "Expense (invoice or receipt)",
           "prop_other": "Other document", "comprovativo": "Payment or transfer receipt"},
}
STAGE_NAMES = {
    "pt": {"proposta": "Proposta enviada", "confirmado": "Confirmado", "preproducao": "Pré-produção", "rodagem": "Rodagem",
           "posproducao": "Pós-produção", "entrega": "Entregue", "pagamento": "Pago"},
    "en": {"proposta": "Proposal sent", "confirmado": "Confirmed", "preproducao": "Pre-production", "rodagem": "Shoot",
           "posproducao": "Post-production", "entrega": "Delivered", "pagamento": "Paid"},
}
PROP_WORDS = {
    "pt": {"processes": "Projetos", "archive": "Arquivo", "videos": "Vídeos", "photos": "Fotografias", "ids": "Identificação", "invoices": "Faturas", "expenses": "Despesas",
           "checklist": "Lista de documentos", "withdrawn": "Cancelados", "declined": "Propostas não aceites"},
    "en": {"processes": "Projects", "archive": "Archive", "videos": "Videos", "photos": "Photos", "ids": "Identification", "invoices": "Invoices", "expenses": "Expenses",
           "checklist": "Document checklist", "withdrawn": "Cancelled", "declined": "Proposals not accepted"},
}
for _l in ("es", "fr"):            # the archive speaks Portuguese and English; other codes fall back to English
    for _d in (STAGE_TASKS, PROP_TYPE_NAMES, STAGE_NAMES, PROP_WORDS):
        _d.setdefault(_l, _d["en"])
ROLES = ["client", "supplier", "other"]


def flang(s):
    return s.get("folder_lang") or s.get("ui_lang") or "pt"


def prop_words(s):
    return PROP_WORDS.get(flang(s), PROP_WORDS["en"])


def prop_type_name(key, lang):
    return PROP_TYPE_NAMES.get(lang, PROP_TYPE_NAMES["en"]).get(key, key)


def stage_name(key, lang):
    return STAGE_NAMES.get(lang, STAGE_NAMES["en"]).get(key, key)


def base_business(b, s=None):
    """The built-in kind a business follows: a type made in Settings (PERMUTA, TERRENO...) borrows the stages of one."""
    if b in STAGES:
        return b
    for x in ((s or get_settings()).get("biz_custom") or []):
        if x.get("key") == b and x.get("base") in STAGES:
            return x["base"]
    return "flip"


def biz_code(x):
    return re.sub(r"[^A-Z0-9]", "", plain(str(x or "")).upper())[:16]


def businesses(s=None):
    """Every kind of process: [{key, code, base, custom, name}]."""
    s = s or get_settings()
    codes = s.get("biz_codes") or {}
    out = [{"key": b, "code": biz_code(codes.get(b)) or BIZ_CODES[b], "base": b, "custom": False, "name": ""} for b in BUSINESSES]
    for x in (s.get("biz_custom") or []):
        if x.get("key") and x.get("base") in STAGES:
            out.append({"key": x["key"], "code": biz_code(x.get("code") or x.get("name")), "base": x["base"], "custom": True,
                        "name": x.get("name") or ""})
    return out


def stages_of(p):
    return STAGES[base_business((p or {}).get("business"))]


def stage_docs(s, stage):
    """What a stage needs: the list from Settings, or the default one."""
    want = (s.get("stage_docs") or {}).get(stage)
    if not isinstance(want, list):
        want = STAGE_DOCS.get(stage, [])
    return [k for k in want if k in CHECK_KEYS]


# The starting tasks that wait for a document: filing that document ticks the task. Position in STAGE_TASKS -> kind.
# The document a starting task waits for: filing it ticks the task (index of the task in STAGE_TASKS).
TASK_DOCS = {
    "proposta": {0: "brief", 1: "proposta"},
    "confirmado": {0: "contrato"},
    "preproducao": {2: "shotlist", 3: "call_sheet", 4: "autorizacao_local"},
    "rodagem": {1: "backup_log", 2: "release", 3: "relatorio_producao"},
    "posproducao": {},
    "entrega": {1: "entrega", 2: "aprovacao"},
    "pagamento": {0: "fatura_comissao", 2: "__archive"},
}


def task_doc(stage, title):
    """The kind of document a task waits for: found by its title in any language (a task renamed in Settings has none)."""
    t = plain(title)
    for lang in STAGE_TASKS.values():
        for i, x in enumerate(lang.get(stage, [])):
            if plain(x) == t:
                return TASK_DOCS.get(stage, {}).get(i, "")
    return ""


def tick_tasks(con, pid, doc_type):
    """Filing a document ticks the open tasks of the process that wait for that kind of document."""
    n = 0
    for t in rows(con.execute("SELECT id, title FROM tasks WHERE property_id=? AND doc_type=? AND (done_at IS NULL OR done_at='')", (pid, doc_type))):
        con.execute("UPDATE tasks SET done_at=?, done_by=? WHERE id=?", (now(), "auto", t["id"]))
        plog(con, pid, "task_done", {"task": t["title"], "auto": True})
        n += 1
    return n


def renewal_tasks(s=None, today=None):
    """A document of an open process that expires within 15 days (or has expired) and has no newer one gets a task
    "Renovar ..." in its stage, due on the expiry day. Filing the new document ticks it."""
    s = s or get_settings()
    today = today or date.today()
    lang = s.get("ui_lang") or "pt"
    word = {"pt": "Renovar", "en": "Renew", "fr": "Renouveler", "es": "Renovar"}.get(lang, "Renew")
    made = 0
    with lock:
        con = db(s)
        try:
            for p in list_properties(con, include_closed=False):
                newest = {}
                for d in property_docs(con, p["id"]):
                    if d["doc_type"] == "prop_other":
                        continue
                    if d["doc_type"] not in newest or (d.get("expires") or "9999") > (newest[d["doc_type"]].get("expires") or "9999"):
                        newest[d["doc_type"]] = d
                for k, d in newest.items():
                    if not d.get("expires") or (date.fromisoformat(d["expires"]) - today).days > 15:
                        continue
                    key = f"renew:{d['id']}"
                    if con.execute("SELECT 1 FROM tasks WHERE property_id=? AND auto_key=?", (p["id"], key)).fetchone():
                        continue
                    stage = d.get("stage") if d.get("stage") in stages_of(p) else type_stage(k, p)
                    con.execute("INSERT INTO tasks(property_id, stage, title, due, done_at, done_by, created, sort, doc_type, auto_key) "
                                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                                (p["id"], stage, f"{word}: {prop_type_name(k, lang)}", d["expires"], "", "", now(), 99, k, key))
                    plog(con, p["id"], "task_added", {"task": f"{word}: {prop_type_name(k, lang)}", "auto": True})
                    made += 1
            con.commit()
        finally:
            con.close()
    return made


def stage_tasks(s, stage):
    want = (s.get("stage_tasks") or {}).get(stage)
    if isinstance(want, list):
        return [str(x).strip() for x in want if str(x).strip()]
    lang = s.get("ui_lang") or "pt"
    return STAGE_TASKS.get(lang, STAGE_TASKS["en"]).get(stage, [])


def type_stage(doc_type, p, current=None):
    """The stage a kind of document belongs to in this process. A document that fits nowhere goes to the current stage."""
    st = stages_of(p)
    home = PROP_HOME.get(doc_type) or ""
    if home in st:
        return home
    home = HOME_MAP.get(base_business((p or {}).get("business")), {}).get(home, home)
    if home in st:
        return home
    if home in ("reserva", "escritura") and "arrendamento" in st:
        return "arrendamento"
    if home == "arrendamento" and "reserva" in st:
        return "reserva"
    cur = current or (p or {}).get("stage")
    return cur if cur in st else st[0]


def stage_folder_name(p, stage, lang):
    st = stages_of(p)
    n = st.index(stage) + 1 if stage in st else 99
    return f"{n:02d} {stage_name(stage, lang)}"


def checklist_types(s, business):                     # kept for older screens: every document the process needs
    out = []
    for st in STAGES[base_business(business)]:
        out += [k for k in stage_docs(s, st) if k not in out]
    return out


def add_months(iso, months):
    import calendar
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    m0 = m - 1 + months
    y, m = y + m0 // 12, m0 % 12 + 1
    d = min(d, calendar.monthrange(y, m)[1])
    return f"{y:04d}-{m:02d}-{d:02d}"


def default_expiry(doc_type, doc_date):
    m = PROP_VALIDITY.get(doc_type, 0)
    if not m or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc_date or ""):
        return ""
    return add_months(doc_date, m)


def prop_folder_name(p):
    """REF-0123 - Rua da Liberdade 23. The reference comes first so folders sort by it."""
    ref = clean_part(p.get("ref") or "", " ")
    addr = clean_part(p.get("address") or "", " ")
    name = f"{ref} - {addr}" if addr else ref
    return clean_part(name[:60], " ") or f"Process {p.get('id')}"      # short: Windows paths stop at 260 characters


def property_root(s, p=None):
    w = prop_words(s)
    if p and p.get("archived_year"):
        if p.get("state") == "declined":              # a proposal that was not accepted: Archive/<year>/Proposals not accepted
            return os.path.join(library(s), w["archive"], str(p["archived_year"]), w["declined"])
        return os.path.join(library(s), w["archive"], str(p["archived_year"]))
    return os.path.join(library(s), w["processes"])


def property_folder(s, p, stage=None, doc_type=None):
    """The process folder, or the folder of one document inside it."""
    base = os.path.join(property_root(s, p), prop_folder_name(p))
    if doc_type and PROP_SPECIAL.get(doc_type):
        return os.path.join(base, prop_words(s)[PROP_SPECIAL[doc_type]])
    if stage:
        return os.path.join(base, stage_folder_name(p, stage, flang(s)))
    return base


def get_property(con, pid):
    r = con.execute("SELECT * FROM properties WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    p = dict(r)
    try:
        p["na"] = json.loads(p.get("na") or "[]")
    except ValueError:
        p["na"] = []
    p["stage"] = p.get("stage") if p.get("stage") in stages_of(p) else stages_of(p)[0]
    p["state"] = p.get("state") if p.get("state") in STATES else "open"
    return p


def list_properties(con, include_closed=True):
    out = []
    codes = {}
    for r in con.execute("SELECT property_id, code FROM listings WHERE removed=0 AND code<>''"):
        codes.setdefault(r[0], []).append(r[1])
    for r in con.execute("SELECT id FROM properties ORDER BY ref COLLATE NOCASE"):
        p = get_property(con, r[0])
        if include_closed or (p["state"] == "open" and not p.get("archived_year")):
            p["listing_codes"] = codes.get(p["id"], [])
            out.append(p)
    return out


# ---------------------------------------------------------------- listings (V3.2): where a process is advertised
def list_listings(con, pid):
    return rows(con.execute("SELECT * FROM listings WHERE property_id=? AND removed=0 ORDER BY active DESC, published DESC, id DESC", (pid,)))


def save_listing(b):
    """A listing of a process on a portal: portal, the portal's own ad code (what callers quote), link, date, active."""
    pid = int(b.get("property_id") or 0)
    portal = str(b.get("portal") or "").strip()[:40]
    code = re.sub(r"\s+", "", str(b.get("code") or ""))[:40]
    url = str(b.get("url") or "").strip()[:500]
    if url and not re.match(r"https?://", url, re.I):
        url = "https://" + url
    if not code and url:                     # the ad code is usually the last number of the link
        m = re.findall(r"(\d{5,})", url)
        code = m[-1] if m else ""
    pub = str(b.get("published") or "").strip()[:10]
    if pub:
        try:
            date.fromisoformat(pub)
        except ValueError:
            raise ValueError("err_date")
    if not portal and not code and not url:
        raise ValueError("err_listing_empty")
    s = get_settings()
    with lock:
        con = db(s)
        try:
            if not con.execute("SELECT 1 FROM properties WHERE id=?", (pid,)).fetchone():
                raise ValueError("err_not_found")
            if b.get("id"):
                con.execute("UPDATE listings SET portal=?, code=?, url=?, published=?, active=?, note=? WHERE id=? AND property_id=?",
                            (portal, code, url, pub, 1 if b.get("active", True) else 0, str(b.get("note") or "")[:300], int(b["id"]), pid))
                lid = int(b["id"])
                plog(con, pid, "listing_edited", {"to": f"{portal} {code}".strip()})
            else:
                lid = con.execute("INSERT INTO listings(property_id, portal, code, url, published, active, note, created, user) VALUES(?,?,?,?,?,?,?,?,?)",
                                  (pid, portal, code, url, pub or date.today().isoformat(), 1, str(b.get("note") or "")[:300], now(),
                                   current_user(s))).lastrowid
                plog(con, pid, "listing_added", {"to": f"{portal} {code}".strip()})
            con.commit()
            return {"id": lid}
        finally:
            con.close()


def delete_listing(lid):
    with lock:
        con = db()
        try:
            r = con.execute("SELECT property_id, portal, code FROM listings WHERE id=?", (lid,)).fetchone()
            if r:
                con.execute("UPDATE listings SET removed=1 WHERE id=?", (lid,))
                plog(con, r[0], "listing_removed", {"to": f"{r[1]} {r[2]}".strip()})
                con.commit()
        finally:
            con.close()


def find_by_listing(q):
    """The process of an ad code (or part of a portal link)."""
    q = re.sub(r"\s+", "", str(q or ""))
    if len(q) < 4:
        return []
    con = db()
    try:
        return [r[0] for r in con.execute("SELECT DISTINCT property_id FROM listings WHERE removed=0 AND (code LIKE ? OR url LIKE ?)",
                                          (f"%{q}%", f"%{q}%"))]
    finally:
        con.close()


def norm_ref(x):
    return re.sub(r"[^0-9a-z]", "", plain(x or ""))


def current_user(s=None):
    s = s or get_settings()
    u = s.get("current_user") or ""
    return u if u in (s.get("users") or []) else ""


def plog(con, pid, action, detail=None):
    """History line of a process, with who did it."""
    d = dict(detail or {})
    d["property"] = pid
    u = current_user()
    if u:
        d["user"] = u
    log(con, None, action, d)


PROP_FIELDS = ("ref", "address", "place", "business", "typology", "owner_name", "owner_tax", "artigo", "descricao", "price", "price_src", "note",
               "commission", "cpcv_date", "deed_date") + INVEST_FIELDS
# A project uses the columns of a property: address = the project title, place = where it is shot, owner_name and
# owner_tax = the client and their tax number, price = the fee agreed with the client.
MONEY_FIELDS = ("price", "budget_total")
DATE_FIELDS = ("shoot_from", "shoot_to", "delivery_date")
IMT_MODES = ("", "exempt", "refund", "paid")      # exempt: no IMT at purchase (habitual reseller); refund: paid, refunded after resale; paid: no resale regime
PAYMENT_MEANS = ("", "transfer", "cheque", "loan", "mixed", "other")


def handlers_of(p, s=None):
    """Who handles each stage of a process: its own choice, else the default from Settings."""
    s = s or get_settings()
    if not s.get("uses_mediator", True):
        base = {k: "company" for k in ALL_STAGES}
    else:
        base = dict(DEFAULT_HANDLERS)
        base.update({k: v for k, v in (s.get("handlers_default") or {}).items() if v in HANDLERS})
    try:
        own = json.loads((p or {}).get("handlers") or "{}")
    except (TypeError, ValueError):
        own = {}
    base.update({k: v for k, v in (own or {}).items() if v in HANDLERS})
    return {k: base.get(k, "company") for k in stages_of(p)}


def _money_field(v):
    raw = re.sub(r"[\s€%]|eur", "", str(v or ""), flags=re.I)
    if not raw:
        return ""
    if re.fullmatch(r"\d{1,3}([.\s']\d{3})+(,\d{1,2})?", raw):      # 185.000 or 1.250.000,00: dots are thousands
        raw = re.sub(r"[.\s']", "", raw)
    a = parse_amount(raw)
    if a is None:
        raise ValueError("err_total")
    return a


def save_property(con, p):
    """Creates or changes a process. Returns (id, old_folder_name or None when the folder name stays).
    A field left out of p keeps its value, so a form that shows only some fields never clears the others."""
    ref = str(p.get("ref") or "").strip()
    if not ref or not clean_part(ref, " "):
        raise ValueError("err_prop_ref")
    keys = [b["key"] for b in businesses()]
    business = p.get("business") if p.get("business") in keys else "flip"
    same = [r for r in con.execute("SELECT id, ref FROM properties")
            if norm_ref(r["ref"]) == norm_ref(ref) and r["id"] != (int(p["id"]) if p.get("id") else -1)]
    if same:
        raise ValueError("err_prop_ref_used")
    given = [k for k in PROP_FIELDS if k in p] if p.get("id") else list(PROP_FIELDS)
    vals = {}
    for k in given:
        v = p.get(k)
        if k == "handlers":
            if isinstance(v, dict):
                v = json.dumps({a: b for a, b in v.items() if a in ALL_STAGES and b in HANDLERS})
            vals[k] = str(v or "")
            continue
        vals[k] = str(v if v is not None else "").strip()
    vals["ref"], vals["business"] = ref, business
    for k in MONEY_FIELDS:                            # the commission stays as typed: "5%" or "9 000 €"
        if vals.get(k):
            vals[k] = _money_field(vals[k])
    for k in DATE_FIELDS:
        if vals.get(k):
            try:
                date.fromisoformat(vals[k])
            except ValueError:
                raise ValueError("err_date")
    if "imt_mode" in vals and vals["imt_mode"] not in IMT_MODES:
        vals["imt_mode"] = ""
    for k in ("buy_payment", "sale_payment"):
        if k in vals and vals[k] not in PAYMENT_MEANS:
            vals[k] = "other"
    if p.get("id"):
        old = get_property(con, int(p["id"]))
        if not old:
            raise ValueError("err_not_found")
        if business != old["business"] and old["stage"] not in STAGES[base_business(business)]:
            con.execute("UPDATE properties SET stage=? WHERE id=?", (STAGES[base_business(business)][-2], old["id"]))
        sets = ", ".join(f"{k}=?" for k in vals)
        con.execute(f"UPDATE properties SET {sets}, updated=? WHERE id=?", tuple(vals.values()) + (now(), old["id"]))
        changes = {k: [old.get(k), v] for k, v in vals.items() if str(old.get(k) or "") != str(v)}
        if changes:
            plog(con, old["id"], "property_edited", {"ref": ref, "changes": changes})
        if business != old["business"]:
            add_stage_tasks(con, dict(old, business=business))
        if "ptype" in vals and vals["ptype"] != (old.get("ptype") or ""):
            apply_ptype(con, old["id"], vals["ptype"], old.get("ptype") or "")
        moved = prop_folder_name(old) != prop_folder_name(dict(old, **vals)) or business != old["business"]
        return old["id"], (prop_folder_name(old) if moved else None)
    bst = STAGES[base_business(business)]
    stage = p.get("stage") if p.get("stage") in bst else bst[0]
    cols = list(vals) + ["stage", "state", "na", "created", "updated", "closed_at", "status"]
    cur = con.execute(f"INSERT INTO properties({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                      tuple(vals.values()) + (stage, "open", "[]", now(), now(), "", "open"))
    pid = cur.lastrowid
    pr = get_property(con, pid)
    add_stage_tasks(con, pr, done_before=stage)
    if vals.get("ptype"):
        apply_ptype(con, pid, vals["ptype"])
    plog(con, pid, "property_created", {"ref": ref, "stage": stage})
    return pid, None


def add_stage_tasks(con, p, done_before=None):
    """The starting tasks of every stage of the process that has none yet. Tasks of stages before done_before are
    marked done: an old process organized now has already been through them."""
    s = get_settings()
    st = stages_of(p)
    have = {r[0] for r in con.execute("SELECT DISTINCT stage FROM tasks WHERE property_id=?", (p["id"],))}
    cut = st.index(done_before) if done_before in st else 0
    for i, stage in enumerate(st):
        if stage in have:
            continue
        for n, title in enumerate(stage_tasks(s, stage)):
            done = now() if i < cut else ""
            con.execute("INSERT INTO tasks(property_id, stage, title, due, done_at, done_by, created, sort, doc_type) VALUES(?,?,?,?,?,?,?,?,?)",
                        (p["id"], stage, title, "", done, "" if not done else "-", now(), n, task_doc(stage, title)))


def save_property_and_move(p):
    """Saves the process; when its reference, address or business changed, every document of it moves to the new folder
    and gets the new reference in its name (through update_document, so each move is in the history)."""
    s = get_settings()
    with lock:
        con = db(s)
        try:
            pid, old_folder = save_property(con, p)
            con.commit()
            pr = get_property(con, pid)
            prefix = _rel(s, property_folder(s, pr)) + "/"
            ids = [r[0] for r in con.execute("SELECT id, rel_path FROM documents WHERE removed=0 AND property_id=? AND family='property'", (pid,))
                   if not (r[1] or "").startswith(prefix)]     # also files left behind by an earlier rename
        finally:
            con.close()
        failed = []
        for i in ids:
            try:
                update_document(i, {})
            except (OSError, ValueError) as e:            # a file open in another program stays where it is
                print("process move: document", i, repr(e), flush=True)
                failed.append(i)
        if old_folder:
            old_dir = os.path.join(property_root(s, pr), old_folder)
            if os.path.isdir(old_dir):
                cleanup_tree(old_dir)
    if failed:
        raise PartialMove(pid, failed)
    try:
        if PROJECT_HOOK["fn"] and (p.get("owner_name") or "").strip():
            PROJECT_HOOK["fn"](p.get("owner_name"), p.get("owner_tax"))      # V4.2: the client of a project is a saved client
    except Exception as e:
        print("project hook:", repr(e)[:120], flush=True)
    return pid


class PartialMove(Exception):
    """The process was saved, but some of its files could not move (open in another program). Saving it again retries."""
    def __init__(self, pid, failed):
        super().__init__("err_prop_move_partial")
        self.pid, self.failed = pid, failed


def delete_property(pid):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            n = con.execute("SELECT COUNT(*) FROM documents WHERE property_id=? AND removed=0", (pid,)).fetchone()[0]
            if n:
                raise ValueError("err_prop_has_docs")
            p = get_property(con, pid)
            if not p:
                raise ValueError("err_not_found")
            con.execute("UPDATE documents SET property_id=NULL WHERE property_id=?", (pid,))
            for t in ("tasks", "notes", "process_people"):
                con.execute(f"DELETE FROM {t} WHERE property_id=?", (pid,))
            con.execute("DELETE FROM properties WHERE id=?", (pid,))
            plog(con, pid, "property_deleted", {"ref": p["ref"]})
            con.commit()
            d = property_folder(s, p)
            if os.path.isdir(d):
                cleanup_tree(d)
        finally:
            con.close()


def cleanup_tree(folder):
    """Removes empty folders inside folder (and folder itself when it ends up empty). Never removes a file."""
    for root, dirs, files in os.walk(folder, topdown=False):
        try:
            if not os.listdir(root):
                os.rmdir(root)
        except OSError:
            pass


def make_process_folders(s, p):
    """All folders of a process exist from the start, so documents can also be dropped in from Explorer or Finder."""
    lang = flang(s)
    try:
        for st in stages_of(p):
            os.makedirs(os.path.join(property_folder(s, p), stage_folder_name(p, st, lang)), exist_ok=True)
        for k in ("photos", "ids"):
            os.makedirs(os.path.join(property_folder(s, p), prop_words(s)[k]), exist_ok=True)
    except OSError:
        pass


# ---- stage, state, archive

def set_stage(pid, stage):
    with lock:
        con = db()
        try:
            p = get_property(con, pid)
            if not p:
                raise ValueError("err_not_found")
            if stage not in stages_of(p):
                raise ValueError("err_stage")
            if p.get("archived_year"):
                raise ValueError("err_archived")
            con.execute("UPDATE properties SET stage=?, updated=? WHERE id=?", (stage, now(), pid))
            plog(con, pid, "stage", {"from": p["stage"], "to": stage})
            con.commit()
        finally:
            con.close()


def _move_process_folder(s, con, p, new_p):
    """Moves the whole process folder (open process <-> archive) and rewrites the paths of its documents."""
    src, dst = property_folder(s, p), property_folder(s, new_p)
    if os.path.normcase(src) == os.path.normcase(dst):
        return
    if os.path.exists(dst) and os.listdir(dst):
        raise ValueError("err_folder_exists")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(src):
        try:
            if os.path.isdir(dst):
                os.rmdir(dst)
            shutil.move(src, dst)
        except PermissionError:
            raise ValueError("err_file_locked")
    old_rel, new_rel = _rel(s, src) + "/", _rel(s, dst) + "/"
    for d in rows(con.execute("SELECT id, rel_path FROM documents WHERE property_id=? AND family='property' AND removed=0", (p["id"],))):
        if (d["rel_path"] or "").startswith(old_rel):
            con.execute("UPDATE documents SET rel_path=? WHERE id=?", (new_rel + d["rel_path"][len(old_rel):], d["id"]))
    cleanup_empty(os.path.dirname(src), library(s))


def archive_process(pid, state="done", lang="pt", year=None):
    """Closes the process: the folder moves to Arquivo/<year>, the final dossier zip is written inside it."""
    s = get_settings()
    if state not in ("done", "withdrawn", "declined"):
        state = "done"
    with lock:
        con = db(s)
        try:
            p = get_property(con, pid)
            if not p:
                raise ValueError("err_not_found")
            if p.get("archived_year") and state == "declined" and p.get("state") != "declined":
                # an old project already closed or cancelled, reclassified as a proposal that was not accepted
                _move_process_folder(s, con, p, dict(p, state="declined"))
                con.execute("UPDATE properties SET state='declined', updated=? WHERE id=?", (now(), pid))
                plog(con, pid, "archived", {"state": "declined", "year": p["archived_year"]})
                con.commit()
                return {"dossier": ""}
            if p.get("archived_year"):
                raise ValueError("err_archived")
            year = str(year or date.today().year)            # V3.1: an imported old project goes to the year it was done
            new_p = dict(p, archived_year=year, state=state)
            _move_process_folder(s, con, p, new_p)
            con.execute("UPDATE properties SET state=?, archived_year=?, closed_at=?, updated=? WHERE id=?", (state, year, now(), now(), pid))
            tick_tasks(con, pid, "__archive")
            plog(con, pid, "archived", {"state": state, "year": year})
            con.commit()
        finally:
            con.close()
    try:
        r = export_dossier(pid, lang, into_process=True)
        return {"dossier": r["path"]}
    except ValueError:
        return {"dossier": ""}


def reopen_process(pid):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            p = get_property(con, pid)
            if not p or not p.get("archived_year"):
                raise ValueError("err_not_found")
            new_p = dict(p, archived_year="")
            _move_process_folder(s, con, p, new_p)
            con.execute("UPDATE properties SET state='open', archived_year='', closed_at='', updated=? WHERE id=?", (now(), pid))
            con.execute("UPDATE tasks SET done_at='', done_by='' WHERE property_id=? AND doc_type='__archive' AND done_by='auto'", (pid,))
            plog(con, pid, "reopened", {})
            con.commit()
        finally:
            con.close()


# ---- tasks, notes, people

LINK_KINDS = ("plan", "expense", "day", "deliv", "doc", "event")


def link_label(con, kind, i, lang="en"):
    """What a task points at, in words: {label, stage, done}. None when the thing is gone."""
    try:
        if kind == "plan":
            r = con.execute("SELECT * FROM pay_plan WHERE id=?", (i,)).fetchone()
            if r:
                p = get_property(con, r["property_id"])
                st = {x["id"]: x for x in plan_lines(con, p)}.get(i, {})
                return {"label": (r["label"] or "Payment") + (" " + money_str(st.get("value")) if st.get("value") else ""), "stage": "confirmado",
                        "done": st.get("state") == "paid"}
        elif kind == "expense":
            r = con.execute("SELECT * FROM expenses WHERE id=? AND COALESCE(removed,0)=0", (i,)).fetchone()
            if r:
                return {"label": ((r["supplier"] or r["note"] or "Cost") + " " + (r["amount"] or "")).strip(), "stage": "pagamento", "done": bool(r["paid_at"])}
        elif kind == "day":
            r = con.execute("SELECT * FROM shoot_days WHERE id=?", (i,)).fetchone()
            if r:
                return {"label": ((r["day"] or "") + " " + (r["location"] or "")).strip(), "stage": "rodagem", "done": bool(r["shot_at"])}
        elif kind == "deliv":
            r = con.execute("SELECT * FROM deliverables WHERE id=?", (i,)).fetchone()
            if r:
                return {"label": ((r["name"] or "") + " " + (r["version"] or "")).strip(), "stage": "posproducao", "done": bool(r["delivered"])}
        elif kind == "doc":
            r = con.execute("SELECT * FROM documents WHERE id=?", (i,)).fetchone()
            if r:
                inv = (r["family"] or "") == "invoice"
                return {"label": prop_type_name(r["doc_type"] or "", lang) + (" " + (r["number"] or "") if "number" in r.keys() and r["number"] else ""),
                        "stage": r["stage"] or "", "done": bool(int(r["paid"] or 0)) if inv else False, "tracks": inv}
        elif kind == "event":
            r = con.execute("SELECT * FROM cal_events WHERE id=?", (i,)).fetchone()
            if r:
                return {"label": (r["day"] or "") + " " + (r["title"] or ""), "stage": "preproducao", "done": bool(r["done"]) if "done" in r.keys() else False}
    except sqlite3.Error:
        pass
    return None


def process_tasks(con, pid):
    out = rows(con.execute("SELECT * FROM tasks WHERE property_id=? ORDER BY sort, id", (pid,)))
    for t in out:
        t["link"] = None
        if t.get("link_kind") and t.get("link_id"):
            t["link"] = link_label(con, t["link_kind"], int(t["link_id"]))
    return out


def apply_link(con, kind, i, done, pid):
    """A task was ticked or unticked: the thing it points at follows (a payment is paid, a deliverable delivered)."""
    today = date.today().isoformat()
    if kind == "plan":
        set_paid("plan", i, done, con=con, from_task=True)
    elif kind == "expense":
        set_paid("expense", i, done, con=con, from_task=True)
    elif kind == "deliv":
        con.execute("UPDATE deliverables SET delivered=? WHERE id=? AND property_id=?", (today if done else "", i, pid))
    elif kind == "day":
        con.execute("UPDATE shoot_days SET shot_at=? WHERE id=? AND property_id=?", (today if done else "", i, pid))
    elif kind == "doc":
        r = con.execute("SELECT family FROM documents WHERE id=?", (i,)).fetchone()
        if r and r[0] == "invoice":                       # an invoice or receipt: the task is about paying or receiving it
            set_paid("doc", i, done, con=con, from_task=True)
    elif kind == "event":
        try:
            con.execute("UPDATE cal_events SET done=? WHERE id=?", (1 if done else 0, i))
        except sqlite3.Error:
            pass


def set_paid(kind, i, paid, con=None, from_task=False):
    """Mark a payment line of the plan, or a cost, as paid or not. An invoice linked to the line is marked too, and the
    tasks that point at it are ticked or unticked."""
    own = con is None
    if own:
        con = db()
    try:
        today = date.today().isoformat()
        pid = 0
        if kind == "plan":
            r = con.execute("SELECT * FROM pay_plan WHERE id=?", (i,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            pid = r["property_id"]
            con.execute("UPDATE pay_plan SET paid_at=? WHERE id=?", (today if paid else "", i))
            p = get_property(con, pid)
            st = {x["id"]: x for x in plan_lines(con, p)}.get(i) or {}
            inv = (st.get("invoice") or {}).get("id")
            if inv:
                con.execute("UPDATE documents SET paid=?, updated_at=? WHERE id=? AND family='invoice'", (1 if paid else 0, now(), inv))
            plog(con, pid, "plan_paid" if paid else "plan_unpaid", {"task": r["label"] or ""})
        elif kind == "expense":
            r = con.execute("SELECT * FROM expenses WHERE id=?", (i,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            pid = r["property_id"]
            con.execute("UPDATE expenses SET paid_at=? WHERE id=?", (today if paid else "", i))
            plog(con, pid, "expense_paid" if paid else "expense_unpaid", {"task": r["supplier"] or r["note"] or ""})
        elif kind == "day":
            r = con.execute("SELECT * FROM shoot_days WHERE id=?", (i,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            pid = r["property_id"]
            con.execute("UPDATE shoot_days SET shot_at=? WHERE id=?", (today if paid else "", i))
        elif kind == "doc":                                   # an invoice or receipt filed in the project
            r = con.execute("SELECT * FROM documents WHERE id=?", (i,)).fetchone()
            if not r or not r["property_id"]:
                raise ValueError("err_not_found")
            pid = r["property_id"]
            con.execute("UPDATE documents SET paid=?, updated_at=? WHERE id=? AND family='invoice'", (1 if paid else 0, now(), i))
        else:
            raise ValueError("err_generic")
        if not from_task:
            for t in rows(con.execute("SELECT * FROM tasks WHERE property_id=? AND link_kind=? AND link_id=?", (pid, kind, i))):
                if paid and not t["done_at"]:
                    con.execute("UPDATE tasks SET done_at=?, done_by=? WHERE id=?", (now(), "auto", t["id"]))
                elif not paid and t["done_at"]:
                    con.execute("UPDATE tasks SET done_at='', done_by='' WHERE id=?", (t["id"],))
        if own:
            con.commit()
    finally:
        if own:
            con.close()


def sync_task_links(con, pid):
    """Tasks that point at something that is already done (an invoice paid, a deliverable delivered) are ticked."""
    p = get_property(con, pid)
    if not p:
        return
    # The usual tasks "receive the deposit" and "receive the payment" follow the payment plan by themselves.
    plan = plan_lines(con, p)
    if plan:
        dep = {STAGE_TASKS[l]["confirmado"][1] for l in STAGE_TASKS}
        fin = {STAGE_TASKS[l]["pagamento"][1] for l in STAGE_TASKS}
        first = next((l for l in plan if l.get("due_kind") == "signing"), plan[0])
        for t in rows(con.execute("SELECT * FROM tasks WHERE property_id=? AND COALESCE(link_kind,'')='' AND COALESCE(done_at,'')=''", (pid,))):
            tgt = first if t["title"] in dep and t["stage"] == "confirmado" else plan[-1] if t["title"] in fin and t["stage"] == "pagamento" else None
            if tgt:
                con.execute("UPDATE tasks SET link_kind='plan', link_id=? WHERE id=?", (tgt["id"], t["id"]))
    ts = rows(con.execute("SELECT * FROM tasks WHERE property_id=? AND link_kind<>'' AND COALESCE(done_at,'')=''", (pid,)))
    if not ts:
        con.commit()
        return
    for t in ts:
        info = link_label(con, t["link_kind"], int(t["link_id"] or 0))
        if info and info["done"] and t["link_kind"] in ("plan", "expense", "deliv", "event", "day", "doc"):
            con.execute("UPDATE tasks SET done_at=?, done_by=? WHERE id=?", (now(), "auto", t["id"]))
            plog(con, pid, "task_done", {"task": t["title"], "auto": True})
    con.commit()


def save_task(t):
    with lock:
        con = db()
        try:
            pid = int(t.get("property_id") or 0)
            p = get_property(con, pid)
            if not p:
                raise ValueError("err_not_found")
            due = (t.get("due") or "").strip()
            if due:
                try:
                    date.fromisoformat(due)
                except ValueError:
                    raise ValueError("err_date")
            if t.get("id"):
                old = con.execute("SELECT * FROM tasks WHERE id=? AND property_id=?", (int(t["id"]), pid)).fetchone()
                if not old:
                    raise ValueError("err_not_found")
                old = dict(old)
                title = str(t.get("title", old["title"]) or "").strip() or old["title"]
                done = old["done_at"]
                by = old["done_by"]
                if "done" in t:
                    if t["done"] and not done:
                        done, by = now(), current_user() or "-"
                    elif not t["done"]:
                        done, by = "", ""
                con.execute("UPDATE tasks SET title=?, due=?, done_at=?, done_by=? WHERE id=?",
                            (title, due if "due" in t else old["due"], done, by, old["id"]))
                if "link_kind" in t:
                    lk = t["link_kind"] if t["link_kind"] in LINK_KINDS else ""
                    con.execute("UPDATE tasks SET link_kind=?, link_id=? WHERE id=?", (lk, int(t.get("link_id") or 0) if lk else 0, old["id"]))
                if t.get("stage") in stages_of(p) and t.get("stage") != old["stage"]:
                    con.execute("UPDATE tasks SET stage=? WHERE id=?", (t["stage"], old["id"]))
                if "done" in t and bool(t["done"]) != bool(old["done_at"]):
                    plog(con, pid, "task_done" if t["done"] else "task_undone", {"task": title})
                    cur = con.execute("SELECT link_kind, link_id FROM tasks WHERE id=?", (old["id"],)).fetchone()
                    if cur and cur[0] and cur[1]:
                        apply_link(con, cur[0], int(cur[1]), bool(t["done"]), pid)
                tid = old["id"]
            else:
                title = str(t.get("title") or "").strip()
                if not title:
                    raise ValueError("err_task_title")
                stage = t.get("stage") if t.get("stage") in stages_of(p) else p["stage"]
                n = con.execute("SELECT COALESCE(MAX(sort),0)+1 FROM tasks WHERE property_id=? AND stage=?", (pid, stage)).fetchone()[0]
                lk = t.get("link_kind") if t.get("link_kind") in LINK_KINDS and t.get("link_id") else ""
                tid = con.execute("INSERT INTO tasks(property_id, stage, title, due, done_at, done_by, created, sort, link_kind, link_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                  (pid, stage, title, due, "", "", now(), n, lk, int(t.get("link_id") or 0) if lk else 0)).lastrowid
                if lk:                                      # the thing is already done: the task starts ticked
                    info = link_label(con, lk, int(t["link_id"]))
                    if info and info["done"] and lk in ("plan", "expense", "deliv", "event", "day", "doc"):
                        con.execute("UPDATE tasks SET done_at=?, done_by=? WHERE id=?", (now(), "auto", tid))
                plog(con, pid, "task_added", {"task": title})
            moved = complete_stages(con, get_property(con, pid)) if t.get("done") else ""
            con.commit()
            LAST_MOVE["stage"] = moved
            return tid
        finally:
            con.close()


def delete_task(tid):
    with lock:
        con = db()
        try:
            t = con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
            if t:
                con.execute("DELETE FROM tasks WHERE id=?", (tid,))
                plog(con, t["property_id"], "task_deleted", {"task": t["title"]})
                con.commit()
        finally:
            con.close()


def change_note(nid, text=None):
    """V4.2: a note of a project can be corrected or removed (text None removes it)."""
    with lock:
        con = db()
        try:
            if not con.execute("SELECT 1 FROM notes WHERE id=?", (int(nid),)).fetchone():
                raise ValueError("err_not_found")
            if text is None:
                con.execute("DELETE FROM notes WHERE id=?", (int(nid),))
            else:
                text = str(text).strip()
                if not text:
                    raise ValueError("err_note_empty")
                con.execute("UPDATE notes SET text=? WHERE id=?", (text, int(nid)))
            con.commit()
        finally:
            con.close()


def add_note(pid, text):
    text = str(text or "").strip()
    if not text:
        raise ValueError("err_note_empty")
    with lock:
        con = db()
        try:
            if not get_property(con, pid):
                raise ValueError("err_not_found")
            con.execute("INSERT INTO notes(property_id, ts, user, text) VALUES(?,?,?,?)", (pid, now(), current_user(), text))
            con.commit()
        finally:
            con.close()


def list_people(con, q=""):
    out = rows(con.execute("SELECT * FROM people ORDER BY name COLLATE NOCASE"))
    if q:
        pq = plain(q)
        out = [x for x in out if pq in plain(" ".join(str(x.get(k) or "") for k in ("name", "tax", "phone", "email", "note")))]
    for x in out:
        x["processes"] = rows(con.execute("SELECT pp.role, p.id, p.ref, p.address FROM process_people pp JOIN properties p ON p.id=pp.property_id "
                                          "WHERE pp.person_id=? ORDER BY p.ref", (x["id"],)))
        x["rentals"] = rows(con.execute("SELECT id, ref, address, active, CASE WHEN owner_id=? THEN 'owner' ELSE 'tenant' END AS role FROM rentals "
                                        "WHERE owner_id=? OR tenant_id=? ORDER BY ref", (x["id"], x["id"], x["id"])))
    return out


PERSON_EXTRA = ["marital", "regime", "spouse", "id_number", "id_valid", "nationality", "profession", "birth",
                "id_type", "pep", "beneficial_owner", "fund_source", "kyc_date"]     # the last five: identification for IMPIC (BC/FT)


def save_person(c):
    name = str(c.get("name") or "").strip()
    if not name:
        raise ValueError("err_person_name")
    tax = str(c.get("tax") or "").strip()
    vals = (name, tax, str(c.get("phone") or "").strip(), str(c.get("email") or "").strip(), str(c.get("address") or "").strip(),
            str(c.get("note") or "").strip())
    with lock:
        con = db()
        try:
            if tax:
                same = con.execute("SELECT id FROM people WHERE tax<>'' AND id<>? ", (int(c.get("id") or 0),)).fetchall()
                for r in same:
                    if same_tax(con.execute("SELECT tax FROM people WHERE id=?", (r[0],)).fetchone()[0], tax):
                        raise ValueError("err_person_tax_used")
            if c.get("id"):
                con.execute("UPDATE people SET name=?, tax=?, phone=?, email=?, address=?, note=? WHERE id=?", vals + (int(c["id"]),))
                pid = int(c["id"])
            else:
                pid = con.execute("INSERT INTO people(name, tax, phone, email, address, note, created) VALUES(?,?,?,?,?,?,?)", vals + (now(),)).lastrowid
            for k in PERSON_EXTRA:
                if k in c:
                    con.execute(f"UPDATE people SET {k}=? WHERE id=?", (str(c.get(k) or "").strip()[:200], pid))
            con.commit()
            return pid
        finally:
            con.close()


def delete_person(person_id):
    with lock:
        con = db()
        try:
            if con.execute("SELECT 1 FROM process_people WHERE person_id=?", (person_id,)).fetchone():
                raise ValueError("err_person_linked")
            con.execute("DELETE FROM people WHERE id=?", (person_id,))
            con.commit()
        finally:
            con.close()


def link_person(pid, person_id, role, on=True):
    role = role if role in ROLES else "other"
    with lock:
        con = db()
        try:
            p = get_property(con, pid)
            who = con.execute("SELECT name FROM people WHERE id=?", (person_id,)).fetchone()
            if not p or not who:
                raise ValueError("err_not_found")
            con.execute("DELETE FROM process_people WHERE property_id=? AND person_id=? AND role=?", (pid, person_id, role))
            if on:
                con.execute("INSERT INTO process_people(property_id, person_id, role) VALUES(?,?,?)", (pid, person_id, role))
            plog(con, pid, "person_linked" if on else "person_unlinked", {"person": who[0], "role": role})
            con.commit()
        finally:
            con.close()


def process_people(con, pid):
    return rows(con.execute("SELECT pp.role, x.* FROM process_people pp JOIN people x ON x.id=pp.person_id WHERE pp.property_id=? "
                            "ORDER BY pp.role, x.name", (pid,)))


# ---- documents of a process

def build_prop_name(pattern, values, rep=" ", date_fmt="YMD", max_len=140):
    vals = {"type": values.get("type", ""), "ref": values.get("ref", ""), "date": format_date(values.get("doc_date", ""), date_fmt),
            "number": values.get("number", ""), "address": values.get("address", ""), "issuer": values.get("issuer", "")}
    out = []
    for part in re.split(r"(\{[a-z]+\})", pattern or "{type}_{ref}_{date}"):
        m = re.fullmatch(r"\{([a-z]+)\}", part)
        if m:
            out.append(clean_part(vals.get(m.group(1), ""), rep))
        else:
            out.append(part if re.fullmatch(r"[ _\-.]*", part) else clean_part(part, rep))
    name = "".join(out)
    name = re.sub(r"(^[_\- ]+|[_\- ]+$)", "", name)
    name = re.sub(r"([_\-])[_\- ]*\1+", r"\1", name)
    name = re.sub(r" {2,}", " ", name)
    name = clean_part(name, rep) or "document"
    return name[:max_len].rstrip(" .")


def prop_doc_name(s, p, f):
    if f.get("doc_type") == "photos":
        return clean_part(p["ref"], s["replace_char"]) + "_001"        # unique_path counts on: _001, _001 (2)... see photo_base
    return build_prop_name(s.get("prop_name_pattern") or DEFAULT_SETTINGS["prop_name_pattern"],
                           {"type": prop_type_name(f["doc_type"], flang(s)), "ref": p["ref"], "doc_date": f["doc_date"],
                            "number": f.get("number", ""), "address": p.get("address", ""), "issuer": f.get("party_name", "")},
                           s["replace_char"], date_fmt=s.get("date_format", "DMY"))


def photo_base(folder, ref, rep):
    """REF-0123_001, _002... the next free number in the photos folder."""
    stem = clean_part(ref, rep) + "_"
    n = 0
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.fullmatch(re.escape(stem) + r"(\d{3,})(?: \(\d+\))?\.[A-Za-z]+", f)
            if m:
                n = max(n, int(m.group(1)))
    return f"{stem}{n + 1:03d}"


def validate_prop_fields(con, f):
    try:
        pid = int(f.get("property_id") or 0)
    except (TypeError, ValueError):
        pid = 0
    p = get_property(con, pid) if pid else None
    if not p:
        raise ValueError("err_prop_missing")
    f["property_id"] = pid
    if f.get("doc_type") not in PROP_TYPE_KEYS:
        raise ValueError("err_prop_type")
    if not f.get("doc_date"):                 # no date on the document: today's date, never a reason to refuse it
        f["doc_date"] = date.today().isoformat()
    try:
        date.fromisoformat(f.get("doc_date", ""))
    except ValueError:
        raise ValueError("err_date")
    exp = (f.get("expires") or "").strip()
    if exp:
        try:
            date.fromisoformat(exp)
        except ValueError:
            raise ValueError("err_expires")
        if exp < f["doc_date"]:
            raise ValueError("err_expires_before")
    f["expires"] = exp
    st = f.get("stage")
    f["stage"] = st if st in stages_of(p) and f["doc_type"] == "prop_other" else type_stage(f["doc_type"], p)
    return p


def first_company_id(con):
    ensure_default_company(con, get_settings().get("ui_lang") or "pt")
    return con.execute("SELECT MIN(id) FROM companies").fetchone()[0]


def doc_folder(s, p, f):
    return property_folder(s, p, f.get("stage"), f.get("doc_type"))


def file_party_doc(src_path, f, force=False):
    """A document that belongs to a supplier, a client or a person and to no process (a certificate, a declaration,
    an ID, a bank detail...): one copy in that party's Documentos folder, checked and locked."""
    s = fix_folder_lang(get_settings())
    party = str(f.get("party_short") or f.get("party_name") or "").strip()
    if not party:
        raise ValueError("err_party")
    if f.get("doc_type") and f["doc_type"] not in PROP_TYPE_KEYS:
        raise ValueError("err_value")
    role = f.get("party_role") if f.get("party_role") in PARTY_ROLES else "supplier"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.get("doc_date") or ""):
        f = dict(f, doc_date=date.today().isoformat())
    with lock:
        con = db(s)
        made = None
        tmp_pdf = None
        try:
            company = con.execute("SELECT * FROM companies WHERE id=?", (first_company_id(con),)).fetchone()
            if not company:
                raise ValueError("err_company")
            company = dict(company)
            ext = os.path.splitext(src_path)[1].lower()
            keep_image = ext == ".docx" or (f.get("doc_type") == "photos" and ext in IMAGE_EXT)
            if ext != ".pdf" and not keep_image:
                tmp_pdf = src_path + ".converting.pdf"
                image_to_pdf(src_path, tmp_pdf)
                source_file = tmp_pdf
            else:
                source_file = src_path
            digest = sha256_file(source_file)
            dups = rows(con.execute("SELECT id, rel_path FROM documents WHERE removed=0 AND sha256=?", (digest,)))
            if dups and not force:
                return {"duplicate": dups}
            folder = party_doc_folder(s, company, role, party, f["doc_date"], con)
            base = build_prop_name(s.get("prop_name_pattern") or DEFAULT_SETTINGS["prop_name_pattern"],
                                   {"type": prop_type_name(f.get("doc_type") or "prop_other", flang(s)), "ref": party, "doc_date": f["doc_date"],
                                    "number": f.get("number", ""), "address": "", "issuer": party},
                                   s["replace_char"], date_fmt=s.get("date_format", "DMY"))
            made = _place_copy(source_file, folder, base, digest, ext=(".jpg" if ext == ".jpeg" else ext) if keep_image else ".pdf")
            rel = _rel(s, made)
            cur = con.execute(
                "INSERT INTO documents(company_id, kind, doc_date, number, party_tax, party_name, total, currency, vat, category, paid, note, "
                "rel_path, sha256, original_name, source, atcud, filed_at, updated_at, rel_path2, doc_type, family, property_id, expires, stage, provider) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (company["id"], role, f["doc_date"], str(f.get("number", "")).strip(), str(f.get("party_tax") or "").strip(), party,
                 "", "", "", "", 0, str(f.get("note", "")).strip(), rel, digest, os.path.basename(src_path), f.get("source", "manual"),
                 "", now(), now(), "", f.get("doc_type") or "prop_other", "partydoc", None, f.get("expires") or "", "",
                 f.get("provider") if f.get("provider") in PROVIDERS else ""))
            doc_id = cur.lastrowid
            try:
                import arc_readers as readers
                con.execute("UPDATE documents SET body=? WHERE id=?", (readers.pdf_text(made), doc_id))
            except Exception:
                pass
            log(con, doc_id, "filed", {"file": rel, "sha256": digest, "from": os.path.basename(src_path), "party": party, "role": role,
                                       "user": current_user(s), "forced_duplicate": bool(dups)})
            con.commit()
        except Exception:
            if made:
                try:
                    make_writable(made)
                    os.remove(made)
                except OSError:
                    pass
            raise
        finally:
            con.close()
            if tmp_pdf and os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)
        if not remove_retry(src_path):
            pending_delete_add(src_path)
        return {"id": doc_id, "rel_path": rel, "rel_path2": ""}


PROPOSAL_WORDS = {"pt": "Propostas", "en": "Proposals", "es": "Propuestas", "fr": "Propositions"}


def client_copy_folder(s, con, p, d):
    """Where the client's copy of a proposal lives: Clients / client / Proposals / year. A proposal is kept there whether or not
    the client accepts it, so the client's folder always holds every proposal made to them. '' for anything else."""
    if not p or d.get("family") != "property" or d.get("doc_type") != "proposta":
        return ""
    client = clean_part(p.get("owner_name") or "", " ")
    co = con.execute("SELECT * FROM companies ORDER BY id LIMIT 1").fetchone()
    if not client or not co:
        return ""
    w = folder_words(s)
    return os.path.join(company_root(s, dict(co), con), w["clients"], client,
                        PROPOSAL_WORDS.get(s.get("folder_lang") or "pt", PROPOSAL_WORDS["pt"]), (d.get("doc_date") or "")[:4] or str(date.today().year))


def sync_client_copy(s, con, doc_id):
    """Makes the client's copy of a proposal match the document: made, moved with it, or taken away when it stops being one.
    Runs inside the caller's transaction. Returns the relative path of the copy ('' when there is none)."""
    d = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
    if not d:
        return ""
    d = dict(d)
    p = get_property(con, d["property_id"]) if d.get("property_id") else None
    folder = client_copy_folder(s, con, p, d)
    cur, main = doc_abs(s, d, 2), doc_abs(s, d, 0)
    rel2 = ""
    if folder and main and os.path.exists(main):
        base, ext = os.path.splitext(os.path.basename(main))
        if cur and os.path.exists(cur):
            rel2 = _rel(s, _move_locked(cur, folder, base, library(s)))
        else:
            rel2 = _rel(s, _place_copy(main, folder, base, sha256_file(main), ext=ext or ".pdf"))
    elif cur and os.path.exists(cur) and not folder:
        make_writable(cur)
        os.remove(cur)
        cleanup_empty(os.path.dirname(cur), library(s))
    if rel2 != (d.get("rel_path2") or ""):
        con.execute("UPDATE documents SET rel_path2=? WHERE id=?", (rel2, doc_id))
    return rel2


def _rel2_of(doc_id):
    con = db()
    try:
        r = con.execute("SELECT rel_path2 FROM documents WHERE id=?", (doc_id,)).fetchone()
        return (r[0] if r else "") or ""
    finally:
        con.close()


def file_property_doc(src_path, f, force=False):
    """Files one inbox file as a document of a process: one copy, in the process folder, checked and locked.
    Photos keep their image format; every other image becomes a PDF."""
    s = fix_folder_lang(get_settings())
    with lock:
        con = db(s)
        made = None
        tmp_pdf = None
        try:
            p = validate_prop_fields(con, f)
            ext = os.path.splitext(src_path)[1].lower()
            keep_image = (f["doc_type"] == "photos" and ext in IMAGE_EXT) or ext == ".docx"     # contracts stay Word files
            if ext != ".pdf" and not keep_image:
                tmp_pdf = src_path + ".converting.pdf"
                image_to_pdf(src_path, tmp_pdf)
                source_file = tmp_pdf
            else:
                source_file = src_path
            digest = sha256_file(source_file)
            dups = rows(con.execute("SELECT id, rel_path FROM documents WHERE removed=0 AND sha256=?", (digest,)))
            if dups and not force:
                return {"duplicate": dups}
            folder = doc_folder(s, p, f)
            base = photo_base(folder, p["ref"], s["replace_char"]) if f["doc_type"] == "photos" else prop_doc_name(s, p, f)
            made = _place_copy(source_file, folder, base, digest, ext=(".jpg" if ext == ".jpeg" else ext) if keep_image else ".pdf")
            rel = _rel(s, made)
            cur = con.execute(
                "INSERT INTO documents(company_id, kind, doc_date, number, party_tax, party_name, total, currency, vat, category, paid, note, "
                "rel_path, sha256, original_name, source, atcud, filed_at, updated_at, rel_path2, doc_type, family, property_id, expires, stage, provider) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (first_company_id(con), "doc", f["doc_date"], str(f.get("number", "")).strip(), "", str(f.get("party_name") or "").strip(),
                 "", "", "", "", 0, str(f.get("note", "")).strip(), rel, digest, os.path.basename(src_path), f.get("source", "manual"),
                 "", now(), now(), "", f["doc_type"], "property", p["id"], f["expires"], f["stage"],
                 f.get("provider") if f.get("provider") in PROVIDERS else default_provider(con, p["id"], f["doc_type"], f["stage"])))
            doc_id = cur.lastrowid
            try:
                import arc_readers as readers
                con.execute("UPDATE documents SET body=? WHERE id=?", (readers.pdf_text(made), doc_id))
            except Exception:
                pass
            log(con, doc_id, "filed", {"file": rel, "sha256": digest, "from": os.path.basename(src_path), "property": p["id"],
                                       "ref": p["ref"], "user": current_user(s), "forced_duplicate": bool(dups)})
            tick_tasks(con, p["id"], f["doc_type"])
            learn_numbers(con, p, f)
            exp_id = None
            if f["doc_type"] == "despesa":
                exp_id = add_expense(con, {"property_id": p["id"], "exp_date": f["doc_date"], "category": f.get("exp_cat") or guess_exp_cat(f),
                                           "supplier": f.get("party_short") or f.get("party_name") or "", "supplier_tax": f.get("party_tax") or "",
                                           "amount": f.get("total") or "", "note": f.get("note") or "", "doc_id": doc_id}, s)
            advanced = "" if f.get("source") == "production-studio" else auto_advance(con, p, f)      # V3.11.0: a document made here is a plan, not proof the stage started
            advanced = complete_stages(con, p, s) or advanced
            sync_client_copy(s, con, doc_id)             # last, so nothing after it can fail and leave a stray copy
            con.commit()
        except Exception:
            if made:
                try:
                    make_writable(made)
                    os.remove(made)
                except OSError:
                    pass
            raise
        finally:
            con.close()
            if tmp_pdf and os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)
        if not remove_retry(src_path):               # held open by Windows: hidden from Entrada, deleted once free
            pending_delete_add(src_path)
        if exp_id and s.get("ia_auto"):
            try:
                send_to_ia([exp_id])
            except Exception as e:
                print("Invoice Archive copy failed:", repr(e), flush=True)
        if f["doc_type"] == "fatura_comissao" and s.get("ia_auto_income"):
            try:
                send_docs_to_ia([doc_id])
            except Exception as e:
                print("Invoice Archive copy failed:", repr(e), flush=True)
        return {"id": doc_id, "rel_path": rel, "rel_path2": _rel2_of(doc_id), "advanced": advanced, "expense": exp_id}


def auto_advance(con, p, f):
    """A document that belongs to a later stage moves the process to that stage (a CPCV: Reserva e CPCV).
    Never backwards, and never for photos, identification or other documents, which belong to every stage."""
    if p.get("archived_year") or p.get("state", "open") != "open":
        return ""
    if f["doc_type"] == "prop_other" or PROP_SPECIAL.get(f["doc_type"]):
        return ""
    st = stages_of(p)
    to = f.get("stage")
    if to not in st or st.index(to) <= st.index(p["stage"]):
        return ""
    con.execute("UPDATE properties SET stage=?, updated=? WHERE id=?", (to, now(), p["id"]))
    plog(con, p["id"], "stage", {"from": p["stage"], "to": to, "auto": True})
    p["stage"] = to
    return to


def update_property_doc(doc_id, f):
    s = fix_folder_lang(get_settings())
    with lock:
        con = db(s)
        try:
            old = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
            if not old:
                raise ValueError("err_not_found")
            old = dict(old)
            merged = dict(old)
            keys = ("doc_date", "number", "party_name", "note", "doc_type", "property_id", "expires", "stage", "provider")
            merged.update({k: v for k, v in f.items() if k in keys})
            if merged.get("provider") not in PROVIDERS:
                merged["provider"] = ""
            p = validate_prop_fields(con, merged)
            src = doc_abs(s, old, 0)
            if not (src and os.path.exists(src)):
                raise ValueError("err_file_missing")
            folder = doc_folder(s, p, merged)
            if merged["doc_type"] == "photos":
                same_place = os.path.normcase(os.path.dirname(os.path.abspath(src))) == os.path.normcase(os.path.abspath(folder))
                base = os.path.splitext(os.path.basename(src))[0] if same_place and re.fullmatch(
                    re.escape(clean_part(p["ref"], s["replace_char"])) + r"_\d{3,}( \(\d+\))?", os.path.splitext(os.path.basename(src))[0]) \
                    else photo_base(folder, p["ref"], s["replace_char"])
            else:
                base = prop_doc_name(s, p, merged)
            dest = _move_locked(src, folder, base, library(s))
            rel = _rel(s, dest)
            changes = {k: [old.get(k), merged.get(k)] for k in keys if str(old.get(k) or "") != str(merged.get(k) or "")}
            if rel != old["rel_path"]:
                changes["file"] = [old["rel_path"], rel]
            con.execute("UPDATE documents SET doc_date=?, number=?, party_name=?, note=?, doc_type=?, property_id=?, expires=?, stage=?, rel_path=?, "
                        "updated_at=?, provider=? WHERE id=?",
                        (merged["doc_date"], str(merged.get("number") or "").strip(), str(merged.get("party_name") or "").strip(),
                         str(merged.get("note") or "").strip(), merged["doc_type"], p["id"], merged["expires"], merged["stage"], rel, now(),
                         merged["provider"], doc_id))
            if changes:
                log(con, doc_id, "edited", dict(changes, user=current_user(s)) if current_user(s) else changes)
            rel2 = sync_client_copy(s, con, doc_id)
            con.commit()
            return {"id": doc_id, "rel_path": rel, "rel_path2": rel2}
        finally:
            con.close()


def property_docs(con, pid):
    return rows(con.execute("SELECT * FROM documents WHERE removed=0 AND family='property' AND property_id=? ORDER BY doc_date DESC, id DESC", (pid,)))


def property_invoices(con, pid):
    return rows(con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice' AND property_id=? ORDER BY doc_date DESC, id DESC", (pid,)))


def doc_state(d, today, alert_days):
    """ok, soon (expires within alert_days) or expired, from the document's valid-until date."""
    exp = d.get("expires") or ""
    if not exp:
        return "ok", None
    left = (date.fromisoformat(exp) - today).days
    if left < 0:
        return "expired", left
    if left <= alert_days:
        return "soon", left
    return "ok", left


def checklist(s, p, docs, today=None, invoices=None):
    """One line per document the process needs, stage by stage: its newest document of that kind and how it stands.
    Stages after the current one show their documents as "later"."""
    today = today or date.today()
    days = int(s.get("alert_days") or 30)
    st = stages_of(p)
    cur = st.index(p["stage"]) if p.get("stage") in st else 0
    hand = handlers_of(p, s)
    out = []
    for i, stage in enumerate(st):
        for k in stage_docs(s, stage):
            if k == "fatura_comissao":
                mine = [d for d in docs if d["doc_type"] == k] + [d for d in (invoices or []) if d.get("kind") == "income"]
            else:
                mine = [d for d in docs if d["doc_type"] == k]
            best = max(mine, key=lambda d: (d.get("expires") or "9999", d["doc_date"], d["id"])) if mine else None
            item = {"type": k, "stage": stage, "doc": {"id": best["id"], "doc_date": best["doc_date"], "expires": best.get("expires") or "",
                                                       "provider": best.get("provider") or ""} if best else None,
                    "count": len(mine), "left": None, "ask": ask_whom(k, hand.get(stage, "company"))}
            if k in (p.get("na") or []):
                item["state"] = "na"
            elif best:
                item["state"], item["left"] = doc_state(best, today, days)
            elif i > cur and not p.get("archived_year"):
                item["state"] = "later"
            else:
                item["state"] = "missing"
            out.append(item)
    return out


def task_flags(tasks, p, today):
    st = stages_of(p)
    cur = st.index(p["stage"]) if p["stage"] in st else 0
    open_ = [t for t in tasks if not t["done_at"]]
    overdue = [t for t in open_ if t["due"] and t["due"] < today.isoformat()]
    now_open = [t for t in open_ if t["stage"] in st and st.index(t["stage"]) <= cur]
    nxt = sorted([t for t in open_ if t["due"]], key=lambda t: t["due"])
    # with no dated task: the first open task of the current stage, then of the stages before it (latest first)
    here = sorted(now_open, key=lambda t: (-st.index(t["stage"]), t.get("sort") or 0, t["id"]))
    return overdue, now_open, (nxt[0] if nxt else (here[0] if here else None))


def property_summary(s, con, p, today=None):
    today = today or date.today()
    docs = property_docs(con, p["id"])
    inv = property_invoices(con, p["id"])
    cl = checklist(s, p, docs, today, inv)
    need = [c for c in cl if c["state"] not in ("na", "later")]
    have = [c for c in need if c["state"] in ("ok", "soon")]
    open_ = p["state"] == "open" and not p.get("archived_year")
    tasks = process_tasks(con, p["id"])
    overdue, now_open, nxt = task_flags(tasks, p, today)
    stage_need = [c for c in cl if c["stage"] == p["stage"] and c["state"] not in ("na", "later")]
    return {"done": len(have), "needed": len(need),
            "missing": len([c for c in need if c["state"] == "missing"]),
            "soon": len([c for c in cl if c["state"] == "soon"]) if open_ else 0,
            "expired": len([c for c in cl if c["state"] == "expired"]) if open_ else 0,
            "overdue": len(overdue) if open_ else 0, "tasks_open": len(now_open),
            "stage_done": len([c for c in stage_need if c["state"] in ("ok", "soon")]), "stage_needed": len(stage_need),
            "next_task": {"title": nxt["title"], "due": nxt["due"]} if nxt else None,
            "deed_days": (date.fromisoformat(p["deed_date"]) - today).days if p.get("deed_date") and open_ else None,
            "docs": len(docs),
            "owners": [x["name"] for x in process_people(con, p["id"]) if x["role"] == "owner"],
            "buyers": [x["name"] for x in process_people(con, p["id"]) if x["role"] == "buyer"]}


def alerts(s=None, today=None):
    """What needs attention in open processes, most urgent first: expired or expiring documents (every document with a
    valid-until date, not only the checklist ones), overdue tasks, a deed within 7 days."""
    s = s or get_settings()
    today = today or date.today()
    days = int(s.get("alert_days") or 30)
    con = db(s)
    try:
        out = []
        for p in list_properties(con, include_closed=False):
            base = {"property_id": p["id"], "ref": p["ref"], "address": p["address"]}
            newest = {}
            for d in property_docs(con, p["id"]):           # an older document replaced by a newer one of the same kind is not an alert
                if d.get("expires") and (d["doc_type"] not in newest or d["expires"] > newest[d["doc_type"]]["expires"]):
                    newest[d["doc_type"]] = d
            for d in newest.values():
                st, left = doc_state(d, today, days)
                if st in ("soon", "expired"):
                    out.append(dict(base, kind="doc", doc_id=d["id"], doc_type=d["doc_type"], expires=d["expires"], left=left, state=st))
            for t in process_tasks(con, p["id"]):
                if not t["done_at"] and t["due"]:
                    left = (date.fromisoformat(t["due"]) - today).days
                    if left < 0 or left <= 2:
                        out.append(dict(base, kind="task", task=t["title"], expires=t["due"], left=left, state="expired" if left < 0 else "soon"))
        for p in list_properties(con, include_closed=False):     # V3.10.0: papers of a project that nobody classified yet
            n = con.execute("SELECT COUNT(*) FROM documents WHERE removed=0 AND property_id=? AND ((family='property' AND COALESCE(doc_type,'') IN ('','prop_other')) "
                            "OR (family='invoice' AND (COALESCE(total,'') IN ('','0','0.0') OR COALESCE(party_name,'') IN ('','?'))))", (p["id"],)).fetchone()[0]
            if n:
                out.append({"property_id": p["id"], "ref": p["ref"], "address": p["address"], "kind": "unclassified", "n": n, "expires": "", "left": 0, "state": "soon"})
        out += investor_alerts(con, s, today)
        if EXTRA_ALERTS:                    # Production Studio adds its tax deadlines
            try:
                out += EXTRA_ALERTS() or []
            except Exception as e:
                print("extra alerts:", repr(e), flush=True)
        return sorted(out, key=lambda a: a["left"])
    finally:
        con.close()


def match_property(con, hints):
    """Finds the process a document belongs to from what the reader found: matrix article, land registry number,
    the reference or the address. Only open processes. Returns (id, how) or (None, '')."""
    props = list_properties(con, include_closed=False)
    art, desc = hints.get("artigo") or "", hints.get("descricao") or ""
    if art:
        hit = [p for p in props if p.get("artigo") and re.sub(r"\D", "", p["artigo"]) == re.sub(r"\D", "", art)]
        if len(hit) == 1:
            return hit[0]["id"], "artigo"
    if desc:
        hit = [p for p in props if p.get("descricao") and re.sub(r"\D", "", p["descricao"]) == re.sub(r"\D", "", desc)]
        if len(hit) == 1:
            return hit[0]["id"], "descricao"
    hay = norm_ref((hints.get("filename") or "") + " " + (hints.get("text") or "")[:4000])
    hit = [p for p in props if len(norm_ref(p["ref"])) >= 3 and norm_ref(p["ref"]) in hay]
    if len(hit) == 1:
        return hit[0]["id"], "ref"
    text = plain(hints.get("text") or "")[:20000]
    if text:
        hit = []
        for p in props:
            a = re.split(r",", plain(p.get("address") or ""))[0].strip()
            if len(a) >= 8 and a in text:
                hit.append(p)
        if len(hit) == 1:
            return hit[0]["id"], "address"
    return match_by_party(con, props, hints)


def match_by_party(con, props, hints):
    """Nothing about the property on the paper: the people and suppliers say it. A person of exactly one open process
    whose NIF is on the document (an ID, a contract, a transfer), or a supplier whose earlier documents all went to one
    open process. Only a suggestion: the screen says how it was found."""
    open_ids = {p["id"] for p in props}
    if not open_ids:
        return None, ""
    text = hints.get("text") or ""
    nifs = set(re.findall(r"(?<!\d)(\d{9})(?!\d)", re.sub(r"(?<=\d)[ .](?=\d)", "", text[:20000])))
    tax = re.sub(r"\D", "", hints.get("tax") or "")[-9:]
    if len(tax) == 9:
        nifs.add(tax)
    if nifs:
        hit = set()
        for r in con.execute("SELECT pp.property_id, REPLACE(REPLACE(COALESCE(pe.tax,''),' ',''),'PT','') FROM process_people pp "
                             "JOIN people pe ON pe.id=pp.person_id WHERE COALESCE(pe.tax,'')<>''"):
            if r[0] in open_ids and r[1][-9:] in nifs:
                hit.add(r[0])
        if len(hit) == 1:
            return hit.pop(), "person"
    name = plain(hints.get("name") or "").strip()
    if len(tax) == 9 or len(name) >= 4:
        seen = {}
        for r in con.execute("SELECT property_id, party_tax, party_name FROM documents WHERE removed=0 AND property_id>0 "
                             "AND family IN ('invoice','payment','property')"):
            same = (len(tax) == 9 and re.sub(r"\D", "", r[1] or "")[-9:] == tax) or (not tax and name and plain(r[2] or "").strip() == name)
            if same and r[0] in open_ids:
                seen[r[0]] = seen.get(r[0], 0) + 1
        if len(seen) == 1:
            return next(iter(seen)), "supplier"
    return None, ""


def build_checklist_xlsx(s, p, cl, docs, invoices, lang):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    W = {"pt": ["Etapa", "Documento", "Estado", "Data", "Válido até", "Ficheiro"], "en": ["Stage", "Document", "Status", "Date", "Valid until", "File"],
         "es": ["Etapa", "Documento", "Estado", "Fecha", "Válido hasta", "Archivo"], "fr": ["Étape", "Document", "Statut", "Date", "Valable jusqu'au", "Fichier"]}
    ST = {"pt": {"ok": "OK", "soon": "Expira em breve", "expired": "Expirado", "missing": "Em falta", "na": "Não se aplica", "later": "Mais tarde"},
          "en": {"ok": "OK", "soon": "Expires soon", "expired": "Expired", "missing": "Missing", "na": "Not applicable", "later": "Later"},
          "es": {"ok": "OK", "soon": "Caduca pronto", "expired": "Caducado", "missing": "Falta", "na": "No aplica", "later": "Más adelante"},
          "fr": {"ok": "OK", "soon": "Expire bientôt", "expired": "Expiré", "missing": "Manquant", "na": "Sans objet", "later": "Plus tard"}}
    head, st = W.get(lang, W["en"]), ST.get(lang, ST["en"])
    by_id = {d["id"]: d for d in docs + list(invoices or [])}
    wb = Workbook()
    ws = wb.active
    ws.title = PROP_WORDS.get(lang, PROP_WORDS["en"])["checklist"][:31]
    ws.append([p["ref"], p.get("address") or "", p.get("place") or ""])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(head)
    for c in ws[3]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="000000")
    for c in cl:
        d = by_id.get(c["doc"]["id"]) if c["doc"] else None
        f = d.get("rel_path") or d.get("rel_path2") or "" if d else ""
        ws.append([stage_name(c["stage"], lang), prop_type_name(c["type"], lang), st.get(c["state"], c["state"]),
                   date.fromisoformat(d["doc_date"]) if d else None,
                   date.fromisoformat(d["expires"]) if d and d.get("expires") else None, os.path.basename(f)])
    listed = {c["doc"]["id"] for c in cl if c["doc"]}
    for d in docs:
        if d["id"] not in listed:
            ws.append([stage_name(d.get("stage") or "", lang), prop_type_name(d["doc_type"], lang), "", date.fromisoformat(d["doc_date"]),
                       date.fromisoformat(d["expires"]) if d.get("expires") else None, os.path.basename(d["rel_path"])])
    for row in ws.iter_rows(min_row=4):
        for c in (row[3], row[4]):
            c.number_format = "yyyy-mm-dd"
    for col, w in zip("ABCDEF", (22, 34, 16, 12, 14, 60)):
        ws.column_dimensions[col].width = w
    if invoices:
        ws2 = wb.create_sheet(PROP_WORDS.get(lang, PROP_WORDS["en"])["invoices"][:31])
        ws2.append(SUMMARY_HEAD.get(lang, SUMMARY_HEAD["en"])[:9])
        for c in ws2[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="000000")
        for d in invoices:
            ws2.append([date.fromisoformat(d["doc_date"]), kind_label(dict(s, ui_lang=lang), d["kind"]), doc_type_name(d.get("doc_type"), lang),
                        d["party_name"], d["party_tax"], d["number"], signed_total(d), d["currency"], d["vat"]])
        for row in ws2.iter_rows(min_row=2):
            row[0].number_format = "yyyy-mm-dd"
            row[6].number_format = "#,##0.00"
        for col, w in zip("ABCDEFGHI", (12, 11, 20, 34, 18, 22, 12, 9, 10)):
            ws2.column_dimensions[col].width = w
    bio = io.BytesIO()
    brand_xlsx(wb)
    wb.save(bio)
    return bio.getvalue()


def export_dossier(pid, lang="pt", with_invoices=True, into_process=False):
    """One zip with everything about a process: its documents in their folders, its invoices, and the checklist.
    into_process: the zip is written into the (archived) process folder itself, as its final dossier."""
    s = get_settings()
    con = db(s)
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        docs = property_docs(con, pid)
        invoices = property_invoices(con, pid) if with_invoices else []
    finally:
        con.close()
    if not docs and not invoices:
        raise ValueError("err_nothing_to_export")
    w = PROP_WORDS.get(lang, PROP_WORDS["en"])
    cl = checklist(s, p, docs, invoices=invoices)
    stamp = date.today().isoformat()
    if into_process:
        out_dir = property_folder(s, p)
        out = unique_path(out_dir, clean_part(f"Dossier {p['ref']} {stamp}", " "), ".zip")
    else:
        out_dir = export_dir(s)
        out = unique_path(out_dir, clean_part(f"{prop_folder_name(p)} {stamp}", " "), ".zip")
    os.makedirs(out_dir, exist_ok=True)
    missing = []
    used = set()

    def arc(folder, path):
        name = folder + "/" + os.path.basename(path)
        b, e = os.path.splitext(name)
        n = 2
        while name in used:
            name = f"{b} ({n}){e}"
            n += 1
        used.add(name)
        return name
    base = property_folder(s, p)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d in docs:
            pth = doc_abs(s, d)
            if os.path.exists(pth):
                rel = os.path.relpath(os.path.dirname(pth), base).replace("\\", "/")
                z.write(pth, arc(rel if not rel.startswith("..") else "Outros", pth))
            else:
                missing.append(d["rel_path"])
        for d in invoices:
            pth = doc_abs(s, d)
            if os.path.exists(pth):
                z.write(pth, arc(w["invoices"], pth))
            else:
                missing.append(d.get("rel_path") or d.get("rel_path2") or "")
        z.writestr(clean_part(w["checklist"], " ") + ".xlsx", build_checklist_xlsx(s, p, cl, docs, invoices, lang))
    if into_process:
        make_readonly(out)
    con = db(s)
    try:
        plog(con, pid, "dossier_exported", {"ref": p["ref"], "zip": out, "count": len(docs) + len(invoices), "missing": missing})
        con.commit()
    finally:
        con.close()
    return {"path": out, "count": len(docs) + len(invoices), "missing": missing}


# ---- V1 to V2

V1_STATUS_STAGE = {"prospect": "angariacao", "active": "comercializacao", "reserved": "reserva", "closed": "fecho", "withdrawn": "comercializacao"}


def migrate_v1():
    """Once: V1 properties become processes (stage from their status, owner as a person, starting tasks), and their
    documents move from Imóveis/REF/01 Imóvel/... to Processos/REF/<stage folder>/..."""
    s = get_settings()
    if s.get("layout_v", 0) >= 2:
        return {"moved": 0}
    moved = 0
    with lock:
        con = db(s)
        try:
            for r in rows(con.execute("SELECT * FROM properties")):
                if r.get("stage"):
                    continue
                stage = V1_STATUS_STAGE.get(r.get("status") or "", "comercializacao")
                if r.get("business") == "rent" and stage == "reserva":
                    stage = "arrendamento"
                state = "withdrawn" if r.get("status") == "withdrawn" else "open"
                con.execute("UPDATE properties SET stage=?, state=? WHERE id=?", (stage, state, r["id"]))
                p = get_property(con, r["id"])
                add_stage_tasks(con, p, done_before=stage)
                if r.get("owner_name"):
                    pe = con.execute("INSERT INTO people(name, tax, phone, email, address, note, created) VALUES(?,?,?,?,?,?,?)",
                                     (r["owner_name"], r.get("owner_tax") or "", "", "", "", "", now())).lastrowid
                    con.execute("INSERT INTO process_people(property_id, person_id, role) VALUES(?,?,?)", (r["id"], pe, "owner"))
            for d in rows(con.execute("SELECT id, doc_type, property_id FROM documents WHERE family='property' AND (stage IS NULL OR stage='')")):
                p = get_property(con, d["property_id"]) if d["property_id"] else None
                if p:
                    con.execute("UPDATE documents SET stage=? WHERE id=?", (type_stage(d["doc_type"], p), d["id"]))
            con.commit()
            ids = [r[0] for r in con.execute("SELECT id FROM documents WHERE family='property' AND removed=0")]
        finally:
            con.close()
        for i in ids:
            try:
                update_document(i, {})
                moved += 1
            except (OSError, ValueError) as e:
                print("V2 move: document", i, repr(e), flush=True)
        old = os.path.join(library(s), {"pt": "Imóveis", "en": "Properties", "es": "Inmuebles", "fr": "Biens"}.get(flang(s), "Imóveis"))
        if os.path.isdir(old):
            cleanup_tree(old)
        s = get_settings()
        s["layout_v"] = 2
        save_settings(s)
    return {"moved": moved}


# ---------------------------------------------------------------- export

SUMMARY_HEAD = {
    "en": ["Date", "Type", "Document", "Supplier / client", "Tax number", "Document number", "Total", "Currency", "VAT", "Category", "Paid", "File", "SHA-256"],
    "pt": ["Data", "Tipo", "Documento", "Fornecedor / cliente", "NIF", "Número do documento", "Total", "Moeda", "IVA", "Categoria", "Pago", "Ficheiro", "SHA-256"],
    "es": ["Fecha", "Tipo", "Documento", "Proveedor / cliente", "NIF", "Número de documento", "Total", "Moneda", "IVA", "Categoría", "Pagado", "Archivo", "SHA-256"],
    "fr": ["Date", "Type", "Document", "Fournisseur / client", "N° fiscal", "N° de document", "Total", "Devise", "TVA", "Catégorie", "Payé", "Fichier", "SHA-256"],
}
DOC_TYPE_NAMES = {
    "en": {"invoice": "Invoice", "invoice_receipt": "Invoice-receipt", "simplified": "Simplified invoice", "receipt": "Receipt",
           "credit_note": "Credit note", "debit_note": "Debit note", "sale_slip": "Sales slip", "state_payment": "Payment to the State",
           "bank_transfer": "Bank transfer", "direct_debit": "Direct debit", "bank_statement": "Bank statement",
           "proforma": "Quote / pro forma", "contract": "Contract", "other": "Other document"},
    "pt": {"invoice": "Fatura", "invoice_receipt": "Fatura-recibo", "simplified": "Fatura simplificada", "receipt": "Recibo",
           "credit_note": "Nota de crédito", "debit_note": "Nota de débito", "sale_slip": "Talão de venda", "state_payment": "Pagamento ao Estado",
           "bank_transfer": "Transferência bancária", "direct_debit": "Débito direto", "bank_statement": "Extrato bancário",
           "proforma": "Orçamento / pró-forma", "contract": "Contrato", "other": "Outro documento"},
    "es": {"invoice": "Factura", "invoice_receipt": "Factura-recibo", "simplified": "Factura simplificada", "receipt": "Recibo",
           "credit_note": "Nota de crédito", "debit_note": "Nota de débito", "sale_slip": "Tique de venta", "state_payment": "Pago a Hacienda / Estado",
           "bank_transfer": "Transferencia bancaria", "direct_debit": "Domiciliación", "bank_statement": "Extracto bancario",
           "proforma": "Presupuesto / proforma", "contract": "Contrato", "other": "Otro documento"},
    "fr": {"invoice": "Facture", "invoice_receipt": "Facture-reçu", "simplified": "Facture simplifiée", "receipt": "Reçu",
           "credit_note": "Note de crédit", "debit_note": "Note de débit", "sale_slip": "Ticket de caisse", "state_payment": "Paiement à l'État",
           "bank_transfer": "Virement bancaire", "direct_debit": "Prélèvement", "bank_statement": "Relevé bancaire",
           "proforma": "Devis / pro forma", "contract": "Contrat", "other": "Autre document"},
}


def signed_total(d):
    """Totals as numbers; a credit note is money coming back, so it counts negative."""
    v = parse_amount(d.get("total") or "")
    if v is None:
        return None
    x = float(v)
    return -abs(x) if doc_type_of(d.get("doc_type")) == "credit_note" else x


def doc_type_name(t, lang):
    return DOC_TYPE_NAMES.get(lang, DOC_TYPE_NAMES["en"]).get(doc_type_of(t), "")


YES = {"en": ("Yes", "No"), "pt": ("Sim", "Não"), "es": ("Sí", "No"), "fr": ("Oui", "Non")}


def period_docs(company_id, date_from, date_to, kind="", unsent_only=False):
    s = get_settings()
    con = db(s)
    try:
        sql = "SELECT * FROM documents WHERE removed=0 AND family='invoice' AND company_id=? AND doc_date>=? AND doc_date<=?"
        args = [int(company_id), date_from, date_to]
        if unsent_only:
            sql += " AND (sent_at IS NULL OR sent_at='')"
        if kind in ("expense", "income"):
            sql += " AND kind=?"
            args.append(kind)
        sql += " ORDER BY doc_date, id"
        return rows(con.execute(sql, args))
    finally:
        con.close()


def build_summary_xlsx(docs, lang, s):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = {"pt": "Faturas", "fr": "Factures"}.get(lang, "Invoices")
    head = SUMMARY_HEAD.get(lang, SUMMARY_HEAD["en"])
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF", name="Calibri")
        c.fill = PatternFill("solid", fgColor="000000")
        c.alignment = Alignment(vertical="center")
    yes, no = YES.get(lang, YES["en"])
    for d in docs:
        total = signed_total(d)
        vat = float(d["vat"]) if d["vat"] and re.fullmatch(r"-?\d+(\.\d+)?", d["vat"]) else (d["vat"] or None)
        ws.append([date.fromisoformat(d["doc_date"]), kind_label(dict(s, ui_lang=lang), d["kind"]), doc_type_name(d.get("doc_type"), lang), d["party_name"], d["party_tax"], d["number"],
                   total, d["currency"], vat, d["category"], yes if d["paid"] else no, export_arcname(d, s, lang), d["sha256"]])
    for row in ws.iter_rows(min_row=2):
        row[0].number_format = "yyyy-mm-dd"
        row[6].number_format = "#,##0.00"
        if isinstance(row[8].value, float):
            row[8].number_format = "#,##0.00"
    widths = [12, 11, 20, 34, 18, 22, 12, 9, 10, 18, 7, 60, 20]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"
    bio = io.BytesIO()
    brand_xlsx(wb)
    wb.save(bio)
    return bio.getvalue()


def build_summary_csv(docs, lang, s):
    bio = io.StringIO()
    w = csv.writer(bio, delimiter=";")
    w.writerow(SUMMARY_HEAD.get(lang, SUMMARY_HEAD["en"]))
    yes, no = YES.get(lang, YES["en"])
    for d in docs:
        w.writerow([d["doc_date"], kind_label(dict(s, ui_lang=lang), d["kind"]), doc_type_name(d.get("doc_type"), lang), d["party_name"], d["party_tax"], d["number"],
                    ("" if signed_total(d) is None else (f"{signed_total(d):.2f}".replace(".", ",") if lang in ("pt", "es", "fr") else f"{signed_total(d):.2f}")), d["currency"],
                    (d["vat"] or "").replace(".", ",") if lang in ("pt", "es", "fr") else d["vat"], d["category"],
                    yes if d["paid"] else no, export_arcname(d, s, lang), d["sha256"]])
    return ("﻿" + bio.getvalue()).encode("utf-8")


def export_arcname(d, s, lang):
    w = folder_words(s)
    return "/".join([d["doc_date"][:4], month_folder(w, d["doc_date"], s), w[d["kind"]],
                     os.path.basename(d.get("rel_path") or d.get("rel_path2") or "")])


def export_zip(company_id, date_from, date_to, kind="", lang="en", label="", unsent_only=False, clear_after=False):
    s = get_settings()
    docs = period_docs(company_id, date_from, date_to, kind, unsent_only)
    if not docs:
        raise ValueError("err_nothing_to_export")
    con = db(s)
    try:
        company = dict(con.execute("SELECT * FROM companies WHERE id=?", (company_id,)).fetchone())
    finally:
        con.close()
    if label:
        pass
    elif date_from[:7] == date_to[:7]:
        label = date_from[:7]
    elif date_from[:4] == date_to[:4] and date_from[5:] == "01-01" and date_to[5:] == "12-31":
        label = date_from[:4]
    else:
        label = {"pt": f"{date_from} a {date_to}", "es": f"{date_from} a {date_to}", "fr": f"{date_from} au {date_to}"}.get(lang, f"{date_from} to {date_to}")
    kind_part = "" if kind not in ("expense", "income") else " " + kind_label(dict(s, ui_lang=lang), kind)
    base = clean_part(f"{company['short']} {label}{kind_part}", " ")
    out_dir = export_dir(s)
    os.makedirs(out_dir, exist_ok=True)
    out = unique_path(out_dir, base, ".zip")
    missing = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d in docs:
            p = doc_abs(s, d)
            if os.path.exists(p):
                z.write(p, export_arcname(d, s, lang))
            else:
                missing.append(d["rel_path"] or d.get("rel_path2") or "")
        sname = {"pt": "Resumo", "es": "Resumen", "fr": "Resume"}.get(lang, "Summary")
        z.writestr(f"{sname}.xlsx", build_summary_xlsx(docs, lang, s))
        z.writestr(f"{sname}.csv", build_summary_csv(docs, lang, s))
    cleared = mark_sent(s, docs, out) if clear_after and not missing else 0
    con = db(s)
    try:
        log(con, None, "exported", {"zip": out, "company": company["short"], "from": date_from, "to": date_to, "count": len(docs),
                                    "missing": missing, "cleared": cleared})
        con.commit()
    finally:
        con.close()
    return {"path": out, "count": len(docs), "missing": missing, "company": company, "cleared": cleared}


def mark_sent(s, docs, zip_path):
    """After a zip for the accountant: each invoice is marked as sent and its accounting copy is cleared, so the
    accounting folder only ever holds what still has to be sent. The supplier/client copy is checked first and stays;
    a copy of the zip is kept in _archive/Sent as the record of what was sent."""
    sent_dir = os.path.join(library(s), "_archive", "Sent")
    os.makedirs(sent_dir, exist_ok=True)
    keep = unique_path(sent_dir, os.path.splitext(os.path.basename(zip_path))[0], ".zip")
    shutil.copy2(zip_path, keep)
    cleared = 0
    with lock:
        con = db(s)
        try:
            for d in docs:
                d = dict(con.execute("SELECT * FROM documents WHERE id=?", (d["id"],)).fetchone())
                p1, p2 = doc_abs(s, d, 0), doc_abs(s, d, 2)
                if not (p2 and os.path.exists(p2) and sha256_file(p2) == d["sha256"]):
                    continue                                # never clear the only good copy
                if p1 and os.path.exists(p1):
                    make_writable(p1)
                    os.remove(p1)
                    cleanup_empty(os.path.dirname(p1), library(s))
                con.execute("UPDATE documents SET rel_path='', sent_at=?, updated_at=? WHERE id=?", (now(), now(), d["id"]))
                log(con, d["id"], "sent", {"zip": _rel(s, keep), "cleared": d.get("rel_path") or ""})
                cleared += 1
            con.commit()
        finally:
            con.close()
    return cleared


# ---------------------------------------------------------------- verification and backup

def verify_all():
    s = get_settings()
    con = db(s)
    bad, missing, ok = [], [], 0
    try:
        for d in rows(con.execute("SELECT * FROM documents WHERE removed=0")):
            for which, key in ((0, "rel_path"), (2, "rel_path2")):
                if not d.get(key):
                    continue
                p = doc_abs(s, d, which)
                if not os.path.exists(p):
                    missing.append(d[key])
                elif sha256_file(p) != d["sha256"]:
                    bad.append(d[key])
                else:
                    ok += 1
        log(con, None, "verified", {"ok": ok, "changed": bad, "missing": missing})
        con.commit()
    finally:
        con.close()
    return {"ok": ok, "changed": bad, "missing": missing}


def backup_now():
    s = get_settings()
    target = s.get("backup_dir", "").strip()
    if not target:
        raise ValueError("err_no_backup_dir")
    target = os.path.abspath(os.path.expanduser(target))
    lib = library(s)
    if os.path.normcase(target).startswith(os.path.normcase(lib + os.sep)) or os.path.normcase(target) == os.path.normcase(lib):
        raise ValueError("err_backup_inside")
    os.makedirs(target, exist_ok=True)
    copied = 0
    with lock:
        for root, dirs, files in os.walk(lib):
            rel_root = os.path.relpath(root, lib)
            if rel_root.split(os.sep)[0] in ("_Inbox",):
                continue
            for fn in files:
                if fn.startswith("archive.db") or fn.endswith(".tmp"):
                    continue
                src = os.path.join(root, fn)
                dst = os.path.join(target, rel_root, fn)
                try:
                    st = os.stat(src)
                    if os.path.exists(dst):
                        dt = os.stat(dst)
                        if dt.st_size == st.st_size and int(dt.st_mtime) >= int(st.st_mtime):
                            continue
                        make_writable(dst)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    copied += 1
                except OSError:
                    pass
        os.makedirs(os.path.join(target, "_archive"), exist_ok=True)
        src_con = db(s)
        dst_con = sqlite3.connect(os.path.join(target, "_archive", "archive.db"))
        try:
            src_con.backup(dst_con)
        finally:
            dst_con.close()
            src_con.close()
    s["last_backup"] = now()
    save_settings(s)
    return {"copied": copied, "target": target, "when": s["last_backup"]}


def backup_age_days(s=None):
    s = s or get_settings()
    if not s.get("last_backup"):
        return None
    try:
        return (datetime.now() - datetime.fromisoformat(s["last_backup"])).days
    except ValueError:
        return None


def index_bodies(limit=None):
    """Reads once the words of documents filed before V2.2, so the search finds them too. Runs quietly in the background."""
    import arc_readers as readers
    s = get_settings()
    if not library(s):
        return 0
    con = db(s)
    try:
        todo = rows(con.execute("SELECT id, rel_path FROM documents WHERE body IS NULL AND removed=0 ORDER BY id DESC"))
    finally:
        con.close()
    n = 0
    for d in todo[:limit] if limit else todo:
        path = doc_abs(s, d)
        txt = readers.pdf_text(path) if path and os.path.exists(path) else ""
        with lock:
            con = db(s)
            try:
                con.execute("UPDATE documents SET body=? WHERE id=?", (txt, d["id"]))
                con.commit()
            finally:
                con.close()
        n += 1
    return n


def zip_documents(ids, dest):
    """A zip with the chosen documents, in folders by process (REF - address / file)."""
    s = get_settings()
    con = db(s)
    try:
        qs = ",".join("?" * len(ids))
        docs = rows(con.execute(f"SELECT d.*, p.ref AS prop_ref, p.address AS prop_address FROM documents d LEFT JOIN properties p ON p.id=d.property_id "
                                f"WHERE d.removed=0 AND d.id IN ({qs})", [int(i) for i in ids]))
    finally:
        con.close()
    if not docs:
        raise ValueError("err_nothing_to_export")
    used = set()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for d in docs:
            src = doc_abs(s, d)
            if not src or not os.path.exists(src):
                continue
            folder = clean_part(" - ".join(x for x in (d.get("prop_ref"), d.get("prop_address")) if x) or "Documentos", s["replace_char"])
            name = os.path.join(folder, os.path.basename(src))
            base, ext = os.path.splitext(name)
            k = 2
            while name in used:
                name = f"{base} ({k}){ext}"
                k += 1
            used.add(name)
            z.write(src, name)
    return {"path": dest, "count": len(used)}



# ---------------------------------------------------------------- expenses of a process (internal control)
# The costs of a property. VAT is part of the cost: a company that sells used homes (VAT exempt) usually cannot deduct it.
# The cost categories of a production. Expense invoices are sorted into them by the supplier's name and the
# category typed; the budget of a project is set per category.
EXP_CATS = ["crew", "talent", "gear", "locations", "travel", "food", "post", "music", "insurance", "production", "other"]
EXP_WORDS = [("crew", r"operador|camera operator|\bdop\b|director of photography|realizador|assistente de|gaffer|eletricista|som directo|sound recordist|maquilh|make ?up|cabeleireir|produtor|freelanc|\bcrew\b|equipa"),
             ("talent", r"\bator\b|\batriz\b|\bactor\b|actress|modelo|\bmodel\b|figurant|locutor|voice ?over|voz off|talent"),
             ("gear", r"aluguer de material|rental|camera rental|lentes|lens|iluminac|lighting|grip|drone|\bgear\b|equipamento|b&h|thomann|fnac|worten"),
             ("locations", r"\blocal\b|location|estudio|studio hire|licenca de filmagem|filming permit|camara municipal|autorizac"),
             ("travel", r"combustivel|gasoleo|gasolina|galp|\bbp\b|repsol|cepsa|prio|portagem|via verde|brisa|\bcp\b|comboio|tap air|ryanair|easyjet|hotel|booking|airbnb|uber|bolt|taxi|parque|parking|rent a car|europcar|hertz|sixt"),
             ("food", r"restaurante|catering|refeic|almoco|jantar|cafe|pastelaria|padaria|continente|pingo doce|lidl|aldi|mercadona"),
             ("post", r"montagem|edicao|editor|color|grading|vfx|motion|legendag|subtitl|mistura|mixing|frame\.io|adobe|blackmagic|davinci"),
             ("music", r"musica|music|artlist|epidemic|musicbed|licenca de musica|spa\b|gda\b"),
             ("insurance", r"seguro|fidelidade|tranquilidade|allianz|ageas|generali|zurich|liberty|insurance"),
             ("production", r"impress|papelaria|adereco|guarda-roupa|wardrobe|props|cenografia|material de escritorio")]


def guess_exp_cat(f):
    txt = plain(" ".join(str(f.get(k) or "") for k in ("party_short", "party_name", "note", "category")))
    for k, pat in EXP_WORDS:
        if re.search(pat, txt):
            return k
    return "other"


def add_expense(con, e, s=None):
    d0 = e.get("exp_date") or date.today().isoformat()
    paid = d0 if e.get("paid", True) not in (False, 0, "0", "") else ""
    cur = con.execute("INSERT INTO expenses(property_id, exp_date, category, supplier, supplier_tax, amount, note, doc_id, created, user, due, paid_at) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                      (int(e["property_id"]), d0, e.get("category") if e.get("category") in EXP_CATS else "other",
                       str(e.get("supplier") or "").strip(), str(e.get("supplier_tax") or "").strip(), money_str(e.get("amount")),
                       str(e.get("note") or "").strip(), e.get("doc_id"), now(), current_user(s or get_settings()), str(e.get("due") or ""), paid))
    plog(con, int(e["property_id"]), "expense", {"supplier": e.get("supplier"), "amount": e.get("amount")})
    return cur.lastrowid


def money_str(v):
    """'1.234,50', '1234.5' or 1234.5 -> '1234.50'."""
    t = re.sub(r"[\s\u00a0\u202f\u2009']", "", str(v if v is not None else "").replace("\u20ac", ""))
    if not t:
        return ""
    if "," in t and "." in t:                 # 1.234,50 or 1,234.50: the last mark is the decimal one
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".") if re.fullmatch(r"-?\d+,\d{1,2}", t) else t.replace(",", "")
    try:
        return "%.2f" % float(t)
    except ValueError:
        return ""


def list_expenses(con, pid):
    return rows(con.execute("SELECT e.*, d.rel_path FROM expenses e LEFT JOIN documents d ON d.id=e.doc_id "
                            "WHERE e.property_id=? AND e.removed=0 ORDER BY e.exp_date DESC, e.id DESC", (pid,)))


def save_expense(e):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            if not con.execute("SELECT 1 FROM properties WHERE id=?", (int(e.get("property_id") or 0),)).fetchone():
                raise ValueError("err_prop_missing")
            if e.get("exp_date"):
                date.fromisoformat(e["exp_date"])
            if not money_str(e.get("amount")):
                raise ValueError("err_amount")
            if e.get("id"):
                con.execute("UPDATE expenses SET exp_date=?, category=?, supplier=?, supplier_tax=?, amount=?, note=? WHERE id=?",
                            (e.get("exp_date") or date.today().isoformat(), e.get("category") if e.get("category") in EXP_CATS else "other",
                             str(e.get("supplier") or "").strip(), str(e.get("supplier_tax") or "").strip(), money_str(e.get("amount")),
                             str(e.get("note") or "").strip(), int(e["id"])))
                eid = int(e["id"])
                if "due" in e:
                    con.execute("UPDATE expenses SET due=? WHERE id=?", (str(e.get("due") or ""), eid))
                if "paid" in e:
                    set_paid("expense", eid, bool(e["paid"]), con=con)
            else:
                eid = add_expense(con, e, s)
            con.commit()
            return {"id": eid}
        except ValueError as x:
            if str(x).startswith("Invalid isoformat"):
                raise ValueError("err_date")
            raise
        finally:
            con.close()


def delete_expense(eid):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            r = con.execute("SELECT property_id FROM expenses WHERE id=?", (eid,)).fetchone()
            con.execute("UPDATE expenses SET removed=1 WHERE id=?", (eid,))
            if r:
                plog(con, r[0], "expense_removed", {"id": eid})
            con.commit()
        finally:
            con.close()


def expenses_xlsx(pid, lang="pt"):
    """The expenses of a process in Excel: date, what, supplier, tax number, amount, receipt file."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    s = get_settings()
    con = db(s)
    try:
        p = get_property(con, pid)
        ex = list_expenses(con, pid)
    finally:
        con.close()
    head = {"pt": ["Data", "Tipo", "Fornecedor", "NIF", "Valor (EUR)", "Nota", "Recibo"],
            "en": ["Date", "Kind", "Supplier", "Tax number", "Amount (EUR)", "Note", "Receipt"],
            "fr": ["Date", "Type", "Fournisseur", "N. fiscal", "Montant (EUR)", "Note", "Reçu"],
            "es": ["Fecha", "Tipo", "Proveedor", "NIF", "Importe (EUR)", "Nota", "Recibo"]}.get(lang) or ["Date", "Kind", "Supplier", "Tax", "Amount", "Note", "Receipt"]
    cats = EXP_CAT_NAMES.get(lang) or EXP_CAT_NAMES["en"]
    wb = Workbook()
    ws = wb.active
    ws.title = (p["ref"] or "Despesas")[:30]
    ws.append([f"{p['ref']} - {p.get('address') or ''}"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(head)
    for c in ws[3]:
        c.font = Font(bold=True)
    total = 0.0
    for e in ex:
        v = float(e["amount"] or 0)
        total += v
        ws.append([e["exp_date"], cats.get(e["category"], e["category"]), e["supplier"], e["supplier_tax"], v, e["note"], (e.get("rel_path") or "").split("/")[-1]])
        ws.cell(ws.max_row, 5).number_format = "#,##0.00"
    ws.append([])
    ws.append(["", "", "", "Total", total])
    ws.cell(ws.max_row, 4).font = Font(bold=True)
    ws.cell(ws.max_row, 5).font = Font(bold=True)
    ws.cell(ws.max_row, 5).number_format = "#,##0.00"
    for col, w in zip("ABCDEFG", (12, 20, 32, 14, 14, 30, 40)):
        ws.column_dimensions[col].width = w
    bio = io.BytesIO()
    brand_xlsx(wb)
    wb.save(bio)
    return bio.getvalue(), p


EXP_CAT_NAMES = {
    "pt": {"crew": "Equipa técnica", "talent": "Talento e elenco", "gear": "Material e aluguer de equipamento", "locations": "Locais e licenças",
           "travel": "Deslocações e alojamento", "food": "Alimentação e catering", "post": "Pós-produção", "music": "Música e licenças",
           "insurance": "Seguros", "production": "Produção (adereços, guarda-roupa, impressões)", "other": "Outro"},
    "en": {"crew": "Crew", "talent": "Talent and cast", "gear": "Gear and rentals", "locations": "Locations and permits",
           "travel": "Travel and accommodation", "food": "Food and catering", "post": "Post-production", "music": "Music and licences",
           "insurance": "Insurance", "production": "Production (props, wardrobe, prints)", "other": "Other"},
}
EXP_CAT_NAMES["es"] = EXP_CAT_NAMES["fr"] = EXP_CAT_NAMES["en"]


# ---------------------------------------------------------------- link to Invoice Archive
def ia_inbox(s=None):
    """Invoice Archive's inbox folder: the one set here, or the one Invoice Archive uses on this computer."""
    s = s or get_settings()
    if s.get("ia_inbox"):
        return os.path.abspath(os.path.expanduser(s["ia_inbox"]))
    homes = []
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        homes.append(os.path.join(base, "Programs", "InvoiceArchive"))
    elif sys.platform == "darwin":
        homes.append(os.path.expanduser("~/Library/Application Support/InvoiceArchive"))
    for h in homes:
        f = os.path.join(h, "data", "settings.json")
        if os.path.isfile(f):
            try:
                with open(f, encoding="utf-8") as fh:
                    st = json.load(fh)
                if st.get("inbox"):
                    return os.path.abspath(os.path.expanduser(st["inbox"]))
                lib = st.get("library") or os.path.join(documents_dir(), "Invoice Archive")
                return os.path.join(os.path.abspath(os.path.expanduser(lib)), "_Inbox")
            except (OSError, ValueError):
                pass
    lib = os.path.join(documents_dir(), "Invoice Archive")
    return os.path.join(lib, "_Inbox") if os.path.isdir(lib) else ""


def send_to_ia(ids):
    """Copies the receipts of these expenses into Invoice Archive's inbox (named REF_supplier_file)."""
    s = get_settings()
    dest = ia_inbox(s)
    if not dest:
        raise ValueError("err_ia_missing")
    os.makedirs(dest, exist_ok=True)
    sent = 0
    with lock:
        con = db(s)
        try:
            for eid in ids:
                e = con.execute("SELECT e.*, d.rel_path, d.rel_path2, p.ref FROM expenses e LEFT JOIN documents d ON d.id=e.doc_id "
                                "LEFT JOIN properties p ON p.id=e.property_id WHERE e.id=?", (int(eid),)).fetchone()
                if not e or not e["rel_path"]:
                    continue
                src = doc_abs(s, dict(e))
                if not os.path.exists(src):
                    continue
                base, ext = os.path.splitext(os.path.basename(src))
                target = unique_path(dest, clean_part(base if (e["ref"] or "") in base else f"{e['ref']}_{base}", s["replace_char"]), ext)
                shutil.copyfile(src, target)
                make_writable(target)
                con.execute("UPDATE expenses SET sent_ia=? WHERE id=?", (now(), int(eid)))
                plog(con, e["property_id"], "expense_sent_ia", {"id": eid, "to": target})
                sent += 1
            con.commit()
        finally:
            con.close()
    return {"sent": sent, "folder": dest}


def send_docs_to_ia(ids):
    """Copies documents of a process (the commission invoice) into Invoice Archive's inbox, where it is filed as income:
    the issuer on its QR code is the agency itself."""
    s = get_settings()
    dest = ia_inbox(s)
    if not dest:
        raise ValueError("err_ia_missing")
    os.makedirs(dest, exist_ok=True)
    sent = 0
    with lock:
        con = db(s)
        try:
            for i in ids:
                d = con.execute("SELECT d.*, p.ref FROM documents d LEFT JOIN properties p ON p.id=d.property_id WHERE d.id=? AND d.removed=0",
                                (int(i),)).fetchone()
                if not d:
                    continue
                src = doc_abs(s, dict(d))
                if not os.path.exists(src):
                    continue
                base, ext = os.path.splitext(os.path.basename(src))
                target = unique_path(dest, clean_part(base if (d["ref"] or "") in base else f"{d['ref'] or ''}_{base}".strip("_"), s["replace_char"]), ext)
                shutil.copyfile(src, target)
                make_writable(target)
                con.execute("UPDATE documents SET sent_ia=? WHERE id=?", (now(), int(i)))
                plog(con, d["property_id"], "doc_sent_ia", {"id": int(i), "to": target})
                sent += 1
            con.commit()
        finally:
            con.close()
    return {"sent": sent, "folder": dest}



LAST_MOVE = {"stage": ""}


def complete_stages(con, p, s=None):
    """When every document the current stage asks for is there (or not applicable) and every task of it is done,
    the process moves on to the next stage, as many times as that holds. Fecho is the end: closing stays a choice."""
    if not p or p.get("archived_year") or p.get("state", "open") != "open":
        return ""
    s = s or get_settings()
    st = stages_of(p)
    moved = ""
    for _ in range(len(st)):
        cur = st.index(p["stage"]) if p["stage"] in st else 0
        if cur >= len(st) - 1:
            break
        docs = property_docs(con, p["id"])
        cl = [c for c in checklist(s, p, docs, None, property_invoices(con, p["id"])) if c["stage"] == p["stage"]]
        if any(c["state"] not in ("ok", "soon", "na") for c in cl):
            break
        open_tasks = con.execute("SELECT COUNT(*) FROM tasks WHERE property_id=? AND stage=? AND (done_at IS NULL OR done_at='')",
                                 (p["id"], p["stage"])).fetchone()[0]
        if open_tasks:
            break
        nxt = st[cur + 1]
        con.execute("UPDATE properties SET stage=?, updated=? WHERE id=?", (nxt, now(), p["id"]))
        plog(con, p["id"], "stage", {"from": p["stage"], "to": nxt, "auto": "complete"})
        p["stage"] = nxt
        moved = nxt
    return moved



def learn_numbers(con, p, f):
    """A filed caderneta or certidão tells the process its article and registry numbers when it did not have them,
    so the next documents of the same property are recognised by themselves."""
    for k, types in (("artigo", ("caderneta", "certidao_permanente", "cpcv", "escritura")), ("descricao", ("certidao_permanente", "cpcv", "escritura"))):
        v = str(f.get(k) or "").strip()
        if v and not (p.get(k) or "").strip() and f.get("doc_type") in types:
            con.execute(f"UPDATE properties SET {k}=?, updated=? WHERE id=?", (v, now(), p["id"]))
            plog(con, p["id"], "learned", {k: v})
            p[k] = v



# ---------------------------------------------------------------- kinds of document added by the user
def register_custom_types(s=None):
    """Adds the user's own kinds of document to the lists every part of the program uses (in place, so every
    reference sees them). Called at start and whenever the list changes."""
    s = s or get_settings()
    for lst in (PROP_TYPES,):
        lst[:] = [x for x in lst if not x[0].startswith("c_")]
    PROP_TYPE_KEYS[:] = [x for x in PROP_TYPE_KEYS if not x.startswith("c_")]
    CHECK_KEYS[:] = [x for x in CHECK_KEYS if not x.startswith("c_")]
    for names in PROP_TYPE_NAMES.values():
        for k in [k for k in names if k.startswith("c_")]:
            del names[k]
    other = next(i for i, x in enumerate(PROP_TYPES) if x[0] == "prop_other")
    for c in s.get("custom_types") or []:
        k, name, stage = c.get("key"), str(c.get("name") or "").strip(), c.get("stage") or ""
        if not (k and k.startswith("c_") and name):
            continue
        PROP_TYPES.insert(other, (k, stage if stage in ALL_STAGES else "", 0, ""))
        other += 1
        PROP_TYPE_KEYS.append(k)
        CHECK_KEYS.append(k)
        for names in PROP_TYPE_NAMES.values():
            names[k] = name
        PROP_HOME[k] = stage if stage in ALL_STAGES else ""
        PROP_VALIDITY[k] = 0
        PROP_SPECIAL[k] = ""


def add_custom_type(name, stage=""):
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:60]
    if not name:
        raise ValueError("err_type_name")
    s = get_settings()
    for k in PROP_TYPE_KEYS:                      # an existing kind with that name: use it
        if plain(prop_type_name(k, s.get("ui_lang") or "pt")) == plain(name):
            return k
    key = "c_" + (re.sub(r"[^a-z0-9]+", "_", plain(name)).strip("_")[:30] or "doc")
    keys = {c.get("key") for c in s.get("custom_types") or []}
    base, n = key, 2
    while key in keys:
        key, n = f"{base}_{n}", n + 1
    s["custom_types"] = (s.get("custom_types") or []) + [{"key": key, "name": name, "stage": stage if stage in ALL_STAGES else ""}]
    save_settings(s)
    register_custom_types(s)
    return key


def remove_custom_type(key):
    s = get_settings()
    con = db(s)
    try:
        used = con.execute("SELECT COUNT(*) FROM documents WHERE doc_type=? AND removed=0", (key,)).fetchone()[0]
    finally:
        con.close()
    if used:
        raise ValueError("err_type_used")
    s["custom_types"] = [c for c in s.get("custom_types") or [] if c.get("key") != key]
    save_settings(s)
    register_custom_types(s)



# ---------------------------------------------------------------- process references made by the program
def ref_prefix(s=None):
    s = s or get_settings()
    p = re.sub(r"[^A-Za-z0-9]", "", str(s.get("ref_prefix") or "")).upper()[:6]
    if p:
        return p
    name = plain((s.get("company") or {}).get("name") or "")
    con = db(s)
    try:
        if not name:
            r = con.execute("SELECT short, name FROM companies ORDER BY id LIMIT 1").fetchone()
            name = plain((r[0] or r[1]) if r else "")
    finally:
        con.close()
    # the initials of the name: Martins & Marabuto - Gest, Lda gives MMG (set MM in Settings)
    words = [w for w in re.split(r"[^a-z0-9]+", name) if w and w not in ("lda", "unipessoal", "sa", "de", "da", "do", "e")]
    if len(words) >= 2:
        return "".join(w[0] for w in words[:4]).upper()
    return (words[0][:3].upper() if words else "REF")


def next_ref(s=None, business="flip"):
    """The next process reference of a kind of process: MM-REVENDA-2026-001, MM-REVENDA-2026-002... Each kind has its own
    counter and the number starts again every year. A number already used, even typed by hand, is never given again."""
    s = s or get_settings()
    pre, year = ref_prefix(s), date.today().year
    code = next((b["code"] for b in businesses(s) if b["key"] == business), "") or BIZ_CODES["flip"]
    con = db(s)
    try:
        refs = [r[0] for r in con.execute("SELECT ref FROM properties")]
    finally:
        con.close()
    n = 0
    for r in refs:
        m = re.fullmatch(re.escape(pre) + r"-" + re.escape(code) + r"-" + str(year) + r"-(\d+)", str(r or "").strip(), re.I)
        if m:
            n = max(n, int(m.group(1)))
    return f"{pre}-{code}-{year}-{n + 1:03d}"


def next_refs(s=None):
    s = s or get_settings()
    return {b["key"]: next_ref(s, b["key"]) for b in businesses(s)}



# ---------------------------------------------------------------- photos and videos (V3.2)
MEDIA_JOB = {"id": 0, "running": False}


def media_kind(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in VIDEO_EXT:
        return "videos"
    if ext in IMAGE_EXT or ext in RAW_EXT:
        return "photos"
    return ""


def new_media_batch(pid, author="", hired=False, note=""):
    with lock:
        con = db()
        try:
            bid = con.execute("INSERT INTO media_batches(property_id, author, hired, note, created) VALUES(?,?,?,?,?)",
                              (int(pid), str(author or "").strip()[:80], 1 if hired else 0, str(note or "").strip()[:300], now())).lastrowid
            con.commit()
            return bid
        finally:
            con.close()


def import_media(pid, src, batch_id=None, keep_source=True, progress=None):
    """One photo or video into the process: copied (never moved from the user's own folder) in one pass that also takes
    its fingerprint, then locked. Photos go to Fotografias, videos to Vídeos. Returns {id} or {duplicate: id}."""
    s = fix_folder_lang(get_settings())
    kind = media_kind(src)
    if not kind:
        raise ValueError("err_media_type")
    con = db(s)
    try:
        p = get_property(con, int(pid))
    finally:
        con.close()
    if not p:
        raise ValueError("err_prop_missing")
    folder = property_folder(s, p, doc_type=kind)
    os.makedirs(folder, exist_ok=True)
    ext = os.path.splitext(src)[1].lower()
    ext = ".jpg" if ext == ".jpeg" else ext
    part = unique_path(folder, "._copying_" + str(int(time.time() * 1000)), ".part")
    h = hashlib.sha256()
    try:
        with open(src, "rb") as fi, open(part, "wb") as fo:
            while True:
                chunk = fi.read(8 << 20)
                if not chunk:
                    break
                h.update(chunk)
                fo.write(chunk)
                if progress:
                    progress(len(chunk))
        digest = h.hexdigest()
        with lock:
            con = db(s)
            try:
                dup = con.execute("SELECT id FROM documents WHERE removed=0 AND sha256=?", (digest,)).fetchone()
                if dup:
                    os.remove(part)
                    return {"duplicate": dup[0]}
                dest = unique_path(folder, photo_base(folder, p["ref"], s["replace_char"]), ext)
                os.replace(part, dest)
                if os.path.getsize(dest) != os.path.getsize(src):
                    os.remove(dest)
                    raise ValueError("err_copy_check")
                make_readonly(dest)
                rel = _rel(s, dest)
                try:
                    taken = datetime.fromtimestamp(os.path.getmtime(src)).date().isoformat()
                except (OSError, ValueError):
                    taken = date.today().isoformat()
                cur = con.execute(
                    "INSERT INTO documents(company_id, kind, doc_date, number, party_tax, party_name, total, currency, vat, category, paid, note, "
                    "rel_path, sha256, original_name, source, atcud, filed_at, updated_at, rel_path2, doc_type, family, property_id, expires, stage, media_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (first_company_id(con), "doc", taken, "", "", "", "", "", "", "", 0, "", rel, digest, os.path.basename(src), "media",
                     "", now(), now(), "", kind, "property", p["id"], "", "", batch_id))
                doc_id = cur.lastrowid
                log(con, doc_id, "filed", {"file": rel, "sha256": digest, "from": os.path.basename(src), "property": p["id"], "ref": p["ref"],
                                           "user": current_user(s)})
                tick_tasks(con, p["id"], kind)
                con.commit()
            finally:
                con.close()
    except BaseException:
        if os.path.exists(part):
            try:
                os.remove(part)
            except OSError:
                pass
        raise
    if not keep_source:
        try:
            os.remove(src)
        except OSError:
            pass
    return {"id": doc_id}


def run_media_job(pid, paths, batch_id, keep_source=True):
    """Copies a batch in the background; the screen follows it through MEDIA_JOB."""
    sizes = []
    for x in paths:
        try:
            sizes.append(os.path.getsize(x))
        except OSError:
            sizes.append(0)
    job = {"id": MEDIA_JOB.get("id", 0) + 1, "running": True, "pid": pid, "total": sum(sizes), "done": 0, "files": len(paths),
           "done_files": 0, "current": "", "dups": 0, "errors": [], "ids": []}
    MEDIA_JOB.clear()
    MEDIA_JOB.update(job)

    def step(n):
        MEDIA_JOB["done"] += n

    def work():
        for x in paths:
            MEDIA_JOB["current"] = os.path.basename(x)
            try:
                r = import_media(pid, x, batch_id, keep_source=keep_source, progress=step)
                if r.get("duplicate"):
                    MEDIA_JOB["dups"] += 1
                else:
                    MEDIA_JOB["ids"].append(r["id"])
            except Exception as e:
                print("media import:", x, repr(e), flush=True)
                MEDIA_JOB["errors"].append(os.path.basename(x) + ": " + (str(e) if isinstance(e, ValueError) else repr(e)))
            MEDIA_JOB["done_files"] += 1
        MEDIA_JOB["current"] = ""
        MEDIA_JOB["running"] = False
        with lock:
            con = db()
            try:
                p = get_property(con, pid)
                if p:
                    complete_stages(con, p)
                con.commit()
            finally:
                con.close()
    threading.Thread(target=work, daemon=True).start()
    return dict(MEDIA_JOB)



# ---------------------------------------------------------------- invoices, reports (V4)
def _num(v):
    x = parse_amount(v or "")
    return float(x) if x is not None else None


def list_invoices(date_from="", date_to="", kind="", pid=None, q="", company_id=None):
    """The invoices: expenses and invoices issued, with their process when they have one."""
    s = get_settings()
    con = db(s)
    try:
        sql = ("SELECT d.*, p.ref AS ref, p.address AS address FROM documents d LEFT JOIN properties p ON p.id=d.property_id "
               "WHERE d.removed=0 AND d.family IN ('invoice','payment')")
        args = []
        if company_id:
            sql += " AND d.company_id=?"
            args.append(int(company_id))
        if date_from:
            sql += " AND d.doc_date>=?"
            args.append(date_from)
        if date_to:
            sql += " AND d.doc_date<=?"
            args.append(date_to)
        if kind in ("expense", "income"):
            sql += " AND d.kind=?"
            args.append(kind)
        if pid == "none":
            sql += " AND (d.property_id IS NULL OR d.property_id=0)"
        elif pid:
            sql += " AND d.property_id=?"
            args.append(int(pid))
        sql += " ORDER BY d.doc_date DESC, d.id DESC"
        out = rows(con.execute(sql, args))
        proofs = {}
        for r in con.execute("SELECT id, pays_id FROM documents WHERE removed=0 AND family='payment' AND pays_id>0"):
            proofs.setdefault(r[1], r[0])
        nums = {r[0]: r[1] for r in con.execute("SELECT id, number FROM documents WHERE id IN (SELECT pays_id FROM documents WHERE family='payment' AND pays_id>0)")}
    finally:
        con.close()
    for d in out:
        d["is_payment"] = d.get("family") == "payment"
        d["proof_id"] = proofs.get(d["id"])
        d["pays_number"] = nums.get(d.get("pays_id")) if d["is_payment"] else None
        d["amount"] = signed_total(d)
        v = _num(d.get("vat"))
        d["vat_amount"] = -abs(v) if v is not None and d["amount"] is not None and d["amount"] < 0 else v
    if q:
        out = [d for d in out if invoice_matches(d, q)]
    return out


def _amt(v):
    n = money_str(v)
    return float(n) if n else None


def _compact(v):
    return re.sub(r"[^0-9a-z]", "", plain(v or ""))


def invoice_matches(d, q):
    """The search of Faturas: every word must be found in the supplier or client, the tax number, the number, the
    category, the note, the process or the amount. A number is compared ignoring spaces and signs (FT 2025/123 finds
    FT2025-123), and an amount is found written either way (84,20 or 84.20)."""
    hay = plain(" ".join(str(d.get(k) or "") for k in ("party_name", "party_tax", "number", "category", "note", "ref", "address", "atcud", "doc_date")))
    hay_c = _compact(" ".join(str(d.get(k) or "") for k in ("number", "party_tax", "atcud")))
    amt = abs(d["amount"]) if d.get("amount") is not None else None
    for w in plain(q).split():
        if w in hay:
            continue
        if len(_compact(w)) >= 3 and _compact(w) in hay_c:
            continue
        if re.fullmatch(r"[0-9.,]+", w) and amt is not None:
            n = _amt(w)
            if n is not None and abs(n - amt) < 0.005:
                continue
        return False
    return True


# ---------------------------------------------------------------- invoices asked for by the accountant (V1.5)
def picked_ids(s=None):
    s = s or get_settings()
    return [int(x) for x in (s.get("inv_picked") or []) if str(x).isdigit()]


def picked_set(add=(), remove=(), clear=False):
    """The invoices ticked in Faturas, kept in the settings: they stay ticked through other searches, other tabs and a
    restart, until the zip is made or they are cleared."""
    s = get_settings()
    ids = [] if clear else picked_ids(s)
    for x in add or ():
        x = int(x)
        if x not in ids:
            ids.append(x)
    rem = {int(x) for x in (remove or ())}
    s["inv_picked"] = [x for x in ids if x not in rem]
    save_settings(s)
    return s["inv_picked"]


def picked_list():
    ids = picked_ids()
    if not ids:
        return []
    by = {d["id"]: d for d in list_invoices()}
    return [by[i] for i in ids if i in by]


def invoices_xlsx(docs, title):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    lang = get_settings().get("ui_lang") or "pt"
    head = (["Data", "Tipo", "Fornecedor ou cliente", "NIF", "Número", "Total (€)", "IVA (€)", "Categoria", "Processo", "Pago", "Ficheiro"] if lang == "pt" else
            ["Date", "Kind", "Supplier or client", "Tax number", "Number", "Total (€)", "VAT (€)", "Category", "Process", "Paid", "File"])
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="000000")
    for d in docs:
        try:
            dd = datetime.strptime((d.get("doc_date") or "")[:10], "%Y-%m-%d")
        except ValueError:
            dd = d.get("doc_date") or ""
        ws.append([dd, ("Despesa" if d.get("kind") == "expense" else "Receita") if lang == "pt" else d.get("kind"),
                   d.get("party_name") or "", d.get("party_tax") or "", d.get("number") or "",
                   abs(d["amount"]) if d.get("amount") is not None else None, abs(d["vat_amount"]) if d.get("vat_amount") is not None else None,
                   d.get("category") or "", d.get("ref") or "", ("Sim" if lang == "pt" else "Yes") if d.get("paid") else "",
                   d.get("_zipname") or d.get("rel_path") or ""])
    for col, w in zip("ABCDEFGHIJK", (12, 10, 34, 13, 20, 12, 10, 20, 26, 7, 50)):
        ws.column_dimensions[col].width = w
    for r in ws.iter_rows(min_row=2, min_col=6, max_col=7):
        for c in r:
            c.number_format = "#,##0.00"
    dfmt = {"MDY": "mm/dd/yyyy", "YMD": "yyyy-mm-dd"}.get(get_settings().get("date_format"), "dd/mm/yyyy")
    for (c,) in ws.iter_rows(min_row=2, min_col=1, max_col=1):
        c.number_format = dfmt
    ws.freeze_panes = "A2"
    return wb


def invoices_bulk(ids, changes):
    """The same change given to several filed invoices: kind, category, process, paid, supplier or client. Each invoice
    keeps its own number, date and amounts. Returns how many changed and the ones that could not change."""
    keep = {k: v for k, v in (changes or {}).items() if k in ("kind", "category", "property_id", "paid", "party_name", "party_tax")}
    if not keep:
        raise ValueError("err_nothing_changed")
    if keep.get("kind") not in (None, "expense", "income"):
        raise ValueError("err_value")
    done, failed = 0, []
    for i in [int(x) for x in ids or []]:
        try:
            update_document(i, dict(keep))
            done += 1
        except (ValueError, PermissionError) as e:
            failed.append({"id": i, "error": str(e) if isinstance(e, ValueError) else "err_file_locked"})
    return {"changed": done, "failed": failed}


def invoices_list_xlsx(ids, label=""):
    """An Excel list of the invoices shown or chosen, in the export folder."""
    s = get_settings()
    want = [int(x) for x in ids or []]
    by = {d["id"]: d for d in list_invoices()}
    docs = [by[i] for i in want if i in by]
    if not docs:
        raise ValueError("err_nothing_to_export")
    lang = s.get("ui_lang") or "pt"
    wb = invoices_xlsx(docs, "Faturas" if lang == "pt" else "Invoices")
    brand_xlsx(wb)
    base = clean_part(f"{'Lista de faturas' if lang == 'pt' else 'Invoice list'} {datetime.now().strftime('%Y-%m-%d %H%M')}{(' ' + label) if label else ''}", " ")
    path = unique_path(export_dir(s), base, ".xlsx")
    wb.save(path)
    return {"path": path, "count": len(docs)}


def invoices_zip(ids, label="", token=""):
    """One zip with the PDFs of the chosen invoices and an Excel list of them, in the export folder, in a subfolder for
    the accountant's requests. Returns its path, how many files went in and which invoices have no file."""
    import zipfile
    s = get_settings()
    want = [int(x) for x in ids or []]
    by = {d["id"]: d for d in list_invoices()}
    docs = [by[i] for i in want if i in by]
    if not docs:
        raise ValueError("err_nothing_to_export")
    lang = s.get("ui_lang") or "pt"
    folder = os.path.join(export_dir(s), "Pedidos do contabilista" if lang == "pt" else "Accountant requests")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H%M")
    base = clean_part(f"{'Faturas pedidas' if lang == 'pt' else 'Requested invoices'} {stamp}{(' ' + label) if label else ''}", " ")
    path = unique_path(folder, base, ".zip")
    missing, used = [], set()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d in sorted(docs, key=lambda x: (x.get("doc_date") or "", x["id"])):
            src = doc_abs(s, d)
            if not src or not os.path.exists(src):
                missing.append(d["id"])
                d["_zipname"] = "-"
                continue
            name = os.path.basename(src)
            stem, ext = os.path.splitext(name)
            k = 2
            while name.lower() in used:
                name = f"{stem} ({k}){ext}"
                k += 1
            used.add(name.lower())
            d["_zipname"] = name
            z.write(src, name)
        # one list only: with the accountant's list open, that list back with what was found (green) and what is still
        # missing (red), plus any invoice sent that was not on it; otherwise a plain list of the invoices sent
        reply = ""
        if token and token in REQ:
            ok = {d["id"] for d in docs if d.get("_zipname") not in (None, "-")}
            on_list = {it.get("doc_id") for it in REQ[token]["items"]}
            extra = [d for d in docs if d["id"] not in on_list and d["id"] in ok]
            data, rname = request_reply(token, ok, {d["id"]: d.get("_zipname") for d in docs}, extra)
            z.writestr(rname, data)
            reply = rname
        else:
            wb = invoices_xlsx(docs, "Faturas" if lang == "pt" else "Invoices")
            brand_xlsx(wb)
            bio = io.BytesIO()
            wb.save(bio)
            z.writestr(("Lista de faturas" if lang == "pt" else "List of invoices") + ".xlsx", bio.getvalue())
    return {"path": path, "files": len(docs) - len(missing), "missing": missing, "count": len(docs), "reply": reply}



def report(year, date_from=None, date_to=None):
    """Income, expenses and the result for a period, month by month, per process and per category, with the VAT on
    both sides (from the invoices' tax QR code or typed in). The VAT figure is an estimate to check with the accountant,
    not the tax return. Process expenses kept without an invoice (V3) are counted as expenses too."""
    y = int(year)
    a = date_from or f"{y}-01-01"
    b = date_to or f"{y}-12-31"
    inv = list_invoices(a, b)
    s = get_settings()
    con = db(s)
    try:
        old = rows(con.execute("SELECT e.*, p.ref AS ref, p.address AS address FROM expenses e LEFT JOIN properties p ON p.id=e.property_id "
                               "WHERE e.removed=0 AND e.exp_date>=? AND e.exp_date<=?", (a, b))) if _has_table(con, "expenses") else []
        props = {r["id"]: dict(r) for r in con.execute("SELECT id, ref, address, business FROM properties")}
    finally:
        con.close()
    months = {}
    per_proc, per_cat = {}, {}
    tot = {"income": 0.0, "expense": 0.0, "vat_out": 0.0, "vat_in": 0.0, "count": 0, "no_amount": 0, "no_vat": 0}

    def add(month, kind, amount, vat, pid, cat):
        m = months.setdefault(month, {"income": 0.0, "expense": 0.0, "vat_out": 0.0, "vat_in": 0.0})
        m[kind] += amount
        tot[kind] += amount
        if vat is not None:
            m["vat_out" if kind == "income" else "vat_in"] += vat
            tot["vat_out" if kind == "income" else "vat_in"] += vat
        key = pid or 0
        pp = per_proc.setdefault(key, {"property_id": pid, "ref": (props.get(pid) or {}).get("ref", ""), "address": (props.get(pid) or {}).get("address", ""),
                                       "income": 0.0, "expense": 0.0})
        pp[kind] += amount
        if kind == "expense":
            c = cat or "-"
            per_cat[c] = per_cat.get(c, 0.0) + amount

    for d in inv:
        if d.get("rental_id") and d["kind"] == "income":   # a rent receipt: the rent is counted from the months marked paid
            continue
        tot["count"] += 1
        if d["amount"] is None:
            tot["no_amount"] += 1
            continue
        if d["vat_amount"] is None:
            tot["no_vat"] += 1
        net = d["amount"] - d["vat_amount"] if d["vat_amount"] is not None else d["amount"]   # VAT is the state's, not income
        add(d["doc_date"][:7], d["kind"], net, d["vat_amount"], d.get("property_id"), d.get("category"))
    names = EXP_CAT_NAMES.get(s.get("ui_lang") or "pt", EXP_CAT_NAMES["pt"])
    rent_word = {"pt": "Rendas", "en": "Rents"}.get(s.get("ui_lang") or "pt", "Rents")
    con = db(s)
    try:                                             # rents, other unit income and costs kept by hand, alojamento local
        for r in rows(con.execute("SELECT id, property_id FROM rentals")):
            for m in rows(con.execute("SELECT * FROM rental_months WHERE rental_id=?", (r["id"],))):
                v = _num(m.get("paid")) or 0
                day = (m.get("paid_date") or (m["period"] + "-01"))[:10]
                if v and a <= day <= b:
                    tot["count"] += 1
                    add(day[:7], "income", v, None, r["property_id"], rent_word)
            for x in rows(con.execute("SELECT * FROM rental_moves WHERE rental_id=? AND removed=0 AND mdate>=? AND mdate<=?", (r["id"], a, b))):
                v = _num(x["amount"]) or 0
                if v:
                    tot["count"] += 1
                    add(x["mdate"][:7], "income" if x["kind"] == "income" else "expense", v, None, r["property_id"],
                        rent_word if x["kind"] == "income" else {"pt": "Despesas das unidades", "en": "Unit costs"}.get(s.get("ui_lang") or "pt", "Unit costs"))
            for bk in rows(con.execute("SELECT * FROM al_bookings WHERE rental_id=? AND removed=0 AND checkin>=? AND checkin<=?", (r["id"], a, b))):
                v = (_num(bk["gross"]) or 0) - (_num(bk["fees"]) or 0)
                if v:
                    tot["count"] += 1
                    add(bk["checkin"][:7], "income", v, None, r["property_id"], "AL")
        lang_ = s.get("ui_lang") or "pt"
        for p in rows(con.execute("SELECT id, sale_price, buy_price, deed_date FROM properties WHERE sale_price<>'' AND deed_date>=? AND deed_date<=?", (a, b))):
            v = _num(p["sale_price"]) or 0
            if v:                                    # the sale of a flip (no VAT: used homes are exempt)
                tot["count"] += 1
                add(p["deed_date"][:7], "income", v, None, p["id"], {"pt": "Vendas", "en": "Sales"}.get(lang_, "Sales"))
                c = _num(p["buy_price"]) or 0
                if c:                                # what the house sold cost to buy: a cost in the month it is sold
                    add(p["deed_date"][:7], "expense", c, None, p["id"],
                        {"pt": "Compra dos imóveis vendidos", "en": "Purchase of the homes sold"}.get(lang_, "Purchase of the homes sold"))
    finally:
        con.close()
    for e in old:
        amt = _num(e.get("amount"))
        if amt is None:
            continue
        tot["count"] += 1
        tot["no_vat"] += 1
        add((e.get("exp_date") or a)[:7], "expense", amt, None, e.get("property_id"), names.get(e.get("category"), e.get("category")))
    mlist = []
    d0 = date.fromisoformat(a)
    d1 = date.fromisoformat(b)
    cur = date(d0.year, d0.month, 1)
    while cur <= d1:
        k = cur.strftime("%Y-%m")
        m = months.get(k, {"income": 0.0, "expense": 0.0, "vat_out": 0.0, "vat_in": 0.0})
        mlist.append(dict(m, month=k, result=round(m["income"] - m["expense"], 2)))
        cur = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
    quarters = []
    for q in range(4):
        ms = [m for m in mlist if m["month"][:4] == str(y) and (int(m["month"][5:]) - 1) // 3 == q]
        if ms:
            vo, vi = sum(m["vat_out"] for m in ms), sum(m["vat_in"] for m in ms)
            quarters.append({"q": q + 1, "income": sum(m["income"] for m in ms), "expense": sum(m["expense"] for m in ms),
                             "vat_out": round(vo, 2), "vat_in": round(vi, 2), "vat_due": round(vo - vi, 2)})
    procs = sorted(per_proc.values(), key=lambda x: (x["property_id"] is None or x["property_id"] == 0, -(x["income"] - x["expense"])))
    for x in procs:
        x["result"] = round(x["income"] - x["expense"], 2)
    tot["result"] = round(tot["income"] - tot["expense"], 2)
    tot["vat_due"] = round(tot["vat_out"] - tot["vat_in"], 2)
    return {"from": a, "to": b, "totals": tot, "months": mlist, "quarters": quarters, "processes": procs,
            "categories": sorted(({"category": k, "amount": round(v, 2)} for k, v in per_cat.items()), key=lambda x: -x["amount"])}


def _has_table(con, name):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


REPORT_WORDS = {
    "pt": {"sheet": "Resumo", "month": "Mês", "income": "Receitas", "expense": "Despesas", "result": "Resultado", "vat_out": "IVA liquidado",
           "vat_in": "IVA dedutível", "vat_due": "IVA a pagar (estimativa)", "quarter": "Trimestre", "process": "Processo", "address": "Morada",
           "none": "Sem processo (geral)", "category": "Categoria", "amount": "Valor", "procs": "Por processo", "cats": "Despesas por categoria",
           "note": "Valores sem IVA quando a fatura o indica. IVA: estimativa feita a partir das faturas arquivadas; confirmar com o contabilista, não substitui a declaração periódica.",
           "total": "Total"},
    "en": {"sheet": "Summary", "month": "Month", "income": "Income", "expense": "Expenses", "result": "Result", "vat_out": "VAT charged",
           "vat_in": "VAT deductible", "vat_due": "VAT to pay (estimate)", "quarter": "Quarter", "process": "Process", "address": "Address",
           "none": "No process (general)", "category": "Category", "amount": "Amount", "procs": "Per process", "cats": "Expenses by category",
           "note": "Amounts without VAT when the invoice states it. VAT: estimate from the archived invoices; confirm with the accountant, it does not replace the VAT return.", "total": "Total"},
}


def report_xlsx(year, date_from=None, date_to=None, lang="pt"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    r = report(year, date_from, date_to)
    W = REPORT_WORDS.get(lang, REPORT_WORDS["en"])
    wb = Workbook()
    head = lambda ws: [setattr(c, "font", Font(bold=True, color="FFFFFF")) or setattr(c, "fill", PatternFill("solid", fgColor="000000")) for c in ws[ws.max_row]]
    ws = wb.active
    ws.title = W["sheet"]
    ws.append([W["month"], W["income"], W["expense"], W["result"], W["vat_out"], W["vat_in"]])
    head(ws)
    for m in r["months"]:
        ws.append([m["month"], round(m["income"], 2), round(m["expense"], 2), m["result"], round(m["vat_out"], 2), round(m["vat_in"], 2)])
    t = r["totals"]
    ws.append([W["total"], round(t["income"], 2), round(t["expense"], 2), t["result"], round(t["vat_out"], 2), round(t["vat_in"], 2)])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
    ws.append([])
    ws.append([W["quarter"], W["income"], W["expense"], W["vat_out"], W["vat_in"], W["vat_due"]])
    head(ws)
    for q in r["quarters"]:
        ws.append([f"Q{q['q']}", round(q["income"], 2), round(q["expense"], 2), q["vat_out"], q["vat_in"], q["vat_due"]])
    ws.append([])
    ws.append([W["note"]])
    for row in ws.iter_rows(min_row=2):
        for c in row[1:]:
            if isinstance(c.value, float):
                c.number_format = "#,##0.00"
    for col, w in zip("ABCDEF", (14, 14, 14, 14, 16, 16)):
        ws.column_dimensions[col].width = w
    ws2 = wb.create_sheet(W["procs"][:31])
    ws2.append([W["process"], W["address"], W["income"], W["expense"], W["result"]])
    head(ws2)
    for x in r["processes"]:
        ws2.append([x["ref"] or W["none"], x["address"] or "", round(x["income"], 2), round(x["expense"], 2), x["result"]])
    for col, w in zip("ABCDE", (28, 40, 14, 14, 14)):
        ws2.column_dimensions[col].width = w
    ws3 = wb.create_sheet(W["cats"][:31])
    ws3.append([W["category"], W["amount"]])
    head(ws3)
    for c in r["categories"]:
        ws3.append([c["category"], c["amount"]])
    ws3.column_dimensions["A"].width = 30
    bio = io.BytesIO()
    brand_xlsx(wb)
    wb.save(bio)
    return bio.getvalue()


# ---------------------------------------------------------------- import from Invoice Archive (V4)
IMPORT_JOB = {"running": False}


def ia_library():
    """Invoice Archive's archive folder on this computer (its settings), or ''."""
    homes = []
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        homes.append(os.path.join(base, "Programs", "InvoiceArchive"))
    elif sys.platform == "darwin":
        homes.append(os.path.expanduser("~/Library/Application Support/InvoiceArchive"))
    extra = os.environ.get("PA_IA_HOME")                 # tests
    if extra:
        homes.insert(0, extra)
    for h in homes:
        f = os.path.join(h, "data", "settings.json")
        if os.path.isfile(f):
            try:
                with open(f, encoding="utf-8") as fh:
                    st = json.load(fh)
                lib = os.path.abspath(os.path.expanduser(st.get("library") or os.path.join(documents_dir(), "Invoice Archive")))
                if os.path.isfile(os.path.join(lib, "_archive", "archive.db")):
                    return lib
            except (OSError, ValueError):
                pass
    lib = os.path.join(documents_dir(), "Invoice Archive")
    return lib if os.path.isfile(os.path.join(lib, "_archive", "archive.db")) else ""


def ia_find(path=""):
    """The Invoice Archive to read: the one on this computer, or one brought from another computer as a folder (copied
    to a pen or a shared drive) or as a zip of that folder. Returns the folder that holds _archive/archive.db, or ''."""
    if not path:
        return ia_library()
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.isfile(path) and path.lower().endswith(".zip"):
        import zipfile
        dest = os.path.join(APP_DIR, "data", "tmp", "ia_zip")
        shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(path) as z:
            for m in z.infolist():
                target = os.path.abspath(os.path.join(dest, m.filename))
                if not target.startswith(os.path.abspath(dest) + os.sep):
                    continue                              # never write outside the temporary folder
                if m.is_dir():
                    os.makedirs(target, exist_ok=True)
                else:
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with z.open(m) as src, open(target, "wb") as out:
                        shutil.copyfileobj(src, out)
        path = dest
    if not os.path.isdir(path):
        return ""
    base = path.rstrip(os.sep)
    for r, dirs, files in os.walk(base):
        if r[len(base):].count(os.sep) > 4:
            dirs[:] = []
            continue
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        if os.path.basename(r) == "_archive" and "archive.db" in files:
            return os.path.dirname(r)
    return ""


def loose_files(path):
    """Invoices in a folder that is not an Invoice Archive (or a zip of it): every PDF or picture in it, any depth."""
    path = os.path.abspath(os.path.expanduser(path or ""))
    if os.path.isfile(path) and path.lower().endswith(".zip"):
        path = os.path.join(APP_DIR, "data", "tmp", "ia_zip")       # already unpacked by ia_find
    out = []
    if os.path.isdir(path):
        for r, dirs, files in os.walk(path):
            dirs[:] = [x for x in dirs if not x.startswith((".", "_archive"))]
            for f in files:
                if f.lower().endswith(FILE_TYPES) and not f.startswith("."):
                    out.append(os.path.join(r, f))
    return sorted(out), path


def ia_preview(path=""):
    lib = ia_find(path)
    if not lib:
        if path:
            files, _ = loose_files(path)
            return {"found": False, "path": path, "loose": len(files)}
        return {"found": False}
    import sqlite3
    c = sqlite3.connect(os.path.join(lib, "_archive", "archive.db"))
    try:
        n = c.execute("SELECT COUNT(*) FROM documents WHERE removed=0").fetchone()[0]
    finally:
        c.close()
    return {"found": True, "library": lib, "count": n, "path": path}


def import_ia(path=""):
    """Copies every invoice of Invoice Archive into this archive, filed the same way (accountant's tree, supplier or
    client tree), with its data (date, number, supplier or client, total, VAT, category, paid). Invoice Archive itself is
    only read, never changed. An invoice already here is skipped, so running it twice adds nothing."""
    lib = ia_find(path)
    if not lib:
        raise ValueError("err_ia_none")
    if IMPORT_JOB.get("running"):
        raise ValueError("err_media_busy")
    import sqlite3
    c = sqlite3.connect(os.path.join(lib, "_archive", "archive.db"))
    c.row_factory = sqlite3.Row
    try:
        docs = [dict(r) for r in c.execute("SELECT * FROM documents WHERE removed=0 ORDER BY doc_date, id")]
    finally:
        c.close()
    IMPORT_JOB.clear()
    IMPORT_JOB.update({"running": True, "total": len(docs), "done": 0, "added": 0, "dups": 0, "errors": []})

    def work():
        tmpd = os.path.join(APP_DIR, "data", "tmp", "ia_import")
        os.makedirs(tmpd, exist_ok=True)
        con = db()
        try:
            cid = first_company_id(con)
        finally:
            con.close()
        for d in docs:
            try:
                rp = d.get("rel_path") or d.get("rel_path2") or ""
                src = os.path.join(lib, rp.replace("/", os.sep)) if rp else ""
                if not src or not os.path.exists(src):
                    raise ValueError("err_file_missing")
                tmp = unique_path(tmpd, "ia_" + str(d["id"]), os.path.splitext(src)[1] or ".pdf")
                shutil.copyfile(src, tmp)
                make_writable(tmp)
                f = {"company_id": cid, "kind": d.get("kind") if d.get("kind") in ("expense", "income") else "expense",
                     "doc_date": d.get("doc_date") or date.today().isoformat(), "number": d.get("number") or "",
                     "party_tax": d.get("party_tax") or "", "party_name": d.get("party_name") or "-", "party_short": d.get("party_name") or "-",
                     "total": d.get("total") or "", "currency": d.get("currency") or "EUR", "vat": d.get("vat") or "",
                     "category": d.get("category") or "", "paid": d.get("paid") or 0, "note": d.get("note") or "",
                     "atcud": d.get("atcud") or "", "doc_type": d.get("doc_type") or "invoice", "source": "invoice_archive"}
                r = file_document(tmp, f)
                if "duplicate" in r:
                    IMPORT_JOB["dups"] += 1
                    os.remove(tmp)
                else:
                    IMPORT_JOB["added"] += 1
            except Exception as e:
                IMPORT_JOB["errors"].append(f"{d.get('party_name') or ''} {d.get('number') or ''}: {e}")
            IMPORT_JOB["done"] += 1
        IMPORT_JOB["running"] = False
    threading.Thread(target=work, daemon=True).start()
    return dict(IMPORT_JOB)


# ---------------------------------------------------------------- managed rentals (V4.1)
# The agency looks after rentals for owners: rent month by month, expenses paid for the owner, its own fee, and a report
# to the owner. The rent and the owner's expenses are the owner's money: they never count as the agency's income or costs.
# Only the agency's fee is its income, and that comes from the fee invoices it issues (filed in Faturas).

RENT_WORDS = {
    "pt": {"root": "Arrendamentos", "docs": "Documentos", "expenses": "Despesas", "reports": "Relatórios", "code": "UNIDADE"},
    "en": {"root": "Lettings", "docs": "Documents", "expenses": "Expenses", "reports": "Reports", "code": "UNIT"},
    "fr": {"root": "Locations gérées", "docs": "Documents", "expenses": "Dépenses", "reports": "Rapports", "code": "GESTAO"},
    "es": {"root": "Alquileres gestionados", "docs": "Documentos", "expenses": "Gastos", "reports": "Informes", "code": "GESTAO"},
}
RENT_MOVE_CATS = ["condominium", "repairs", "insurance", "imi", "utilities", "fees", "other_exp", "other_inc", "deposit"]


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def rent_words(s):
    return RENT_WORDS.get(flang(s), RENT_WORDS["pt"])


def rental_root(s):
    return os.path.join(library(s), rent_words(s)["root"])


def rental_folder(s, r, sub=""):
    name = clean_part(f"{r.get('ref') or ''} - {r.get('unit_name') or r.get('address') or ''}"[:60], " ").strip(" -") or f"Rental {r.get('id')}"
    base = os.path.join(rental_root(s), name)
    return os.path.join(base, rent_words(s)[sub]) if sub else base


def owner_reports_folder(s, owner_name):
    return os.path.join(rental_root(s), rent_words(s)["reports"], clean_part(owner_name or "", " ")[:50] or "-")


def next_rental_ref(con, s=None):
    s = s or get_settings()
    pre, year = ref_prefix(s), date.today().year
    code = (s.get("rental_code") or "GESTAO").strip().upper() or "GESTAO"
    n = 0
    for (r,) in con.execute("SELECT ref FROM rentals"):
        m = re.fullmatch(re.escape(pre) + "-" + re.escape(code) + "-" + str(year) + r"-(\d+)", str(r or ""), re.I)
        if m:
            n = max(n, int(m.group(1)))
    return f"{pre}-{code}-{year}-{n + 1:03d}"


def _month(iso):
    return (iso or "")[:7] if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", iso or "") else ""


def _months_between(a, b):
    """'2026-03', '2026-06' -> ['2026-03', '2026-04', '2026-05', '2026-06']"""
    out = []
    if not a or not b or a > b:
        return out
    y, m = int(a[:4]), int(a[5:7])
    while True:
        p = f"{y:04d}-{m:02d}"
        if p > b:
            break
        out.append(p)
        m += 1
        if m > 12:
            y, m = y + 1, 1
        if len(out) > 600:
            break
    return out


def _clean_rental(d):
    r = {}
    r["address"] = str(d.get("address") or "").strip()[:200]
    r["place"] = str(d.get("place") or "").strip()[:100]
    for k in ("rent", "deposit", "fee_value", "fee_vat"):
        v = str(d.get(k) or "").strip()
        if v:
            t = parse_amount(v)
            if t is None:
                raise ValueError("err_amount")
            v = t
        r[k] = v
    r["unit_kind"] = d.get("unit_kind") if d.get("unit_kind") in UNIT_KINDS else "other"
    r["unit_name"] = str(d.get("unit_name") or "").strip()[:80]
    for k in UNIT_LEGAL:                              # a unit that is its own fração (a parking space, a flat): its own data
        r[k] = str(d.get(k) or "").strip()[:60]
    r["property_id"] = _int(d.get("property_id")) or None
    if not r["address"] and not r["property_id"]:
        raise ValueError("err_rent_address")
    r["due_day"] = min(28, max(1, _int(d.get("due_day")) or 8))
    r["notice_days"] = max(0, _int(d.get("notice_days")) if str(d.get("notice_days") or "") != "" else 120)
    for k in ("start", "end_date"):
        v = str(d.get(k) or "").strip()
        if v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError("err_date")
        r[k] = v
    # a unit with no lease is vacant: no start, no months. Alojamento local has bookings instead of a monthly rent.
    if r["start"] and r["unit_kind"] != "al" and not r["rent"]:
        raise ValueError("err_rent")
    if r["end_date"] and r["start"] and r["end_date"] < r["start"]:
        raise ValueError("err_rent_end")
    r["fee_kind"] = "none"
    r["rent_to_me"] = 1
    r["note"] = str(d.get("note") or "").strip()[:2000]
    r["owner_id"] = _int(d.get("owner_id")) or None
    r["tenant_id"] = _int(d.get("tenant_id")) or None
    if r["fee_vat"] == "":
        r["fee_vat"] = "0"
    return r


def save_rental(d):
    """Creates or changes a managed rental. Its folder follows its reference and address."""
    s = fix_folder_lang(get_settings())
    r = _clean_rental(d)
    with lock:
        con = db(s)
        try:
            if r["property_id"]:                       # a unit of a property: its address unless another was typed
                pr = get_property(con, r["property_id"])
                if not pr:
                    raise ValueError("err_not_found")
                r["address"] = r["address"] or pr.get("address") or pr["ref"]
                r["place"] = r["place"] or pr.get("place") or ""
            for k in ("owner_id", "tenant_id"):
                if r[k] and not con.execute("SELECT 1 FROM people WHERE id=?", (r[k],)).fetchone():
                    raise ValueError("err_not_found")
            rid = _int(d.get("id"))
            if rid:
                old = con.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone()
                if not old:
                    raise ValueError("err_not_found")
                old = dict(old)
                con.execute("UPDATE rentals SET property_id=?, owner_id=?, tenant_id=?, address=?, place=?, rent=?, due_day=?, start=?, "
                            "end_date=?, notice_days=?, deposit=?, fee_kind=?, fee_value=?, fee_vat=?, rent_to_me=?, note=?, unit_kind=?, unit_name=? "
                            "WHERE id=?",
                            (r["property_id"], r["owner_id"], r["tenant_id"], r["address"], r["place"], r["rent"], r["due_day"], r["start"],
                             r["end_date"], r["notice_days"], r["deposit"], r["fee_kind"], r["fee_value"], r["fee_vat"], r["rent_to_me"],
                             r["note"], r["unit_kind"], r["unit_name"], rid))
                new = dict(old, **r)
                if old.get("folder"):                   # the address changed: the folder follows
                    src = os.path.join(library(s), old["folder"].replace("/", os.sep))
                    dst = rental_folder(s, new)
                    if os.path.isdir(src) and os.path.normcase(src) != os.path.normcase(dst) and not os.path.exists(dst):
                        _move_tree(con, s, src, dst)
                    con.execute("UPDATE rentals SET folder=? WHERE id=?", (_rel(s, dst), rid))
                # rent not yet paid follows the new rent
                con.execute("UPDATE rental_months SET due=? WHERE rental_id=? AND (paid IS NULL OR paid='') AND period>=?",
                            (r["rent"], rid, date.today().isoformat()[:7]))
                log(con, None, "rental_changed", {"rental": rid, "user": current_user(s)})
            else:
                ref = str(d.get("ref") or "").strip() or next_rental_ref(con, s)
                rid = con.execute("INSERT INTO rentals(ref, property_id, owner_id, tenant_id, address, place, rent, due_day, start, end_date, "
                                  "notice_days, deposit, fee_kind, fee_value, fee_vat, rent_to_me, note, created, unit_kind, unit_name) "
                                  "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                  (ref, r["property_id"], r["owner_id"], r["tenant_id"], r["address"], r["place"], r["rent"], r["due_day"],
                                   r["start"], r["end_date"], r["notice_days"], r["deposit"], r["fee_kind"], r["fee_value"], r["fee_vat"],
                                   r["rent_to_me"], r["note"], now(), r["unit_kind"], r["unit_name"])).lastrowid
                row = dict(con.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone())
                folder = rental_folder(s, row)
                for sub in ("docs", "expenses"):
                    os.makedirs(rental_folder(s, row, sub), exist_ok=True)
                con.execute("UPDATE rentals SET folder=? WHERE id=?", (_rel(s, folder), rid))
                if r["property_id"] and not d.get("_bulk"):
                    plog(con, r["property_id"], "rental_started", {"ref": ref})
                    tick_tasks(con, r["property_id"], "__units")      # "Criar as unidades para arrendar"
                log(con, None, "rental_created", {"rental": rid, "ref": ref, "user": current_user(s)})
            con.execute("UPDATE rentals SET " + ", ".join(k + "=?" for k in UNIT_LEGAL) + " WHERE id=?", [r[k] for k in UNIT_LEGAL] + [rid])
            con.commit()
            return rid
        finally:
            con.close()


UNIT_LEGAL = ("unit_fracao", "unit_artigo", "unit_descricao", "unit_lic")


def bulk_units(d):
    """Many units of one property at once: a name and a range of numbers (Lugar 1 to Lugar 15), one kind, an optional
    rent. Names already used in the property are skipped. Returns the ids made."""
    pid = _int(d.get("property_id"))
    a, b = _int(d.get("from")), _int(d.get("to"))
    name = str(d.get("name") or "").strip()[:60]
    if not pid or not name or a is None or b is None or b < a or b - a > 199:
        raise ValueError("err_value")
    con = db()
    try:
        have = {plain(x[0]) for x in con.execute("SELECT unit_name FROM rentals WHERE property_id=?", (pid,))}
    finally:
        con.close()
    made, skipped = [], 0
    for n in range(a, b + 1):
        nm = f"{name} {n}"
        if plain(nm) in have:
            skipped += 1
            continue
        made.append(save_rental({"property_id": pid, "unit_kind": d.get("unit_kind") or "other", "unit_name": nm, "_bulk": True,
                                 "note": str(d.get("note") or "")}))
    if made:
        con = db()
        try:
            plog(con, pid, "rental_started", {"ref": f"{name} {a}-{b}"})
            tick_tasks(con, pid, "__units")
            con.commit()
        finally:
            con.close()
    if d.get("rent") and made:                        # the usual rent, kept as a note until a lease starts
        con = db()
        try:
            for rid in made:
                con.execute("UPDATE rentals SET rent=? WHERE id=?", (parse_amount(str(d["rent"])) or "", rid))
            con.commit()
        finally:
            con.close()
    return {"made": made, "skipped": skipped}


def _move_tree(con, s, src, dst):
    """Moves a rental folder and keeps every recorded path right (the files stay locked)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for root, dirs, files in os.walk(src):
        for fn in files:
            make_writable(os.path.join(root, fn))
    shutil.move(src, dst)
    old_rel, new_rel = _rel(s, src) + "/", _rel(s, dst) + "/"
    for d in rows(con.execute("SELECT id, rel_path FROM documents WHERE rel_path LIKE ?", (old_rel + "%",))):
        con.execute("UPDATE documents SET rel_path=? WHERE id=?", (new_rel + d["rel_path"][len(old_rel):], d["id"]))
    for root, dirs, files in os.walk(dst):
        for fn in files:
            make_readonly(os.path.join(root, fn))


def end_rental(rid, on=True):
    with lock:
        con = db()
        try:
            con.execute("UPDATE rentals SET active=?, ended=? WHERE id=?", (0 if on else 1, now() if on else None, rid))
            log(con, None, "rental_ended" if on else "rental_reopened", {"rental": rid, "user": current_user()})
            con.commit()
        finally:
            con.close()


def rental_from_process(pid):
    """What a new managed rental takes from a rental process: address, place, owner, tenant, rent."""
    con = db()
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        ppl = process_people(con, pid)
        owner = next((x for x in ppl if x["role"] == "owner"), None)
        tenant = next((x for x in ppl if x["role"] == "tenant"), None)
        return {"property_id": pid, "address": p.get("address") or "", "place": p.get("place") or "", "rent": p.get("price") or "",
                "owner_id": owner["id"] if owner else None, "tenant_id": tenant["id"] if tenant else None,
                "start": (p.get("deed_date") or p.get("cpcv_date") or "")[:10]}
    finally:
        con.close()


def _sync_months(con, r):
    """One line per month from the start of the lease up to this month (or the end of the lease)."""
    start = _month(r.get("start"))
    if not start or r.get("unit_kind") == "al":       # a vacant unit or alojamento local: no monthly rent
        return
    last = date.today().isoformat()[:7]
    if r.get("end_date"):
        last = min(last, _month(r["end_date"]))
    have = {x[0] for x in con.execute("SELECT period FROM rental_months WHERE rental_id=?", (r["id"],))}
    for p in _months_between(start, last):
        if p not in have:
            con.execute("INSERT INTO rental_months(rental_id, period, due, paid, paid_date, receipt, note) VALUES(?,?,?,?,?,?,?)",
                        (r["id"], p, r.get("rent") or "", "", "", 0, ""))


def _month_state(m, due_day, today=None):
    today = today or date.today()
    due, paid = _num(m.get("due")) or 0, _num(m.get("paid")) or 0
    if due <= 0 or paid >= due - 0.005:
        return "paid" if paid > 0 or due <= 0 else "due"
    cur = today.isoformat()[:7]
    late = m["period"] < cur or (m["period"] == cur and today.day > (due_day or 8))
    if paid > 0:
        return "partial_late" if late else "partial"
    return "late" if late else "due"


def _lease_alert(r, today=None):
    """'' or 'end' (the lease ends within 60 days) or 'notice' (the last day to give notice is within 30 days)."""
    today = today or date.today()
    if not r.get("end_date"):
        return ""
    try:
        end = date.fromisoformat(r["end_date"])
    except ValueError:
        return ""
    if end < today:
        return "ended"
    from datetime import timedelta
    notice = end - timedelta(days=_int(r.get("notice_days")))
    if today <= notice <= today + timedelta(days=30):
        return "notice"
    if (end - today).days <= 60:
        return "end"
    return ""


def list_rentals(q="", owner_id=None, include_ended=False):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            out = []
            for r in rows(con.execute("SELECT * FROM rentals ORDER BY ref")):
                if not include_ended and not r["active"]:
                    continue
                if owner_id and r["owner_id"] != owner_id:
                    continue
                if r["active"]:
                    _sync_months(con, r)
                r["owner"] = (con.execute("SELECT name FROM people WHERE id=?", (r["owner_id"],)).fetchone() or [""])[0]
                r["tenant"] = (con.execute("SELECT name FROM people WHERE id=?", (r["tenant_id"],)).fetchone() or [""])[0]
                if q and plain(q) not in plain(" ".join(str(r.get(k) or "") for k in ("ref", "address", "place", "owner", "tenant"))):
                    continue
                months = rows(con.execute("SELECT * FROM rental_months WHERE rental_id=? ORDER BY period", (r["id"],)))
                states = [_month_state(m, r["due_day"]) for m in months]
                r["late"] = sum(1 for x in states if x in ("late", "partial_late"))
                r["owed"] = round(sum((_num(m["due"]) or 0) - (_num(m["paid"]) or 0) for m, st in zip(months, states)
                                      if st in ("late", "partial_late")), 2)
                cur = date.today().isoformat()[:7]
                r["this_month"] = next((st for m, st in zip(months, states) if m["period"] == cur), "")
                r["lease_alert"] = _lease_alert(r) if r["active"] else ""
                r["no_receipt"] = sum(1 for m in months if (_num(m["paid"]) or 0) > 0 and not m["receipt"])
                if r.get("property_id"):
                    pr = con.execute("SELECT ref, address FROM properties WHERE id=?", (r["property_id"],)).fetchone()
                    r["process_ref"] = pr[0] if pr else ""
                    r["process_address"] = pr[1] if pr else ""
                r["vacant"] = bool(r.get("unit_kind") != "al" and (not r.get("start") or (r.get("end_date") and r["end_date"] < date.today().isoformat())))
                if r.get("unit_kind") == "al":
                    al = al_summary(con, r["id"])
                    r["al"] = {"siba_late": al["totals"]["siba_late"], "siba_pending": al["totals"]["siba_pending"],
                               "net": al["totals"]["net"], "nights": al["totals"]["nights"]}
                    cur_m = date.today().month
                    r["al"]["occ_month"] = al["occupancy"][cur_m - 1]["pct"]
                out.append(r)
            con.commit()
            return out
        finally:
            con.close()


def rental_alerts():
    try:
        rs = list_rentals()
    except Exception:
        return {"late": 0, "lease": 0}
    return {"late": sum(1 for r in rs if r["late"]), "lease": sum(1 for r in rs if r["lease_alert"] in ("end", "notice"))}


def get_rental(rid):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            r = con.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            r = dict(r)
            if r["active"]:
                _sync_months(con, r)
                con.commit()
            for k in ("owner", "tenant"):
                x = con.execute("SELECT * FROM people WHERE id=?", (r[k + "_id"],)).fetchone()
                r[k] = dict(x) if x else None
            months = rows(con.execute("SELECT * FROM rental_months WHERE rental_id=? ORDER BY period DESC", (rid,)))
            for m in months:
                m["state"] = _month_state(m, r["due_day"])
            r["months"] = months
            r["moves"] = rows(con.execute("SELECT m.*, d.rel_path FROM rental_moves m LEFT JOIN documents d ON d.id=m.doc_id "
                                          "WHERE m.rental_id=? AND m.removed=0 ORDER BY m.mdate DESC, m.id DESC", (rid,)))
            # invoices of the unit (the company's own costs, filed for the accountant) show with the hand-kept moves
            for d in rows(con.execute("SELECT * FROM documents WHERE rental_id=? AND removed=0 AND family='invoice' AND kind='expense'", (rid,))):
                v = signed_total(d)
                r["moves"].append({"id": -d["id"], "rental_id": rid, "mdate": d["doc_date"], "kind": "income" if d["kind"] == "income" else "expense",
                                   "category": "invoice", "description": d.get("party_name") or "", "amount": "%.2f" % abs(v or 0),
                                   "doc_id": d["id"], "rel_path": d["rel_path"], "invoice": True})
            r["moves"].sort(key=lambda m: (m.get("mdate") or "", m.get("id") or 0), reverse=True)
            if r.get("unit_kind") == "al":
                r["al"] = al_summary(con, rid)
            r["docs"] = rows(con.execute("SELECT id, doc_type, doc_date, party_name, total, rel_path, family, kind FROM documents "
                                         "WHERE rental_id=? AND removed=0 ORDER BY doc_date DESC, id DESC", (rid,)))
            r["reports"] = rows(con.execute("SELECT * FROM rental_reports WHERE owner_id=? ORDER BY id DESC", (r["owner_id"],))) if r["owner_id"] else []
            r["lease_alert"] = _lease_alert(r) if r["active"] else ""
            if r.get("property_id"):
                pr = con.execute("SELECT ref, address FROM properties WHERE id=?", (r["property_id"],)).fetchone()
                r["process"] = {"id": r["property_id"], "ref": pr[0], "address": pr[1]} if pr else None
            return r
        finally:
            con.close()


def set_rent_month(rid, period, d):
    if not re.fullmatch(r"\d{4}-\d{2}", period or ""):
        raise ValueError("err_date")
    vals = {}
    for k in ("due", "paid"):
        if k in d:
            v = str(d.get(k) or "").strip()
            if v:
                t = parse_amount(v)
                if t is None:
                    raise ValueError("err_amount")
                v = t
            vals[k] = v
    if "paid_date" in d:
        v = str(d.get("paid_date") or "").strip()
        if v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError("err_date")
        vals["paid_date"] = v
    if "receipt" in d:
        vals["receipt"] = 1 if d.get("receipt") in (1, True, "1", "true", "on") else 0
    if "note" in d:
        vals["note"] = str(d.get("note") or "").strip()[:300]
    with lock:
        con = db()
        try:
            r = con.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            if not con.execute("SELECT 1 FROM rental_months WHERE rental_id=? AND period=?", (rid, period)).fetchone():
                con.execute("INSERT INTO rental_months(rental_id, period, due, paid, paid_date, receipt, note) VALUES(?,?,?,?,?,?,?)",
                            (rid, period, r["rent"], "", "", 0, ""))
            if vals.get("paid") and not vals.get("paid_date") and "paid_date" not in d:
                old = con.execute("SELECT paid_date FROM rental_months WHERE rental_id=? AND period=?", (rid, period)).fetchone()
                if not (old and old[0]):
                    vals["paid_date"] = date.today().isoformat()
            for k, v in vals.items():
                con.execute(f"UPDATE rental_months SET {k}=? WHERE rental_id=? AND period=?", (v, rid, period))
            log(con, None, "rent_month", {"rental": rid, "period": period, "values": vals, "user": current_user()})
            con.commit()
        finally:
            con.close()


def add_rental_move(rid, d, con=None):
    kind = d.get("kind") if d.get("kind") in ("income", "expense") else "expense"
    mdate = str(d.get("mdate") or "").strip() or date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", mdate):
        raise ValueError("err_date")
    amt = parse_amount(str(d.get("amount") or ""))
    if amt is None or float(amt) == 0:
        raise ValueError("err_amount")
    cat = d.get("category") if d.get("category") in RENT_MOVE_CATS else ("other_inc" if kind == "income" else "other_exp")
    desc = str(d.get("description") or "").strip()[:200]
    own = con is None
    if own:
        lock.acquire()
        con = db()
    try:
        if not con.execute("SELECT 1 FROM rentals WHERE id=?", (rid,)).fetchone():
            raise ValueError("err_not_found")
        mid = con.execute("INSERT INTO rental_moves(rental_id, mdate, kind, category, description, amount, doc_id, created, user) "
                          "VALUES(?,?,?,?,?,?,?,?,?)", (rid, mdate, kind, cat, desc, "%.2f" % abs(float(amt)),
                                                       _int(d.get("doc_id")) or None, now(), current_user())).lastrowid
        log(con, d.get("doc_id"), "rental_move", {"rental": rid, "kind": kind, "amount": amt, "user": current_user()})
        if own:
            con.commit()
        return mid
    finally:
        if own:
            con.close()
            lock.release()


def update_rental_move(mid, d):
    with lock:
        con = db()
        try:
            m = con.execute("SELECT * FROM rental_moves WHERE id=? AND removed=0", (mid,)).fetchone()
            if not m:
                raise ValueError("err_not_found")
            if d.get("remove"):
                con.execute("UPDATE rental_moves SET removed=1 WHERE id=?", (mid,))
                log(con, m["doc_id"], "rental_move_removed", {"move": mid, "user": current_user()})
            else:
                vals = {}
                if "amount" in d:
                    a = parse_amount(str(d["amount"] or ""))
                    if a is None or float(a) == 0:
                        raise ValueError("err_amount")
                    vals["amount"] = "%.2f" % abs(float(a))
                if "mdate" in d:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d["mdate"] or "")):
                        raise ValueError("err_date")
                    vals["mdate"] = d["mdate"]
                if "description" in d:
                    vals["description"] = str(d["description"] or "").strip()[:200]
                if d.get("category") in RENT_MOVE_CATS:
                    vals["category"] = d["category"]
                for k, v in vals.items():
                    con.execute(f"UPDATE rental_moves SET {k}=? WHERE id=?", (v, mid))
            con.commit()
        finally:
            con.close()


RENT_DOC_EXPENSE = ("despesa",)


def file_rental_doc(src_path, f, force=False):
    """A document of a managed rental: one locked copy in the rental's folder. An expense (condominium, a repair...)
    goes to its Despesas folder and becomes an expense of the rental, with its amount, for the owner's report.
    These are the owner's costs: they are not the agency's invoices and never go to the agency's accountant."""
    s = fix_folder_lang(get_settings())
    rid = _int(f.get("rental_id"))
    with lock:
        con = db(s)
        made, tmp_pdf = None, None
        try:
            r = con.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            r = dict(r)
            dt = f.get("doc_type") or "prop_other"
            ddate = f.get("doc_date") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.get("doc_date") or "") else date.today().isoformat()
            is_exp = dt in RENT_DOC_EXPENSE
            amt = parse_amount(str(f.get("total") or "")) if f.get("total") else None
            if is_exp and amt is None:
                raise ValueError("err_total")
            ext = os.path.splitext(src_path)[1].lower()
            keep = ext in (".docx",) or (dt == "photos" and ext in IMAGE_EXT)
            if ext != ".pdf" and not keep:
                tmp_pdf = src_path + ".converting.pdf"
                image_to_pdf(src_path, tmp_pdf)
                source_file = tmp_pdf
            else:
                source_file = src_path
            digest = sha256_file(source_file)
            dups = rows(con.execute("SELECT id, rel_path FROM documents WHERE removed=0 AND sha256=?", (digest,)))
            if dups and not force:
                return {"duplicate": dups}
            folder = rental_folder(s, r, "expenses" if is_exp else "docs")
            party = str(f.get("party_short") or f.get("party_name") or "").strip()
            lang = flang(s)
            parts = [prop_type_name(dt, lang), r["ref"], ddate, party, str(f.get("number") or "")]
            base = clean_part("_".join(x for x in parts if x), s.get("replace_char") or " ")[:140] or "document"
            made = _place_copy(source_file, folder, base, digest, ext=(".jpg" if ext == ".jpeg" else ext) if keep else ".pdf")
            rel = _rel(s, made)
            doc_id = con.execute(
                "INSERT INTO documents(company_id, kind, doc_date, number, party_tax, party_name, total, currency, vat, category, paid, note, "
                "rel_path, sha256, original_name, source, atcud, filed_at, updated_at, rel_path2, doc_type, family, property_id, rental_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (first_company_id(con), "doc", ddate, str(f.get("number") or "").strip(), str(f.get("party_tax") or ""), party,
                 amt or "", "EUR" if amt else "", str(f.get("vat") or "").replace(",", "."), "", 0, str(f.get("note") or "").strip(),
                 rel, digest, os.path.basename(src_path), f.get("source", "manual"), f.get("atcud", ""), now(), now(), "", dt,
                 "rental", r.get("property_id"), rid)).lastrowid
            try:
                import arc_readers as readers
                con.execute("UPDATE documents SET body=? WHERE id=?", (readers.pdf_text(made), doc_id))
            except Exception:
                pass
            log(con, doc_id, "filed", {"file": rel, "sha256": digest, "from": os.path.basename(src_path), "rental": rid,
                                       "user": current_user(s), "forced_duplicate": bool(dups)})
            if is_exp:
                cat = f.get("rent_cat") if f.get("rent_cat") in RENT_MOVE_CATS else guess_rent_cat(f)
                add_rental_move(rid, {"kind": "expense", "mdate": ddate, "category": cat, "amount": amt,
                                      "description": party + (" " + str(f.get("number")) if f.get("number") else ""), "doc_id": doc_id}, con)
            con.commit()
        except Exception:
            if made:
                try:
                    make_writable(made)
                    os.remove(made)
                except OSError:
                    pass
            raise
        finally:
            con.close()
            if tmp_pdf and os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)
        if not remove_retry(src_path):               # held open by Windows: hidden from Entrada, deleted once free
            pending_delete_add(src_path)
        return {"id": doc_id, "rel_path": rel, "rental_id": rid}


def guess_rent_cat(f):
    t = plain(" ".join(str(f.get(k) or "") for k in ("party_name", "party_short", "note", "category")))
    for cat, pat in (("condominium", r"condominio|administracao de condominios"), ("insurance", r"seguro|fidelidade|tranquilidade|allianz|ageas|generali"),
                     ("imi", r"\bimi\b|autoridade tributaria|financas"), ("utilities", r"edp|agua|smas|epal|gas|galp|endesa|iberdrola|meo|nos\b|vodafone"),
                     ("repairs", r"repara|canaliz|eletric|obras|pintura|serralh|manuten")):
        if re.search(pat, t):
            return cat
    return "other_exp"


def rental_fee(r, received, months_count):
    """The agency's fee on rent received: a % of it, or a fixed amount per month with rent, plus VAT."""
    v = _num(r.get("fee_value")) or 0
    if r.get("fee_kind") == "none" or v <= 0:
        net = 0.0
    elif r.get("fee_kind") == "fixed":
        net = v * months_count
    else:
        net = received * v / 100
    vat = net * (_num(r.get("fee_vat")) or 0) / 100
    return round(net, 2), round(vat, 2)


def owner_statement(owner_id, date_from, date_to):
    """Everything for an owner's report over a period: per rental, the rent of each month in the period, other income,
    expenses, the agency's fee and the result."""
    a, b = _month(date_from), _month(date_to)
    if not a or not b or a > b:
        raise ValueError("err_period")
    with lock:
        con = db()
        try:
            owner = con.execute("SELECT * FROM people WHERE id=?", (owner_id,)).fetchone()
            if not owner:
                raise ValueError("err_not_found")
            out = {"owner": dict(owner), "date_from": date_from, "date_to": date_to, "rentals": []}
            for r in rows(con.execute("SELECT * FROM rentals WHERE owner_id=? ORDER BY ref", (owner_id,))):
                if r["start"] and _month(r["start"]) > b:
                    continue
                if r["end_date"] and _month(r["end_date"]) < a and not r["active"]:
                    continue
                if r["active"]:
                    _sync_months(con, r)
                tenant = con.execute("SELECT name FROM people WHERE id=?", (r["tenant_id"],)).fetchone()
                months = rows(con.execute("SELECT * FROM rental_months WHERE rental_id=? AND period>=? AND period<=? ORDER BY period",
                                          (r["id"], a, b)))
                for m in months:
                    m["state"] = _month_state(m, r["due_day"])
                moves = rows(con.execute("SELECT * FROM rental_moves WHERE rental_id=? AND removed=0 AND substr(mdate,1,7)>=? "
                                         "AND substr(mdate,1,7)<=? ORDER BY mdate, id", (r["id"], a, b)))
                received = round(sum(_num(m["paid"]) or 0 for m in months), 2)
                due = round(sum(_num(m["due"]) or 0 for m in months), 2)
                with_rent = sum(1 for m in months if (_num(m["paid"]) or 0) > 0)
                other_in = round(sum(_num(x["amount"]) or 0 for x in moves if x["kind"] == "income"), 2)
                exp = round(sum(_num(x["amount"]) or 0 for x in moves if x["kind"] == "expense"), 2)
                fee, fee_vat = rental_fee(r, received, with_rent)
                if r["rent_to_me"]:
                    result = round(received + other_in - exp - fee - fee_vat, 2)
                else:                   # the tenant pays the owner: the owner owes the agency its expenses and fee
                    result = round(-(exp + fee + fee_vat) + other_in, 2)
                out["rentals"].append(dict(r, fee_vat_rate=r["fee_vat"], tenant=tenant[0] if tenant else "", months=months, moves=moves, received=received,
                                           due=due, owed=round(due - received, 2), other_in=other_in, expenses=exp, fee=fee,
                                           fee_vat=fee_vat, result=result))
            con.commit()
            rs = out["rentals"]
            out["totals"] = {k: round(sum(x[k] for x in rs), 2) for k in ("received", "due", "owed", "other_in", "expenses", "fee", "fee_vat", "result")}
            out["rent_to_me"] = all(x["rent_to_me"] for x in rs) if rs else True
            return out
        finally:
            con.close()


def owners_with_rentals():
    con = db()
    try:
        return rows(con.execute("SELECT DISTINCT p.id, p.name FROM rentals r JOIN people p ON p.id=r.owner_id ORDER BY p.name COLLATE NOCASE"))
    finally:
        con.close()


def next_report_number(con):
    y = date.today().year
    n = con.execute("SELECT MAX(number) FROM rental_reports WHERE year=?", (y,)).fetchone()[0] or 0
    return n + 1, y


# ================================================================ Property Investor
# A property company: it buys, renovates and sells (flip), or buys and lets by units (hold). A mediation company may do
# some stages; that never changes the process, only who is asked for what is missing.

def buy_or_sell_type(k, pid, con):
    """A CPCV, deed or deposit read while the process is still buying (Análise, Aquisição) is the purchase one, and in a
    process bought to let it always is."""
    if k not in BUY_TWIN or not pid:
        return k
    p = get_property(con, pid)
    if not p:
        return k
    st = stages_of(p)
    if base_business(p.get("business")) == "hold" and k not in ("id_client", "kyc_buyer"):
        return BUY_TWIN[k]
    if "aquisicao" in st and p.get("stage") in st and st.index(p["stage"]) <= st.index("aquisicao"):
        return BUY_TWIN[k]
    return k


# who usually hands over each kind of document when the company does the stage itself
# Who usually hands a document of a production over: the client (brief, approval, signed agreement, purchase order),
# a supplier (quotes, gear rental, insurance, music licence) or the company itself (everything it makes).
NATURAL_PROVIDER = {"brief": "client", "adjudicacao": "client", "aprovacao": "client", "nda": "client",
                    "orcamento_fornecedor": "supplier", "reserva_material": "supplier", "seguro": "supplier", "licenca_musica": "supplier",
                    "autorizacao_local": "supplier"}


def ask_whom(doc_type, handler):
    """Who to ask for a missing document: the mediator for a stage it handles, else whoever usually has it."""
    if handler == "mediator":
        return "mediator"
    nat = NATURAL_PROVIDER.get(doc_type, "company")
    if handler == "both" and nat in ("seller", "buyer"):
        return "mediator"
    return nat


def default_provider(con, pid, doc_type, stage=None):
    """Who most likely handed over a document that is being filed: the mediator when it handles that stage."""
    if not pid:
        return ""
    p = get_property(con, pid)
    if not p:
        return ""
    st = stage or type_stage(doc_type, p)
    h = handlers_of(p).get(st, "company")
    if h == "mediator" or (h == "both" and NATURAL_PROVIDER.get(doc_type) in ("seller", "buyer", "mediator")):
        return "mediator"
    return "company" if doc_type in ("photos", "videos", "estudo", "kyc_seller", "kyc_buyer", "impic", "imt_anulacao") else (NATURAL_PROVIDER.get(doc_type) or "company")


def set_handler(pid, stage, handler):
    if handler not in HANDLERS or stage not in ALL_STAGES:
        raise ValueError("err_value")
    s = get_settings()
    with lock:
        con = db(s)
        try:
            p = get_property(con, pid)
            if not p:
                raise ValueError("err_not_found")
            try:
                own = json.loads(p.get("handlers") or "{}") or {}
            except ValueError:
                own = {}
            old = handlers_of(p, s).get(stage)
            own[stage] = handler
            con.execute("UPDATE properties SET handlers=?, updated=? WHERE id=?", (json.dumps(own), now(), pid))
            plog(con, pid, "handler", {"stage": stage, "from": old, "to": handler})
            con.commit()
        finally:
            con.close()


def missing_requests(pid, lang="pt"):
    """Every missing document of the stages up to the current one, grouped by who to ask. The mediator's list is the
    one the company sends when the mediator keeps the papers."""
    s = get_settings()
    con = db(s)
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        docs = property_docs(con, pid)
        cl = checklist(s, p, docs, invoices=property_invoices(con, pid))
        st = stages_of(p)
        cur = st.index(p["stage"])
        groups = {}
        for c in cl:
            if c["state"] in ("missing", "expired") and st.index(c["stage"]) <= cur + 1:
                groups.setdefault(c["ask"], []).append({"type": c["type"], "name": prop_type_name(c["type"], lang), "stage": c["stage"],
                                                        "stage_name": stage_name(c["stage"], lang), "expired": c["state"] == "expired"})
        people = process_people(con, pid)
        med = next((x for x in people if x["role"] == "mediator"), None)
        return {"ref": p["ref"], "address": p.get("address") or "", "groups": groups,
                "mediator": {"id": med["id"], "name": med["name"], "email": med.get("email") or ""} if med else None}
    finally:
        con.close()


# ---------------------------------------------------------------- money of a property
def save_budget(pid, budgets):
    s = get_settings()
    with lock:
        con = db(s)
        try:
            if not get_property(con, pid):
                raise ValueError("err_not_found")
            for k, v in (budgets or {}).items():
                if k not in EXP_CATS:
                    continue
                raw, v = str(v or "").strip(), money_str(v)
                if raw and not v:
                    raise ValueError("err_amount")
                if v:
                    con.execute("INSERT OR REPLACE INTO budgets(property_id, category, amount) VALUES(?,?,?)", (pid, k, v))
                else:
                    con.execute("DELETE FROM budgets WHERE property_id=? AND category=?", (pid, k))
            plog(con, pid, "budget", {"n": len(budgets or {})})
            con.commit()
        finally:
            con.close()


@functools.lru_cache(maxsize=5000)
def _cat_key(text):
    """An invoice keeps its category as words; this finds the cost category it stands for."""
    if text in EXP_CATS:
        return text
    t = plain(text or "")
    for lang in EXP_CAT_NAMES.values():
        for k, v in lang.items():
            if plain(v) == t:
                return k
    return guess_exp_cat({"category": text}) if t else "other"


def resale_deadline(p, s=None):
    return None                       # a property idea; a production project has no resale term


def rent_income(con, pid, date_from="", date_to=""):
    """Rent received from the units of a property (months marked paid), other unit income, unit expenses kept by hand,
    and alojamento local bookings net of the channel fees."""
    out = {"rent": 0.0, "other_in": 0.0, "moves_out": 0.0, "al": 0.0}
    for r in rows(con.execute("SELECT id FROM rentals WHERE property_id=?", (pid,))):
        for m in rows(con.execute("SELECT * FROM rental_months WHERE rental_id=?", (r["id"],))):
            day = (m.get("paid_date") or (m["period"] + "-01"))[:10]
            if (_num(m.get("paid")) or 0) and (not date_from or day >= date_from) and (not date_to or day <= date_to):
                out["rent"] += _num(m["paid"]) or 0
        for x in rows(con.execute("SELECT * FROM rental_moves WHERE rental_id=? AND removed=0", (r["id"],))):
            if (date_from and x["mdate"] < date_from) or (date_to and x["mdate"] > date_to):
                continue
            out["other_in" if x["kind"] == "income" else "moves_out"] += _num(x["amount"]) or 0
        for b in rows(con.execute("SELECT * FROM al_bookings WHERE rental_id=? AND removed=0", (r["id"],))):
            if (date_from and (b["checkin"] or "") < date_from) or (date_to and (b["checkin"] or "") > date_to):
                continue
            out["al"] += (_num(b["gross"]) or 0) - (_num(b["fees"]) or 0)
    return {k: round(v, 2) for k, v in out.items()}


# ---------------------------------------------------------------- exchange rates for project money (V3.11.0)
FX_FAIL = {"until": 0.0}
FX_FETCH = None                       # tests replace this: FX_FETCH(cur, day_iso) -> (per_eur Decimal, day_iso) or raises


def _fx_ecb(cur, day):
    """Units of cur per 1 EUR on the last ECB publication day on or before day."""
    import csv as _csv, io as _io, urllib.request as _ur, ssl as _ssl
    from decimal import Decimal as _D
    d0 = date.fromisoformat(day)
    url = ("https://data-api.ecb.europa.eu/service/data/EXR/D." + cur + ".EUR.SP00.A?startPeriod=" + (d0 - timedelta(days=10)).isoformat()
           + "&endPeriod=" + d0.isoformat() + "&format=csvdata")
    req = _ur.Request(url, headers={"User-Agent": "ProductionStudio/1.0"})
    text = None
    ctxs = []
    try:
        import certifi
        ctxs.append(_ssl.create_default_context(cafile=certifi.where()))
    except Exception:
        pass
    ctxs.append(_ssl.create_default_context())
    for ctx in ctxs:
        try:
            with _ur.urlopen(req, timeout=6, context=ctx) as r:
                text = r.read().decode("utf-8-sig")
            break
        except Exception:
            continue
    if text is None:
        raise OSError("no connection")
    best = None
    for row in _csv.DictReader(_io.StringIO(text)):
        dd, v = row.get("TIME_PERIOD"), row.get("OBS_VALUE")
        if dd and v and dd <= day and (best is None or dd > best[0]):
            best = (dd, v)
    if not best:
        raise ValueError("no rate")
    return _D(best[1]), best[0]


def fx_per_eur(con, cur, day):
    """(per_eur Decimal, exact) for cur on day. Cached in the archive; offline it uses the nearest rate already known (exact False); None when none is known."""
    import time as _t
    from decimal import Decimal as _D
    cur = (cur or "").upper()
    if cur in ("", "EUR"):
        return _D(1), True
    day = day or date.today().isoformat()
    con.execute("CREATE TABLE IF NOT EXISTS fx_rates(day TEXT, cur TEXT, per_eur TEXT, PRIMARY KEY(day, cur))")
    r = con.execute("SELECT per_eur FROM fx_rates WHERE day=? AND cur=?", (day, cur)).fetchone()
    if r:
        return _D(r[0]), True
    if _t.time() >= FX_FAIL["until"]:
        try:
            v, got = (FX_FETCH or _fx_ecb)(cur, day)
            con.execute("INSERT OR REPLACE INTO fx_rates(day, cur, per_eur) VALUES(?,?,?)", (day, cur, str(v)))
            con.commit()
            return _D(v), True
        except Exception:
            FX_FAIL["until"] = _t.time() + 120          # offline: do not wait for the network again for two minutes
    r = con.execute("SELECT per_eur FROM fx_rates WHERE cur=? ORDER BY ABS(julianday(day) - julianday(?)) LIMIT 1", (cur, day)).fetchone()
    return (_D(r[0]), False) if r else (None, False)


def fx_convert(con, amount, cur_from, cur_to, day):
    """(value in cur_to, rate used, state) with state ok, approx (nearest known rate) or missing (value left as typed)."""
    cf, ct = (cur_from or cur_to or "EUR").upper(), (cur_to or "EUR").upper()
    if cf == ct:
        return amount, 1.0, "ok"
    a, ea = fx_per_eur(con, cf, day)
    b, eb = fx_per_eur(con, ct, day)
    if not a or not b:
        return amount, None, "missing"
    rate = float(b / a)
    return round(amount * rate, 2), round(rate, 6), "ok" if (ea and eb) else "approx"


def property_finance(pid, con=None, s=None):
    """The money of one project: the fee agreed with the client, the budget against what was spent per category, what
    was invoiced and received, and the margin. Costs count without VAT when the invoice says how much VAT it has (a
    production company deducts it); otherwise with the total."""
    s = s or get_settings()
    own = con is None                       # V4.2.4: the list of projects hands over its open database instead of opening it again for every project
    con = con or db(s)
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        budget = {r["category"]: _num(r["amount"]) or 0 for r in rows(con.execute("SELECT * FROM budgets WHERE property_id=?", (pid,)))}
        pcur = (p.get("currency") or "EUR").upper()
        fxs = {"converted": 0, "approx": 0, "missing": 0}

        def conv(v, cur, day):
            """The amount in the project's currency, with what was done to it."""
            cur = (cur or pcur).upper()
            if cur == pcur:
                return v, None
            nv, rate, st = fx_convert(con, v, cur, pcur, day)
            if st == "missing":
                fxs["missing"] += 1
                return v, {"cur": cur, "rate": None, "state": st}
            fxs["converted"] += 1
            if st == "approx":
                fxs["approx"] += 1
            return nv, {"cur": cur, "rate": rate, "state": st, "orig": v}
        actual, lines = {}, []
        for e in list_expenses(con, pid):
            if e.get("doc_id"):
                continue                                   # its invoice is counted below
            v = _num(e.get("amount")) or 0
            k = e["category"] if e["category"] in EXP_CATS else "other"
            actual[k] = actual.get(k, 0) + v
            lines.append({"date": e["exp_date"], "category": k, "party": e.get("supplier") or "", "amount": v, "doc_id": None, "expense_id": e["id"],
                          "note": e.get("note") or "", "paid": bool(e.get("paid_at")), "due": e.get("due") or "", "category_raw": e["category"]})
        invoiced = received = 0.0
        for d in property_invoices(con, pid):
            v = signed_total(d)
            if v is None:
                continue
            if d["kind"] == "income":
                v, _fi = conv(v, d.get("currency"), d.get("doc_date"))
                invoiced += v
                if int(d.get("paid") or 0):
                    received += v
                continue
            net = v - (_num(d.get("vat")) or 0) if _num(d.get("vat")) else v
            net, fi = conv(net, d.get("currency"), d.get("doc_date"))
            k = _cat_key(d.get("category"))
            actual[k] = actual.get(k, 0) + net
            lines.append({"date": d["doc_date"], "category": k, "party": d.get("party_name") or "", "amount": round(net, 2), "doc_id": d["id"],
                          "note": d.get("note") or "", "paid": bool(int(d.get("paid") or 0)), "due": "", "fx": fi})
        costs = round(sum(actual.values()), 2)
        fee = _num(p.get("price")) or 0
        budget_total = round(sum(budget.values()), 2) or (_num(p.get("budget_total")) or 0)
        income = round(invoiced, 2)
        base = income or fee
        margin = round(base - costs, 2) if base else None
        plan_margin = round(fee - budget_total, 2) if fee and budget_total else None
        cats = []
        for k in EXP_CATS:
            if k in budget or k in actual:
                cats.append({"category": k, "budget": round(budget.get(k, 0), 2) if k in budget else None, "actual": round(actual.get(k, 0), 2)})
        tm = time_summary(con, pid, s)
        km_rate = _num(s.get("km_rate")) or 0
        trips = [dict(t) for t in con.execute("SELECT km, round_trip FROM trips WHERE property_id=?", (pid,))]
        trip_v = round(sum(trip_value(t, km_rate) for t in trips), 2)
        trip_km = round(sum(t["km"] * (2 if t["round_trip"] else 1) for t in trips), 1)
        net = round(margin - tm["value"] - trip_v, 2) if margin is not None else None
        return {"time": {"hours": tm["hours"], "rate": tm["rate"], "value": tm["value"]}, "trips": {"km": trip_km, "value": trip_v}, "margin_net": net,
                "fee": fee, "currency": p.get("currency") or "EUR", "budget_total": budget_total, "costs": costs, "income": income,
                "received": round(received, 2), "to_receive": round(invoiced - received, 2), "to_invoice": round(fee - invoiced, 2) if fee else None,
                "margin": margin, "margin_pct": round(margin / base * 100, 1) if margin is not None and base else None,
                "plan_margin": plan_margin, "plan_margin_pct": round(plan_margin / fee * 100, 1) if plan_margin is not None and fee else None,
                "over_budget": round(costs - budget_total, 2) if budget_total and costs > budget_total else 0,
                "categories": cats, "fx": fxs, "lines": sorted(lines, key=lambda x: x["date"] or "", reverse=True)}
    finally:
        if own:
            con.close()


def finance_brief(con, p, s):
    """The money figures shown on the list of projects."""
    try:
        f = property_finance(p["id"], con, s)
    except Exception:
        return {}
    return {"fee": f["fee"], "costs": f["costs"], "margin": f["margin"], "income": f["income"], "to_receive": f["to_receive"]}


# ---------------------------------------------------------------- units to let and alojamento local
UNIT_KINDS = ["room", "flat", "house", "parking", "shop", "storage", "al", "other"]
AL_CHANNELS = ["Airbnb", "Booking", "Direto", "Outro"]


def save_booking(d):
    s = get_settings()
    rid = _int(d.get("rental_id"))
    ci, co = str(d.get("checkin") or "").strip(), str(d.get("checkout") or "").strip()
    for v in (ci, co):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError("err_date")
    if co <= ci:
        raise ValueError("err_al_dates")
    vals = {"guest": str(d.get("guest") or "").strip()[:120], "nationality": str(d.get("nationality") or "").strip()[:60],
            "guests": max(1, _int(d.get("guests")) or 1), "checkin": ci, "checkout": co, "channel": str(d.get("channel") or "").strip()[:40],
            "note": str(d.get("note") or "").strip()[:1000], "invoiced": 1 if d.get("invoiced") in (1, True, "1", "true") else 0,
            "siba_done": str(d.get("siba_done") or "").strip()[:10]}
    if not vals["guest"]:
        raise ValueError("err_al_guest")
    for k in ("gross", "fees", "cleaning", "tourist_tax"):
        v = str(d.get(k) or "").strip()
        vals[k] = money_str(v) if v else ""
        if v and not vals[k]:
            raise ValueError("err_amount")
    with lock:
        con = db(s)
        try:
            r = con.execute("SELECT unit_kind FROM rentals WHERE id=?", (rid,)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            bid = _int(d.get("id"))
            if bid:
                sets = ", ".join(f"{k}=?" for k in vals)
                con.execute(f"UPDATE al_bookings SET {sets} WHERE id=? AND rental_id=?", tuple(vals.values()) + (bid, rid))
            else:
                cols = list(vals) + ["rental_id", "created", "user"]
                bid = con.execute(f"INSERT INTO al_bookings({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                                  tuple(vals.values()) + (rid, now(), current_user(s))).lastrowid
            log(con, None, "al_booking", {"rental": rid, "booking": bid, "user": current_user(s)})
            con.commit()
            return bid
        finally:
            con.close()


def delete_booking(bid):
    with lock:
        con = db()
        try:
            con.execute("UPDATE al_bookings SET removed=1 WHERE id=?", (bid,))
            con.commit()
        finally:
            con.close()


def siba_late(b, s=None, today=None):
    """Guests already arrived and not yet reported to SIBA: 'late' after siba_days, 'pending' before, '' when reported."""
    s = s or get_settings()
    today = today or date.today()
    if b.get("siba_done") or not b.get("checkin"):
        return ""
    from datetime import timedelta
    ci = date.fromisoformat(b["checkin"])
    if ci > today:
        return ""
    return "late" if ci + timedelta(days=int(s.get("siba_days") or 3)) < today else "pending"


def al_summary(con, rid, year=None):
    year = year or date.today().year
    bs = rows(con.execute("SELECT * FROM al_bookings WHERE rental_id=? AND removed=0 ORDER BY checkin DESC", (rid,)))
    months = {}
    for b in bs:
        ci, co = date.fromisoformat(b["checkin"]), date.fromisoformat(b["checkout"])
        b["nights"] = (co - ci).days
        b["net"] = round((_num(b["gross"]) or 0) - (_num(b["fees"]) or 0), 2)
        b["siba_late"] = siba_late(b)
        from datetime import timedelta
        d = ci
        while d < co:
            if d.year == year:
                months.setdefault(d.month, 0)
                months[d.month] += 1
            d += timedelta(days=1)
    import calendar
    occ = [{"month": m, "nights": months.get(m, 0), "days": calendar.monthrange(year, m)[1],
            "pct": round(months.get(m, 0) / calendar.monthrange(year, m)[1] * 100)} for m in range(1, 13)]
    yb = [b for b in bs if b["checkin"][:4] == str(year)]
    return {"bookings": bs, "occupancy": occ, "year": year,
            "totals": {"nights": sum(b["nights"] for b in yb), "gross": round(sum(_num(b["gross"]) or 0 for b in yb), 2),
                       "fees": round(sum(_num(b["fees"]) or 0 for b in yb), 2), "net": round(sum(b["net"] for b in yb), 2),
                       "tourist_tax": round(sum(_num(b["tourist_tax"]) or 0 for b in yb), 2),
                       "siba_late": sum(1 for b in bs if b["siba_late"] == "late"), "siba_pending": sum(1 for b in bs if b["siba_late"])}}


# ---------------------------------------------------------------- IMPIC (Lei 83/2017): quarterly report of transactions
def quarter_bounds(period):
    """'2026-Q3' -> ('2026-07-01', '2026-09-30')."""
    m = re.fullmatch(r"(\d{4})-Q([1-4])", period or "")
    if not m:
        raise ValueError("err_period")
    y, q = int(m.group(1)), int(m.group(2))
    import calendar
    a = date(y, 3 * q - 2, 1)
    b = date(y, 3 * q, calendar.monthrange(y, 3 * q)[1])
    return a.isoformat(), b.isoformat()


def current_quarter(today=None):
    today = today or date.today()
    return f"{today.year}-Q{(today.month - 1) // 3 + 1}"


def previous_quarter(today=None):
    today = today or date.today()
    q = (today.month - 1) // 3 + 1
    return f"{today.year - 1}-Q4" if q == 1 else f"{today.year}-Q{q - 1}"


KYC_NEED = ("name", "tax", "id_type", "id_number", "nationality", "address")


def impic_rows(period):
    """The transactions of a quarter: purchases (purchase deed date), sales (sale deed date) and leases with a monthly rent
    of 2 500 € or more that started in the quarter. Each row says which data is still missing."""
    a, b = quarter_bounds(period)
    s = get_settings()
    con = db(s)
    try:
        out = []
        for p in list_properties(con, include_closed=True):
            ppl = process_people(con, p["id"])
            for kind, day, value, pay, role in (("purchase", p.get("buy_date"), p.get("buy_price"), p.get("buy_payment"), "owner"),
                                                ("sale", p.get("deed_date") if p.get("sale_price") else "", p.get("sale_price"), p.get("sale_payment"), "buyer")):
                if not day or not (a <= day <= b):
                    continue
                parties = [x for x in ppl if x["role"] == role]
                miss = []
                if not value:
                    miss.append("value")
                if not pay:
                    miss.append("payment")
                if not p.get("artigo"):
                    miss.append("artigo")
                if not parties:
                    miss.append("party")
                for x in parties:
                    full = con.execute("SELECT * FROM people WHERE id=?", (x["id"],)).fetchone()
                    full = dict(full) if full else {}
                    miss += [f"{x['name']}: {k}" for k in KYC_NEED if not str(full.get(k) or "").strip()]
                kyc_doc = "kyc_seller" if kind == "purchase" else "kyc_buyer"
                if not con.execute("SELECT 1 FROM documents WHERE property_id=? AND doc_type=? AND removed=0", (p["id"], kyc_doc)).fetchone() \
                        and kyc_doc not in (p.get("na") or []):
                    miss.append(kyc_doc)
                out.append({"kind": kind, "date": day, "value": value or "", "payment": pay or "", "property_id": p["id"], "ref": p["ref"],
                            "address": p.get("address") or "", "place": p.get("place") or "", "artigo": p.get("artigo") or "",
                            "descricao": p.get("descricao") or "", "typology": p.get("typology") or "",
                            "parties": [dict(con.execute("SELECT * FROM people WHERE id=?", (x["id"],)).fetchone()) for x in parties],
                            "missing": miss})
        for r in rows(con.execute("SELECT * FROM rentals WHERE start>=? AND start<=?", (a, b))):
            if (_num(r.get("rent")) or 0) < 2500:
                continue
            t = con.execute("SELECT * FROM people WHERE id=?", (r["tenant_id"],)).fetchone() if r.get("tenant_id") else None
            pr = get_property(con, r["property_id"]) if r.get("property_id") else {}
            miss = [] if t else ["party"]
            if t:
                miss += [f"{t['name']}: {k}" for k in KYC_NEED if not str(dict(t).get(k) or "").strip()]
            out.append({"kind": "lease", "date": r["start"], "value": r["rent"], "payment": "", "property_id": r.get("property_id"),
                        "ref": r["ref"], "address": r.get("address") or "", "place": r.get("place") or "", "artigo": (pr or {}).get("artigo") or "",
                        "descricao": (pr or {}).get("descricao") or "", "typology": r.get("unit_name") or "",
                        "parties": [dict(t)] if t else [], "missing": miss})
        sent = con.execute("SELECT * FROM impic_reports WHERE period=?", (period,)).fetchone()
        return {"period": period, "from": a, "to": b, "rows": sorted(out, key=lambda x: x["date"]), "sent": dict(sent) if sent else None}
    finally:
        con.close()


IMPIC_WORDS = {
    "pt": {"sheet": "IMPIC", "kind": "Tipo", "purchase": "Compra", "sale": "Venda", "lease": "Arrendamento (renda 2 500 € ou mais)",
           "date": "Data da escritura ou do contrato", "value": "Valor (€)", "payment": "Meio de pagamento", "ref": "Referência interna",
           "address": "Morada", "place": "Localidade", "artigo": "Artigo matricial", "descricao": "Descrição predial", "party": "Contraparte",
           "tax": "NIF", "id_type": "Documento de identificação", "id_number": "N.º do documento", "id_valid": "Validade",
           "nationality": "Nacionalidade", "paddress": "Morada da contraparte", "pep": "Pessoa politicamente exposta", "bo": "Beneficiário efetivo",
           "funds": "Origem dos fundos", "missing": "Em falta",
           "note": "Dados reunidos pelo Property Investor para preencher a comunicação no portal do IMPIC. Confirme cada campo no formulário oficial."},
    "en": {"sheet": "IMPIC", "kind": "Type", "purchase": "Purchase", "sale": "Sale", "lease": "Lease (rent 2,500 € or more)",
           "date": "Deed or contract date", "value": "Value (€)", "payment": "Means of payment", "ref": "Internal reference",
           "address": "Address", "place": "Town", "artigo": "Tax article", "descricao": "Land registry number", "party": "Counterparty",
           "tax": "Tax number", "id_type": "Identity document", "id_number": "Document number", "id_valid": "Valid until",
           "nationality": "Nationality", "paddress": "Counterparty address", "pep": "Politically exposed person", "bo": "Beneficial owner",
           "funds": "Source of funds", "missing": "Missing",
           "note": "Data gathered by Property Investor to fill in the report on the IMPIC portal. Check every field against the official form."},
}
PAY_WORDS = {"pt": {"transfer": "Transferência bancária", "cheque": "Cheque", "loan": "Crédito bancário", "mixed": "Misto", "other": "Outro"},
             "en": {"transfer": "Bank transfer", "cheque": "Cheque", "loan": "Bank loan", "mixed": "Mixed", "other": "Other"}}


def impic_xlsx(period, lang="pt"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    data = impic_rows(period)
    w = IMPIC_WORDS.get(lang, IMPIC_WORDS["en"])
    pw = PAY_WORDS.get(lang, PAY_WORDS["en"])
    wb = Workbook()
    ws = wb.active
    ws.title = w["sheet"]
    ws.append([f"IMPIC {period}  ({data['from']} - {data['to']})"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([w["note"]])
    ws.append([])
    head = [w[k] for k in ("kind", "date", "value", "payment", "ref", "address", "place", "artigo", "descricao", "party", "tax", "id_type",
                           "id_number", "id_valid", "nationality", "paddress", "pep", "bo", "funds", "missing")]
    ws.append(head)
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="000000")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    yes = {"pt": ("Sim", "Não"), "en": ("Yes", "No")}.get(lang, ("Yes", "No"))
    mw = {"value": w["value"], "payment": w["payment"], "artigo": w["artigo"], "party": w["party"], "name": w["party"], "tax": w["tax"],
          "id_type": w["id_type"], "id_number": w["id_number"], "nationality": w["nationality"], "address": w["paddress"]}

    def miss_word(m):
        who, _, k = m.rpartition(": ")
        word = mw.get(k) or prop_type_name(k, lang)
        return f"{who}: {word}" if who else word
    for r in data["rows"]:
        parties = r["parties"] or [{}]
        for x in parties:
            ws.append([w[r["kind"]], r["date"], _num(r["value"]) or r["value"], pw.get(r["payment"], r["payment"]), r["ref"], r["address"], r["place"],
                       r["artigo"], r["descricao"], x.get("name", ""), x.get("tax", ""), x.get("id_type", ""), x.get("id_number", ""),
                       x.get("id_valid", ""), x.get("nationality", ""), x.get("address", ""),
                       {"yes": yes[0], "no": yes[1]}.get(x.get("pep") or "", ""), x.get("beneficial_owner", ""), x.get("fund_source", ""),
                       "; ".join(miss_word(m) for m in r["missing"])])
    for col, width in zip("ABCDEFGHIJKLMNOPQRST", (16, 14, 12, 18, 22, 34, 14, 12, 12, 30, 13, 16, 16, 12, 14, 34, 12, 24, 22, 30)):
        ws.column_dimensions[col].width = width
    s = get_settings()
    folder = os.path.join(library(s), "_archive", "IMPIC")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"IMPIC {period}.xlsx")
    brand_xlsx(wb)
    wb.save(path)
    return path


def impic_mark(period, sent=True, note=""):
    quarter_bounds(period)
    s = get_settings()
    with lock:
        con = db(s)
        try:
            if sent:
                con.execute("INSERT OR REPLACE INTO impic_reports(period, sent_at, rel_path, user, note) VALUES(?,?,?,?,?)",
                            (period, date.today().isoformat(), "", current_user(s), str(note or "")[:500]))
            else:
                con.execute("DELETE FROM impic_reports WHERE period=?", (period,))
            log(con, None, "impic", {"period": period, "sent": bool(sent), "user": current_user(s)})
            con.commit()
        finally:
            con.close()


EXTRA_ALERTS = None


def investor_alerts(con, s, today):
    """Alerts of a production company: a shoot or a delivery coming within 7 days, a delivered project not invoiced
    in full, a project invoice still unpaid 30 days after its date."""
    out = studio_alerts(con, today)                       # V3.11.0: lead follow-ups and proposals past their validity
    for p in list_properties(con, include_closed=False):
        base = {"property_id": p["id"], "ref": p["ref"], "address": p.get("address") or ""}
        out += production_alerts(con, p, today)          # V3.1: every shoot day and the payment plan
        for k, kind in (("delivery_date", "delivery"),):
            if p.get(k):
                try:
                    left = (date.fromisoformat(p[k]) - today).days
                except ValueError:
                    continue
                if 0 <= left <= 7 and not (kind == "shoot" and p["stage"] in ALL_STAGES[ALL_STAGES.index("rodagem") + 1:]) \
                        and not (kind == "delivery" and p["stage"] in ("entrega", "pagamento")):
                    out.append(dict(base, kind=kind, expires=p[k], left=left, state="soon"))
        for d in property_invoices(con, p["id"]):
            if d["kind"] == "income" and not int(d.get("paid") or 0) and d.get("doc_date"):
                try:
                    left = (date.fromisoformat(d["doc_date"]) - today).days + 30
                except ValueError:
                    continue
                if left < 0:
                    out.append(dict(base, kind="unpaid", doc_id=d["id"], number=d.get("number") or "", expires=d["doc_date"], left=left, state="expired"))
    return out


def polish_xlsx(ws):
    """The table of a sheet drawn as a clean list, not a grid: no gridlines, a black header band with white text,
    a thin grey line under each row, roomy rows, Calibri, amounts with two decimals. Coloured cells (a status) keep
    their colours."""
    from openpyxl.styles import Font, Border, Side, Alignment
    ws.sheet_view.showGridLines = False
    line = Border(bottom=Side(style="thin", color="E3E3E3"))
    started = False
    isnum = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    cnt = {}
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
        for c in row:
            if c.value not in (None, ""):
                k = cnt.setdefault(c.column, [0, 0])
                k[0] += 1
                k[1] += isnum(c.value)
    numcol = {col for col, (n, k) in cnt.items() if k and k >= (n - 1) * 0.6}
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
        vals = [c for c in row if c.value not in (None, "")]
        first = row[0]
        is_head = first.fill is not None and first.fill.fill_type == "solid" and (first.fill.fgColor.rgb or "")[-6:] == "000000"
        if is_head:
            started = True
            ws.row_dimensions[first.row].height = 24
            for c in row:
                if c.value not in (None, "") or (c.fill is not None and c.fill.fill_type == "solid"):
                    c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
                    c.alignment = Alignment(vertical="center", indent=1, horizontal="right" if c.column in numcol else "left")
            continue
        if not started or not vals:
            continue
        if ws.row_dimensions[first.row].height in (None, 15):
            ws.row_dimensions[first.row].height = 20
        last = max(c.column for c in vals)
        for c in row[:last]:
            f = c.font
            c.font = Font(name="Calibri", size=10, bold=f.bold if f else False, italic=f.italic if f else False,
                          color=(f.color.rgb if f and f.color is not None and isinstance(f.color.rgb, str) and f.color.rgb[-6:] not in ("000000",) else "1A1A1A"))
            c.border = line
            h = "right" if isnum(c.value) else (c.alignment.horizontal if c.alignment and c.alignment.horizontal else "left")
            c.alignment = Alignment(vertical="center", horizontal=h, indent=0 if h == "center" else 1)
            if isinstance(c.value, float) and c.number_format == "General":
                c.number_format = "#,##0.00"


def brand_xlsx(wb, s=None):
    """Every Excel file the program makes opens with the company's header: the logo on the left (or the name when there
    is no logo yet) and the name, address and contacts on the right, like the Word documents. The table starts on row 5."""
    try:
        from openpyxl.styles import Font, Alignment
        s = s or get_settings()
        c = s.get("company") or {}
        logo = os.path.join(library(s), "_archive", "logo.png")
        has_logo = os.path.exists(logo)
        info = [x for x in (c.get("name") or "", c.get("hq") or c.get("address") or "",
                            " | ".join(x for x in (("Tel. " + c["phone"]) if c.get("phone") else "", c.get("email") or "") if x)) if x]
        for ws in wb.worksheets:
            try:
                polish_xlsx(ws)
            except Exception as e:
                print("polish_xlsx:", repr(e), flush=True)
        if not has_logo and not info:
            return
        for ws in wb.worksheets:
            freeze = ws.freeze_panes
            ws.insert_rows(1, 4)
            if freeze:
                col = re.match(r"([A-Z]+)(\d+)", freeze)
                ws.freeze_panes = f"{col.group(1)}{int(col.group(2)) + 4}" if col else None
            for r in (1, 2, 3):
                ws.row_dimensions[r].height = 17
            last = max(ws.max_column, 3)
            if has_logo:
                from openpyxl.drawing.image import Image as XLImage
                img = XLImage(logo)
                h = 48
                img.width, img.height = int(img.width * h / max(img.height, 1)), h
                if img.width > 200:
                    img.height, img.width = int(img.height * 200 / img.width), 200
                ws.add_image(img, "A1")
                rows = info
                for i, txt in enumerate(rows[:3], start=1):
                    cell = ws.cell(i, last, txt)
                    cell.alignment = Alignment(horizontal="right")
                    cell.font = Font(name="Calibri", bold=(i == 1), size=10 if i == 1 else 8, color="000000" if i == 1 else "4D4D4D")
            else:
                ws.cell(1, 1, info[0]).font = Font(name="Calibri", bold=True, size=13)
                for i, txt in enumerate(info[1:3], start=2):
                    ws.cell(i, 1, txt).font = Font(name="Calibri", size=8, color="4D4D4D")
            ws.oddHeader.left.text = (c.get("name") or "").replace("&", "&&")
            ws.page_setup.orientation = "landscape"
            ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
            ws.sheet_properties.pageSetUpPr.fitToPage = True
    except Exception as e:
        print("brand_xlsx:", repr(e), flush=True)


# ---------------------------------------------------------------- the accountant's list of missing invoices (V1.5)
# The accountant sends a list (Excel, a Google Sheet downloaded as Excel or CSV, a CSV, or lines pasted from an e-mail).
# The program reads it whatever its layout, finds each invoice in the archive, ticks the ones found, lists the ones
# missing, and gives the list back with every row coloured: green sent, red still missing. A list sent back by the
# accountant with those colours, or with colours of their own (green done, red or yellow still wanted), is read again:
# rows already sent or marked done are left out.
REQ = {}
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
            raise ValueError("err_list_xls")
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
        raise ValueError("err_list_format")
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
            raise ValueError("err_list_empty")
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
        raise ValueError("err_list_empty")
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
        raise ValueError("err_list_empty")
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
        raise ValueError("err_list_empty")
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


def check_request(name="", data=b"", text="", cols=None, sheets=None):
    """Reads the list and looks for every invoice in it. Found ones are ticked in Faturas."""
    import secrets
    parsed = read_request_list(name, data, text, cols, sheets)
    docs = [d for d in list_invoices() if not d.get("is_payment")]   # the accountant asks for invoices: a receipt is not one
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
    if found:
        picked_set(add=[f["doc"]["id"] for f in found])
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


def request_reply(tok, sent_ids, names, extra=None):
    """The answer to the accountant's list, as one clean list: every invoice asked for with its state (sent, with the
    file name in the zip; still missing; sent before), the missing ones first, then the invoices sent that were not
    on the list. Read back by the program, rows marked sent are left out. Returns the bytes of the .xlsx and its name."""
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment
    rq = REQ.get(tok)
    if not rq:
        raise ValueError("err_list_gone")
    s = get_settings()
    lang = s.get("ui_lang") or "pt"
    pt = lang == "pt"
    today = date.today()
    sent_ids = {int(x) for x in sent_ids}
    W = {"sent": ("Enviada" if pt else "Sent", "E6F4EA", "00873C"), "missing": ("Em falta" if pt else "Missing", "FDE7E7", "C00000"),
         "before": ("Já tratada antes" if pt else "Done before", "F2F2F2", "4D4D4D"), "extra": ("Enviada, fora da lista" if pt else "Sent, not on the list", "E6F4EA", "00873C")}

    def state_of(it):
        if it.get("state") in ("sent_before", "done"):
            return "before"
        return "sent" if it.get("state") == "found" and it.get("doc_id") in sent_ids else "missing"
    by = {d["id"]: d for d in list_invoices()} if any(it.get("doc_id") for it in rq["items"]) else {}
    many = len({it.get("sheet") or "" for it in rq["items"]}) > 1
    rows_ = []
    for it in rq["items"]:
        st = state_of(it)
        d = by.get(it.get("doc_id")) or {}
        rows_.append((st, [it.get("date") or (d.get("doc_date") or "")[:10], it.get("name") or d.get("party_name") or "", it.get("nif") or d.get("party_tax") or "",
                           it.get("number") or d.get("number") or "", it.get("atcud") or d.get("atcud") or "",
                           it.get("amount") if it.get("amount") is not None else _num(d.get("total")),
                           names.get(it.get("doc_id")) or "" if st == "sent" else "", it.get("sheet") or ""]))
    order = {"missing": 0, "sent": 1, "before": 2}
    rows_.sort(key=lambda x: order[x[0]])
    for d in extra or []:
        rows_.append(("extra", [(d.get("doc_date") or "")[:10], d.get("party_name") or "", d.get("party_tax") or "", d.get("number") or "",
                                d.get("atcud") or "", abs(_num(d.get("total")) or 0) or None, names.get(d["id"]) or "", ""]))
    wb = Workbook()
    ws = wb.active
    ws.title = "Resposta" if pt else "Reply"
    co = (s.get("company") or {}).get("name") or ""
    n = {k: sum(1 for r in rows_ if r[0] == k) for k in W}
    ws["A1"] = "Resposta à lista do contabilista" if pt else "Reply to the accountant's list"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="000000")
    ws["A2"] = " | ".join(x for x in (("Lista: " if pt else "List: ") + (rq.get("name") or "") if rq.get("name") else "", today.strftime("%d/%m/%Y")) if x)
    ws["A2"].font = Font(name="Calibri", size=9, color="4D4D4D")
    summ = [(f"{n['sent']} " + ("enviadas" if pt else "sent"), "00873C"), (f"{n['missing']} " + ("em falta" if pt else "missing"), "C00000")]
    if n["before"]:
        summ.append((f"{n['before']} " + ("já tratadas antes" if pt else "done before"), "4D4D4D"))
    if n["extra"]:
        summ.append((f"{n['extra']} " + ("fora da lista" if pt else "not on the list"), "00873C"))
    for i, (txt, col) in enumerate(summ):
        c = ws.cell(3, 1 + i * 2, txt)
        c.font = Font(name="Calibri", size=11, bold=True, color=col)
    ws.row_dimensions[3].height = 22
    head = (["Estado", "Data", "Entidade", "NIF", "Nº Fatura", "ATCUD", "Valor (€)", "Ficheiro no zip"] if pt else
            ["Status", "Date", "Party", "Tax no.", "Invoice no.", "ATCUD", "Amount (€)", "File in the zip"]) + ((["Folha"] if pt else ["Sheet"]) if many else [])
    ws.append([])
    ws.append(head)
    hr = ws.max_row
    for c in ws[hr]:
        c.fill = PatternFill("solid", fgColor="000000")
    dfmt = {"MDY": "mm/dd/yyyy", "YMD": "yyyy-mm-dd"}.get(s.get("date_format"), "dd/mm/yyyy")
    for st, v in rows_:
        try:
            dv = datetime.strptime(str(v[0])[:10], "%Y-%m-%d")
        except ValueError:
            dv = v[0]
        lab, bg, fg = W[st]
        ws.append([lab, dv] + v[1:7] + ([v[7]] if many else []))
        r = ws.max_row
        c = ws.cell(r, 1)
        c.fill = PatternFill("solid", fgColor=bg)
        c.font = Font(name="Calibri", size=10, bold=True, color=fg)
        ws.cell(r, 2).number_format = dfmt
        ws.cell(r, 7).number_format = "#,##0.00"
        if st == "missing":
            ws.cell(r, 8).value = "-"
    for i, w in enumerate((20, 12, 34, 13, 20, 18, 12, 44, 16), 1):
        ws.column_dimensions[ws.cell(hr, i).column_letter].width = w
    ws.freeze_panes = ws.cell(hr + 1, 1).coordinate
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    brand_xlsx(wb, s)
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=1):
        c = row[0]
        if c.fill is not None and c.fill.fill_type == "solid" and (c.fill.fgColor.rgb or "")[-6:] in ("E6F4EA", "FDE7E7", "F2F2F2"):
            c.alignment = Alignment(horizontal="center", vertical="center")
    out_name = os.path.splitext(rq["name"] or ("Lista" if pt else "List"))[0] + (" - resposta " if pt else " - reply ") + today.isoformat() + ".xlsx"
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue(), clean_part(out_name, " ") or "Lista.xlsx"


# ---------------------------------------------------------------- suppliers and clients (V1.5.1)
def _party_key(tax, name):
    t = normalize_tax(tax or "")
    return ("T" + t["key"]) if t else ("N" + plain(name or "").strip())


def parties_list():
    """Every supplier and client of the invoices: name, tax number, legal name, how many invoices, their total and
    the last date. Grouped by tax number (or by name when there is none)."""
    con = db()
    try:
        docs = rows(con.execute("SELECT id, kind, party_tax, party_name, total, doc_date FROM documents WHERE removed=0 AND family='invoice'"))
        sup = {r["tax_key"]: r for r in rows(con.execute("SELECT * FROM suppliers"))}
        owners = rows(con.execute("SELECT owner_name, owner_tax, updated FROM properties WHERE COALESCE(owner_name,'')<>''"))
    finally:
        con.close()
    out = {}
    for o in owners:                       # V4.2: a client of a project is a client even before any invoice (proposals, not accepted ones, old projects)
        k = _party_key(o.get("owner_tax"), o.get("owner_name"))
        if k == "N":
            continue
        g = out.setdefault(k, {"key": k, "tax": "", "names": {}, "count": 0, "total": 0.0, "last": "", "kinds": set()})
        t = normalize_tax(o.get("owner_tax") or "")
        if t:
            g["tax"] = t["display"]
        nm = (o.get("owner_name") or "").strip()
        if nm:
            g["names"][nm] = g["names"].get(nm, 0) + 1
        g["kinds"].add("income")
    for d in docs:
        k = _party_key(d.get("party_tax"), d.get("party_name"))
        if k == "N":
            continue
        g = out.setdefault(k, {"key": k, "tax": "", "names": {}, "count": 0, "total": 0.0, "last": "", "kinds": set()})
        t = normalize_tax(d.get("party_tax") or "")
        if t:
            g["tax"] = t["display"]
        nm = (d.get("party_name") or "").strip()
        if nm:
            g["names"][nm] = g["names"].get(nm, 0) + 1
        g["count"] += 1
        g["total"] += _num(d.get("total")) or 0
        g["last"] = max(g["last"], d.get("doc_date") or "")
        g["kinds"].add(d.get("kind"))
    for tk, r in sup.items():
        k = "T" + tk
        if k not in out:
            out[k] = {"key": k, "tax": normalize_tax(tk)["display"] if normalize_tax(tk) else tk, "names": {}, "count": 0, "total": 0.0, "last": "", "kinds": set()}
    res = []
    for k, g in out.items():
        sp = sup.get(k[1:]) if k.startswith("T") else None
        names = sorted(g["names"], key=lambda n: -g["names"][n])
        res.append({"key": k, "tax": g["tax"], "name": (sp or {}).get("short_name") or (names[0] if names else ""), "legal": (sp or {}).get("legal_name") or "",
                    "other_names": names[1:], "count": g["count"], "total": round(g["total"], 2), "last": g["last"],
                    "kinds": sorted(x for x in g["kinds"] if x)})
    res.sort(key=lambda x: plain(x["name"] or x["tax"]))
    return res


def party_save(key, name, legal="", tax="", apply=True):
    """Changes a supplier or client: the name used from now on, the legal name and the tax number. With apply, the
    invoices already filed take the new name and tax number in the program (their file names stay as they were)."""
    name, legal, tax = str(name or "").strip()[:80], str(legal or "").strip()[:200], str(tax or "").strip()
    if not name:
        raise ValueError("err_party")
    nt = normalize_tax(tax) if tax else None
    if tax and not nt:
        raise ValueError("err_tax")
    with lock:
        con = db()
        try:
            docs = rows(con.execute("SELECT id, party_tax, party_name FROM documents WHERE removed=0 AND family='invoice'"))
            mine = [d["id"] for d in docs if _party_key(d.get("party_tax"), d.get("party_name")) == key]
            old_tk = key[1:] if key.startswith("T") else ""
            if nt:
                if old_tk and old_tk != nt["key"]:
                    con.execute("DELETE FROM suppliers WHERE tax_key=?", (old_tk,))
                save_supplier(con, nt["key"], legal_name=legal or None, short_name=name, country=nt["country"])
            elif old_tk:
                con.execute("DELETE FROM suppliers WHERE tax_key=?", (old_tk,))
            if apply:                      # the clients of projects take the new name and tax number too
                for pr in rows(con.execute("SELECT id, owner_name, owner_tax FROM properties WHERE COALESCE(owner_name,'')<>''")):
                    if _party_key(pr.get("owner_tax"), pr.get("owner_name")) == key:
                        con.execute("UPDATE properties SET owner_name=?, owner_tax=?, updated=? WHERE id=?", (name, nt["display"] if nt else (tax or ""), now(), pr["id"]))
            if apply and mine:
                q = ",".join("?" * len(mine))
                con.execute(f"UPDATE documents SET party_name=?, party_tax=?, updated_at=? WHERE id IN ({q})",
                            [name, nt["display"] if nt else (tax or ""), now()] + mine)
            log(con, None, "party_changed", {"key": key, "name": name, "tax": tax, "invoices": len(mine) if apply else 0, "user": current_user()})
            con.commit()
            return {"changed": len(mine) if apply else 0, "key": _party_key(tax, name)}
        finally:
            con.close()


# ---------------------------------------------------------------- V3.1.0: production planning
# A project has a payment plan (lines of the fee, each due at signing, on a date or at delivery), shoot days (each
# with its location, call time and crew), deliverables (with the revision rounds the agreement includes) and a type
# (which documents it asks for). Everything is in the archive database next to the project.

PROD_SCHEMA = """
CREATE TABLE IF NOT EXISTS pay_plan(id INTEGER PRIMARY KEY, property_id INTEGER, sort INTEGER, label TEXT, pct TEXT, amount TEXT,
  due_kind TEXT, due TEXT, doc_id INTEGER, created TEXT);
CREATE TABLE IF NOT EXISTS shoot_days(id INTEGER PRIMARY KEY, property_id INTEGER, day TEXT, location TEXT, call_time TEXT,
  note TEXT, crew TEXT DEFAULT '[]', created TEXT);
CREATE TABLE IF NOT EXISTS deliverables(id INTEGER PRIMARY KEY, property_id INTEGER, sort INTEGER, name TEXT, version TEXT,
  rounds_used INTEGER DEFAULT 0, rounds_incl INTEGER DEFAULT 2, due TEXT, delivered TEXT, approved TEXT, note TEXT, created TEXT);
"""
DUE_KINDS = ("signing", "date", "shoot", "delivery")
PLAN_PRESETS = {
    "full": [("Payment", 100, "delivery")],
    "50_50": [("Deposit", 50, "signing"), ("Balance", 50, "delivery")],
    "30_40_30": [("Deposit", 30, "signing"), ("Shoot", 40, "shoot"), ("Balance", 30, "delivery")],
}
PLAN_LABELS = {"pt": {"Payment": "Pagamento", "Deposit": "Adiantamento", "Balance": "Restante", "Shoot": "Rodagem", "Month": "Mês"},
               "en": {"Payment": "Payment", "Deposit": "Deposit", "Balance": "Balance", "Shoot": "Shoot", "Month": "Month"},
               "fr": {"Payment": "Paiement", "Deposit": "Acompte", "Balance": "Solde", "Shoot": "Tournage", "Month": "Mois"}}
# Documents a type of project does not ask for. A simple shoot needs the agreement, the delivery and the invoice,
# not a shotlist or a call sheet.
DEFAULT_PTYPES = [
    {"key": "simple", "name": {"pt": "Rodagem simples", "en": "Simple shoot"},
     "off": ["guiao", "shotlist", "call_sheet", "autorizacao_local", "seguro", "reserva_material", "relatorio_producao", "backup_log",
             "notas_audio", "licenca_musica", "nda", "orcamento_fornecedor"]},
    {"key": "multi", "name": {"pt": "Produção com vários dias", "en": "Multi-day production"}, "off": []},
    {"key": "retainer", "name": {"pt": "Avença mensal", "en": "Monthly retainer"},
     "off": ["guiao", "autorizacao_local", "seguro", "relatorio_producao", "nda", "orcamento_fornecedor", "call_sheet"]},
]


def prod_tables(con):
    con.executescript(PROD_SCHEMA)
    if "paid_at" not in [r[1] for r in con.execute("PRAGMA table_info(pay_plan)")]:
        con.execute("ALTER TABLE pay_plan ADD COLUMN paid_at TEXT DEFAULT ''")
    if "post" not in [r[1] for r in con.execute("PRAGMA table_info(shoot_days)")]:
        con.execute("ALTER TABLE shoot_days ADD COLUMN post TEXT DEFAULT '{}'")        # V4.2: where each shoot day stands in post-production


def project_types(s=None):
    s = s or get_settings()
    own = s.get("project_types")
    lst = own if isinstance(own, list) and own else DEFAULT_PTYPES
    out = []
    for t in lst:
        if isinstance(t, dict) and t.get("key"):
            nm = t.get("name")
            out.append({"key": str(t["key"]), "name": nm if isinstance(nm, dict) else {"pt": str(nm or t["key"]), "en": str(nm or t["key"])},
                        "off": [k for k in (t.get("off") or []) if k in CHECK_KEYS]})
    return out


def ptype_off(key, s=None):
    for t in project_types(s):
        if t["key"] == key:
            return t["off"]
    return []


def apply_ptype(con, pid, new_key, old_key=None):
    """The documents a type does not ask for are marked Not applicable on the project (one marked by hand stays), and
    the starting tasks that only wait for those documents are removed."""
    s = get_settings()
    p = get_property(con, pid)
    if not p:
        return
    old_off = set(ptype_off(old_key, s)) if old_key else set()
    new_off = set(ptype_off(new_key, s))
    na = [k for k in (p.get("na") or []) if k not in old_off or k in new_off]
    na += [k for k in new_off if k not in na]
    con.execute("UPDATE properties SET na=?, ptype=? WHERE id=?", (json.dumps(na), new_key or "", pid))
    if new_off:
        q = ",".join("?" * len(new_off))
        con.execute(f"DELETE FROM tasks WHERE property_id=? AND COALESCE(done_at,'')='' AND doc_type IN ({q})", (pid, *new_off))


def _f(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _days(con, pid):
    out = []
    for r in rows(con.execute("SELECT * FROM shoot_days WHERE property_id=? ORDER BY day, id", (pid,))):
        try:
            r["crew"] = json.loads(r.get("crew") or "[]")
        except ValueError:
            r["crew"] = []
        try:
            r["post"] = json.loads(r.get("post") or "{}")
        except ValueError:
            r["post"] = {}
        out.append(r)
    return out


POST_STEPS = ("ingest", "selects", "rough", "final")


def set_day_post(pid, did, step, done):
    """V4.2: for a project with several shoot days, each day has its own post-production steps (footage ingested, selects, rough cut, final)."""
    if step not in POST_STEPS:
        raise ValueError("err_generic")
    with lock:
        con = db()
        try:
            r = con.execute("SELECT post FROM shoot_days WHERE id=? AND property_id=?", (int(did), pid)).fetchone()
            if not r:
                raise ValueError("err_not_found")
            try:
                post = json.loads(r[0] or "{}")
            except ValueError:
                post = {}
            if done:
                post[step] = date.today().isoformat()
            else:
                post.pop(step, None)
            con.execute("UPDATE shoot_days SET post=? WHERE id=?", (json.dumps(post), int(did)))
            plog(con, pid, "day_post", {"day": did, "step": step, "done": bool(done)})
            con.commit()
        finally:
            con.close()


def shoot_days(con, p):
    """The shoot days of a project. A project from before V3.1 with a shoot period gets its days from it once."""
    pid = p["id"]
    days = _days(con, pid)
    if not days and p.get("shoot_from") and not con.execute("SELECT 1 FROM audit WHERE action='days_seeded' AND doc_id=?", (-pid,)).fetchone():
        try:
            a = date.fromisoformat(p["shoot_from"])
            b = date.fromisoformat(p.get("shoot_to") or p["shoot_from"])
        except ValueError:
            a = b = None
        if a and b and 0 <= (b - a).days <= 30:
            d = a
            while d <= b:
                con.execute("INSERT INTO shoot_days(property_id, day, location, call_time, note, crew, created) VALUES(?,?,?,?,?,?,?)",
                            (pid, d.isoformat(), p.get("place") or "", "", "", "[]", now()))
                d += timedelta(days=1)
        con.execute("INSERT INTO audit(ts, doc_id, action, detail) VALUES(?,?,?,?)", (now(), -pid, "days_seeded", "{}"))
        con.commit()
        days = _days(con, pid)
    return days


def _sync_shoot_range(con, pid):
    """The project's shoot from/to follow its days, so the list, the reminders and the documents keep working."""
    r = con.execute("SELECT MIN(day), MAX(day) FROM shoot_days WHERE property_id=? AND COALESCE(day,'')<>''", (pid,)).fetchone()
    con.execute("UPDATE properties SET shoot_from=?, shoot_to=?, updated=? WHERE id=?", (r[0] or "", r[1] or "", now(), pid))


def _crew_key(c):
    return (normalize_tax(c.get("tax") or "", "PT") or {}).get("key") or name_key(c.get("name") or "")


def save_shoot_day(pid, d):
    day = str(d.get("day") or "").strip()
    if day:
        try:
            date.fromisoformat(day)
        except ValueError:
            raise ValueError("err_date")
    crew = []
    for c in d.get("crew") or []:
        if isinstance(c, dict) and str(c.get("name") or "").strip():
            crew.append({"name": str(c["name"]).strip()[:120], "tax": str(c.get("tax") or "").strip()[:40], "role": str(c.get("role") or "").strip()[:60]})
    vals = (day, str(d.get("location") or "").strip()[:200], str(d.get("call_time") or "").strip()[:20], str(d.get("note") or "").strip()[:1000],
            json.dumps(crew, ensure_ascii=False))
    with lock:
        con = db()
        try:
            if d.get("id"):
                con.execute("UPDATE shoot_days SET day=?, location=?, call_time=?, note=?, crew=? WHERE id=? AND property_id=?", vals + (int(d["id"]), pid))
                i = int(d["id"])
            else:
                i = con.execute("INSERT INTO shoot_days(day, location, call_time, note, crew, property_id, created) VALUES(?,?,?,?,?,?,?)",
                                vals + (pid, now())).lastrowid
            _sync_shoot_range(con, pid)
            plog(con, pid, "shoot_day", {"day": day})
            con.commit()
            return i
        finally:
            con.close()


def delete_shoot_day(pid, did):
    with lock:
        con = db()
        try:
            con.execute("DELETE FROM shoot_days WHERE id=? AND property_id=?", (did, pid))
            _sync_shoot_range(con, pid)
            con.commit()
        finally:
            con.close()


def booking_conflicts(con, pid=None):
    """Crew or gear (a supplier) booked on two open projects on the same day: {day_id: [{name, ref, title, project_id}]}."""
    open_ids = {p["id"]: p for p in list_properties(con, include_closed=False)}
    by = {}
    for r in con.execute("SELECT id, property_id, day, crew FROM shoot_days WHERE COALESCE(day,'')<>''"):
        if r[1] not in open_ids:
            continue
        try:
            crew = json.loads(r[3] or "[]")
        except ValueError:
            crew = []
        for c in crew:
            k = _crew_key(c)
            if k:
                by.setdefault((r[2], k), []).append((r[0], r[1], c.get("name") or ""))
    out = {}
    for (day, k), lst in by.items():
        projects = {x[1] for x in lst}
        if len(projects) < 2:
            continue
        for did, p_id, name in lst:
            if pid and p_id != pid:
                continue
            out.setdefault(did, []).extend({"name": name, "project_id": o, "ref": open_ids[o]["ref"], "title": open_ids[o].get("address") or ""}
                                           for o in sorted(projects) if o != p_id)
    return out


def plan_lines(con, p, s=None):
    """The payment plan of a project with the value of each line, its due date and where it stands. An income invoice
    of the project is matched to the lines in order (a line linked by hand keeps its invoice)."""
    s = s or get_settings()
    fee = _f(p.get("price")) or 0
    lines = rows(con.execute("SELECT * FROM pay_plan WHERE property_id=? ORDER BY sort, id", (p["id"],)))
    inv = [d for d in property_invoices(con, p["id"]) if d["kind"] == "income" and (d.get("doc_type") or "") != "credit_note"]
    inv.sort(key=lambda d: (d.get("doc_date") or "", d["id"]))
    used = {l["doc_id"] for l in lines if l.get("doc_id")}
    free = [d for d in inv if d["id"] not in used]
    by_id = {d["id"]: d for d in inv}
    days = [d["day"] for d in _days(con, p["id"]) if d.get("day")]
    signed = [d.get("doc_date") for d in property_docs(con, p["id"]) if d.get("doc_type") in ("contrato", "adjudicacao") and d.get("doc_date")]
    today = date.today().isoformat()
    out = []
    for l in lines:
        v = _f(l.get("amount"))
        if v is None and _f(l.get("pct")) is not None:
            v = round(fee * _f(l["pct"]) / 100, 2)
        d = by_id.get(l["doc_id"]) if l.get("doc_id") else (free.pop(0) if free else None)
        due = {"date": l.get("due") or "", "signing": min(signed) if signed else "", "shoot": days[0] if days else "",
               "delivery": p.get("delivery_date") or ""}.get(l.get("due_kind") or "date", l.get("due") or "")
        st = "paid" if l.get("paid_at") or (d and int(d.get("paid") or 0)) else "invoiced" if d else "late" if due and due < today else "planned"
        out.append(dict(l, value=v or 0, due_date=due, state=st, invoice={"id": d["id"], "number": d.get("number") or "", "date": d.get("doc_date") or "",
                                                                             "total": d.get("total") or ""} if d else None))
    return out


def save_plan(pid, lines):
    clean = []
    for i, l in enumerate(lines or []):
        if not isinstance(l, dict):
            continue
        kind = l.get("due_kind") if l.get("due_kind") in DUE_KINDS else "date"
        due = str(l.get("due") or "").strip()
        if due:
            try:
                date.fromisoformat(due)
            except ValueError:
                raise ValueError("err_date")
        pct, amt = str(l.get("pct") or "").strip().replace("%", ""), str(l.get("amount") or "").strip()
        if amt:
            amt = _money_field(amt)
        if pct and _f(pct) is None:
            raise ValueError("err_total")
        clean.append((i, str(l.get("label") or "").strip()[:80], pct, amt, kind, due, int(l["doc_id"]) if l.get("doc_id") else None,
                      int(l["id"]) if l.get("id") else 0))
    with lock:
        con = db()
        try:
            old = {r["id"]: r for r in rows(con.execute("SELECT * FROM pay_plan WHERE property_id=?", (pid,)))}
            keep = {c[7] for c in clean if c[7] in old}
            for oid in set(old) - keep:                     # a line that is gone takes its tasks' link with it
                con.execute("UPDATE tasks SET link_kind='', link_id=0 WHERE link_kind='plan' AND link_id=?", (oid,))
                con.execute("DELETE FROM pay_plan WHERE id=?", (oid,))
            for c in clean:
                if c[7] in old:                            # same line: the id, the paid mark and the tasks stay
                    con.execute("UPDATE pay_plan SET sort=?, label=?, pct=?, amount=?, due_kind=?, due=?, doc_id=? WHERE id=?", c[:7] + (c[7],))
                else:
                    con.execute("INSERT INTO pay_plan(property_id, sort, label, pct, amount, due_kind, due, doc_id, created) VALUES(?,?,?,?,?,?,?,?,?)",
                                (pid,) + c[:7] + (now(),))
            plog(con, pid, "pay_plan", {"lines": len(clean)})
            con.commit()
        finally:
            con.close()


def preset_plan(preset, lang="en", months=0, start=""):
    L = PLAN_LABELS.get(lang[:2], PLAN_LABELS["en"])
    if preset == "monthly":
        n = max(1, min(36, int(months or 3)))
        try:
            d0 = date.fromisoformat(start)
        except ValueError:
            d0 = date.today().replace(day=1)
        out = []
        for i in range(n):
            y, m = d0.year + (d0.month - 1 + i) // 12, (d0.month - 1 + i) % 12 + 1
            out.append({"label": "%s %d" % (L["Month"], i + 1), "pct": str(round(100 / n, 4)).rstrip("0").rstrip("."), "due_kind": "date",
                        "due": date(y, m, min(d0.day, 28)).isoformat()})
        return out
    return [{"label": L[a], "pct": str(b), "due_kind": c} for a, b, c in PLAN_PRESETS.get(preset, [])]


def deliverables(con, pid):
    return rows(con.execute("SELECT * FROM deliverables WHERE property_id=? ORDER BY sort, id", (pid,)))


def save_deliverable(pid, d):
    def dt(k):
        v = str(d.get(k) or "").strip()
        if v:
            date.fromisoformat(v)
        return v
    try:
        vals = (str(d.get("name") or "").strip()[:160], str(d.get("version") or "").strip()[:40], max(0, int(d.get("rounds_used") or 0)),
                max(0, int(d.get("rounds_incl") if d.get("rounds_incl") not in (None, "") else get_settings().get("rounds_included", 2))),
                dt("due"), dt("delivered"), dt("approved"), str(d.get("note") or "").strip()[:500], str(d.get("link") or "").strip()[:300], str(d.get("sent_to") or "").strip()[:160])
    except ValueError:
        raise ValueError("err_date")
    if not vals[0]:
        raise ValueError("err_required")
    with lock:
        con = db()
        try:
            if d.get("id"):
                con.execute("UPDATE deliverables SET name=?, version=?, rounds_used=?, rounds_incl=?, due=?, delivered=?, approved=?, note=?, link=?, sent_to=? "
                            "WHERE id=? AND property_id=?", vals + (int(d["id"]), pid))
                i = int(d["id"])
            else:
                n = con.execute("SELECT COUNT(*) FROM deliverables WHERE property_id=?", (pid,)).fetchone()[0]
                i = con.execute("INSERT INTO deliverables(name, version, rounds_used, rounds_incl, due, delivered, approved, note, link, sent_to, property_id, sort, created) "
                                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", vals + (pid, n, now())).lastrowid
            plog(con, pid, "deliverable", {"name": vals[0]})
            con.commit()
            return i
        finally:
            con.close()


def delete_deliverable(pid, did):
    with lock:
        con = db()
        try:
            con.execute("DELETE FROM deliverables WHERE id=? AND property_id=?", (did, pid))
            con.commit()
        finally:
            con.close()


def production_alerts(con, p, today):
    """Payment lines due within 7 days or late and not invoiced, shoot days within 7 days, crew booked twice."""
    out = []
    base = {"property_id": p["id"], "ref": p["ref"], "address": p.get("address") or ""}
    for l in plan_lines(con, p):
        if l["state"] in ("planned", "late") and l["due_date"]:
            try:
                left = (date.fromisoformat(l["due_date"]) - today).days
            except ValueError:
                continue
            if left <= 7:
                out.append(dict(base, kind="payment", task=l.get("label") or "", amount=l["value"], expires=l["due_date"], left=left,
                                state="expired" if left < 0 else "soon"))
    for d in _days(con, p["id"]):
        try:
            left = (date.fromisoformat(d["day"]) - today).days
        except (TypeError, ValueError):
            continue
        if 0 <= left <= 7:
            out.append(dict(base, kind="shoot", expires=d["day"], left=left, state="soon", task=d.get("location") or ""))
    return out


# ---------------------------------------------------------------- V3.2.0: calendar
CAL_KINDS = ("shoot", "meeting", "due", "payment", "delivery", "deliv", "deadline", "task", "tax", "other")
# The program's own events (a shoot, a meeting, an invoice due, a payment, a delivery, a deadline, a note) can be linked to a
# project or stand alone. They are shown with the dates that already live in the projects.
CAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS cal_events(id INTEGER PRIMARY KEY, property_id INTEGER, kind TEXT, title TEXT, day TEXT, end_day TEXT,
  start_time TEXT, end_time TEXT, note TEXT, done INTEGER DEFAULT 0, created TEXT);
"""
CAL_OWN = ("shoot", "meeting", "due", "payment", "delivery", "deadline", "other")


def calendar_events(frm, to, s=None, only=None):
    """Everything with a date between frm and to (ISO): shoot days, project deliveries, deliverables due, payment
    lines, open tasks with a due date and tax deadlines. Each event says which project and tab it opens."""
    s = s or get_settings()
    out = []
    con = db(s)
    try:
        props = {p["id"]: p for p in list_properties(con, include_closed=True)}
        clash = booking_conflicts(con)
        inr = lambda d: bool(d) and frm <= d[:10] <= to
        for r in rows(con.execute("SELECT * FROM cal_events")):
            p = props.get(r["property_id"]) or {}
            end = r.get("end_day") or r["day"]
            if r["day"] and r["day"][:10] <= to and (end or r["day"])[:10] >= frm and (not only or r["property_id"] == only):
                out.append({"pid": p.get("id"), "ref": p.get("ref") or "", "title": p.get("address") or "", "client": p.get("owner_name") or "", "closed": False,
                            "kind": r["kind"] if r["kind"] in CAL_OWN else "other", "src": "event", "id": r["id"], "date": r["day"][:10], "end_day": r.get("end_day") or "",
                            "call_time": r.get("start_time") or "", "end_time": r.get("end_time") or "", "label": r["title"] or "", "note": r.get("note") or "",
                            "done": bool(r.get("done")), "tab": "cal"})
        for p in props.values():
            if only and p["id"] != only:
                continue
            base = {"pid": p["id"], "ref": p["ref"], "title": p.get("address") or "", "client": p.get("owner_name") or "", "closed": p.get("state") != "open"}
            for i, d in enumerate(shoot_days(con, p)):
                if inr(d.get("day")):
                    out.append(dict(base, kind="shoot", src="shoot", date=d["day"], id=d["id"], tab="days", n=i + 1, location=d.get("location") or "", call_time=d.get("call_time") or "",
                                    note=d.get("note") or "", crew=d.get("crew") or [], clash=clash.get(d["id"], [])))
            if inr(p.get("delivery_date")):
                out.append(dict(base, kind="delivery", src="delivery", id=p["id"], date=p["delivery_date"], tab="deliv"))
            for d in deliverables(con, p["id"]):
                if inr(d.get("due")) and not d.get("delivered"):
                    out.append(dict(base, kind="deliv", src="deliverable", id=d["id"], date=d["due"], tab="deliv", label=d.get("name") or ""))
            for l in plan_lines(con, p, s):
                if inr(l.get("due_date")):
                    out.append(dict(base, kind="payment", src="plan", id=l["id"], fixed=(l.get("due_kind") or "date") == "date", date=l["due_date"], tab="expenses", label=l.get("label") or "", amount=l["value"],
                                    currency=p.get("currency") or "", state=l["state"]))
        for p in props.values():                 # invoices issued (income or expense) of each open project, paid or not
            if only and p["id"] != only or p.get("state") != "open" or p.get("archived_year"):
                continue
            for d in property_invoices(con, p["id"]):
                if inr(d.get("doc_date")):
                    paid = bool(int(d.get("paid") or 0))
                    out.append({"pid": p["id"], "ref": p["ref"], "title": p.get("address") or "", "client": p.get("owner_name") or "", "closed": False, "kind": "payment" if paid else "due",
                                "src": "invoice", "id": d["id"], "date": d["doc_date"], "tab": "expenses", "done": paid, "state": "paid" if paid else "",
                                "label": ("Invoice " if d.get("kind") == "income" else "Expense ") + (d.get("number") or "") + " " + (d.get("total") or "")})
        for r in con.execute("SELECT id, property_id, title, due, stage FROM tasks WHERE COALESCE(done_at,'')='' AND COALESCE(due,'')<>''"):
            p = props.get(r[1])
            if p and inr(r[3]) and p.get("state") == "open" and (not only or p["id"] == only):
                out.append({"pid": p["id"], "ref": p["ref"], "title": p.get("address") or "", "client": p.get("owner_name") or "", "closed": False,
                            "kind": "task", "src": "task", "id": r[0], "date": r[3][:10], "tab": r[4] or "", "label": r[2] or ""})
    finally:
        con.close()
    if EXTRA_ALERTS and not only:
        try:
            for a in EXTRA_ALERTS() or []:
                if a.get("kind") == "tax" and inr(a.get("expires")):
                    out.append({"pid": None, "ref": a.get("ref") or "", "title": a.get("address") or "", "kind": "tax", "date": a["expires"][:10], "tab": "taxes", "closed": False})
        except Exception as e:
            print("calendar: tax deadlines not read", repr(e), flush=True)
    order = {k: i for i, k in enumerate(CAL_KINDS)}
    out.sort(key=lambda e: (e["date"], order.get(e["kind"], 9), e.get("call_time") or "", e.get("ref") or ""))
    return out


def calendar_ics(events, lang="en"):
    """An .ics file (all-day events) that a phone, Google Calendar or Outlook can import."""
    names = {"pt": {"shoot": "Rodagem", "delivery": "Entrega", "deliv": "Entregável", "payment": "Pagamento", "task": "Tarefa", "tax": "Prazo fiscal", "meeting": "Reunião", "due": "A vencer", "deadline": "Prazo", "other": ""},
             "en": {"shoot": "Shoot", "delivery": "Delivery", "deliv": "Deliverable", "payment": "Payment", "task": "Task", "tax": "Tax deadline", "meeting": "Meeting", "due": "Due", "deadline": "Deadline", "other": ""}}
    N = names.get(lang[:2], names["en"])

    def esc(t):
        return str(t or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    def fold(line):
        b = line.encode("utf-8")
        if len(b) <= 74:
            return line
        parts, cur = [], ""
        for ch in line:
            if len((cur + ch).encode("utf-8")) > 73:
                parts.append(cur)
                cur = " " + ch
            else:
                cur += ch
        parts.append(cur)
        return "\r\n".join(parts)
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Eiger Visuals//Production Studio//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Production Studio"]
    for i, e in enumerate(events):
        d = e["date"].replace("-", "")
        nxt = (date.fromisoformat((e.get("end_day") or e["date"])[:10]) + timedelta(days=1)).strftime("%Y%m%d")
        what = e.get("label") or ""
        if e.get("src") == "event":
            what = (N.get(e["kind"], "") + ": " if N.get(e["kind"]) else "") + what
        elif e["kind"] == "shoot":
            what = "%s %d" % (N["shoot"], e.get("n") or 1) + (" | " + e["location"] if e.get("location") else "") + (" | " + e["call_time"] if e.get("call_time") else "")
        elif e["kind"] == "payment" and e.get("amount") is not None:
            what = "%s: %s %s %s" % (N["payment"], what, ("%.2f" % (e.get("amount") or 0)), e.get("currency") or "")
        else:
            what = N.get(e["kind"], e["kind"]) + (": " + what if what else "")
        summ = "%s | %s %s" % (what, e.get("ref") or "", e.get("title") or "")
        desc = "\n".join(x for x in [e.get("client") or "", ", ".join(c.get("name", "") + (" (" + c["role"] + ")" if c.get("role") else "") for c in e.get("crew") or []), e.get("note") or ""] if x)
        uid = "%s-%s-%s-%s@productionstudio" % (e["kind"], e.get("id") or e.get("pid") or "x", d, i)
        lines += ["BEGIN:VEVENT", "UID:" + uid, "DTSTAMP:" + stamp, "DTSTART;VALUE=DATE:" + d, "DTEND;VALUE=DATE:" + nxt, fold("SUMMARY:" + esc(summ))]
        if e.get("location"):
            lines.append(fold("LOCATION:" + esc(e["location"])))
        if desc:
            lines.append(fold("DESCRIPTION:" + esc(desc)))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _cal_day(v, required=True):
    v = str(v or "").strip()
    if not v:
        if required:
            raise ValueError("err_date")
        return ""
    try:
        date.fromisoformat(v)
    except ValueError:
        raise ValueError("err_date")
    return v


def save_cal_event(d):
    kind = d.get("kind") if d.get("kind") in CAL_OWN else "other"
    day = _cal_day(d.get("day"))
    end = _cal_day(d.get("end_day"), False)
    if end and end < day:
        end = day
    title = str(d.get("title") or "").strip()[:200]
    if not title:
        raise ValueError("err_title")
    pid = d.get("property_id")
    pid = int(pid) if str(pid or "").strip() not in ("", "0", "None", "null") else None
    vals = (pid, kind, title, day, end, str(d.get("start_time") or "").strip()[:8], str(d.get("end_time") or "").strip()[:8],
            str(d.get("note") or "").strip()[:2000], 1 if d.get("done") else 0)
    with lock:
        con = db()
        try:
            if pid is not None and not con.execute("SELECT 1 FROM properties WHERE id=?", (pid,)).fetchone():
                raise ValueError("err_project")
            if d.get("id"):
                con.execute("UPDATE cal_events SET property_id=?, kind=?, title=?, day=?, end_day=?, start_time=?, end_time=?, note=?, done=? WHERE id=?", vals + (int(d["id"]),))
                i = int(d["id"])
            else:
                i = con.execute("INSERT INTO cal_events(property_id, kind, title, day, end_day, start_time, end_time, note, done, created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                vals + (now(),)).lastrowid
            con.commit()
            return i
        finally:
            con.close()


def delete_cal_event(i):
    with lock:
        con = db()
        try:
            con.execute("DELETE FROM cal_events WHERE id=?", (int(i),))
            con.commit()
        finally:
            con.close()


def calendar_move(source, i, day):
    """Drag to another day: own events, shoot days, deliverables, the delivery date, tasks and payment lines on a fixed date."""
    day = _cal_day(day)
    i = int(i)
    with lock:
        con = db()
        try:
            if source == "event":
                r = con.execute("SELECT day, end_day FROM cal_events WHERE id=?", (i,)).fetchone()
                if not r:
                    raise ValueError("err_missing")
                end = ""
                if r["end_day"]:
                    end = (date.fromisoformat(day) + (date.fromisoformat(r["end_day"]) - date.fromisoformat(r["day"]))).isoformat()
                con.execute("UPDATE cal_events SET day=?, end_day=? WHERE id=?", (day, end, i))
            elif source == "shoot":
                r = con.execute("SELECT property_id FROM shoot_days WHERE id=?", (i,)).fetchone()
                if not r:
                    raise ValueError("err_missing")
                con.execute("UPDATE shoot_days SET day=? WHERE id=?", (day, i))
                _sync_shoot_range(con, r[0])
            elif source == "deliverable":
                con.execute("UPDATE deliverables SET due=? WHERE id=?", (day, i))
            elif source == "delivery":
                con.execute("UPDATE properties SET delivery_date=? WHERE id=?", (day, i))
            elif source == "plan":
                con.execute("UPDATE pay_plan SET due_kind='date', due=? WHERE id=?", (day, i))
            elif source == "task":
                con.execute("UPDATE tasks SET due=? WHERE id=?", (day, i))
            else:
                raise ValueError("err_move")
            con.commit()
        finally:
            con.close()


# ---------------------------------------------------------------- V3.11.0: leads, acceptance, time, mileage, money, crew, templates, reports
STUDIO_SCHEMA = """
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, company TEXT, contact TEXT DEFAULT '', email TEXT DEFAULT '', phone TEXT DEFAULT '',
  language TEXT DEFAULT 'en', market TEXT DEFAULT '', source TEXT DEFAULT '', status TEXT DEFAULT 'new', next_follow TEXT DEFAULT '',
  value TEXT DEFAULT '', note TEXT DEFAULT '', property_id INTEGER DEFAULT 0, last_contact TEXT DEFAULT '', created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS lead_log(id INTEGER PRIMARY KEY, lead_id INTEGER, ts TEXT, kind TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS time_entries(id INTEGER PRIMARY KEY, property_id INTEGER, day TEXT, hours REAL, kind TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY, property_id INTEGER DEFAULT 0, day TEXT, from_place TEXT DEFAULT '', to_place TEXT DEFAULT '',
  km REAL DEFAULT 0, round_trip INTEGER DEFAULT 0, note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS recurring(id INTEGER PRIMARY KEY, client TEXT, tax TEXT DEFAULT '', property_id INTEGER DEFAULT 0, label TEXT, amount TEXT,
  currency TEXT DEFAULT 'EUR', every TEXT DEFAULT 'monthly', day INTEGER DEFAULT 1, start TEXT, end TEXT DEFAULT '', last_period TEXT DEFAULT '',
  lang TEXT DEFAULT 'en', note TEXT DEFAULT '', active INTEGER DEFAULT 1, created TEXT);
CREATE TABLE IF NOT EXISTS crew(id INTEGER PRIMARY KEY, name TEXT, role TEXT DEFAULT '', phone TEXT DEFAULT '', email TEXT DEFAULT '', rate TEXT DEFAULT '',
  kit TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS gear(id INTEGER PRIMARY KEY, name TEXT, kit TEXT DEFAULT '', qty INTEGER DEFAULT 1, note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS proj_templates(id INTEGER PRIMARY KEY, name TEXT, ptype TEXT DEFAULT '', plan TEXT DEFAULT '[]', crew TEXT DEFAULT '[]',
  deliverables TEXT DEFAULT '[]', tasks TEXT DEFAULT '[]', gear_kit TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS dunning(id INTEGER PRIMARY KEY, doc_id INTEGER, ts TEXT, level INTEGER);
CREATE TABLE IF NOT EXISTS own_revenue(id INTEGER PRIMARY KEY, property_id INTEGER, day TEXT, source TEXT DEFAULT '', amount TEXT DEFAULT '', currency TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT);
CREATE TABLE IF NOT EXISTS owner_moves(id INTEGER PRIMARY KEY, entity TEXT, day TEXT, kind TEXT, amount TEXT DEFAULT '', note TEXT DEFAULT '', created TEXT);
"""


def studio_cols(con):
    """Columns the version adds to older tables."""
    def add(table, col, ddl):
        if col not in [r[1] for r in con.execute("PRAGMA table_info(%s)" % table)]:
            con.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, col, ddl))
    add("properties", "accepted_at", "TEXT DEFAULT ''")
    add("properties", "valid_until", "TEXT DEFAULT ''")
    add("properties", "crew_default", "TEXT DEFAULT '[]'")
    add("properties", "gear_kit", "TEXT DEFAULT ''")
    add("documents", "signed_at", "TEXT DEFAULT ''")
    add("deliverables", "link", "TEXT DEFAULT ''")
    add("deliverables", "sent_to", "TEXT DEFAULT ''")


def _today():
    return date.today()


def _d(v, empty_ok=True):
    v = str(v or "").strip()
    if not v:
        if empty_ok:
            return ""
        raise ValueError("err_date")
    try:
        date.fromisoformat(v)
    except ValueError:
        raise ValueError("err_date")
    return v


def _studio(fn):
    """Runs fn(con) in the lock with a connection and commits."""
    with lock:
        con = db()
        try:
            r = fn(con)
            con.commit()
            return r
        finally:
            con.close()


# ---- leads
LEAD_STATUS = ("new", "contacted", "replied", "meeting", "proposal", "won", "lost")
LEAD_KINDS = ("email", "call", "meeting", "reply", "note")


def _lead_out(con, r, today):
    d = dict(r)
    d["due"] = bool(d["next_follow"]) and d["next_follow"] <= today.isoformat() and d["status"] not in ("won", "lost")
    d["days_since"] = (today - date.fromisoformat(d["last_contact"])).days if d.get("last_contact") else None
    return d


def leads_sync(con):
    """A lead linked to a project is won when the client accepted it and lost when the project was declined."""
    for r in con.execute("SELECT l.id, l.status, p.accepted_at, p.state FROM leads l JOIN properties p ON p.id=l.property_id WHERE l.property_id>0"):
        want = "won" if r["accepted_at"] else "lost" if r["state"] == "declined" else None
        if want and r["status"] != want:
            con.execute("UPDATE leads SET status=?, next_follow='', updated=? WHERE id=?", (want, now(), r["id"]))
            con.execute("INSERT INTO lead_log(lead_id, ts, kind, text) VALUES(?,?,?,?)", (r["id"], now(), "status", want))


def leads_list(show="open"):
    con = db()
    try:
        _studio_write(con, leads_sync)
        today = _today()
        out = [_lead_out(con, r, today) for r in con.execute("SELECT * FROM leads ORDER BY CASE WHEN next_follow='' THEN 1 ELSE 0 END, next_follow, company COLLATE NOCASE")]
    finally:
        con.close()
    if show == "open":
        out = [x for x in out if x["status"] not in ("won", "lost")]
    elif show in ("won", "lost"):
        out = [x for x in out if x["status"] == show]
    return out


def _studio_write(con, fn):
    fn(con)
    con.commit()


def lead_get(lid):
    con = db()
    try:
        r = con.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
        if not r:
            raise ValueError("err_not_found")
        d = _lead_out(con, r, _today())
        d["log"] = rows(con.execute("SELECT * FROM lead_log WHERE lead_id=? ORDER BY ts DESC, id DESC", (lid,)))
        return d
    finally:
        con.close()


def save_lead(d):
    company = str(d.get("company") or "").strip()[:160]
    if not company:
        raise ValueError("err_required")
    status = d.get("status") if d.get("status") in LEAD_STATUS else "new"
    lang = d.get("language") if d.get("language") in ("en", "fr", "pt", "es") else "en"
    vals = (company, str(d.get("contact") or "").strip()[:120], str(d.get("email") or "").strip()[:160], str(d.get("phone") or "").strip()[:60], lang,
            str(d.get("market") or "").strip()[:20], str(d.get("source") or "").strip()[:80], status, _d(d.get("next_follow")),
            str(d.get("value") or "").strip()[:30], str(d.get("note") or "").strip()[:2000])

    def go(con):
        if d.get("id"):
            con.execute("UPDATE leads SET company=?, contact=?, email=?, phone=?, language=?, market=?, source=?, status=?, next_follow=?, value=?, note=?, updated=? WHERE id=?",
                        vals + (now(), int(d["id"])))
            return int(d["id"])
        return con.execute("INSERT INTO leads(company, contact, email, phone, language, market, source, status, next_follow, value, note, created, updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           vals + (now(), now())).lastrowid
    return _studio(go)


def delete_lead(lid):
    def go(con):
        con.execute("DELETE FROM lead_log WHERE lead_id=?", (lid,))
        con.execute("DELETE FROM leads WHERE id=?", (lid,))
    _studio(go)


def lead_log_add(lid, kind, text, follow_days=None, status=None):
    """Writes down an email, a call, a meeting or a reply. Contact moves a new lead to Contacted, a reply to Replied, and the next follow-up
    is set (7 days by default) unless the lead is already a proposal, won or lost."""
    kind = kind if kind in LEAD_KINDS else "note"
    s = get_settings()
    n = int(follow_days if follow_days not in (None, "") else (s.get("followup_days") or 7))

    def go(con):
        r = con.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
        if not r:
            raise ValueError("err_not_found")
        con.execute("INSERT INTO lead_log(lead_id, ts, kind, text) VALUES(?,?,?,?)", (lid, now(), kind, str(text or "").strip()[:2000]))
        st, nf, lc = r["status"], r["next_follow"], r["last_contact"]
        if kind in ("email", "call", "meeting", "reply"):
            lc = _today().isoformat()
        if status in LEAD_STATUS:
            st = status
        elif kind == "reply" and st in ("new", "contacted"):
            st = "replied"
        elif kind == "meeting" and st in ("new", "contacted", "replied"):
            st = "meeting"
        elif kind in ("email", "call") and st == "new":
            st = "contacted"
        if st in ("won", "lost"):
            nf = ""
        elif st != "proposal" and kind != "note":
            nf = (_today() + timedelta(days=max(0, n))).isoformat()
        con.execute("UPDATE leads SET status=?, next_follow=?, last_contact=?, updated=? WHERE id=?", (st, nf, lc, now(), lid))
    _studio(go)


def lead_link(lid, pid):
    """The lead got a proposal: it is linked to the project and set to Proposal."""
    def go(con):
        con.execute("UPDATE leads SET property_id=?, status=CASE WHEN status IN ('won','lost') THEN status ELSE 'proposal' END, next_follow='', updated=? WHERE id=?", (pid, now(), lid))
        con.execute("INSERT INTO lead_log(lead_id, ts, kind, text) VALUES(?,?,?,?)", (lid, now(), "status", "proposal"))
    _studio(go)


def lead_by_company(name):
    con = db()
    try:
        r = con.execute("SELECT id FROM leads WHERE LOWER(company)=LOWER(?) AND status NOT IN ('won','lost') ORDER BY id DESC", (str(name or "").strip(),)).fetchone()
        return r[0] if r else 0
    finally:
        con.close()


_FOLLOW = {
    "en": ("Following up on my email", "Hello {name},\n\nI am coming back to my message of {date}. Did you get a chance to look at it?\n\nIf now is not a good time, just tell me and I will get back to you later.\n\nKind regards,\n{sig}"),
    "fr": ("Suite à mon message", "Bonjour {name},\n\nJe reviens vers vous au sujet de mon message du {date}. Avez-vous pu y jeter un œil ?\n\nSi le moment n'est pas le bon, dites-le moi simplement et je reviendrai plus tard.\n\nBien cordialement,\n{sig}"),
    "pt": ("Seguimento da minha mensagem", "Olá {name},\n\nVolto à minha mensagem de {date}. Teve oportunidade de a ver?\n\nSe agora não for o momento, diga-me e volto a contactá-lo mais tarde.\n\nCom os melhores cumprimentos,\n{sig}"),
    "es": ("Seguimiento de mi mensaje", "Hola {name},\n\nVuelvo sobre mi mensaje del {date}. ¿Ha podido echarle un vistazo?\n\nSi ahora no es buen momento, dígamelo y vuelvo a escribirle más tarde.\n\nUn cordial saludo,\n{sig}"),
}
_FOLLOW_GREET = {"en": "there", "fr": "", "pt": "", "es": ""}


def lead_draft(lid, sig=""):
    """A short follow-up in the language of the lead. The first message is written by hand from the visual audit; this one only asks."""
    lead = lead_get(lid)
    lang = lead.get("language") if lead.get("language") in _FOLLOW else "en"
    subj, body = _FOLLOW[lang]
    name = (lead.get("contact") or "").strip() or _FOLLOW_GREET[lang]
    last = next((l for l in lead["log"] if l["kind"] == "email"), None)
    when = (last["ts"] if last else lead.get("last_contact") or "")[:10]
    body = body.format(name=name, date=when or "", sig=sig or "Eiger Visuals").replace("Hello ,", "Hello,").replace("Bonjour ,", "Bonjour,").replace("Olá ,", "Olá,").replace("Hola ,", "Hola,")
    body = body.replace(" of .", ".").replace(" du .", ".").replace(" de .", ".").replace(" del .", ".")
    return {"to": lead.get("email") or "", "subject": subj, "body": body, "language": lang}


# ---- acceptance, validity, signed copies
def accept_project(pid, day="", offers=None):
    """The client accepted the proposal: the project is Confirmed, the date is written down and the linked lead is won. The result says what the
    acceptance still needs: the agreement, the release, a payment plan and a signed copy."""
    day = _d(day) or _today().isoformat()

    def go(con):
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        if p.get("archived_year") or p["state"] != "open":
            raise ValueError("err_archived")
        con.execute("UPDATE properties SET accepted_at=?, updated=? WHERE id=?", (day, now(), pid))
        st = stages_of(p)
        if "confirmado" in st and st.index(p["stage"]) < st.index("confirmado"):
            con.execute("UPDATE properties SET stage='confirmado' WHERE id=?", (pid,))
            plog(con, pid, "stage", {"from": p["stage"], "to": "confirmado", "auto": True})
        plog(con, pid, "accepted", {"day": day})
        leads_sync(con)
    _studio(go)
    return acceptance(pid)


def unaccept_project(pid):
    _studio(lambda con: con.execute("UPDATE properties SET accepted_at='' WHERE id=?", (pid,)))


def sign_document(doc_id, signed):
    def go(con):
        r = con.execute("SELECT id, property_id FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
        if not r:
            raise ValueError("err_not_found")
        con.execute("UPDATE documents SET signed_at=? WHERE id=?", (_today().isoformat() if signed else "", doc_id))
        if r["property_id"]:
            plog(con, r["property_id"], "signed" if signed else "unsigned", {"doc": doc_id})
    _studio(go)


SIGNABLE = ("proposta", "contrato", "release", "adjudicacao")


def acceptance(pid):
    """What the acceptance of a project looks like: when, which documents need a signature and have it, and what is still to make."""
    con = db()
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        docs = [d for d in property_docs(con, pid) if d.get("doc_type") in SIGNABLE]
        docs = [{"id": d["id"], "doc_type": d["doc_type"], "number": d.get("number") or "", "date": d.get("doc_date") or "", "signed_at": d.get("signed_at") or "",
                 "name": os.path.basename(d.get("rel_path") or "")} for d in docs]
        have = {d["doc_type"] for d in docs}
        plan = con.execute("SELECT COUNT(*) FROM pay_plan WHERE property_id=?", (pid,)).fetchone()[0]
        return {"accepted_at": p.get("accepted_at") or "", "valid_until": p.get("valid_until") or "", "docs": docs,
                "need": {"agreement": "contrato" not in have, "release": "release" not in have, "plan": plan == 0,
                         "signed": any(not d["signed_at"] for d in docs if d["doc_type"] in ("contrato", "release", "proposta"))},
                "expired": bool(p.get("valid_until")) and p["valid_until"] < _today().isoformat() and not p.get("accepted_at") and p["state"] == "open"}
    finally:
        con.close()


def set_valid_until(pid, day):
    _studio(lambda con: con.execute("UPDATE properties SET valid_until=? WHERE id=?", (_d(day), pid)))


# ---- time and mileage
def _hours(v):
    try:
        h = float(str(v).replace(",", "."))
    except ValueError:
        raise ValueError("err_hours")
    if h <= 0 or h > 24:
        raise ValueError("err_hours")
    return round(h, 2)


def save_time(pid, d):
    h, day = _hours(d.get("hours")), _d(d.get("day"), False)

    def go(con):
        if not get_property(con, pid):
            raise ValueError("err_not_found")
        v = (day, h, str(d.get("kind") or "").strip()[:40], str(d.get("note") or "").strip()[:300])
        if d.get("id"):
            con.execute("UPDATE time_entries SET day=?, hours=?, kind=?, note=? WHERE id=? AND property_id=?", v + (int(d["id"]), pid))
            return int(d["id"])
        return con.execute("INSERT INTO time_entries(day, hours, kind, note, property_id, created) VALUES(?,?,?,?,?,?)", v + (pid, now())).lastrowid
    return _studio(go)


def delete_time(pid, tid):
    _studio(lambda con: con.execute("DELETE FROM time_entries WHERE id=? AND property_id=?", (tid, pid)))


def time_summary(con, pid, s=None):
    s = s or get_settings()
    rate = _num(s.get("hourly_rate")) or 0
    ent = rows(con.execute("SELECT * FROM time_entries WHERE property_id=? ORDER BY day DESC, id DESC", (pid,)))
    hrs = round(sum(e["hours"] for e in ent), 2)
    return {"entries": ent, "hours": hrs, "rate": rate, "value": round(hrs * rate, 2)}


def trip_value(t, rate):
    return round((t["km"] or 0) * (2 if t.get("round_trip") else 1) * rate, 2)


def save_trip(d):
    try:
        km = float(str(d.get("km")).replace(",", "."))
    except ValueError:
        raise ValueError("err_km")
    if km <= 0 or km > 5000:
        raise ValueError("err_km")
    day = _d(d.get("day"), False)
    pid = int(d.get("property_id") or 0)

    def go(con):
        v = (pid, day, str(d.get("from_place") or "").strip()[:120], str(d.get("to_place") or "").strip()[:120], round(km, 1), 1 if d.get("round_trip") else 0, str(d.get("note") or "").strip()[:300])
        if d.get("id"):
            con.execute("UPDATE trips SET property_id=?, day=?, from_place=?, to_place=?, km=?, round_trip=?, note=? WHERE id=?", v + (int(d["id"]),))
            return int(d["id"])
        return con.execute("INSERT INTO trips(property_id, day, from_place, to_place, km, round_trip, note, created) VALUES(?,?,?,?,?,?,?,?)", v + (now(),)).lastrowid
    return _studio(go)


def delete_trip(tid):
    _studio(lambda con: con.execute("DELETE FROM trips WHERE id=?", (tid,)))


def trips_list(pid=None, year=None):
    s = get_settings()
    rate = _num(s.get("km_rate")) or 0
    con = db()
    try:
        q, a = "SELECT t.*, COALESCE(p.ref,'') AS ref FROM trips t LEFT JOIN properties p ON p.id=t.property_id WHERE 1=1", []
        if pid is not None:
            q += " AND t.property_id=?"; a.append(pid)
        if year:
            q += " AND substr(t.day,1,4)=?"; a.append(str(year))
        out = rows(con.execute(q + " ORDER BY t.day DESC, t.id DESC", a))
    finally:
        con.close()
    for t in out:
        t["km_total"] = round(t["km"] * (2 if t["round_trip"] else 1), 1)
        t["value"] = trip_value(t, rate)
    return {"trips": out, "km": round(sum(t["km_total"] for t in out), 1), "value": round(sum(t["value"] for t in out), 2), "rate": rate}


# ---- crew, gear, project templates
def _simple_save(table, cols, d, req):
    vals = []
    for c in cols:
        v = d.get(c)
        vals.append(int(v or 0) if c == "qty" else str(v or "").strip()[:300])
    if not str(d.get(req) or "").strip():
        raise ValueError("err_required")

    def go(con):
        if d.get("id"):
            con.execute("UPDATE %s SET %s WHERE id=?" % (table, ", ".join(c + "=?" for c in cols)), vals + [int(d["id"])])
            return int(d["id"])
        return con.execute("INSERT INTO %s(%s, created) VALUES(%s)" % (table, ", ".join(cols), ", ".join("?" * (len(cols) + 1))), vals + [now()]).lastrowid
    return _studio(go)


def crew_list():
    con = db()
    try:
        return rows(con.execute("SELECT * FROM crew ORDER BY name COLLATE NOCASE"))
    finally:
        con.close()


def save_crew(d):
    return _simple_save("crew", ["name", "role", "phone", "email", "rate", "kit", "note"], d, "name")


def delete_crew(i):
    _studio(lambda con: con.execute("DELETE FROM crew WHERE id=?", (i,)))


def gear_list():
    con = db()
    try:
        return rows(con.execute("SELECT * FROM gear ORDER BY kit COLLATE NOCASE, name COLLATE NOCASE"))
    finally:
        con.close()


def save_gear(d):
    d = dict(d, qty=max(1, int(d.get("qty") or 1)))
    return _simple_save("gear", ["name", "kit", "qty", "note"], d, "name")


def delete_gear(i):
    _studio(lambda con: con.execute("DELETE FROM gear WHERE id=?", (i,)))


def templates_list():
    con = db()
    try:
        out = rows(con.execute("SELECT * FROM proj_templates ORDER BY name COLLATE NOCASE"))
    finally:
        con.close()
    for t in out:
        for k in ("plan", "crew", "deliverables", "tasks"):
            try:
                t[k] = json.loads(t.get(k) or "[]")
            except ValueError:
                t[k] = []
    return out


def save_template(d):
    name = str(d.get("name") or "").strip()[:80]
    if not name:
        raise ValueError("err_required")
    j = lambda k: json.dumps([x for x in (d.get(k) or []) if isinstance(x, dict)], ensure_ascii=False)

    def go(con):
        v = (name, str(d.get("ptype") or ""), j("plan"), j("crew"), j("deliverables"), j("tasks"), str(d.get("gear_kit") or "").strip()[:60], str(d.get("note") or "").strip()[:300])
        if d.get("id"):
            con.execute("UPDATE proj_templates SET name=?, ptype=?, plan=?, crew=?, deliverables=?, tasks=?, gear_kit=?, note=? WHERE id=?", v + (int(d["id"]),))
            return int(d["id"])
        return con.execute("INSERT INTO proj_templates(name, ptype, plan, crew, deliverables, tasks, gear_kit, note, created) VALUES(?,?,?,?,?,?,?,?,?)", v + (now(),)).lastrowid
    return _studio(go)


def delete_template(i):
    _studio(lambda con: con.execute("DELETE FROM proj_templates WHERE id=?", (i,)))


def template_from_project(pid, name):
    """What a project is made of (its type, payment plan percentages, deliverables, open tasks and crew) saved as a template for the next one."""
    con = db()
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        plan = [{"label": l["label"], "pct": l["pct"] or "", "due_kind": l["due_kind"] or "date"} for l in rows(con.execute("SELECT * FROM pay_plan WHERE property_id=? ORDER BY sort, id", (pid,))) if l["pct"]]
        deliv = [{"name": d["name"], "rounds_incl": d["rounds_incl"]} for d in deliverables(con, pid)]
        tasks = [{"stage": t["stage"], "title": t["title"]} for t in rows(con.execute("SELECT stage, title FROM tasks WHERE property_id=? ORDER BY sort, id", (pid,)))]
        crew = {}
        for dd in shoot_days(con, p):
            for c in dd.get("crew") or []:
                crew[c.get("name")] = {"name": c.get("name"), "role": c.get("role") or ""}
        base = {"name": name, "ptype": p.get("ptype") or "", "plan": plan, "deliverables": deliv, "tasks": tasks, "crew": list(crew.values()), "gear_kit": p.get("gear_kit") or ""}
    finally:
        con.close()
    return save_template(base)


def apply_template(pid, tid):
    """Fills a project from a template. Nothing that already exists is overwritten: the plan, deliverables and tasks are added only where the project has none."""
    t = next((x for x in templates_list() if x["id"] == tid), None)
    if not t:
        raise ValueError("err_not_found")
    con = db()
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        has_plan = con.execute("SELECT COUNT(*) FROM pay_plan WHERE property_id=?", (pid,)).fetchone()[0]
        has_del = con.execute("SELECT COUNT(*) FROM deliverables WHERE property_id=?", (pid,)).fetchone()[0]
        titles = {(r[0] or "").lower() for r in con.execute("SELECT title FROM tasks WHERE property_id=?", (pid,))}
    finally:
        con.close()
    if t["ptype"] and t["ptype"] != (p.get("ptype") or ""):
        _studio(lambda con: apply_ptype(con, pid, t["ptype"], p.get("ptype") or None))
    if t["plan"] and not has_plan:
        save_plan(pid, t["plan"])
    if not has_del:
        for d in t["deliverables"]:
            save_deliverable(pid, {"name": d.get("name"), "rounds_incl": d.get("rounds_incl")})
    for k in t["tasks"]:
        if (k.get("title") or "").lower() not in titles:
            save_task({"property_id": pid, "stage": k.get("stage") or p["stage"], "title": k.get("title")})
    _studio(lambda con: con.execute("UPDATE properties SET crew_default=?, gear_kit=? WHERE id=?", (json.dumps(t["crew"], ensure_ascii=False), t["gear_kit"], pid)))
    return {"plan": bool(t["plan"] and not has_plan), "deliverables": 0 if has_del else len(t["deliverables"]), "tasks": len(t["tasks"]), "crew": len(t["crew"])}


def docfill(pid, code):
    """What the document form fills from a project: the shoot days with their crew and calls for a call sheet, the title and locations
    for a shotlist, the deliverables for the delivery tracker. The crew list and the gear kit of the project complete it."""
    con = db()
    try:
        p = get_property(con, pid)
        if not p:
            raise ValueError("err_not_found")
        days = shoot_days(con, p)
        dels = deliverables(con, pid)
        try:
            dflt = json.loads(p.get("crew_default") or "[]")
        except ValueError:
            dflt = []
        kit = p.get("gear_kit") or ""
        gear = rows(con.execute("SELECT * FROM gear WHERE kit=? ORDER BY name COLLATE NOCASE", (kit,))) if kit else []
        crew_db = {c["name"].lower(): c for c in rows(con.execute("SELECT * FROM crew"))}
    finally:
        con.close()
    title, client = p.get("address") or "", p.get("owner_name") or ""

    def crew_rows(lst):
        out = []
        for c in lst:
            k = crew_db.get((c.get("name") or "").lower(), {})
            out.append({"role": c.get("role") or k.get("role") or "", "name": c.get("name") or "", "contact": " ".join(x for x in (k.get("phone"), k.get("email")) if x), "call": "", "kit": k.get("kit") or ""})
        return out
    out = {"project_title": title, "client": client, "project_ref": p.get("ref") or ""}
    if code == "CLSHT":
        d_out = []
        for i, d in enumerate(days):
            ds = d.get("day") or ""
            txt = ""
            try:
                txt = date.fromisoformat(ds).strftime("%d/%m/%Y")
            except ValueError:
                pass
            note = d.get("note") or ""
            gl = ("Gear: " + ", ".join(("%dx " % g["qty"] if g["qty"] > 1 else "") + g["name"] for g in gear)) if gear else ""
            d_out.append({"day_label": "DAY %d OF %d" % (i + 1, len(days)), "date_text": txt, "general_call": d.get("call_time") or "", "shoot_call": d.get("call_time") or "",
                          "location": d.get("location") or "", "crew": crew_rows(d.get("crew") or dflt),
                          "deliverables": "\n".join(x["name"] for x in dels), "general_notes": "\n".join(x for x in (note, gl) if x)})
        out["days"] = d_out
        out["tracker"] = [{"what": x["name"], "due": x.get("due") or "", "to": x.get("sent_to") or "", "method": x.get("link") or "", "ok": x.get("approved") or ""} for x in dels] or None
    elif code == "SHTLST":
        out["production_title"] = title
        out["locations"] = "; ".join(sorted({d.get("location") for d in days if d.get("location")}))
        out["date"] = next((d["day"] for d in days if d.get("day")), "")
        out["deliverables"] = ", ".join(x["name"] for x in dels)
    return out


# ---- money: overdue invoices, reminders, recurring billing, bank statement, cash view
def _due_of(d, s):
    base = d.get("doc_date") or ""
    try:
        return (date.fromisoformat(base) + timedelta(days=int(s.get("payment_days") or 30))).isoformat()
    except ValueError:
        return ""


def _eur(con, v, cur, day):
    if not cur or cur.upper() == "EUR":
        return v
    nv, _r, st = fx_convert(con, v, cur.upper(), "EUR", day)
    return nv


def receivables(con=None, s=None):
    """Income invoices not paid yet, with their due date (invoice date + payment days), the days late and the reminders already sent."""
    s = s or get_settings()
    own = con is None
    con = con or db(s)
    try:
        today = _today().isoformat()
        out = []
        sent = {}
        for r in con.execute("SELECT doc_id, MAX(level) AS lv, MAX(ts) AS ts FROM dunning GROUP BY doc_id"):
            sent[r["doc_id"]] = (r["lv"], r["ts"])
        for d in con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice' AND kind='income' AND COALESCE(paid,0)=0 AND COALESCE(doc_type,'') NOT IN ('credit_note','receipt','payment_proof')"):
            d = dict(d)
            v = signed_total(d)
            if not v or v <= 0:
                continue
            due = _due_of(d, s)
            late = (_today() - date.fromisoformat(due)).days if due and due < today else 0
            lv, ts = sent.get(d["id"], (0, ""))
            p = get_property(con, d["property_id"]) if d.get("property_id") else None
            out.append({"id": d["id"], "number": d.get("number") or "", "party": d.get("party_name") or "", "total": v, "currency": (d.get("currency") or "EUR").upper(),
                        "date": d.get("doc_date") or "", "due": due, "late": late, "level": lv or 0, "reminded": (ts or "")[:10], "project_id": d.get("property_id") or 0,
                        "ref": (p or {}).get("ref") or "", "title": (p or {}).get("address") or ""})
        out.sort(key=lambda x: (-x["late"], x["due"] or "9999"))
        return out
    finally:
        if own:
            con.close()


_DUN = {
    "en": [("Payment reminder: invoice {num}", "Hello {name},\n\nA quick note about invoice {num} of {date} for {amount}, due on {due}. It still shows as open on our side.\n\nIf it has already been paid, please ignore this message and send me the transfer date so I can match it.\n\nKind regards,\n{sig}"),
           ("Second reminder: invoice {num}", "Hello {name},\n\nInvoice {num} for {amount} was due on {due} and is now {late} days late. I wrote to you on {last}.\n\nPlease arrange the payment this week, or tell me the date it will be paid.\n\nKind regards,\n{sig}"),
           ("Final reminder: invoice {num}", "Hello {name},\n\nInvoice {num} for {amount}, due on {due}, is {late} days late and my earlier reminders went unanswered.\n\nI need the payment within 7 days. After that I will have to take the next step under our terms.\n\nKind regards,\n{sig}")],
    "fr": [("Rappel de paiement : facture {num}", "Bonjour {name},\n\nUn petit mot au sujet de la facture {num} du {date} d'un montant de {amount}, échue le {due}. Elle apparaît encore ouverte chez nous.\n\nSi elle a déjà été réglée, ignorez ce message et indiquez-moi la date du virement pour que je la rapproche.\n\nBien cordialement,\n{sig}"),
           ("Deuxième rappel : facture {num}", "Bonjour {name},\n\nLa facture {num} de {amount} était échue le {due} et accuse {late} jours de retard. Je vous ai écrit le {last}.\n\nMerci d'organiser le paiement cette semaine, ou de m'indiquer la date à laquelle il sera effectué.\n\nBien cordialement,\n{sig}"),
           ("Dernier rappel : facture {num}", "Bonjour {name},\n\nLa facture {num} de {amount}, échue le {due}, a {late} jours de retard et mes rappels précédents sont restés sans réponse.\n\nJ'ai besoin du paiement sous 7 jours. Passé ce délai, je devrai passer à l'étape suivante prévue par nos conditions.\n\nBien cordialement,\n{sig}")],
    "pt": [("Lembrete de pagamento: fatura {num}", "Olá {name},\n\nUma nota rápida sobre a fatura {num} de {date}, no valor de {amount}, com vencimento em {due}. Continua em aberto do nosso lado.\n\nSe já foi paga, ignore esta mensagem e diga-me a data da transferência para eu a regularizar.\n\nCom os melhores cumprimentos,\n{sig}"),
           ("Segundo lembrete: fatura {num}", "Olá {name},\n\nA fatura {num}, de {amount}, venceu em {due} e tem {late} dias de atraso. Escrevi-lhe em {last}.\n\nPeço que organize o pagamento esta semana, ou me indique a data em que será feito.\n\nCom os melhores cumprimentos,\n{sig}"),
           ("Último lembrete: fatura {num}", "Olá {name},\n\nA fatura {num}, de {amount}, com vencimento em {due}, tem {late} dias de atraso e os lembretes anteriores ficaram sem resposta.\n\nPreciso do pagamento em 7 dias. Depois disso terei de avançar para o passo seguinte previsto nas nossas condições.\n\nCom os melhores cumprimentos,\n{sig}")],
    "es": [("Recordatorio de pago: factura {num}", "Hola {name},\n\nUna nota rápida sobre la factura {num} del {date}, por {amount}, con vencimiento el {due}. Sigue abierta por nuestra parte.\n\nSi ya se pagó, ignore este mensaje e indíqueme la fecha de la transferencia para conciliarla.\n\nUn cordial saludo,\n{sig}"),
           ("Segundo recordatorio: factura {num}", "Hola {name},\n\nLa factura {num}, por {amount}, venció el {due} y lleva {late} días de retraso. Le escribí el {last}.\n\nOrganice el pago esta semana o indíqueme la fecha en que se hará.\n\nUn cordial saludo,\n{sig}"),
           ("Último recordatorio: factura {num}", "Hola {name},\n\nLa factura {num}, por {amount}, con vencimiento el {due}, lleva {late} días de retraso y mis recordatorios anteriores no tuvieron respuesta.\n\nNecesito el pago en 7 días. Pasado ese plazo tendré que dar el paso siguiente previsto en nuestras condiciones.\n\nUn cordial saludo,\n{sig}")],
}


def dunning_draft(doc_id, lang="en", sig=""):
    """The reminder text for an overdue invoice, in the client's language. The level goes up with each reminder sent (friendly, firm, final)."""
    r = next((x for x in receivables() if x["id"] == doc_id), None)
    if not r:
        raise ValueError("err_not_found")
    lang = lang if lang in _DUN else "en"
    lvl = min(r["level"], 2)
    subj, body = _DUN[lang][lvl]
    amount = ("%.2f" % r["total"]).replace(".", ",") + " " + r["currency"] if lang != "en" else "%.2f %s" % (r["total"], r["currency"])
    f = lambda v: "/".join(reversed(v.split("-"))) if v else ""
    d = dict(num=r["number"], name=r["party"], date=f(r["date"]), due=f(r["due"]), amount=amount, late=max(r["late"], 0), last=f(r["reminded"]) or "-", sig=sig or "Eiger Visuals")
    return {"subject": subj.format(**d), "body": body.format(**d), "level": lvl + 1, "invoice": r}


def dunning_mark(doc_id):
    def go(con):
        lv = con.execute("SELECT COALESCE(MAX(level),0) FROM dunning WHERE doc_id=?", (doc_id,)).fetchone()[0]
        con.execute("INSERT INTO dunning(doc_id, ts, level) VALUES(?,?,?)", (doc_id, now(), lv + 1))
        return lv + 1
    return _studio(go)


# recurring billing (retainers)
EVERY = ("monthly", "quarterly", "yearly")


def recurring_list():
    con = db()
    try:
        return rows(con.execute("SELECT * FROM recurring ORDER BY active DESC, client COLLATE NOCASE"))
    finally:
        con.close()


def save_recurring(d):
    client = str(d.get("client") or "").strip()[:160]
    amount = str(d.get("amount") or "").strip()
    if not client or not amount:
        raise ValueError("err_required")
    if _num(amount) is None or _num(amount) <= 0:
        raise ValueError("err_total")
    every = d.get("every") if d.get("every") in EVERY else "monthly"
    start = _d(d.get("start"), False)
    day = max(1, min(28, int(d.get("day") or 1)))
    v = (client, str(d.get("tax") or "").strip()[:40], int(d.get("property_id") or 0), str(d.get("label") or "").strip()[:160] or client, amount, (str(d.get("currency") or "EUR").upper())[:3],
         every, day, start, _d(d.get("end")), d.get("lang") if d.get("lang") in ("en", "fr", "pt", "es") else "en", str(d.get("note") or "").strip()[:300], 0 if d.get("active") in (0, False, "0") else 1)

    def go(con):
        if d.get("id"):
            con.execute("UPDATE recurring SET client=?, tax=?, property_id=?, label=?, amount=?, currency=?, every=?, day=?, start=?, end=?, lang=?, note=?, active=? WHERE id=?", v + (int(d["id"]),))
            return int(d["id"])
        return con.execute("INSERT INTO recurring(client, tax, property_id, label, amount, currency, every, day, start, end, lang, note, active, created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", v + (now(),)).lastrowid
    return _studio(go)


def delete_recurring(i):
    _studio(lambda con: con.execute("DELETE FROM recurring WHERE id=?", (i,)))


def _periods(r, today):
    """The periods of a recurring item that are due and not invoiced yet (at most 12, oldest first)."""
    try:
        d0 = date.fromisoformat(r["start"])
    except ValueError:
        return []
    step = {"monthly": 1, "quarterly": 3, "yearly": 12}.get(r["every"], 1)
    end = r.get("end") or ""
    out, i = [], 0
    while len(out) < 60:
        y, m = d0.year + (d0.month - 1 + i * step) // 12, (d0.month - 1 + i * step) % 12 + 1
        due = date(y, m, min(r["day"], 28))
        if due > today or (end and due.isoformat() > end):
            break
        label = "%04d-%02d" % (y, m) if r["every"] == "monthly" else "%04d-Q%d" % (y, (m - 1) // 3 + 1) if r["every"] == "quarterly" else "%04d" % y
        if label > (r.get("last_period") or ""):
            out.append({"period": label, "due": due.isoformat()})
        i += 1
    return out[-12:]


def recurring_due(today=None):
    today = today or _today()
    out = []
    for r in recurring_list():
        if not r["active"]:
            continue
        for p in _periods(r, today):
            out.append(dict(r, period=p["period"], due=p["due"], desc="%s %s" % (r["label"], p["period"])))
    out.sort(key=lambda x: x["due"])
    return out


def recurring_done(rid, period):
    def go(con):
        r = con.execute("SELECT last_period FROM recurring WHERE id=?", (rid,)).fetchone()
        if not r:
            raise ValueError("err_not_found")
        if period > (r[0] or ""):
            con.execute("UPDATE recurring SET last_period=? WHERE id=?", (period, rid))
    _studio(go)


# bank statement
def _stmt_num(v):
    v = str(v or "").strip().replace("\xa0", "").replace(" ", "")
    if not v:
        return None
    neg = v.startswith("-") or v.endswith("-") or v.startswith("(")
    v = re.sub(r"[^\d,.]", "", v)
    if "," in v and "." in v:
        v = v.replace(".", "").replace(",", ".") if v.rfind(",") > v.rfind(".") else v.replace(",", "")
    elif "," in v:
        v = v.replace(",", ".")
    try:
        x = float(v)
    except ValueError:
        return None
    return -x if neg else x


def parse_statement(text):
    """Lines of a bank statement exported as CSV (comma or semicolon): date, description and the amount (one signed column, or debit and credit)."""
    text = (text or "").replace("\r", "")
    lines = [l for l in text.split("\n") if l.strip()]
    if not lines:
        return []
    delim = ";" if lines[0].count(";") >= lines[0].count(",") else ","
    import csv as _csv
    grid = list(_csv.reader(lines, delimiter=delim))
    hdr_i = next((i for i, r in enumerate(grid[:15]) if sum(bool(re.search(r"data|date|valor|amount|montante|descri|libell|movimento|d[ée]bito|cr[ée]dito|credit|debit", c, re.I)) for c in r) >= 2), None)
    if hdr_i is None:
        return []
    H = [c.strip().lower() for c in grid[hdr_i]]
    find = lambda *pats: next((i for i, c in enumerate(H) if any(re.search(p, c) for p in pats)), None)
    ci_date, ci_desc = find(r"^data( mov| op)?", r"date", r"data"), find(r"descri", r"libell", r"movimento", r"detail", r"text")
    ci_amt, ci_deb, ci_cre = find(r"^(valor|amount|montante|betrag)$"), find(r"d[ée]bit", r"debit"), find(r"cr[ée]dit", r"credit")
    out = []
    for r in grid[hdr_i + 1:]:
        if ci_date is None or ci_date >= len(r):
            continue
        ds = r[ci_date].strip()
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", ds) or re.match(r"(\d{2})[-/.](\d{2})[-/.](\d{4})", ds)
        if not m:
            continue
        day = "%s-%s-%s" % m.groups() if len(m.group(1)) == 4 else "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
        amt = _stmt_num(r[ci_amt]) if ci_amt is not None and ci_amt < len(r) else None
        if amt is None:
            cr = _stmt_num(r[ci_cre]) if ci_cre is not None and ci_cre < len(r) else None
            db_ = _stmt_num(r[ci_deb]) if ci_deb is not None and ci_deb < len(r) else None
            amt = (cr or 0) - abs(db_ or 0) if (cr or db_) else None
        if not amt:
            continue
        out.append({"date": day, "text": (r[ci_desc].strip() if ci_desc is not None and ci_desc < len(r) else ""), "amount": round(amt, 2)})
    return out


def match_statement(lines):
    """Each credit is matched to an unpaid income invoice, each debit to an unpaid cost invoice: by the invoice number written in the text, or by an
    exact amount (when only one invoice has it)."""
    norm = lambda v: re.sub(r"[^A-Z0-9]", "", (v or "").upper())
    con = db()
    try:
        inv = [dict(d) for d in con.execute("SELECT id, kind, number, party_name, total, currency, doc_date, doc_type FROM documents WHERE removed=0 AND family='invoice' AND COALESCE(paid,0)=0")]
    finally:
        con.close()
    res, used = [], set()
    for ln in lines:
        kind = "income" if ln["amount"] > 0 else "expense"
        pool = [d for d in inv if d["kind"] == kind and d["id"] not in used and signed_total(d) and signed_total(d) > 0]
        t = norm(ln["text"])
        hit, how = None, ""
        for d in pool:
            n = norm(d["number"])
            if len(n) >= 4 and n in t and abs(abs(ln["amount"]) - signed_total(d)) < 0.015:
                hit, how = d, "number"
                break
        if not hit:
            for d in pool:
                n = norm(d["number"])
                if len(n) >= 4 and n in t:
                    hit, how = d, "number_amount_differs"
                    break
        if not hit:
            same = [d for d in pool if abs(abs(ln["amount"]) - signed_total(d)) < 0.015]
            if len(same) == 1:
                hit, how = same[0], "amount"
        if hit:
            used.add(hit["id"])
        res.append(dict(ln, kind=kind, invoice={"id": hit["id"], "number": hit["number"], "party": hit["party_name"], "total": signed_total(hit), "currency": hit["currency"]} if hit else None, how=how))
    return res


def apply_statement(ids):
    n = 0
    for i in ids:
        try:
            set_paid_invoice(int(i))
            n += 1
        except ValueError:
            pass
    return n


def set_paid_invoice(doc_id):
    def go(con):
        r = con.execute("SELECT id, property_id FROM documents WHERE id=? AND removed=0 AND family='invoice'", (doc_id,)).fetchone()
        if not r:
            raise ValueError("err_not_found")
        con.execute("UPDATE documents SET paid=1, updated_at=? WHERE id=?", (now(), doc_id))
        if r["property_id"]:
            plog(con, r["property_id"], "invoice_paid", {"doc": doc_id})
    _studio(go)


def cash_view(months=6):
    """What is coming in and going out in the next months: unpaid invoices at their due date, payment plan lines not invoiced yet, recurring billing.
    Everything is shown in euros (other currencies at the rate of the invoice date)."""
    s = get_settings()
    con = db(s)
    try:
        today = _today()
        mo = lambda d: d[:7]
        first = today.replace(day=1)
        keys = []
        for i in range(months):
            y, m = first.year + (first.month - 1 + i) // 12, (first.month - 1 + i) % 12 + 1
            keys.append("%04d-%02d" % (y, m))
        grid = {k: {"month": k, "in": 0.0, "out": 0.0} for k in keys}
        overdue_in = overdue_out = 0.0
        items = []

        def put(due, amount_eur, direction, label, extra):
            nonlocal overdue_in, overdue_out
            late = bool(due) and due < today.isoformat()
            k = mo(due) if due and not late else keys[0]
            if late:
                if direction == "in":
                    overdue_in += amount_eur
                else:
                    overdue_out += amount_eur
            if k in grid:
                grid[k][direction] += amount_eur
            items.append(dict(extra, direction=direction, label=label, due=due, late=late, amount=round(amount_eur, 2)))
        for r in receivables(con, s):
            put(r["due"] or today.isoformat(), _eur(con, r["total"], r["currency"], r["date"]), "in", "%s %s" % (r["number"], r["party"]), {"kind": "invoice", "id": r["id"], "project_id": r["project_id"]})
        for d in con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice' AND kind='expense' AND COALESCE(paid,0)=0 AND COALESCE(doc_type,'') NOT IN ('credit_note','receipt','payment_proof')"):
            d = dict(d)
            v = signed_total(d)
            if v and v > 0:
                put(_due_of(d, s) or today.isoformat(), _eur(con, v, d.get("currency"), d.get("doc_date")), "out", "%s %s" % (d.get("number") or "", d.get("party_name") or ""), {"kind": "expense", "id": d["id"], "project_id": d.get("property_id") or 0})
        for p in list_properties(con, include_closed=False):
            for l in plan_lines(con, p, s):
                if l["state"] in ("planned", "late") and l.get("due_date"):
                    put(l["due_date"], _eur(con, l["value"], p.get("currency"), l["due_date"]), "in", "%s %s" % (p["ref"], l.get("label") or ""), {"kind": "plan", "id": l["id"], "project_id": p["id"]})
        for r in recurring_list():
            if not r["active"]:
                continue
            step = {"monthly": 1, "quarterly": 3, "yearly": 12}[r["every"]]
            try:
                d0 = date.fromisoformat(r["start"])
            except ValueError:
                continue
            for i in range(0, 400):
                y, m = d0.year + (d0.month - 1 + i * step) // 12, (d0.month - 1 + i * step) % 12 + 1
                due = date(y, m, min(r["day"], 28))
                if r.get("end") and due.isoformat() > r["end"]:
                    break
                lab = "%04d-%02d" % (y, m) if r["every"] == "monthly" else "%04d-Q%d" % (y, (m - 1) // 3 + 1) if r["every"] == "quarterly" else "%04d" % y
                if due.isoformat() < today.isoformat() or lab <= (r.get("last_period") or ""):
                    continue
                if mo(due.isoformat()) > keys[-1]:
                    break
                put(due.isoformat(), _eur(con, _num(r["amount"]) or 0, r["currency"], due.isoformat()), "in", "%s %s" % (r["label"], lab), {"kind": "recurring", "id": r["id"], "project_id": r["property_id"]})
        run = 0.0
        for k in keys:
            g = grid[k]
            g["in"], g["out"] = round(g["in"], 2), round(g["out"], 2)
            g["net"] = round(g["in"] - g["out"], 2)
            run += g["net"]
            g["running"] = round(run, 2)
        items.sort(key=lambda x: x["due"] or "")
        return {"months": [grid[k] for k in keys], "overdue_in": round(overdue_in, 2), "overdue_out": round(overdue_out, 2),
                "total_in": round(sum(g["in"] for g in grid.values()), 2), "total_out": round(sum(g["out"] for g in grid.values()), 2), "items": items,
                "receivable": round(sum(i["amount"] for i in items if i["direction"] == "in" and i["kind"] == "invoice"), 2)}
    finally:
        con.close()


# ---- reports: profit by client and by type
def profit_report(year):
    """For a calendar year: income and costs of every project (documents dated in that year), in euros, grouped by client and by type of project."""
    s = get_settings()
    con = db(s)
    try:
        ptypes = {t["key"]: (t["name"].get(s.get("ui_lang") or "en") or t["name"].get("en") or t["key"]) for t in project_types(s)}
        km_rate = _num(s.get("km_rate")) or 0
        hr = _num(s.get("hourly_rate")) or 0
        y = str(year)
        projects = []
        for p in list_properties(con, include_closed=True):
            inc = cost = 0.0
            n_inv = 0
            for d in property_invoices(con, p["id"]):
                if (d.get("doc_date") or "")[:4] != y:
                    continue
                v = signed_total(d)
                if v is None:
                    continue
                if d["kind"] == "income":
                    inc += _eur(con, v, d.get("currency"), d.get("doc_date"))
                    n_inv += 1
                else:
                    net = v - (_num(d.get("vat")) or 0) if _num(d.get("vat")) else v
                    cost += _eur(con, net, d.get("currency"), d.get("doc_date"))
            for e in list_expenses(con, p["id"]):
                if not e.get("doc_id") and (e.get("exp_date") or "")[:4] == y:
                    cost += _eur(con, _num(e.get("amount")) or 0, p.get("currency"), e.get("exp_date"))
            hours = con.execute("SELECT COALESCE(SUM(hours),0) FROM time_entries WHERE property_id=? AND substr(day,1,4)=?", (p["id"], y)).fetchone()[0]
            trips = sum(trip_value(dict(t), km_rate) for t in con.execute("SELECT km, round_trip FROM trips WHERE property_id=? AND substr(day,1,4)=?", (p["id"], y)))
            if not (inc or cost or hours or trips):
                continue
            projects.append({"id": p["id"], "ref": p["ref"], "title": p.get("address") or "", "client": (p.get("owner_name") or "").strip() or "-", "ptype": p.get("ptype") or "",
                             "type_name": ptypes.get(p.get("ptype") or "", ""), "income": round(inc, 2), "costs": round(cost, 2), "hours": round(hours, 2),
                             "time_value": round(hours * hr, 2), "trips": round(trips, 2), "margin": round(inc - cost, 2),
                             "margin_net": round(inc - cost - hours * hr - trips, 2), "pct": round((inc - cost) / inc * 100, 1) if inc else None})
    finally:
        con.close()

    def group(key, name):
        g = {}
        for p in projects:
            k = p[key] or ""
            x = g.setdefault(k, {"name": p[name] if name else k, "projects": 0, "income": 0.0, "costs": 0.0, "hours": 0.0, "margin": 0.0, "margin_net": 0.0})
            x["projects"] += 1
            for f in ("income", "costs", "hours", "margin", "margin_net"):
                x[f] = round(x[f] + p[f], 2)
        for x in g.values():
            x["pct"] = round(x["margin"] / x["income"] * 100, 1) if x["income"] else None
            x["per_hour"] = round(x["margin_net"] / x["hours"], 2) if x["hours"] else None
        return sorted(g.values(), key=lambda x: -x["margin"])
    tot = {f: round(sum(p[f] for p in projects), 2) for f in ("income", "costs", "hours", "margin", "margin_net")}
    tot["pct"] = round(tot["margin"] / tot["income"] * 100, 1) if tot["income"] else None
    return {"year": int(year), "by_client": group("client", "client"), "by_type": group("ptype", "type_name"), "projects": sorted(projects, key=lambda x: -x["margin"]), "totals": tot}


def insights_report(year=None):
    """V4.2: the year (or all years) beyond the money: how many proposals went out and how many were accepted, the pipeline, shoot days, hours, kilometres, costs by category,
    the months, and the clients that came back. Every list carries the project ids so the screen can open them."""
    s = get_settings()
    con = db(s)
    y = str(year) if year else ""
    ptypes = {t["key"]: (t["name"].get(s.get("ui_lang") or "en") or t["name"].get("en") or t["key"]) for t in project_types(s)}
    km_rate = _num(s.get("km_rate")) or 0
    try:
        props = [dict(r) for r in con.execute("SELECT * FROM properties")]
        yr = lambda d: (not y) or (str(d or "")[:4] == y)
        def started(p):
            return (p.get("created") or "")[:10]
        mine = [p for p in props if yr(started(p)) or yr(p.get("closed_at")) or yr(p.get("archived_year"))]
        sent = [p for p in props if yr(started(p))]
        accepted = [p for p in sent if p.get("accepted_at")]
        declined = [p for p in sent if p.get("state") == "declined"]
        waiting = [p for p in sent if not p.get("accepted_at") and p.get("state") not in ("declined", "withdrawn") and (p.get("stage") or "") == "proposta"]
        days_to = []
        for p in accepted:
            try:
                days_to.append((date.fromisoformat(p["accepted_at"][:10]) - date.fromisoformat(started(p))).days)
            except (ValueError, TypeError):
                pass
        stages = {}
        for p in props:
            if p.get("state") in ("done", "declined", "withdrawn") or p.get("archived_year"):
                continue
            stages[p.get("stage") or ""] = stages.get(p.get("stage") or "", 0) + 1
        month = lambda d: str(d or "")[:7]
        months = {}
        def m(k):
            return months.setdefault(k, {"month": k, "proposals": 0, "accepted": 0, "shoot_days": 0, "income": 0.0, "costs": 0.0})
        for p in sent:
            if started(p):
                m(month(started(p)))["proposals"] += 1
        for p in accepted:
            if p.get("accepted_at"):
                m(month(p["accepted_at"]))["accepted"] += 1
        shoot = [dict(r) for r in con.execute("SELECT d.*, p.ref, p.address FROM shoot_days d JOIN properties p ON p.id=d.property_id")]
        shoot = [d for d in shoot if yr(d.get("day")) and d.get("day")]
        for d in shoot:
            m(month(d["day"]))["shoot_days"] += 1
        inc_total = cost_total = 0.0
        cats = {}
        clients = {}
        proj_shoot = {}
        for d in shoot:
            proj_shoot[d["property_id"]] = proj_shoot.get(d["property_id"], 0) + 1
        for d in con.execute("SELECT d.*, p.owner_name FROM documents d LEFT JOIN properties p ON p.id=d.property_id WHERE d.removed=0 AND d.family='invoice'"):
            d = dict(d)
            if not yr(d.get("doc_date")):
                continue
            v = signed_total(d)
            if v is None:
                continue
            if d["kind"] == "income":
                e = _eur(con, v, d.get("currency"), d.get("doc_date"))
                inc_total += e
                m(month(d["doc_date"]))["income"] += e
                nm = (d.get("owner_name") or d.get("party_name") or "").strip() or "-"
                c = clients.setdefault(nm, {"name": nm, "income": 0.0, "projects": set()})
                c["income"] += e
                if d.get("property_id"):
                    c["projects"].add(d["property_id"])
            else:
                net = v - (_num(d.get("vat")) or 0) if _num(d.get("vat")) else v
                e = _eur(con, net, d.get("currency"), d.get("doc_date"))
                cost_total += e
                m(month(d["doc_date"]))["costs"] += e
                cat = d.get("category") or d.get("doc_type") or "-"
                cats[cat] = cats.get(cat, 0.0) + e
        for r in con.execute("SELECT e.category, e.amount, e.exp_date, e.property_id, p.currency FROM expenses e LEFT JOIN properties p ON p.id=e.property_id WHERE e.removed=0 AND COALESCE(e.doc_id,0)=0"):
            r = dict(r)
            if not yr(r.get("exp_date")):
                continue
            e = _eur(con, _num(r["amount"]) or 0, r.get("currency"), r.get("exp_date"))
            cost_total += e
            if r.get("exp_date"):
                m(month(r["exp_date"]))["costs"] += e
            cats[r.get("category") or "-"] = cats.get(r.get("category") or "-", 0.0) + e
        hours = sum((r[0] or 0) for r in con.execute("SELECT hours, day FROM time_entries") if yr(r[1]))
        km = 0.0
        trips_n = 0
        for r in con.execute("SELECT km, round_trip, day FROM trips"):
            if yr(r[2]):
                km += (r[0] or 0) * (2 if r[1] else 1)
                trips_n += 1
        delivered = [dict(r) for r in con.execute("SELECT name, delivered, rounds_used FROM deliverables WHERE delivered<>''") if yr(r[1])]
        counts = {}
        for p in props:
            nm = (p.get("owner_name") or "").strip()
            if nm:
                counts[nm] = counts.get(nm, 0) + 1
        top = sorted(clients.values(), key=lambda c: -c["income"])[:10]
        for c in top:
            c["projects"] = len(c["projects"])
            c["income"] = round(c["income"], 2)
        by_type = {}
        for p in mine:
            k = ptypes.get(p.get("ptype") or "", "") or "-"
            by_type[k] = by_type.get(k, 0) + 1
        locs = {}
        for d in shoot:
            lc = (d.get("location") or "").strip()
            if lc:
                locs[lc] = locs.get(lc, 0) + 1
        for v in months.values():
            v["income"], v["costs"] = round(v["income"], 2), round(v["costs"], 2)
        return {
            "year": int(year) if year else 0,
            "proposals": {"sent": len(sent), "accepted": len(accepted), "declined": len(declined), "waiting": len(waiting),
                          "rate": round(len(accepted) / len(sent) * 100) if sent else None,
                          "avg_days": round(sum(days_to) / len(days_to), 1) if days_to else None,
                          "ids": {"sent": [p["id"] for p in sent], "accepted": [p["id"] for p in accepted], "declined": [p["id"] for p in declined], "waiting": [p["id"] for p in waiting]}},
            "pipeline": [{"stage": k, "n": v} for k, v in stages.items()],
            "production": {"shoot_days": len(shoot), "projects_shot": len(proj_shoot), "hours": round(hours, 1), "km": round(km), "trips": trips_n, "trip_cost": round(km * km_rate, 2),
                           "deliverables": len(delivered), "rounds": sum(int(d.get("rounds_used") or 0) for d in delivered),
                           "locations": sorted(({"name": k, "days": v} for k, v in locs.items()), key=lambda x: -x["days"])[:10]},
            "money": {"income": round(inc_total, 2), "costs": round(cost_total, 2), "margin": round(inc_total - cost_total, 2),
                      "costs_by_category": sorted(({"name": k, "amount": round(v, 2)} for k, v in cats.items()), key=lambda x: -x["amount"])[:12]},
            "clients": {"total": len({(p.get("owner_name") or "").strip() for p in mine if (p.get("owner_name") or "").strip()}),
                        "repeat": sum(1 for v in counts.values() if v > 1), "top": top},
            "by_type": sorted(({"name": k, "n": v} for k, v in by_type.items()), key=lambda x: -x["n"]),
            "months": [months[k] for k in sorted(months) if k and (not y or k.startswith(y))],
            "projects": {p["id"]: {"ref": p["ref"], "title": p.get("address") or "", "client": p.get("owner_name") or "", "stage": p.get("stage") or "", "state": p.get("state") or ""} for p in props},
        }
    finally:
        con.close()


def studio_alerts(con, today):
    """Things that need a look: follow-ups due, proposals past their validity, invoices late."""
    out = []
    n = sum(1 for r in con.execute("SELECT 1 FROM leads WHERE next_follow<>'' AND next_follow<=? AND status NOT IN ('won','lost')", (today.isoformat(),)))
    if n:
        out.append({"kind": "followup", "count": n, "property_id": 0, "ref": "", "address": "", "expires": today.isoformat(), "left": 0, "state": "soon"})
    for p in list_properties(con, include_closed=False):
        if p.get("valid_until") and not p.get("accepted_at") and p["stage"] == "proposta":
            left = (date.fromisoformat(p["valid_until"]) - today).days
            if left <= 5:
                out.append({"kind": "proposal", "property_id": p["id"], "ref": p["ref"], "address": p.get("address") or "", "left": left, "expires": p["valid_until"], "state": "expired" if left < 0 else "soon"})
    return out


# ---- one list of everything that waits on someone else
def waiting():
    """Proposals without an answer, signed copies not back, deliverables waiting for approval, invoices late. One list to chase."""
    s = get_settings()
    con = db(s)
    today = _today()
    out = {"proposals": [], "signatures": [], "deliverables": [], "invoices": []}
    try:
        for p in list_properties(con, include_closed=False):
            base = {"property_id": p["id"], "ref": p["ref"], "address": p.get("address") or "", "client": p.get("owner_name") or ""}
            if (p.get("stage") or "") == "proposta" and not p.get("accepted_at"):
                vu = p.get("valid_until") or ""
                left = (date.fromisoformat(vu) - today).days if vu else None
                out["proposals"].append(dict(base, valid_until=vu, left=left))
            if p.get("accepted_at"):
                for d in property_docs(con, p["id"]):
                    if d.get("doc_type") in ("contrato", "release") and not d.get("signed_at"):
                        out["signatures"].append(dict(base, doc_id=d["id"], doc_type=d["doc_type"], number=d.get("number") or "", date=d.get("doc_date") or ""))
            for d in deliverables(con, p["id"]):
                if d.get("delivered") and not d.get("approved"):
                    try:
                        days = (today - date.fromisoformat(d["delivered"])).days
                    except ValueError:
                        days = 0
                    out["deliverables"].append(dict(base, name=d["name"], delivered=d["delivered"], days=days, sent_to=d.get("sent_to") or ""))
        out["invoices"] = [x for x in receivables(con, s) if x.get("late", 0) > 0]
    finally:
        con.close()
    out["count"] = sum(len(v) for v in out.values() if isinstance(v, list))
    return out


# ---------------------------------------------------------------- V4.4.0: own productions, entities and starting funds
OWN_BIZ = "own"
MOVE_KINDS = {"capital": 1, "loan": 1, "withdrawal": -1, "salary": -1, "dividend": -1, "loan_repay": -1}


def _own_conn(s=None):
    con = db(s or get_settings())
    con.executescript(STUDIO_SCHEMA)
    return con


def entities_list(s=None):
    """The sets of books, oldest first. Nothing saved yet means one independent entity that covers all the dates, with no starting funds."""
    s = s or get_settings()
    out = []
    for x in (s.get("entities") or []):
        if isinstance(x, dict) and x.get("id"):
            out.append({"id": str(x["id"]), "name": str(x.get("name") or ""), "kind": "company" if x.get("kind") == "company" else "independent",
                        "tax": str(x.get("tax") or ""), "country": str(x.get("country") or ""), "start": str(x.get("start") or ""), "end": str(x.get("end") or ""),
                        "funds": str(x.get("funds") or "")})
    if not out:
        out = [{"id": "e1", "name": "", "kind": "independent", "tax": "", "country": "", "start": "", "end": "", "funds": "", "implied": True}]
    return sorted(out, key=lambda e: e["start"] or "0000")


def entity_at(day, s=None):
    es = entities_list(s)
    d = day or _today().isoformat()
    for e in reversed(es):
        if (e["start"] or "0000") <= d and (not e["end"] or d <= e["end"]):
            return e
    return es[-1]


def _chk_date(v, req=False):
    v = (v or "").strip()
    if not v:
        if req:
            raise ValueError("err_date")
        return ""
    try:
        date.fromisoformat(v)
    except ValueError:
        raise ValueError("err_date")
    return v


def entity_save(x):
    """Change one entity (name, tax number, country, dates, starting funds). The funds are optional: empty means no funds line."""
    s = get_settings()
    with lock:
        es = entities_list(s)
        if es and es[0].get("implied"):
            es = [dict(es[0])]
        i = str(x.get("id") or "")
        cur = next((e for e in es if e["id"] == i), None)
        if not cur:
            raise ValueError("err_not_found")
        funds = str(x.get("funds") or "").strip()
        if funds and parse_amount(funds) is None:
            raise ValueError("err_amount")
        cur.update(name=str(x.get("name") or "").strip(), tax=str(x.get("tax") or "").strip(), country=str(x.get("country") or "").strip().upper()[:2],
                   start=_chk_date(x.get("start")), end=_chk_date(x.get("end")), funds=funds)
        cur.pop("implied", None)
        if cur["start"] and cur["end"] and cur["end"] < cur["start"]:
            raise ValueError("err_date")
        s["entities"] = es
        save_settings(s)
        return entities_list(s)


def entity_open(x):
    """Start a new set of books from a date, for example the company after years as an independent. The one that was open ends the day before.
    Nothing is deleted or moved: documents belong to the entity of their date."""
    s = get_settings()
    with lock:
        start = _chk_date(x.get("start"), True)
        kind = "company" if x.get("kind") == "company" else "independent"
        funds = str(x.get("funds") or "").strip()
        if funds and parse_amount(funds) is None:
            raise ValueError("err_amount")
        es = [dict(e) for e in entities_list(s)]
        for e in es:
            e.pop("implied", None)
        for e in es:
            if e["start"] and start <= e["start"]:
                raise ValueError("err_entity_before")
        for e in es:
            if not e["end"]:
                e["end"] = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
        n = 1 + max([int(re.sub(r"\D", "", e["id"]) or 0) for e in es] + [0])
        es.append({"id": "e%d" % n, "name": str(x.get("name") or "").strip(), "kind": kind, "tax": str(x.get("tax") or "").strip(),
                   "country": str(x.get("country") or "").strip().upper()[:2], "start": start, "end": "", "funds": funds})
        s["entities"] = es
        save_settings(s)
        return entities_list(s)


def move_save(x):
    k = str(x.get("kind") or "")
    if k not in MOVE_KINDS:
        raise ValueError("err_move_kind")
    day = _chk_date(x.get("day"), True)
    amt = parse_amount(x.get("amount") or "")
    if amt is None or float(amt) <= 0:
        raise ValueError("err_amount")
    with lock:
        con = _own_conn()
        try:
            if x.get("id"):
                con.execute("UPDATE owner_moves SET entity=?, day=?, kind=?, amount=?, note=? WHERE id=?", (str(x.get("entity") or ""), day, k, str(amt), str(x.get("note") or ""), int(x["id"])))
                i = int(x["id"])
            else:
                i = con.execute("INSERT INTO owner_moves(entity, day, kind, amount, note, created) VALUES(?,?,?,?,?,?)",
                                (str(x.get("entity") or ""), day, k, str(amt), str(x.get("note") or ""), now())).lastrowid
            con.commit()
            return i
        finally:
            con.close()


def move_delete(i):
    with lock:
        con = _own_conn()
        try:
            con.execute("DELETE FROM owner_moves WHERE id=?", (int(i),))
            con.commit()
        finally:
            con.close()


def revenue_list(con, pid):
    return rows(con.execute("SELECT * FROM own_revenue WHERE property_id=? ORDER BY day DESC, id DESC", (int(pid),)))


def revenue_save(x):
    day = _chk_date(x.get("day"), True)
    amt = parse_amount(x.get("amount") or "")
    if amt is None or float(amt) <= 0:
        raise ValueError("err_amount")
    pid = int(x.get("property_id") or 0)
    with lock:
        con = _own_conn()
        try:
            if not con.execute("SELECT 1 FROM properties WHERE id=?", (pid,)).fetchone():
                raise ValueError("err_prop_missing")
            cur = str(x.get("currency") or "EUR").upper()[:3]
            if x.get("id"):
                con.execute("UPDATE own_revenue SET day=?, source=?, amount=?, currency=?, note=? WHERE id=? AND property_id=?",
                            (day, str(x.get("source") or "").strip(), str(amt), cur, str(x.get("note") or ""), int(x["id"]), pid))
                i = int(x["id"])
            else:
                i = con.execute("INSERT INTO own_revenue(property_id, day, source, amount, currency, note, created) VALUES(?,?,?,?,?,?,?)",
                                (pid, day, str(x.get("source") or "").strip(), str(amt), cur, str(x.get("note") or ""), now())).lastrowid
            con.commit()
            return i
        finally:
            con.close()


def revenue_delete(i):
    with lock:
        con = _own_conn()
        try:
            con.execute("DELETE FROM own_revenue WHERE id=?", (int(i),))
            con.commit()
        finally:
            con.close()


def own_summary(con, p):
    """One own production: what you put in (costs, in euros), what came back, and what is still open."""
    inv = cost = rev = 0.0
    for d in property_invoices(con, p["id"]):
        if doc_type_of(d.get("doc_type")) in ("receipt", "payment_proof"):
            continue
        v = signed_total(d)
        if v is None:
            continue
        if d["kind"] == "income":
            rev += _eur(con, v, d.get("currency"), d.get("doc_date"))
        else:
            cost += _eur(con, v, d.get("currency"), d.get("doc_date"))
    for e in list_expenses(con, p["id"]):
        if not e.get("doc_id"):
            cost += _eur(con, _num(e.get("amount")) or 0, p.get("currency"), e.get("exp_date"))
    for r in revenue_list(con, p["id"]):
        rev += _eur(con, _num(r.get("amount")) or 0, r.get("currency"), r.get("day"))
    budget = _eur(con, _num(p.get("price")) or 0, p.get("currency"), _today().isoformat())
    return {"budget": round(budget, 2), "invested": round(cost, 2), "earned": round(rev, 2), "open": round(cost - rev, 2), "left": round(budget - cost, 2) if budget else None}


def books(entity_id=None):
    """The books of one entity over its dates. Income and costs are what was paid, in euros. Starting funds are optional: without them there is no funds line."""
    s = get_settings()
    es = entities_list(s)
    e = next((x for x in es if x["id"] == entity_id), None) or entity_at(None, s)
    lo, hi = e["start"] or "0000-01-01", e["end"] or "9999-12-31"
    con = _own_conn()
    try:
        inc_in = inc_gross = inc_open = cost_net = cost_gross = cost_open = 0.0
        for d in con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice' AND doc_date>=? AND doc_date<=?", (lo, hi)):
            d = dict(d)
            if doc_type_of(d.get("doc_type")) in ("receipt", "payment_proof"):
                continue
            v = signed_total(d)
            if v is None:
                continue
            g = _eur(con, v, d.get("currency"), d.get("doc_date"))
            vat = _num(d.get("vat")) or 0
            net = _eur(con, v - vat, d.get("currency"), d.get("doc_date")) if vat else g
            paid = bool(d.get("paid"))
            if d["kind"] == "income":
                if paid:
                    inc_gross += g
                    inc_in += net
                else:
                    inc_open += g
            else:
                if paid:
                    cost_gross += g
                    cost_net += net
                else:
                    cost_open += g
        for r in con.execute("SELECT e.* FROM expenses e WHERE e.removed=0 AND COALESCE(e.doc_id,0)=0 AND e.exp_date>=? AND e.exp_date<=?", (lo, hi)):
            r = dict(r)
            pc = con.execute("SELECT currency FROM properties WHERE id=?", (r["property_id"],)).fetchone()
            a = _eur(con, _num(r.get("amount")) or 0, pc[0] if pc else "EUR", r.get("exp_date"))
            if (r.get("paid_at") or ""):
                cost_gross += a
                cost_net += a
            else:
                cost_open += a
        for r in con.execute("SELECT * FROM own_revenue WHERE day>=? AND day<=?", (lo, hi)):
            a = _eur(con, _num(r["amount"]) or 0, r["currency"], r["day"])
            inc_gross += a
            inc_in += a
        moves = rows(con.execute("SELECT * FROM owner_moves WHERE entity=? ORDER BY day DESC, id DESC", (e["id"],)))
        mv_in = sum(_num(m["amount"]) or 0 for m in moves if MOVE_KINDS.get(m["kind"]) == 1)
        mv_out = sum(_num(m["amount"]) or 0 for m in moves if MOVE_KINDS.get(m["kind"]) == -1)
        out = {"entity": e, "from": e["start"], "to": e["end"], "income": round(inc_in, 2), "income_gross": round(inc_gross, 2), "income_open": round(inc_open, 2),
               "costs": round(cost_net, 2), "costs_gross": round(cost_gross, 2), "costs_open": round(cost_open, 2), "result": round(inc_in - cost_net, 2),
               "moves": moves, "moves_in": round(mv_in, 2), "moves_out": round(mv_out, 2), "funds": None}
        funds = parse_amount(e.get("funds") or "")
        if funds is not None:
            left = float(funds) + inc_gross - cost_gross + mv_in - mv_out
            today = _today().isoformat()
            a0 = max(lo, (_today() - timedelta(days=183)).isoformat())
            spent = 0.0
            for d in con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice' AND kind='expense' AND paid=1 AND doc_date>=? AND doc_date<=?", (a0, min(hi, today))):
                d = dict(d)
                if doc_type_of(d.get("doc_type")) in ("receipt", "payment_proof"):
                    continue
                v = signed_total(d)
                if v is not None:
                    spent += _eur(con, v, d.get("currency"), d.get("doc_date"))
            for r in con.execute("SELECT * FROM expenses WHERE removed=0 AND COALESCE(doc_id,0)=0 AND COALESCE(paid_at,'')<>'' AND exp_date>=? AND exp_date<=?", (a0, min(hi, today))):
                spent += _num(r["amount"]) or 0
            months = max(1.0, (date.fromisoformat(today) - date.fromisoformat(a0)).days / 30.4)
            avg = spent / months
            out["funds"] = {"start": round(float(funds), 2), "left": round(left, 2), "avg_spend": round(avg, 2), "months_left": round(left / avg, 1) if avg > 0 and left > 0 else None}
        own = []
        for p in list_properties(con, include_closed=True):
            if p.get("business") == OWN_BIZ:
                sm = own_summary(con, p)
                own.append(dict(sm, id=p["id"], ref=p["ref"], title=p.get("address") or "", state=p.get("state")))
        out["own"] = own
        out["own_total"] = {k: round(sum(x[k] for x in own), 2) for k in ("invested", "earned", "open")}
        out["entities"] = es
        return out
    finally:
        con.close()
