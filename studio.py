import time as _t0mod
import os as _os0
_os0.environ["PS_T0"] = str(_t0mod.time())     # V4.3.3: start of the process, for startup_times.txt
import base64
import csv
import io
import json
import os
import tempfile
import re
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
import webbrowser
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import Flask, jsonify, render_template, request, send_from_directory, send_file, Response

if getattr(sys, "frozen", False):
    RES_DIR = sys._MEIPASS
    APP_DIR = os.environ.get("PS_HOME") or os.path.dirname(sys.executable)     # app.py sets PS_HOME (see home_dir there)
    if sys.platform == "darwin" and not os.environ.get("PS_HOME"):      # inside a Mac .app the folder is read-only
        APP_DIR = os.path.expanduser("~/Documents/ProductionStudio")
    os.makedirs(APP_DIR, exist_ok=True)
else:
    APP_DIR = RES_DIR = os.path.dirname(os.path.abspath(__file__))

VERSION = "4.7.14"
try:
    from build_info import BUILD
except ImportError:
    BUILD = "0"
os.environ["PS_RES"] = RES_DIR
UPDATE_DIR = os.path.join(APP_DIR, "update")
os.makedirs(UPDATE_DIR, exist_ok=True)
sys.path.insert(0, RES_DIR)


def update_allowed():
    """app.py decides whether the update folder may be used (its BUILD.txt must be newer than this program)."""
    return os.environ.get("PS_UPDATE_OK") != "0"


def load_updates():
    """Files in the 'update' folder next to the program replace the built-in modules. No rebuild needed."""
    import importlib.util
    loaded = []
    if not update_allowed():
        return loaded
    for name in ("clauses_i18n", "docs_schema", "pricelist", "invoice_pdf", "docs_build", "records", "readers",
                 "arc_readers", "arc_lookup", "arc_core", "arc_contracts", "arc_agreements", "arc_app"):
        f = os.path.join(UPDATE_DIR, name + ".py")
        if not os.path.exists(f):
            continue
        try:
            spec = importlib.util.spec_from_file_location(name, f)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
            loaded.append(name)
        except Exception as e:      # a broken update must never stop the program: fall back to the built-in file
            sys.modules.pop(name, None)
            print("update file ignored:", name, repr(e), flush=True)
    return loaded


UPDATES_LOADED = load_updates()
import invoice_pdf  # noqa: E402
import docs_build  # noqa: E402
import pricelist  # noqa: E402
import records  # noqa: E402
from docs_build import build_doc  # noqa: E402
docs_build.BRAND_DIRS[:] = [os.path.join(APP_DIR, "brand"), os.path.join(UPDATE_DIR, "static", "brand"), os.path.join(RES_DIR, "static", "brand")]


def proposal_total(d):
    """The amount a proposal comes to after every discount; it becomes the fee of the project the proposal starts. Empty when there is no amount."""
    try:
        t = docs_build.proposal_amounts(d)["total"]
    except Exception:
        return str(d.get("total") or "")
    return "" if t <= 0 else format(t, "f")

from docs_schema import CODES, DEFAULT_NUMBERING, LABELS, SCHEMAS, SETTINGS_FORM, CURRENCIES  # noqa: E402
import docs_schema  # noqa: E402

DATA = os.path.join(APP_DIR, "data")
OUT = os.path.join(APP_DIR, "invoices_pdf")
DOCS = os.path.join(APP_DIR, "documents")
PRICE = os.path.join(APP_DIR, "pricelist")
ARCHIVE = os.path.join(APP_DIR, "archive")
EXPORTS = os.path.join(APP_DIR, "exports")
INBOX = os.path.join(APP_DIR, "inbox")
USER_LANGS = os.path.join(APP_DIR, "languages")
USER_FONTS = os.path.join(APP_DIR, "fonts")
BUNDLED_LANGS = os.path.join(RES_DIR, "languages")
for _d in (DATA, OUT, DOCS, USER_LANGS, USER_FONTS):
    os.makedirs(_d, exist_ok=True)


def logo_path():
    user = os.path.join(APP_DIR, "logo.png")
    return user if os.path.exists(user) else os.path.join(RES_DIR, "static", "logo.png")


def jbody():
    """The JSON body as a dict, whatever was sent (nothing, a list, text)."""
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


app = Flask(__name__, template_folder=os.path.join(RES_DIR, "templates"), static_folder=os.path.join(RES_DIR, "static"))
lock = threading.RLock()
app.json.sort_keys = False


@app.errorhandler(Exception)
def _any_error(e):
    """A bug must never show a blank page or raw HTML: the interface gets a short message it can display."""
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e
    import traceback
    traceback.print_exc()
    return jsonify(error="Something went wrong: " + repr(e)[:140]), 500
if update_allowed() and os.path.isdir(os.path.join(UPDATE_DIR, "templates")):
    from jinja2 import ChoiceLoader, FileSystemLoader
    app.jinja_loader = ChoiceLoader([FileSystemLoader(os.path.join(UPDATE_DIR, "templates")), app.jinja_loader])


def read_update_build():
    try:
        with open(os.path.join(UPDATE_DIR, "BUILD.txt"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


PRODUCT = "Production Studio"       # one place for the program name
MAKER = "EIGER VISUALS"


@app.route("/api/about")
def about_api():
    s = get_settings()
    legal = (s.get("company_legal") or "").strip()
    return jsonify(product=PRODUCT, maker=MAKER, version=VERSION, build=BUILD, legal=legal or MAKER,
                   address=s.get("legal_address", ""), lines=(s.get("header_lines") or []) + (s.get("header_red_lines") or []),
                   year=time.strftime("%Y"))


@app.route("/api/licences")
def licences_api():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "licences.txt"), encoding="utf-8") as f:
            return jsonify(text=f.read())
    except OSError:
        return jsonify(text="")


@app.route("/api/version")
def version_api():
    note = ""
    try:
        with open(os.path.join(UPDATE_DIR, "VERSION.txt"), encoding="utf-8") as f:
            note = f.read().strip()
    except OSError:
        pass
    active = update_allowed() and bool(read_update_build())
    return jsonify(version=VERSION, update=note if active else "", files=UPDATES_LOADED, data_dir=APP_DIR, can_restart=bool(getattr(sys, "frozen", False)))


# ---------------------------------------------------------------- installing an update zip from inside the program

WINDOW = {"w": None}
UPDATE_FILES = ("studio.py", "clauses_i18n.py", "docs_schema.py", "pricelist.py", "invoice_pdf.py", "docs_build.py", "records.py", "readers.py",
                "arc_readers.py", "arc_lookup.py", "arc_core.py", "arc_contracts.py", "arc_agreements.py", "arc_app.py", "BUILD.txt", "VERSION.txt")


def _update_members(files):
    """files: {path inside the zip: bytes}. Returns {path in the update folder: bytes}, or None when this is not a
    Production Studio update. A single top folder around everything is accepted."""
    data = {n.replace("\\", "/").lstrip("/"): b for n, b in files.items()}
    builds = [n for n in data if (n == "BUILD.txt" or n.endswith("/BUILD.txt")) and (n[:-len("BUILD.txt")] + "studio.py") in data]
    if not builds:
        return None
    root = min(builds, key=len)[:-len("BUILD.txt")]
    keep = {}
    for n, b in data.items():
        if not n.startswith(root):
            continue
        rel = n[len(root):]
        if not rel or ".." in rel.split("/") or ":" in rel:
            continue
        if rel in UPDATE_FILES or rel.startswith(("templates/", "static/", "languages/")):
            keep[rel] = b
    return keep if "BUILD.txt" in keep and "studio.py" in keep else None


def _upd_err(msg, code=400, **kw):
    return jsonify(ok=False, message=msg, **kw), code


@app.route("/api/update/install", methods=["POST"])
def update_install():
    """Installs an UPDATE zip. It is checked first; nothing is changed when anything is wrong."""
    import zipfile
    files = {}
    for f in request.files.getlist("file"):
        raw = f.read()
        try:
            zf = zipfile.ZipFile(io.BytesIO(raw))
            for n in zf.namelist():
                if not n.endswith("/"):
                    files[n] = zf.read(n)
        except zipfile.BadZipFile:
            return _upd_err("This is not a Production Studio update file.")
    keep = _update_members(files) if files else None
    if not keep:
        return _upd_err("This is not a Production Studio update file.")
    build = keep["BUILD.txt"].decode("utf-8", "replace").strip()
    m = re.search(r'^VERSION = "([^"]+)"', keep["studio.py"].decode("utf-8", "replace"), re.M)
    version = "V" + m.group(1) if m else ""
    if not re.fullmatch(r"\d{8}-\d{6}", build):
        return _upd_err("This is not a Production Studio update file.")
    if build <= BUILD:
        return _upd_err("This update ({v}) is older than the program you have. Nothing was changed.", version=version)
    if build == read_update_build():
        return _upd_err("This update ({v}) is already installed.", version=version)
    try:
        os.makedirs(UPDATE_DIR, exist_ok=True)
        for name in os.listdir(UPDATE_DIR):          # clear what an earlier update left, keep only what is new
            pth = os.path.join(UPDATE_DIR, name)
            for i in range(5):
                try:
                    shutil.rmtree(pth) if os.path.isdir(pth) else os.remove(pth)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(0.3)
        for rel in sorted(keep, key=lambda r: r == "BUILD.txt"):      # BUILD.txt last: a half-copied update is never used
            out = os.path.join(UPDATE_DIR, *rel.split("/"))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            for i in range(5):
                try:
                    with open(out, "wb") as o:
                        o.write(keep[rel])
                    break
                except OSError:
                    if i == 4:
                        raise
                    time.sleep(0.3)
    except OSError as e:
        print("update install failed:", repr(e), flush=True)
        return _upd_err("The update could not be installed.", 500, detail=str(e))
    print("update installed:", version, build, flush=True)
    return jsonify(ok=True, version=version, can_restart=bool(getattr(sys, "frozen", False)))


@app.route("/api/restart", methods=["POST"])
def restart():
    """Opens the program again a moment after this copy has closed, so the new update is used."""
    if not getattr(sys, "frozen", False):
        return _upd_err("Restart the program yourself to use the update.")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI_", "_MEIPASS", "PS_UPDATE_OK")) and k != "PYINSTALLER_RESET_ENVIRONMENT"}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"           # the new copy is a fresh program, not a child of this one
    exe = sys.executable
    try:
        if os.name == "nt":
            subprocess.Popen([exe, "--after", str(os.getpid())], cwd=os.path.dirname(exe), env=env,
                             creationflags=0x00000008 | 0x00000200, close_fds=True)
        else:
            app_path = exe.split(".app/")[0] + ".app" if ".app/" in exe else exe
            subprocess.Popen(["/bin/sh", "-c", f'sleep 2; open -n "{app_path}"'], env=env, start_new_session=True)
    except OSError as e:
        print("restart failed:", repr(e), flush=True)
        return _upd_err("Restart the program yourself to use the update.")
    print("restarting", flush=True)

    def bye():
        try:
            if WINDOW.get("w"):
                WINDOW["w"].destroy()
        except Exception:
            pass
        os._exit(0)
    threading.Timer(0.6, bye).start()
    return jsonify(ok=True)


def wait_for_previous():
    """Started by Restart now: wait (at most 20 s) until the copy that started us has closed."""
    if "--after" not in sys.argv:
        return
    try:
        pid = int(sys.argv[sys.argv.index("--after") + 1])
    except (ValueError, IndexError):
        return
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x00100000, False, pid)        # SYNCHRONIZE
        if h:
            ctypes.windll.kernel32.WaitForSingleObject(h, 20000)
            ctypes.windll.kernel32.CloseHandle(h)
    else:
        for _ in range(100):
            try:
                os.kill(pid, 0)
            except OSError:
                break
            time.sleep(0.2)
    time.sleep(0.5)


LIST_KEYS = ["header_lines", "header_red_lines", "sign_lines", "scan_folders"]
DEFAULT_SETTINGS = {
    "company_legal": "", "legal_address": "", "tax_id": "",
    "header_lines": [], "header_red_lines": [], "sign_lines": [],
    "font_title": "Arial Black", "font_sub": "Trebuchet MS", "font_body": "Arial",
    "color_accent": "FF0000", "color_dark": "111111", "color_price": "2E9E5B",
    "ui_lang": "en", "default_currency": "EUR", "ref_currency": "EUR", "invoice_lang": "en", "date_format": "DD/MM/YYYY", "payment_days": 30,
    "default_tax_note": "", "account_holder": "", "bank_name": "", "iban": "", "bic": "", "payment_note": "",
    "setup_done": False, "issuer_region": "", "other_invoicing": True, "bills_swiss": False,
    "vat_registered": False, "vat_rates": "",
    "reg_country": "", "entity_type": "", "vat_period": "quarterly", "tax_track_saft": True, "tax_start": "", "tab_order": "",
    "swiss_iban": "", "swiss_holder": "", "creditor_street": "", "creditor_house_num": "", "creditor_pcode": "", "creditor_city": "", "creditor_country": "CH",
    "file_pattern": "{number}_{client}", "tier_1": "Low", "tier_2": "Standard", "tier_3": "High",
    "style_PROP": "Brand", "style_LSA": "Brand", "style_RLS": "Brand", "style_PRPT": "Brand", "style_CLSHT": "Brand", "style_SHTLST": "Brand", "style_AUD": "Brand", "brand_style_v479": True, "style_STORY": "Slate",
    "wm_opacity": 8, "wm_color": "B8B8B8", "ui_pattern": True, "ui_pattern_strength": 4,
    "epc_qr": True, "pay_note_other": "", "pay_link": "", "pay_link_label": "",
    "scan_watch": False, "scan_folders": [],
    "motion": "Subtle",
}


def path(name):
    return os.path.join(DATA, name)


def load(name, default):
    try:
        with open(path(name), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save(name, obj):
    tmp = path(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path(name))


def documents_dir():
    """The real Documents folder. On Windows it can be moved (for example into OneDrive), so ask Windows."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD), ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]
            g = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
            pth = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(pth)) == 0:
                val = pth.value
                ctypes.windll.ole32.CoTaskMemFree(pth)
                if val:
                    return val
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


DEFAULT_ARCHIVE, DEFAULT_INBOX, DEFAULT_EXPORTS = ARCHIVE, INBOX, EXPORTS
_stor = load("storage.json", {})        # where the invoice archive lives (V2.5.0): any folder, also an external drive or a network share
if str(_stor.get("archive_dir") or "").strip():
    ARCHIVE = str(_stor["archive_dir"]).strip()
if str(_stor.get("inbox_dir") or "").strip():
    INBOX = str(_stor["inbox_dir"]).strip()
if str(_stor.get("exports_dir") or "").strip():
    EXPORTS = str(_stor["exports_dir"]).strip()
try:
    records.configure(load, save, ARCHIVE, DOCS, OUT, EXPORTS, LABELS)
except OSError as _e:                    # the drive is not connected: start anyway, the Invoice Archive tab shows a warning
    print("archive folder not reachable:", repr(_e)[:100], flush=True)
    records._cfg.update(load=load, save=save, archive=ARCHIVE, docs=DOCS, out=OUT, exports=EXPORTS, labels=LABELS)


def get_settings():
    s = dict(DEFAULT_SETTINGS)
    saved = load("settings.json", {})
    s.update(saved)
    if str(s.get("color_accent", "")).lstrip("#").upper() in ("C8102E", "DC0000"):    # the old crimson default looked pink; the brand red is Alpine Red
        s["color_accent"] = "FF0000"
    if not saved.get("brand_style_v479"):                # V4.7.9: the white documents take the brand look once; the dark ones stay
        for k in ("style_PROP", "style_LSA", "style_RLS", "style_PRPT", "style_CLSHT", "style_SHTLST", "style_AUD"):
            s[k] = "Brand"
    records.DATE_FMT = s.get("date_format") or "DD/MM/YYYY"
    records.COMPANY = s.get("company_legal", "")
    num = json.loads(json.dumps(DEFAULT_NUMBERING))
    for code, v in (saved.get("numbering") or {}).items():
        if code in num:
            num[code].update({k: v[k] for k in ("pattern", "next") if k in v})
    s["numbering"] = num
    return s


def render_number(pattern, n, today=None):
    d = today or date.today()

    def pad(m):
        return str(n).zfill(len(m.group(0)) - 2)
    out = pattern.replace("{YYYY}", f"{d.year}").replace("{YY}", f"{d.year % 100:02d}").replace("{MM}", f"{d.month:02d}").replace("{DD}", f"{d.day:02d}")
    return re.sub(r"\{N+\}", pad, out)


def ref_for(code, s=None):
    s = s or get_settings()
    return render_number(s["numbering"][code]["pattern"], int(s["numbering"][code]["next"]))


def counter_from(number, pattern):
    """Read the counter back out of a number that follows the pattern, or None."""
    rx = re.escape(pattern)
    rx = re.sub(r"\\\{N+\\\}", r"(\\d+)", rx)
    for t in ("YYYY", "YY", "MM", "DD"):
        rx = rx.replace(r"\{%s\}" % t, r"\d+")
    m = re.fullmatch(rx, number)
    return int(m.group(1)) if m and m.groups() else None


def bump(s, code, number):
    n = counter_from(number, s["numbering"][code]["pattern"])
    if n is not None and n >= int(s["numbering"][code]["next"]):
        s["numbering"][code]["next"] = n + 1
        save("settings.json", s)


def file_name(s, number, d, ext):
    vals = {"number": number, "client": d.get("client", ""), "project": d.get("project_title", ""), "date": d.get("date", "")}
    name = s["file_pattern"] or "{number}"
    for k, v in vals.items():
        name = name.replace("{%s}" % k, str(v or ""))
    base = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return (re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("_") or "document") + ext


# ---------- pages and settings ----------
@app.route("/")
def index():
    try:
        load_lists()          # makes pricelist/pricelist.xlsx on the first start
    except Exception as e:
        print("price list:", repr(e), flush=True)
    return render_template("index.html")


def setup_errors(s):
    if not s["company_legal"].strip():
        return "Enter your company or business name."
    if s["issuer_region"] not in ("CH", "EU", "OTHER"):
        return "Choose where you are registered."
    if s.get("reg_country") and s["reg_country"] != "XX" and not re.fullmatch(r"[A-Z]{2}", s["reg_country"]):
        return "Choose the country where you are registered."
    if s["issuer_region"] == "CH" and not s["swiss_iban"].strip():
        return "Enter your Swiss IBAN: the Swiss QR-bill needs it."
    if s["issuer_region"] != "CH":
        if s["bills_swiss"] and not s["swiss_iban"].strip():
            return "You bill Swiss clients: enter your Swiss IBAN."
        if not s["iban"].strip():
            return "Enter the IBAN or account number that clients outside Switzerland should pay to."
    if s["swiss_iban"].strip() and not (s["creditor_pcode"].strip() and s["creditor_city"].strip()):
        return "The Swiss QR-bill needs the postcode and town of the account holder."
    return ""


def vat_rate_list(s):
    out = []
    for x in re.split(r"[;,\n]+", s.get("vat_rates", "")):
        x = x.strip().replace("%", "").replace(",", ".")
        try:
            if x and float(x) >= 0:
                out.append(x)
        except ValueError:
            pass
    return out


def invoice_mode(s, country):
    """What kind of document the setup allows for a client in this country."""
    swiss_client = (country or "").strip().upper() == "CH"
    if s["issuer_region"] == "CH":
        return {"kind": "invoice", "qr": True, "currency": "CHF", "original": "off", "vat_rates": vat_rate_list(s) if s["vat_registered"] else []}
    notice = bool(s["other_invoicing"])
    qr = swiss_client and bool(s["bills_swiss"]) and bool(s["swiss_iban"].strip())
    cur = "CHF" if qr else ((s["ref_currency"] if notice else s["default_currency"]) or "EUR")
    return {"kind": "notice" if notice else "invoice", "qr": qr, "currency": cur, "original": "required" if notice else "optional", "vat_rates": vat_rate_list(s) if (s["vat_registered"] and not notice) else []}


@app.route("/api/invoice-mode")
def invoice_mode_api():
    return jsonify(invoice_mode(get_settings(), request.args.get("country", "")))


@app.route("/api/openurl", methods=["POST"])
def openurl_api():
    url = (jbody()).get("url", "")
    if not url.startswith("https://www.google.com/maps/"):
        return jsonify(error="Only Google Maps links can be opened from here."), 400
    webbrowser.open(url)
    return jsonify(ok=True)


@app.route("/api/settings", methods=["GET", "POST"])
def settings_api():
    helper_msg = ""
    with lock:
        if request.method == "POST":
            body = jbody()
            s = get_settings()
            for k, v in body.items():
                if k == "numbering":
                    for row in v:
                        code = row.get("code")
                        if code in s["numbering"]:
                            try:
                                s["numbering"][code] = {"pattern": row["pattern"].strip() or DEFAULT_NUMBERING[code]["pattern"], "next": max(1, int(row["next"]))}
                            except (ValueError, KeyError):
                                pass
                elif k in LIST_KEYS:
                    s[k] = [x.strip() for x in (v if isinstance(v, list) else str(v).split("\n")) if x.strip()]
                elif k in DEFAULT_SETTINGS:
                    s[k] = v
            s["payment_days"] = int(float(s["payment_days"] or 30))
            for k in ("setup_done", "other_invoicing", "bills_swiss", "vat_registered", "tax_track_saft", "epc_qr", "ui_pattern", "scan_watch"):
                s[k] = bool(s[k])
            s["reg_country"] = str(s.get("reg_country", "") or "").strip().upper()
            if s["reg_country"]:        # the region follows the country
                s["issuer_region"] = {"CH": "CH", "EU": "EU", "EEA": "EU", "INTL": "OTHER"}.get(records.region_of(s["reg_country"]), s["issuer_region"])
            if s.get("entity_type") not in ("", "independent", "company"):
                s["entity_type"] = ""
            if s.get("vat_period") not in ("monthly", "quarterly"):
                s["vat_period"] = "quarterly"
            if s.get("motion") not in ("Off", "Subtle", "Full"):
                s["motion"] = "Subtle"
            if body.get("setup_done"):
                err = setup_errors(s)
                if err:
                    return jsonify(error=err), 400
            was = bool(load("settings.json", {}).get("scan_watch")) and s.get("scan_folders") == load("settings.json", {}).get("scan_folders")
            save("settings.json", s)
            arc_sync(s)
            helper_msg = ""
            if s.get("scan_watch"):
                if not was:
                    scan_baseline(s)
                helper_msg = scan_helper_install(s)
            else:
                scan_helper_remove()
        s = get_settings()
        out = dict(s)
        out["helper_message"] = helper_msg
        for k in LIST_KEYS:
            out[k] = "\n".join(s[k])
        out["numbering"] = [{"code": c, "doc": LABELS[c], "pattern": s["numbering"][c]["pattern"], "next": s["numbering"][c]["next"],
                             "preview": ref_for(c, s)} for c in CODES]
        return jsonify(out)


@app.route("/api/logo", methods=["POST"])
def logo_api():
    d = jbody()
    try:
        raw = base64.b64decode(d["data"])
    except Exception:
        return jsonify(error="The image could not be read."), 400
    if not raw.startswith(b"\x89PNG"):
        return jsonify(error="Use a PNG image (a transparent background works best)."), 400
    with open(os.path.join(APP_DIR, "logo.png"), "wb") as f:
        f.write(raw)
    return jsonify(ok=True)


@app.route("/api/logo", methods=["DELETE"])
def logo_delete():
    p = os.path.join(APP_DIR, "logo.png")
    if os.path.exists(p):
        os.remove(p)
    return jsonify(ok=True)


@app.route("/logo.png")
def logo_file():
    p = logo_path()
    return send_from_directory(os.path.dirname(p), os.path.basename(p))


# ---------- fonts installed on this computer, for the slide decks (V4.6.1) ----------
_SYSFONTS = {}


def system_font_dirs():
    home = os.path.expanduser("~")
    if os.name == "nt":
        return [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"), USER_FONTS]
    if sys.platform == "darwin":
        return ["/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts", os.path.join(home, "Library", "Fonts"), USER_FONTS]
    return ["/usr/share/fonts", "/usr/local/share/fonts", os.path.join(home, ".fonts"), os.path.join(home, ".local", "share", "fonts"), USER_FONTS]


def windows_registry_fonts():
    """Every font Windows lists as installed, including per-user and store fonts that are not in C:\\Windows\\Fonts."""
    out = []
    if os.name != "nt":
        return out
    try:
        import winreg
        wf = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                k = winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
            except OSError:
                continue
            i = 0
            while True:
                try:
                    _n, v, _t = winreg.EnumValue(k, i)
                except OSError:
                    break
                i += 1
                if isinstance(v, str):
                    out.append(v if os.path.isabs(v) else os.path.join(wf, v))
    except Exception:
        pass
    return out


def scan_system_fonts(force=False):
    if _SYSFONTS and not force:
        return _SYSFONTS
    _SYSFONTS.clear()
    seen = set()

    def add(f):
        if f in seen or not f.lower().endswith((".ttf", ".otf", ".ttc")) or not os.path.isfile(f):
            return
        seen.add(f)
        for idx in range(40 if f.lower().endswith(".ttc") else 1):
            info = _font_names(f, idx)
            if not info:
                break
            if info["family"]:
                _SYSFONTS.setdefault(info["family"], []).append({"file": f, "style": (info["style"] or "Regular").lower(), "ttf": info["ttf"] and not f.lower().endswith(".ttc"), "idx": idx})
    for base in system_font_dirs():
        for root, _d, files in os.walk(base):
            for fn in files:
                add(os.path.join(root, fn))
    for f in windows_registry_fonts():
        add(f)
    return _SYSFONTS


def find_font_file(family, bold=False):
    """The TrueType file of a family installed on this computer (a PDF needs the file; PowerPoint only needs the name)."""
    fam = scan_system_fonts().get(family) or next((v for k, v in scan_system_fonts().items() if k.lower() == str(family).lower()), None)
    if not fam:
        return None
    pref = ("bold", "regular", "book", "roman", "normal") if bold else ("regular", "book", "roman", "normal", "medium")
    for st in pref:
        for x in fam:
            if x["ttf"] and x["style"] == st:
                return x["file"]
    return next((x["file"] for x in fam if x["ttf"]), None)


docs_build.FONT_FINDER[0] = find_font_file


def font_file_for(family, bold=False):
    fam = scan_system_fonts().get(family)
    if not fam:
        return None
    want = ("bold",) if bold else ("regular", "book", "roman", "normal", "medium")
    for st in want:
        for x in fam:
            if x["style"] == st and not x["file"].lower().endswith(".ttc"):
                return x["file"]
    return next((x["file"] for x in fam if not x["file"].lower().endswith(".ttc")), None)


@app.route("/api/fonts/file")
def fonts_file_api():
    """The installed font file itself, so the screen shows exactly what the PDF will use. Only fonts found by the scan are served."""
    fp = font_file_for(request.args.get("f", ""), request.args.get("b") == "1")
    if not fp:
        return Response(status=404)
    return send_from_directory(os.path.dirname(fp), os.path.basename(fp), max_age=3600)


@app.route("/api/fonts/system")
def fonts_system_api():
    return jsonify(families=sorted(scan_system_fonts().keys(), key=str.lower))


@app.route("/api/deck/layout", methods=["POST"])
def deck_layout_api():
    d = jbody()
    s = get_settings()
    docs_build.LANG = d.get("lang") if d.get("lang") in docs_build.LI else (s.get("ui_lang") if s.get("ui_lang") in docs_build.LI else "en")
    kind = d.get("kind") or "Text"
    if d.get("defaults"):
        return jsonify(slides=docs_build.deck_defaults(d, s))
    return jsonify(slide=docs_build.deck_layout(kind, d.get("spec") or {}, d, s))


# ---------- pictures inside documents (V4.6.0) ----------
DOCIMG = os.path.join(APP_DIR, "docimages")
os.makedirs(DOCIMG, exist_ok=True)
docs_build.DOCIMG_DIR[0] = DOCIMG


@app.route("/api/docimg", methods=["POST"])
def docimg_upload():
    """One picture for a pitch, a storyboard or a shotlist: kept as a JPEG of at most 1800 px, named by an id the form stores."""
    try:
        from PIL import Image, ImageOps
        raw = base64.b64decode(jbody()["data"])
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        if im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            im = im.convert("RGBA")
            bg.paste(im, mask=im.split()[3])
            im = bg
        im = im.convert("RGB")
        im.thumbnail((1800, 1800))
    except Exception:
        return jsonify(error="That picture could not be read. Use a JPG or PNG file."), 400
    i = uuid.uuid4().hex[:12]
    im.save(os.path.join(DOCIMG, i + ".jpg"), "JPEG", quality=85)
    return jsonify(ok=True, id=i)


@app.route("/api/docimg/<i>")
def docimg_get(i):
    f = docs_build.docimg_path(i)
    if not f:
        return Response(status=404)
    return send_file(f, mimetype="image/jpeg", max_age=3600)


# ---------- scan notifications (V4.6.0) ----------
# A scheduled task (Windows Task Scheduler, or launchd on a Mac) runs a tiny script about once a minute. The script lists the watched
# folders, notifies once for each new file and exits, so nothing stays in memory. The program itself only lists and imports the files.
HELPER = os.path.join(APP_DIR, "helper")
TASK_NAME = "EigerProductionStudioScans"
MAC_LABEL = "com.eigervisuals.productionstudio.scans"


def scan_key(path_):
    try:
        return "%s|%d" % (os.path.abspath(path_), os.path.getsize(path_))
    except OSError:
        return ""


def scan_watch_folders(s=None):
    s = s or get_settings()
    out = [f for f in s.get("scan_folders", []) if f and os.path.isdir(f)]
    return out


def scan_files(folder):
    found = []
    try:
        for n in os.listdir(folder):
            f = os.path.join(folder, n)
            if os.path.isfile(f) and n.lower().endswith(INBOX_EXT) and not n.startswith("."):
                found.append(f)
    except OSError:
        pass
    return found


def scan_candidates():
    home = os.path.expanduser("~")
    docs = documents_dir()
    names = [os.path.join(home, "Pictures", "Scans"), os.path.join(home, "Pictures", "Scanned Documents"), os.path.join(docs, "Scanned Documents"),
             os.path.join(docs, "Scans"), os.path.join(docs, "Scan"), os.path.join(docs, "HP Scans"), os.path.join(docs, "EPSON Scan"), os.path.join(docs, "Epson Scan"),
             os.path.join(docs, "Brother"), os.path.join(docs, "Canon"), os.path.join(docs, "Scanned"), os.path.join(home, "Desktop", "Scans"), os.path.join(home, "Scans")]
    seen, out = set(), []
    for n in names:
        if n.lower() in seen or not os.path.isdir(n):
            continue
        seen.add(n.lower())
        out.append({"path": n, "count": len(scan_files(n))})
    return out


def scan_state_load():
    return load("scans_state.json", {"imported": [], "baseline": []})


def scan_waiting(s=None):
    st = scan_state_load()
    skip = set(st.get("imported", [])) | set(st.get("baseline", []))
    waiting = []
    for folder in scan_watch_folders(s):
        for f in scan_files(folder):
            k = scan_key(f)
            if k and k not in skip:
                waiting.append({"path": f, "name": os.path.basename(f), "key": k, "size": os.path.getsize(f)})
    return waiting


def scan_baseline(s=None):
    """Files already in the folders when watching starts are not news: they are remembered and never announced."""
    st = scan_state_load()
    base = set(st.get("baseline", []))
    for folder in scan_watch_folders(s):
        for f in scan_files(folder):
            k = scan_key(f)
            if k:
                base.add(k)
    st["baseline"] = sorted(base)
    save("scans_state.json", st)
    os.makedirs(HELPER, exist_ok=True)
    with open(os.path.join(HELPER, "notified.txt"), "w", encoding="utf-8") as fh:        # the helper's own memory starts from the same baseline
        fh.write("\n".join(sorted(base | set(load("scans_state.json", {}).get("imported", [])))) + "\n")


PS_SCRIPT = r"""$ErrorActionPreference = 'SilentlyContinue'
$cfg = Get-Content -Raw -Encoding UTF8 '__CFG__' | ConvertFrom-Json
$seenFile = '__SEEN__'
$seen = @{}
if (Test-Path $seenFile) { Get-Content -Encoding UTF8 $seenFile | ForEach-Object { if ($_) { $seen[$_] = 1 } } }
$new = @()
foreach ($d in $cfg.folders) {
  if (-not (Test-Path $d)) { continue }
  Get-ChildItem -LiteralPath $d -File | Where-Object { $cfg.ext -contains $_.Extension.ToLower() -and $_.LastWriteTime -lt (Get-Date).AddSeconds(-20) } | ForEach-Object {
    $k = $_.FullName + '|' + $_.Length
    if (-not $seen.ContainsKey($k)) { $new += $k; $seen[$k] = 1 }
  }
}
if ($args -contains '-Test') { $new = @('test') }
if ($new.Count -gt 0) {
  if ($new[0] -ne 'test') { Add-Content -Encoding UTF8 -Path $seenFile -Value $new }
  $n = $new.Count
  $msg = if ($new[0] -eq 'test') { $cfg.testText } else { if ($n -eq 1) { $cfg.oneText } else { "$n " + $cfg.manyText } }
  [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
  [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
  $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
  $launch = if ($cfg.exe) { " activationType='protocol' launch='file:///" + ($cfg.exe -replace '\\', '/') + "'" } else { '' }
  $esc = [System.Security.SecurityElement]::Escape($msg)
  $xml.LoadXml("<toast$launch><visual><binding template='ToastGeneric'><text>Production Studio</text><text>$esc</text></binding></visual></toast>")
  $toast = New-Object Windows.UI.Notifications.ToastNotification $xml
  [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe').Show($toast)
}
"""

SH_SCRIPT = """#!/bin/sh
SEEN="__SEEN__"
touch "$SEEN"
now=$(date +%s)
for d in __FOLDERS__; do
  [ -d "$d" ] || continue
  for f in "$d"/*; do
    [ -f "$f" ] || continue
    case "$f" in
      *.[pP][dD][fF]|*.[jJ][pP][gG]|*.[jJ][pP][eE][gG]|*.[pP][nN][gG]|*.[tT][iI][fF]|*.[tT][iI][fF][fF]|*.[hH][eE][iI][cC]|*.[wW][eE][bB][pP]) ;;
      *) continue ;;
    esac
    m=$(stat -f%m "$f" 2>/dev/null || stat -c%Y "$f")
    [ $((now - m)) -ge 20 ] || continue
    k="$f|$(stat -f%z "$f" 2>/dev/null || stat -c%s "$f")"
    if ! grep -qxF "$k" "$SEEN"; then
      echo "$k" >> "$SEEN"
      osascript -e 'display notification "__TEXT__" with title "Production Studio"'
    fi
  done
done
"""


def scan_helper_installed():
    try:
        if os.name == "nt":
            return subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, creationflags=0x08000000).returncode == 0
        if sys.platform == "darwin":
            return os.path.exists(os.path.expanduser("~/Library/LaunchAgents/%s.plist" % MAC_LABEL))
    except Exception:
        pass
    return False


def scan_texts(s):
    lang = s.get("ui_lang") or "en"
    return {"en": ("1 new scan. Open Production Studio to add it to the inbox.", "new scans. Open Production Studio to add them to the inbox.", "Test notification from Production Studio."),
            "pt": ("1 nova digitalização. Abra o Production Studio para a juntar à caixa de entrada.", "novas digitalizações. Abra o Production Studio para as juntar à caixa de entrada.", "Notificação de teste do Production Studio."),
            "fr": ("1 nouveau scan. Ouvrez Production Studio pour l'ajouter à la boîte de réception.", "nouveaux scans. Ouvrez Production Studio pour les ajouter à la boîte de réception.", "Notification de test de Production Studio."),
            "es": ("1 escaneo nuevo. Abra Production Studio para añadirlo a la bandeja de entrada.", "escaneos nuevos. Abra Production Studio para añadirlos a la bandeja de entrada.", "Notificación de prueba de Production Studio.")}.get(lang, None) or \
        ("1 new scan. Open Production Studio to add it to the inbox.", "new scans. Open Production Studio to add them to the inbox.", "Test notification from Production Studio.")


def scan_helper_install(s=None):
    """Writes the small script and registers it with the system's scheduler. Returns an error text or ''."""
    s = s or get_settings()
    os.makedirs(HELPER, exist_ok=True)
    folders = scan_watch_folders(s)
    exe = sys.executable if getattr(sys, "frozen", False) else ""
    one, many, test = scan_texts(s)
    cfg = {"folders": folders, "ext": list(INBOX_EXT), "exe": exe, "oneText": one, "manyText": many, "testText": test}
    cfgp, seen = os.path.join(HELPER, "scan_watch.json"), os.path.join(HELPER, "notified.txt")
    with open(cfgp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    try:
        if os.name == "nt":
            ps = os.path.join(HELPER, "scancheck.ps1")
            with open(ps, "w", encoding="utf-8-sig") as f:
                f.write(PS_SCRIPT.replace("__CFG__", cfgp).replace("__SEEN__", seen))
            vbs = os.path.join(HELPER, "scancheck.vbs")
            with open(vbs, "w", encoding="utf-8") as f:       # runs the script with no window at all
                f.write('CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -File ""' + ps + '"" " & WScript.Arguments.Item(0), 0, False\r\n'
                        .replace("WScript.Arguments.Item(0)", '""'))
            r = subprocess.run(["schtasks", "/Create", "/F", "/SC", "MINUTE", "/MO", "1", "/TN", TASK_NAME, "/TR", 'wscript.exe //B //Nologo "%s"' % vbs],
                               capture_output=True, text=True, creationflags=0x08000000)
            return "" if r.returncode == 0 else ("The background check could not be set up: " + (r.stderr or r.stdout).strip()[:160])
        if sys.platform == "darwin":
            sh = os.path.join(HELPER, "scancheck.sh")
            body = SH_SCRIPT.replace("__SEEN__", seen).replace("__TEXT__", one.replace('"', "'")).replace(
                "__FOLDERS__", " ".join("'%s'" % f.replace("'", "'\\''") for f in folders) or "/dev/null")
            with open(sh, "w", encoding="utf-8") as f:
                f.write(body)
            os.chmod(sh, 0o755)
            pl = os.path.expanduser("~/Library/LaunchAgents/%s.plist" % MAC_LABEL)
            os.makedirs(os.path.dirname(pl), exist_ok=True)
            with open(pl, "w", encoding="utf-8") as f:
                f.write('<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
                        '<plist version="1.0"><dict><key>Label</key><string>%s</string><key>ProgramArguments</key><array><string>/bin/sh</string><string>%s</string></array>'
                        '<key>StartInterval</key><integer>60</integer><key>RunAtLoad</key><true/></dict></plist>' % (MAC_LABEL, sh))
            subprocess.run(["launchctl", "unload", pl], capture_output=True)
            r = subprocess.run(["launchctl", "load", pl], capture_output=True, text=True)
            return "" if r.returncode == 0 else ("The background check could not be set up: " + (r.stderr or "").strip()[:160])
    except Exception as e:
        return "The background check could not be set up: " + repr(e)[:140]
    return "The background check works on Windows and on a Mac. While the program is open it still tells you about new scans."


def scan_helper_remove():
    try:
        if os.name == "nt":
            subprocess.run(["schtasks", "/Delete", "/F", "/TN", TASK_NAME], capture_output=True, creationflags=0x08000000)
        elif sys.platform == "darwin":
            pl = os.path.expanduser("~/Library/LaunchAgents/%s.plist" % MAC_LABEL)
            if os.path.exists(pl):
                subprocess.run(["launchctl", "unload", pl], capture_output=True)
                os.remove(pl)
    except Exception:
        pass


@app.route("/api/scans")
def scans_api():
    s = get_settings()
    w = scan_waiting(s) if s.get("scan_watch") else []
    return jsonify(helper=scan_helper_installed(), watching=bool(s.get("scan_watch")), waiting=len(w), files=[{k: x[k] for k in ("name", "size", "key")} for x in w][:50])


@app.route("/api/scans/detect")
def scans_detect():
    return jsonify(folders=scan_candidates())


@app.route("/api/scans/import", methods=["POST"])
def scans_import():
    """Copies the waiting scans into the program's inbox (the originals stay where the scanner put them)."""
    with lock:
        s = get_settings()
        keys = set(jbody().get("keys") or [])
        st = scan_state_load()
        done = []
        os.makedirs(INBOX, exist_ok=True)
        for w in scan_waiting(s):
            if keys and w["key"] not in keys:
                continue
            name, n = os.path.basename(w["path"]), 1
            stem, ext = os.path.splitext(name)
            while os.path.exists(os.path.join(INBOX, name)):
                n += 1
                name = "%s (%d)%s" % (stem, n, ext)
            shutil.copy2(w["path"], os.path.join(INBOX, name))
            st.setdefault("imported", []).append(w["key"])
            done.append(name)
        save("scans_state.json", st)
        return jsonify(ok=True, added=done)


@app.route("/api/scans/test", methods=["POST"])
def scans_test():
    """Shows a test notification now, to prove the background check can reach the screen."""
    s = get_settings()
    if os.name != "nt" or not os.path.exists(os.path.join(HELPER, "scancheck.ps1")):
        return jsonify(ok=False, message="Turn on the background check and save first. The test works on Windows.")
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HELPER, "scancheck.ps1"), "-Test"], creationflags=0x08000000)
    return jsonify(ok=True)


# ---------- brand kit (V4.6.0) ----------
os.makedirs(os.path.join(APP_DIR, "brand"), exist_ok=True)
BRAND_USER = os.path.join(APP_DIR, "brand")
TEMPLATES = os.path.join(APP_DIR, "Templates")
KIT_ROLES = [("logo_dark", "Logo for dark pages", "logo"), ("mark", "Mountain mark (watermark)", "mask"), ("ridge", "Ridge pattern", "mask"),
             ("dots", "Dot grid pattern", "mask"), ("cross", "Cross mark", "mask")]


def kit_status():
    out = []
    for role, label, kind in KIT_ROLES:
        out.append({"role": role, "label": label, "kind": kind, "custom": os.path.exists(os.path.join(BRAND_USER, role + ".png")),
                    "have": bool(docs_build.brand_file(role + ".png"))})
    out.insert(0, {"role": "logo", "label": "Logo for light pages", "kind": "logo", "custom": os.path.exists(os.path.join(APP_DIR, "logo.png")), "have": True})
    return out


@app.route("/api/brandkit")
def brandkit_api():
    s = get_settings()
    return jsonify(items=kit_status(), colors={k: s.get(k) for k in ("color_accent", "color_dark", "color_price", "wm_color", "wm_opacity")},
                   fonts={k: s.get(k) for k in ("font_title", "font_sub", "font_body")}, folder=BRAND_USER, templates=TEMPLATES)


@app.route("/api/brandkit/image", methods=["POST"])
def brandkit_upload():
    d = jbody()
    role = d.get("role")
    kind = {r: k for r, _l, k in KIT_ROLES}.get(role)
    if not kind:
        return jsonify(error="Unknown image."), 400
    try:
        raw = base64.b64decode(d["data"])
        os.makedirs(BRAND_USER, exist_ok=True)
        if kind == "mask":
            raw = docs_build.to_mask_png(raw)
        elif not raw.startswith(b"\x89PNG"):
            return jsonify(error="Use a PNG image (a transparent background works best)."), 400
    except Exception:
        return jsonify(error="The image could not be read."), 400
    with open(os.path.join(BRAND_USER, role + ".png"), "wb") as f:
        f.write(raw)
    docs_build._mask.cache_clear()
    return jsonify(ok=True)


@app.route("/api/brandkit/image/<role>", methods=["DELETE"])
def brandkit_reset(role):
    if role in {r for r, _l, _k in KIT_ROLES}:
        f = os.path.join(BRAND_USER, role + ".png")
        if os.path.exists(f):
            os.remove(f)
        docs_build._mask.cache_clear()
    return jsonify(ok=True)


@app.route("/brand/<role>.png")
def brandkit_image(role):
    """A preview of one kit image: masks are shown in the colour given (default grey), logos as they are."""
    from flask import make_response
    if role == "logo":
        p = logo_path()
        return send_from_directory(os.path.dirname(p), os.path.basename(p))
    if role == "logo_dark":
        f = docs_build.brand_file("logo_dark.png")
        return send_from_directory(os.path.dirname(f), os.path.basename(f)) if f else Response(status=404)
    m = docs_build.brand_mask(role + ".png")
    if m is None:
        return Response(status=404)
    col = (request.args.get("c") or "888888").lstrip("#")[:6]
    try:
        op = max(0.02, min(1.0, float(request.args.get("o") or 1.0)))
    except ValueError:
        op = 1.0
    r = make_response(docs_build.tint_png(m, col, op, width=1400 if role == "ridge" and request.args.get("o") else 600))
    r.headers["Content-Type"] = "image/png"
    r.headers["Cache-Control"] = "no-store"
    return r


def write_stationery():
    """Blank Word pages with the header, footer and page style, saved in the Templates folder for use outside the program."""
    from docx import Document  # noqa: F401
    s = get_settings()
    os.makedirs(TEMPLATES, exist_ok=True)
    made = []
    logo = logo_path() if os.path.exists(logo_path()) else None
    for style in ("Plain", "Brand", "Mountain", "Ridge", "Slate", "Black"):
        doc, _u = docs_build.new_doc(s, "", logo, style=style)
        name = "Stationery - %s.docx" % style
        doc.save(os.path.join(TEMPLATES, name))
        made.append(name)
    with open(os.path.join(TEMPLATES, "README.txt"), "w", encoding="utf-8") as f:
        f.write("These are blank Word pages with your header, footer and page style.\nOpen one in Word and write on it, or copy it for another program.\n"
                "Production Studio makes them again from Settings, Brand kit, Make the templates.\n")
    return made


@app.route("/api/brandkit/templates", methods=["POST"])
def brandkit_templates():
    with lock:
        return jsonify(ok=True, files=write_stationery(), folder=TEMPLATES)


# ---------- languages ----------
def lang_files():
    found = {}
    for folder in (BUNDLED_LANGS, os.path.join(UPDATE_DIR, "templates", "languages"), USER_LANGS):   # an update carries its translations inside templates/languages
        if os.path.isdir(folder):
            for f in sorted(os.listdir(folder)):
                if f.endswith(".json") and not f.startswith("_"):
                    try:
                        with open(os.path.join(folder, f), encoding="utf-8") as fh:
                            found[f[:-5]] = json.load(fh)
                    except (OSError, json.JSONDecodeError):
                        pass
    return found


@app.route("/api/languages")
def languages_api():
    return jsonify([{"code": k, "name": v.get("name", k)} for k, v in lang_files().items()])


@app.route("/api/language-template")
def language_template():
    return send_from_directory(BUNDLED_LANGS, "_template.json", as_attachment=True, download_name="language_template.json")


@app.route("/api/language/<code>")
def language_api(code):
    return jsonify(lang_files().get(code, {"name": "English", "strings": {}}))


# ---------- clients ----------
@app.route("/api/clients", methods=["GET", "POST"])
def clients_api():
    with lock:
        clients = load("clients.json", [])
        if request.method == "POST":
            c = jbody()
            for k in ("name", "city", "country"):
                if not str(c.get(k, "")).strip():
                    return jsonify(error=f"Client field '{k}' is required."), 400
            c["country"] = c["country"].strip().upper()
            if c.get("id"):
                clients = [c if x["id"] == c["id"] else x for x in clients]
            else:
                c["id"] = uuid.uuid4().hex[:10]
                clients.append(c)
            clients.sort(key=lambda x: x["name"].lower())
            save("clients.json", clients)
        return jsonify(clients)


@app.route("/api/clients/<cid>", methods=["DELETE"])
def client_delete(cid):
    with lock:
        save("clients.json", [c for c in load("clients.json", []) if c["id"] != cid])
    return jsonify(ok=True)


# ---------- exchange rate (European Central Bank) ----------
def ssl_contexts():
    ctxs = []
    try:
        import truststore
        ctxs.append(truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
    except Exception:
        pass
    try:
        import certifi
        ctxs.append(ssl.create_default_context(cafile=certifi.where()))
    except Exception:
        pass
    ctxs.append(ssl.create_default_context())
    return ctxs


def ecb_per_eur(cur, wanted):
    """Units of cur per 1 EUR on the last ECB publication day on or before wanted."""
    if cur == "EUR":
        return Decimal(1), wanted.isoformat()
    start = (wanted - timedelta(days=10)).isoformat()
    url = ("https://data-api.ecb.europa.eu/service/data/EXR/D." + cur + ".EUR.SP00.A"
           f"?startPeriod={start}&endPeriod={wanted.isoformat()}&format=csvdata")
    req = urllib.request.Request(url, headers={"User-Agent": "ProductionStudio/1.0"})
    last = None
    for ctx in ssl_contexts():
        try:
            with urllib.request.urlopen(req, timeout=12, context=ctx) as r:
                text = r.read().decode("utf-8-sig")
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise ValueError(f"The ECB publishes no rate for {cur}.")
            last = e
        except (ssl.SSLError, urllib.error.URLError) as e:
            last = e
    else:
        raise last
    best = None
    for row in csv.DictReader(io.StringIO(text)):
        d, v = row.get("TIME_PERIOD"), row.get("OBS_VALUE")
        if d and v and d <= wanted.isoformat() and (best is None or d > best[0]):
            best = (d, v)
    if not best:
        raise ValueError(f"The ECB has no rate for {cur} around that date.")
    return Decimal(best[1]), best[0]


@app.route("/api/rate")
def rate_api():
    try:
        wanted = date.fromisoformat(request.args["date"])
        a, b = request.args["from"].upper(), request.args["to"].upper()
        if a == b:
            return jsonify(rate="1", rate_date=wanted.isoformat())
        pa, da = ecb_per_eur(a, wanted)       # a per EUR
        pb, db = ecb_per_eur(b, wanted)       # b per EUR
        rate = (pb / pa).quantize(Decimal("0.000001"))
        return jsonify(rate=str(rate), rate_date=min(da, db))
    except Exception as e:
        print("rate lookup failed:", repr(e), flush=True)
        reason = getattr(e, "reason", e)
        if isinstance(e, ValueError):
            msg = str(e)
        elif isinstance(reason, ssl.SSLError):
            msg = "Could not make a secure connection to the ECB (a firewall or antivirus may be blocking it)."
        elif isinstance(reason, (socket.gaierror, ConnectionError, TimeoutError)):
            msg = "No internet connection."
        else:
            msg = "The ECB did not answer."
        return jsonify(error=msg + " Type the rate in the box instead."), 502


# ---------- read values from an original invoice PDF ----------
AMOUNT = r"(\d{1,3}(?:[ .\u202f']\d{3})*[.,]\d{2}|\d+[.,]\d{2})"


def to_amount(txt):
    t = re.sub(r"[ \u202f']", "", txt)
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    else:
        t = t.replace(",", ".")
    return t


def extract_invoice(text):
    out = {}
    m = re.search(r"(?:invoice|facture|fatura|factura|ft|fr|fs|rechnung)\s*(?:no\.?|n[.°ºo]*|nr\.?|#)?\s*[:\-]?\s*([A-Z]{0,5}\s?\d{1,6}\s?[/\-]\s?\d{1,8}|[A-Z]{1,5}[\- ]?\d{3,})", text, re.I)
    if m:
        out["number"] = re.sub(r"\s+", " ", m.group(1)).strip()
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text) or re.search(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b", text)
    if m:
        out["date"] = m.group(1) if len(m.groups()) == 1 else f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    cur = None
    for code in ["EUR", "CHF", "USD", "GBP", "CAD", "AUD", "SEK", "NOK", "DKK", "PLN", "BRL", "JPY"]:
        if re.search(r"\b%s\b" % code, text):
            cur = code
            break
    if not cur:
        cur = "EUR" if "€" in text else ("USD" if "$" in text else ("GBP" if "£" in text else None))
    if cur:
        out["currency"] = cur
    totals = []
    for line in text.splitlines():
        if re.search(r"total|montant|amount due|a pagar|importe|gesamt|to pay", line, re.I) and not re.search(r"sub\s?total|total (sem|sans|excl|net)", line, re.I):
            amts = re.findall(AMOUNT, line)
            if amts:
                totals.append(to_amount(amts[-1]))
    if totals:
        out["total"] = max(totals, key=lambda x: Decimal(x))
    vat = []
    for line in text.splitlines():
        if re.search(r"\b(iva|vat|tva|mwst|tax|impuesto|imposto)\b", line, re.I):
            p = re.search(r"(\d{1,2}(?:[.,]\d{1,2})?)\s?%", line)
            a = re.findall(AMOUNT, line)
            vat.append({"line": re.sub(r"\s+", " ", line).strip()[:90], "rate": p.group(1) if p else "", "amount": to_amount(a[-1]) if a else ""})
    if vat:
        out["tax"] = vat[:4]
    return out


@app.route("/api/extract-pdf", methods=["POST"])
def extract_pdf_api():
    try:
        raw = base64.b64decode((jbody())["data"])
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(raw))
        if r.is_encrypted and not r.decrypt(""):
            raise ValueError("The PDF is password protected.")
        text = "\n".join((p.extract_text() or "") for p in r.pages[:3])
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=f"The PDF could not be read ({e})."), 400
    if len(text.strip()) < 20:
        return jsonify(error="This PDF has no readable text (it may be a scan). Type the values by hand."), 400
    return jsonify(found=extract_invoice(text))


# ---------- invoices ----------
def merge_pdfs(notice_path, original_bytes, out_path, title, author):
    try:
        from pypdf import PdfReader, PdfWriter
        original = PdfReader(io.BytesIO(original_bytes))
        if original.is_encrypted and not original.decrypt(""):
            raise ValueError("The original PDF is password protected.")
        writer = PdfWriter()
        for page in PdfReader(notice_path).pages:
            writer.add_page(page)
        for page in original.pages:
            writer.add_page(page)
        writer.add_metadata({"/Title": title, "/Author": author})
        with open(out_path, "wb") as f:
            writer.write(f)
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"The original PDF could not be added ({e}).")


@app.route("/api/invoices")
def invoices_api():
    return jsonify(load("invoices.json", []))


PREVIEW_PDF = os.path.join(tempfile.gettempdir(), "ps_notice_preview_%d.pdf" % os.getpid())


@app.route("/preview/notice")
def preview_notice():
    if not os.path.exists(PREVIEW_PDF):
        return jsonify(error="No preview yet."), 404
    return send_file(PREVIEW_PDF, mimetype="application/pdf", max_age=0)


@app.route("/api/invoice", methods=["POST"])
def invoice_create():
    d = jbody()
    with lock:
        s = get_settings()
        invoice_pdf.LOGO = logo_path()
        apply_pdf_fonts(s)
        try:
            c = d.get("client") or {}
            client = {k: str(c.get(k, "")).strip() for k in ("name", "uid", "vat", "street", "house_num", "pcode", "city", "country")}
            for k, label in (("name", "company name"), ("city", "town"), ("country", "country code")):
                if not client[k]:
                    raise ValueError(f"Enter the client's {label}.")
            client["country"] = client["country"].upper()
            client["id"] = c.get("id") or ""
            mode = invoice_mode(s, client["country"])
            if mode["qr"] and not client["pcode"]:
                raise ValueError("Enter the client's postcode: the Swiss QR-bill needs it.")
            items = [i for i in d.get("items", []) if str(i.get("desc", "")).strip()]
            if not items:
                raise ValueError("Add at least one line.")
            try:
                [Decimal(str(i["amount"]).replace(",", ".")) for i in items]
                [Decimal(str(t["amount"]).replace(",", ".")) for t in d.get("tax_lines", []) if str(t.get("label", "")).strip()]
                if str(d.get("rate", "")).strip():
                    if Decimal(str(d["rate"]).replace(",", ".")) <= 0:
                        raise ValueError("The exchange rate must be above zero.")
            except (InvalidOperation, KeyError):
                raise ValueError("An amount or the exchange rate is not a valid number.")
            if str(d.get("rate", "")).strip() and not str(d.get("ref_currency", "")).strip():
                raise ValueError("Enter the currency of the original invoice.")
            prev = bool(d.get("preview"))     # V4.7.9: a preview needs no original, no original number, no rate
            if mode["original"] == "required" and not prev and not d.get("original_pdf"):
                raise ValueError("Attach the original invoice PDF: your setup says your invoices are issued in another program, so this document is a payment notice.")
            if mode["original"] == "required" and not prev and not str(d.get("original_no", "")).strip():
                raise ValueError("Enter the original invoice number.")
            cur_in = (d.get("currency") or "").strip().upper()
            if mode["original"] == "required" and not prev and cur_in and cur_in != (d.get("ref_currency") or "").strip().upper() and not str(d.get("rate", "")).strip():
                raise ValueError("The notice is in a different currency from the original invoice. Get the ECB rate or type it.")
            if s["issuer_region"] == "CH" and (d.get("currency") or "CHF").upper() != "CHF":
                raise ValueError("Swiss invoices are in CHF.")
            orig_bytes = None
            if d.get("original_pdf"):
                try:
                    orig_bytes = base64.b64decode(d["original_pdf"])
                except Exception:
                    raise ValueError("The original PDF could not be read.")
                if not orig_bytes.startswith(b"%PDF"):
                    raise ValueError("The attached file is not a PDF.")
                if len(orig_bytes) > 20 * 1024 * 1024:
                    raise ValueError("The original PDF is larger than 20 MB.")
            data = {k: v for k, v in d.items() if k != "original_pdf"}
            data.update(items=items, client=client, rate=str(d.get("rate", "")).replace(",", "."), kind=mode["kind"], qr=mode["qr"])
            if (d.get("currency") or "").strip().upper() == (d.get("ref_currency") or "").strip().upper():
                data["rate"] = ""      # same currency: no conversion line
            vr = str(d.get("vat_rate", "")).strip()
            if vr and mode["vat_rates"]:
                sub = sum(Decimal(str(i["amount"]).replace(",", ".")) for i in items)
                vw = {"en": "VAT", "fr": "TVA", "pt": "IVA", "es": "IVA"}.get(d.get("lang"), "VAT")
                amt = (sub * Decimal(vr) / Decimal(100)).quantize(Decimal("0.01"))
                data["tax_lines"] = list(data.get("tax_lines") or []) + [{"label": f"{vw} {vr}%", "amount": str(amt)}]
            for t in data.get("tax_lines", []):
                t["amount"] = str(t["amount"]).replace(",", ".")
            for i in data["items"]:
                i["amount"] = str(i["amount"]).replace(",", ".")
            fname = file_name(s, d["number"], {"client": client["name"], "date": d.get("date", "")}, ".pdf")
            out_path = PREVIEW_PDF if d.get("preview") else os.path.join(OUT, fname)       # V4.7.8: a preview is a temporary file: no number used, nothing filed
            if orig_bytes:
                tmp = out_path + ".notice.tmp"
                try:
                    res = invoice_pdf.build_invoice(data, s, tmp)
                    merge_pdfs(tmp, orig_bytes, out_path, d["number"], s["company_legal"])
                finally:
                    if os.path.exists(tmp):
                        os.remove(tmp)
            else:
                res = invoice_pdf.build_invoice(data, s, out_path)
        except PermissionError:
            return jsonify(error="That PDF is open in another program. Close it and generate again."), 400
        except ValueError as e:
            return jsonify(error=str(e)), 400
        if d.get("preview"):
            return jsonify(preview=True, **res)
        bump(s, "INV", d["number"])
        history = [h for h in load("invoices.json", []) if h["number"] != d["number"]]
        history.insert(0, {"number": d["number"], "date": d["date"], "client": client["name"], "currency": d.get("currency", ""),
                           "total": res["total"], "eq": res["eq"], "kind": mode["kind"], "ref_currency": d.get("ref_currency", ""),
                           "original_no": d.get("original_no", ""), "file": fname, "saved": datetime.now().isoformat(timespec="seconds"),
                           "merged": bool(orig_bytes), "project_id": str(d.get("project_id") or ""), "form": {k: v for k, v in d.items() if k != "original_pdf"}})
        save("invoices.json", history)
        if ARC["port"]:                  # V3.0.0: an income invoice of the archive, in its project and in the client's folder
            h = history[0]
            arc_file_copy(out_path, {"family": "invoice", "kind": "income", "doc_type": "invoice", "company_id": arc_company_id(),
                                     "doc_date": h["date"], "party_name": h["client"], "party_short": h["client"], "party_tax": client.get("vat") or client.get("uid") or "",
                                     "total": str(h["total"]), "currency": h.get("currency") or "", "property_id": arc_pid(h.get("project_id")) or None,
                                     "note": ("Payment notice, original invoice " + h["original_no"]) if h.get("original_no") else ""}, h["number"])
        else:
            records.register_generated(history[0], out_path)
        clients = load("clients.json", [])
        client_id = client["id"]
        if d.get("save_client"):
            match = (next((x for x in clients if x["id"] == client_id), None)
                     or next((x for x in clients if x["name"].lower() == client["name"].lower()), None))
            rec = dict(client, id=match["id"] if match else uuid.uuid4().hex[:10], lang=d.get("lang", ""))
            clients = [rec if x["id"] == rec["id"] else x for x in clients] if match else clients + [rec]
            clients.sort(key=lambda x: x["name"].lower())
            save("clients.json", clients)
            client_id = rec["id"]
        rc = d.get("recurring") or {}
        if rc.get("id") and rc.get("period") and ARC.get("port"):        # V4.2: the retainer period this invoice is for is done
            try:
                import arc_core
                arc_core.recurring_done(int(rc["id"]), str(rc["period"]))
            except Exception as e:
                print("retainer period not marked:", repr(e)[:120], flush=True)
        return jsonify(file=fname, client_id=client_id, clients=clients, merged=bool(orig_bytes), counters=get_settings()["numbering"], **res)



# ---------- fonts folder ----------
def _font_names(path, idx=0):
    """Reads the font's own family and style from the file (TrueType or OpenType). Returns None if the file is not a font. idx picks a font inside a .ttc collection."""
    import struct
    try:
        with open(path, "rb") as f:
            head = f.read(12)
            tag = head[:4]
            if tag == b"ttcf":
                cnt_ = struct.unpack(">I", head[8:12])[0]
                if idx >= cnt_:
                    return None
                f.seek(12 + 4 * idx); off = struct.unpack(">I", f.read(4))[0]; f.seek(off); head = f.read(12); tag = head[:4]
            if tag not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                return None
            n = struct.unpack(">H", head[4:6])[0]
            table = None
            for _ in range(n):
                rec = f.read(16)
                if rec[:4] == b"name":
                    table = struct.unpack(">II", rec[8:16])
            if not table:
                return None
            f.seek(table[0]); data = f.read(table[1])
        cnt, soff = struct.unpack(">HH", data[2:6])
        names = {}
        for i in range(cnt):
            pid, eid, lid, nid, ln, o = struct.unpack(">HHHHHH", data[6 + i * 12: 18 + i * 12])
            raw = data[soff + o: soff + o + ln]
            try:
                txt = raw.decode("utf-16-be") if pid in (0, 3) else raw.decode("mac_roman")
            except Exception:
                continue
            if txt and (nid not in names or pid == 3):
                names[nid] = txt
        return {"family": names.get(16) or names.get(1, ""), "style": names.get(17) or names.get(2, "Regular"), "ttf": tag != b"OTTO"}
    except Exception:
        return None


def scan_fonts():
    out = []
    try:
        files = sorted(os.listdir(USER_FONTS))
    except OSError:
        return out
    for fn in files:
        if not fn.lower().endswith((".ttf", ".otf")):
            continue
        info = _font_names(os.path.join(USER_FONTS, fn))
        if info and info["family"]:
            out.append({"file": fn, "family": info["family"], "style": info["style"], "ttf": info["ttf"]})
    return out


def apply_pdf_fonts(s):
    """The invoice PDF uses the fonts from the fonts folder that are chosen in Settings. Otherwise it keeps the bundled Carlito."""
    found = scan_fonts()

    def pick(family, *styles):
        for st in styles:
            for x in found:
                if x["family"] == family and x["ttf"] and x["style"].lower() == st:
                    return os.path.join(USER_FONTS, x["file"])
        return None
    choice = {}
    body = s.get("font_body")
    reg = pick(body, "regular", "book", "roman", "normal")
    if reg:
        choice["Body"] = reg
        choice["BodyB"] = pick(body, "bold") or reg
        choice["BodyI"] = pick(body, "italic", "regular") or reg
    t = s.get("font_title"); tf = pick(t, "bold", "regular", "book")
    if tf:
        choice["Title"] = tf
    sb = s.get("font_sub"); sf = pick(sb, "bold", "regular", "book")
    if sf:
        choice["Sub"] = sf
    invoice_pdf.set_fonts(choice)


@app.route("/api/fonts")
def fonts_api():
    found = scan_fonts()
    return jsonify(fonts=found, families=sorted({x["family"] for x in found}))

# ---------- production documents ----------
@app.route("/api/doctypes")
def doctypes_api():
    fams = sorted({x["family"] for x in scan_fonts()})
    form = []
    for f in SETTINGS_FORM:
        if f.get("k") in ("font_title", "font_sub", "font_body"):
            f = dict(f); f["opts"] = fams + [o for o in f["opts"] if o not in fams]
        form.append(f)
    return jsonify(schemas=SCHEMAS, labels=LABELS, codes=CODES, settings_form=form, currencies=CURRENCIES)


@app.route("/api/next/<code>")
def next_api(code):
    if code not in DEFAULT_NUMBERING:
        return jsonify(error="Unknown document type."), 404
    return jsonify(number=ref_for(code))


PL_FILE = os.path.join(PRICE, "pricelist.xlsx")


def tiers_of(s):
    return (s["tier_1"], s["tier_2"], s["tier_3"])


def load_lists():
    """Reads pricelist/pricelist.xlsx every time, so changes made in Excel show up at once. {market: {"currency", "rows"}}"""
    os.makedirs(PRICE, exist_ok=True)
    s = get_settings()
    if not os.path.exists(PL_FILE):
        pricelist.export_xlsx(PL_FILE, pricelist.sample_lists(s["default_currency"] or "EUR"), tiers_of(s))
    with open(PL_FILE, "rb") as f:
        lists = pricelist.parse_file("pricelist.xlsx", f.read(), s["default_currency"] or "EUR")
    if list(lists) == ["EUR", "CHF"] and s.get("reg_country") == "PT":      # V4.5.0: a Portuguese company's sheets named by currency become Portugal and Switzerland
        lists = {"Portugal": lists["EUR"], "Switzerland": lists["CHF"]}
        try:
            save_lists(lists)
        except Exception:
            pass
    return lists


def save_lists(lists):
    """Writes the lists back to the same Excel file, in the standard layout, after keeping a dated backup."""
    s = get_settings()
    if os.path.exists(PL_FILE):
        bdir = os.path.join(DATA, "pricelist_backups")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy(PL_FILE, os.path.join(bdir, "pricelist_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".xlsx"))
        for old in [x for x in sorted(os.listdir(bdir)) if x.startswith("pricelist_")][:-20]:
            os.remove(os.path.join(bdir, old))
    pricelist.export_xlsx(PL_FILE, lists, tiers_of(s))


def pricelist_payload(lists):
    s = get_settings()
    return dict(rows=pricelist.flatten(lists), lists=lists, markets=[{"name": k, "currency": v["currency"], "count": len(v["rows"])} for k, v in lists.items()],
                tiers=list(tiers_of(s)), currencies=sorted({v["currency"] for v in lists.values()}), types=pricelist.TYPES, prefix=pricelist.PREFIX)


def clean_lists(lists):
    """Checks what the page sends: market names and currency codes. Returns (clean, error)."""
    clean, seen = {}, set()
    for name, m in (lists or {}).items():
        name = str(name).strip()
        if not pricelist.market_name_ok(name):
            return None, f"'{name}' is not a usable market name (1 to 31 characters, without [ ] : * ? / \\)."
        if name.lower() in seen:
            return None, f"There are two markets called '{name}'."
        seen.add(name.lower())
        if isinstance(m, list):                                   # an older page sent a bare list: the name is the currency
            m = {"currency": name.upper(), "rows": m}
        cur = str((m or {}).get("currency") or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", cur):
            return None, f"'{cur}' is not a currency code (three letters, for example EUR) for the market {name}."
        clean[name] = {"currency": cur, "rows": [pricelist._clean(r) for r in (m.get("rows") or []) if str(r.get("name", "")).strip()]}
    return clean, None


@app.route("/api/pricelist")
def pricelist_api():
    try:
        lists = load_lists()
    except Exception as e:
        return jsonify(error=f"The price list could not be read ({e}). Close it in Excel and try again."), 400
    return jsonify(**pricelist_payload(lists))


@app.route("/api/pricelist/save", methods=["POST"])
def pricelist_save():
    lists = (jbody()).get("lists")
    if not isinstance(lists, dict):
        return jsonify(error="Nothing to save."), 400
    clean, err = clean_lists(lists)
    if err:
        return jsonify(error=err), 400
    try:
        with lock:
            save_lists(clean)
    except PermissionError:
        return jsonify(error="The price list is open in Excel. Close it there, then save again."), 400
    return jsonify(ok=True, currencies=sorted({v["currency"] for v in clean.values()}), markets=list(clean))


@app.route("/api/pricelist/suggest", methods=["POST"])
def pricelist_suggest():
    """The price a pack comes to from the services in its contents, in the same market."""
    d = jbody()
    rows = [pricelist._clean(r) for r in ((d.get("rows") or []))]
    return jsonify(pricelist.contents_price(rows, d.get("contents") or ""))


def price_roles():
    """The rows a crew member can be picked from: crew and third party rows (and any row marked internal), with their markets."""
    lists = load_lists()
    out = []
    for r in pricelist.flatten(lists):
        if r.get("category") == "Third party" or (r.get("internal") and r.get("category") not in ("Monthly pack", "Quarterly pack")):
            out.append({"name": r["name"], "unit": r.get("unit", ""), "market": r["market"], "currency": r["currency"],
                        "price_1": r["price_1"], "price_2": r["price_2"], "price_3": r["price_3"]})
    return {"roles": out, "tiers": list(tiers_of(get_settings()))}


PL_IMPORTS = {}          # token -> (file name, bytes) of a file waiting for the mapping screen


@app.route("/api/pricelist/inspect", methods=["POST"])
def pricelist_inspect():
    f = request.files.get("file")
    if not f:
        return jsonify(error="Choose a file."), 400
    data = f.read()
    try:
        info = pricelist.inspect_file(f.filename or "list.xlsx", data, get_settings()["default_currency"] or "EUR")
    except Exception as e:
        return jsonify(error=f"The file could not be read ({e})."), 400
    token = uuid.uuid4().hex[:12]
    PL_IMPORTS.clear()
    PL_IMPORTS[token] = (f.filename or "list.xlsx", data)
    return jsonify(token=token, **info)


@app.route("/api/pricelist/import", methods=["POST"])
def pricelist_import():
    """Reads the waiting file with the columns and sheets chosen on the mapping screen and rewrites the list in the program's layout.
    mode 'replace' = the file becomes the whole list; 'add' = its markets are added, a market with the same name is replaced."""
    d = jbody()
    got = PL_IMPORTS.get(d.get("token"))
    if not got:
        return jsonify(error="The file is no longer waiting. Choose it again."), 400
    name, data = got
    s = get_settings()
    sheets = {x["name"]: {"use": bool(x.get("use")), "market": str(x.get("market") or "").strip(), "currency": str(x.get("currency") or "").strip().upper()} for x in (d.get("sheets") or [])}
    try:
        new = pricelist.parse_file(name, data, s["default_currency"] or "EUR", columns=d.get("columns") or None, sheets=sheets or None)
        if sheets:
            for x in sheets.values():
                if x["use"] and x["market"] and x["market"] not in new and len(new) == 1 and sum(1 for y in sheets.values() if y["use"]) == 1:
                    new = {x["market"]: next(iter(new.values()))}
    except Exception as e:
        return jsonify(error=f"The file could not be imported ({e})."), 400
    if d.get("mode") == "add":
        try:
            merged = load_lists()
        except Exception:
            merged = {}
        merged.update(new)
        new = merged
    new, err = clean_lists(new)
    if err:
        return jsonify(error=err), 400
    try:
        with lock:
            bdir = os.path.join(DATA, "pricelist_backups")
            os.makedirs(bdir, exist_ok=True)
            with open(os.path.join(bdir, "import_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + re.sub(r"[^\w.\-]", "_", name)), "wb") as f:
                f.write(data)                                  # the file as it came, kept
            save_lists(new)
    except PermissionError:
        return jsonify(error="The price list is open in Excel. Close it there, then import again."), 400
    PL_IMPORTS.pop(d.get("token"), None)
    return jsonify(ok=True, **pricelist_payload(new))


@app.route("/api/docs")
def docs_history_api():
    return jsonify(load("docs.json", []))


# ---------- V4.7.9: preview of any document before it is generated (no number used, nothing filed) ----------
DOC_PREVIEW_DIR = os.path.join(tempfile.gettempdir(), "ps_doc_preview_%d" % os.getpid())
DOC_PREVIEW_PDF = os.path.join(DOC_PREVIEW_DIR, "preview.pdf")


def office_binary():
    """LibreOffice, or None."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    for pth in (r"C:\Program Files\LibreOffice\program\soffice.exe", r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if os.path.exists(pth):
            return pth
    return None


def office_to_pdf(src, out_pdf):
    """Word file to PDF: LibreOffice if installed, else Word itself on Windows."""
    outdir = os.path.dirname(out_pdf)
    lo = office_binary()
    if lo:
        prof = os.path.join(outdir, "lo_profile")
        subprocess.run([lo, "-env:UserInstallation=" + (("file:///" + prof.replace("\\", "/").lstrip("/")) if os.name == "nt" else "file://" + prof), "--headless",
                        "--convert-to", "pdf", "--outdir", outdir, src], capture_output=True, timeout=110)
        made = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
        if os.path.exists(made):
            os.replace(made, out_pdf)
            return
    elif os.name == "nt":
        ps = ("$w=New-Object -ComObject Word.Application;$w.Visible=$false;try{$d=$w.Documents.Open('%s');$d.SaveAs([ref]'%s',[ref]17);$d.Close($false)}finally{$w.Quit()}"
              % (src.replace("'", "''"), out_pdf.replace("'", "''")))
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=110, creationflags=0x08000000)
        if os.path.exists(out_pdf):
            return
    raise ValueError("The preview needs LibreOffice (free) or Microsoft Word on this computer. Install LibreOffice from libreoffice.org, then try again.")


@app.route("/api/docpreview/<code>", methods=["POST"])
def doc_preview(code):
    if code not in SCHEMAS:
        return jsonify(error="Unknown document type."), 404
    d = jbody()
    d["number"] = (d.get("number") or "").strip() or "PREVIEW"
    with lock:
        s = get_settings()
        shutil.rmtree(DOC_PREVIEW_DIR, ignore_errors=True)
        os.makedirs(DOC_PREVIEW_DIR, exist_ok=True)
        try:
            logo = logo_path() if os.path.exists(logo_path()) else None
            if code == "PITCH":
                docs_build.build_deck(d, s, os.path.join(DOC_PREVIEW_DIR, "deck.pptx"), DOC_PREVIEW_PDF)
            else:
                if code == "CLSHT" and d.get("variant") == "Both files":
                    d = dict(d, variant="Without the media backup page")
                src = os.path.join(DOC_PREVIEW_DIR, "preview.docx")
                build_doc(code, d, s, logo, src)
                office_to_pdf(src, DOC_PREVIEW_PDF)
        except ValueError as e:
            return jsonify(error=str(e)), 400
        except subprocess.TimeoutExpired:
            return jsonify(error="The preview took too long. Try again."), 400
        except Exception as e:
            return jsonify(error="The preview could not be made: %s" % e), 400
    return jsonify(ok=True)


@app.route("/preview/doc")
def preview_doc():
    if not os.path.exists(DOC_PREVIEW_PDF):
        return jsonify(error="No preview yet."), 404
    return send_file(DOC_PREVIEW_PDF, mimetype="application/pdf", max_age=0)


@app.route("/api/doc/<code>", methods=["POST"])
def doc_create(code):
    if code not in SCHEMAS:
        return jsonify(error="Unknown document type."), 404
    d = jbody()
    miss = docs_schema.missing_fields(code, d)
    if miss:                                         # V3.11.0: an empty form is not a document and does not take a reference number
        return jsonify(error="Fill in: " + ", ".join(m.split(" (")[0] for m in miss) + "."), 400
    with lock:
        s = get_settings()
        number = (d.get("number") or "").strip() or ref_for(code, s)
        d["number"] = number
        label = (d.get("client") or d.get("project_title") or d.get("production_title") or d.get("title") or "").strip()
        fname = file_name(s, number, d, ".docx")
        rev_n = 0
        prev_hist = next((h for h in load("docs.json", []) if h["number"] == number), None)
        if code == "PROP" and d.get("revision") and prev_hist:     # V3.11.0: a new version keeps the old file
            rev_n = int(prev_hist.get("rev") or 1) + 1
            b0, e0 = os.path.splitext(fname)
            fname = "%s_R%d%s" % (b0, rev_n, e0)
        extra_files = []
        font_note = []
        if code == "PROP":                            # V4.7.7: the euro equivalent "for the record" needs a rate; empty = ECB rate of the proposal date
            cur_p = str(d.get("currency") or "EUR").strip().upper()
            if cur_p != "EUR" and d.get("eur_note") is not False and not str(d.get("eur_rate", "")).strip():
                try:
                    day = date.fromisoformat(str(d.get("date") or "")[:10]) if d.get("date") else date.today()
                except ValueError:
                    day = date.today()
                try:
                    pa, da = ecb_per_eur(cur_p, day)
                    d["eur_rate"] = format((Decimal(1) / pa).quantize(Decimal("0.000001")).normalize(), "f"); d["eur_rate_date"] = str(da)[:10]
                except Exception as e:
                    return jsonify(error="The euro equivalent needs a rate and the ECB could not be reached (" + str(e) + "). Type the rate in 'Rate for that line', or untick 'Show the euro equivalent for the record'."), 400
        try:
            logo = logo_path() if os.path.exists(logo_path()) else None
            if code == "PITCH":                       # V4.6.1: a PowerPoint file and a PDF, both from the slides on the canvas
                fname = os.path.splitext(fname)[0] + ".pptx"
                pdfn = os.path.splitext(fname)[0] + ".pdf"
                font_note = docs_build.build_deck(d, s, os.path.join(DOCS, fname), os.path.join(DOCS, pdfn))
                extra_files = [pdfn]
            elif code == "CLSHT" and d.get("variant") == "Both files":
                base_name, ext = os.path.splitext(fname)
                fname = base_name + "_crew" + ext
                media = base_name + "_media" + ext
                build_doc(code, dict(d, variant="Without the media backup page"), s, logo, os.path.join(DOCS, fname))
                build_doc(code, dict(d, variant="Media backup page only"), s, logo, os.path.join(DOCS, media))
                extra_files = [media]
            else:
                build_doc(code, d, s, logo, os.path.join(DOCS, fname))
        except PermissionError:
            return jsonify(error="That file is open in Word. Close it and generate again."), 400
        except ValueError as e:
            return jsonify(error=str(e)), 400
        except Exception as e:
            return jsonify(error=f"The document could not be built: {e}"), 400
        bump(s, code, number)
        project_id = str(d.get("project_id") or "")
        if ARC["port"]:                              # V3.0.0: the project is a project of the archive (a12)
            if project_id and not any(p["id"] == project_id for p in arc_projects()):
                project_id = ""
            if code == "PROP" and not project_id:     # a proposal starts its project
                try:
                    project_id = "a%d" % arc_new_project(d.get("project_title") or label, d.get("client") or "", d.get("client_tax") or d.get("tax_id") or "",
                                                         number, str(proposal_total(d)), d.get("currency") or "")
                except Exception as e:
                    print("archive: project not created:", repr(e), flush=True)
                    project_id = ""
        else:
            if project_id and not records.get_project(project_id):
                project_id = ""
            if code == "PROP" and not project_id:       # a proposal starts a project
                pr = records.ensure_project(d.get("project_title") or label, d.get("client") or "")
                project_id = pr["id"] if pr else ""
        old = next((h for h in load("docs.json", []) if h["number"] == number), None)
        if old and not project_id:
            project_id = old.get("project_id", "")
        hist = [h for h in load("docs.json", []) if h["number"] != number]
        hist.insert(0, {"number": number, "code": code, "label": label, "file": fname, "project_id": project_id, "rev": rev_n or (prev_hist or {}).get("rev") or 1,
                        "saved": datetime.now().isoformat(timespec="seconds"), "form": d})
        save("docs.json", hist)
        if arc_pid(project_id) and code in ARC_DOC_TYPES:     # the document is filed in its project, as made (Word)
            for k, fn in enumerate([fname] + extra_files):
                arc_file_copy(os.path.join(DOCS, fn), {"family": "property", "property_id": arc_pid(project_id), "doc_type": ARC_DOC_TYPES[code],
                                                       "doc_date": date.today().isoformat(), "party_name": d.get("client") or "",
                                                       "note": label}, number + ("" if not k else "-%d" % k) + ("-R%d" % rev_n if rev_n else ""))
        pdf_name = ""
        if code == "PROP" and d.get("pdf"):          # V3.11.0: the same proposal as a PDF to send
            try:
                pdf_name = os.path.splitext(fname)[0] + ".pdf"
                invoice_pdf.proposal_pdf(d, s, logo_path() if os.path.exists(logo_path()) else None, os.path.join(DOCS, pdf_name))
                extra_files.append(pdf_name)
            except Exception as e:
                print("proposal pdf:", repr(e), flush=True)
                pdf_name = ""
        if code == "PROP" and arc_pid(project_id) and ARC["port"]:
            try:
                pid_ = arc_pid(project_id)
                vu = docs_build.valid_until_of(d)
                if vu:
                    _arc().set_valid_until(pid_, vu)
                lid = _arc().lead_by_company(d.get("client") or "")
                if lid:
                    _arc().lead_link(lid, pid_)
            except Exception as e:
                print("proposal link:", repr(e), flush=True)
        return jsonify(file=fname, files=[fname] + extra_files, number=number, project_id=project_id,
                       counters=get_settings()["numbering"], fonts_missing=font_note)


@app.route("/api/open", methods=["POST"])
def open_api():
    body = jbody()
    name = body.get("file")
    base = {"data": APP_DIR, "documents": DOCS, "pricelist": PRICE, "languages": USER_LANGS, "fonts": USER_FONTS, "archive": records._cfg["archive"], "exports": EXPORTS, "inbox": INBOX, "brand": BRAND_USER, "templates": TEMPLATES}.get(body.get("dir"), OUT)
    target = os.path.join(base, os.path.basename(name)) if name else base
    if not os.path.exists(target):
        return jsonify(error="File not found."), 404
    try:
        if os.name == "nt":
            os.startfile(target)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
    except Exception as e:
        return jsonify(error=str(e)), 500
    return jsonify(ok=True)


# ---------------------------------------------------------------- projects, invoice records, search, exports

def _fail(e):
    out = {"error": str(e)}
    if getattr(e, "duplicate", None):
        out["duplicate"] = e.duplicate
    return jsonify(out), 400


def _b64(d, key="file_b64"):
    if not d.get(key):
        return None
    try:
        return base64.b64decode(d[key])
    except Exception:
        raise records.RecordError("The file could not be read.")


RUNNABLE = (".exe", ".bat", ".cmd", ".com", ".msi", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".scr", ".lnk", ".jar", ".sh", ".command", ".app", ".pif", ".reg", ".hta", ".cpl")


def _open_path(target):
    if os.path.isfile(target) and os.path.splitext(target)[1].lower() in RUNNABLE:
        return jsonify(error="For safety, the program does not start this kind of file. Open its folder and decide yourself."), 400
    try:
        if os.name == "nt":
            os.startfile(target)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
    except Exception as e:
        return jsonify(error=str(e)), 500
    return jsonify(ok=True)


@app.route("/api/meta")
def meta_api():
    clients = [c["name"] for c in load("clients.json", [])]
    sup = records.list_suppliers()
    names = sorted(set(records.parties("supplier")) | {x["name"] for x in sup}, key=str.lower)
    taxes = {}
    for r in records.list_records():                      # tax numbers seen on filed invoices (the latest wins)
        if r.get("party_tax") and r.get("party"):
            taxes[r["party"].strip().lower()] = r["party_tax"]
    for x in sup:
        if x.get("tax"):
            taxes[x["name"].strip().lower()] = x["tax"]
    for c in load("clients.json", []):
        if c.get("vat") or c.get("uid"):
            taxes[c["name"].strip().lower()] = c.get("vat") or c.get("uid")
    return jsonify(categories=records.all_categories(), statuses=records.STATUSES, clients=records.parties("client", clients),
                   suppliers=names, labels=LABELS, last_categories=records.last_categories(), taxes=taxes)


@app.route("/api/projects")
def projects_api():
    if ARC["port"]:                                 # V3.0.0: projects live in the archive
        try:
            return jsonify(arc_projects())
        except Exception as e:
            print("archive projects:", repr(e), flush=True)
    out = []
    for p in records.list_projects():
        sm = records.project_summary(p["id"])
        out.append(dict(sm["project"], income=sm["income"], expenses=sm["expenses"], margin=sm["margin"], invoices=sm["invoices"],
                        documents=sm["documents"], missing_receipts=sm["missing_receipts"]))
    return jsonify(out)


@app.route("/api/project", methods=["POST"])
def project_save_api():
    with lock:
        try:
            return jsonify(records.save_project(jbody()))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/project/<pid>")
def project_get_api(pid):
    try:
        sm = records.project_summary(pid)
    except records.RecordError as e:
        return _fail(e)
    return jsonify(dict(sm, items=records.search(project=pid)))


@app.route("/api/project/<pid>", methods=["DELETE"])
def project_delete_api(pid):
    with lock:
        records.delete_project(pid)
    return jsonify(ok=True)


@app.route("/api/project/<pid>/file", methods=["POST"])
def project_file_api(pid):
    d = jbody()
    with lock:
        try:
            return jsonify(records.add_project_file(pid, _b64(d), d.get("filename", ""), d.get("note", "")))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/project/<pid>/export", methods=["POST"])
def project_export_api(pid):
    d = jbody()
    with lock:
        try:
            return jsonify(records.project_export(pid, d.get("mode", "internal"), documents=d.get("documents", True),
                                                  income=d.get("income", True), expenses=d.get("expenses", True)))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/projectfile/<fid>", methods=["DELETE"])
def project_file_delete_api(fid):
    with lock:
        try:
            records.delete_project_file(fid)
        except records.RecordError as e:
            return _fail(e)
    return jsonify(ok=True)


@app.route("/api/doclink", methods=["POST"])
def doc_link_api():
    d = jbody()
    with lock:
        try:
            records.link_document(d.get("number", ""), d.get("project_id", ""))
        except records.RecordError as e:
            return _fail(e)
    return jsonify(ok=True)


# ---------- inbox: drop files here, they are read, then filed (V2.2.0)
INBOX_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff")
_read_cache, _reading = {}, {"now": "", "running": False}


def _inbox_path(name):
    p = os.path.join(INBOX, os.path.basename(name or ""))
    if not os.path.isfile(p):
        raise records.RecordError("That file is no longer in the inbox.")
    return p


def _digits(v):
    return re.sub(r"\D", "", str(v or ""))


_COMPANY = re.compile(r"\b(lda|limitada|unipessoal|s\.?\s?a\.?|sociedade|s[àa]rl|gmbh|ag|sas|sarl|s\.?l\.?|ltd|inc|llc|b\.?v\.?|e\.?i\.?|snc)\b\.?", re.I)
_NOT_NAME = re.compile(r"fatura|factura|facture|invoice|recibo|receipt|rechnung|original|duplicado|nif|nipc|vat|tva|data|date|total|p[áa]gina|page|www\.|@|tel|\d{4}", re.I)
_name_cache = {}


def _name_from_header(lines):
    """The company name printed at the top of an invoice: a line with a company ending, else the first plain line."""
    cands = [re.sub(r"\s+", " ", l).strip(" -|,;:") for l in (lines or [])[:6]]
    for l in cands:
        if 3 < len(l) <= 60 and _COMPANY.search(l) and not re.search(r"\d{5,}", l):
            return l
    for l in cands:
        if 3 < len(l) <= 40 and not _NOT_NAME.search(l) and re.search(r"[A-Za-zÀ-ÿ]{3}", l):
            return l
    return ""


def _norm_words(x):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(x or "")).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]{3,}", t) if w not in ("lda", "unipessoal", "sociedade", "sa", "the", "sarl")}


def _match_party(name):
    """The saved supplier, client or person a bank name belongs to (bank names are upper case, without accents, often shortened)."""
    w = _norm_words(name)
    if not w:
        return "", ""
    cands = [(x["name"], x.get("tax", "")) for x in records.list_suppliers()]
    cands += [(c.get("name", ""), re.sub(r"\s", "", str(c.get("uid") or c.get("vat") or "")).upper()) for c in load("clients.json", [])]
    cands += [(r["party"], r.get("party_tax", "")) for r in records.list_records() if r.get("party")]
    best, bs = ("", ""), 0.0
    for nm, tx in cands:
        cw = _norm_words(nm)
        if not cw:
            continue
        sc = len(w & cw) / min(len(w), len(cw))
        if sc > bs or (sc == bs and tx and not best[1]):
            best, bs = (nm, tx), sc
    return best if bs >= 0.6 else ("", "")


def _suggest(found, s):
    """Turns what the reader found into form values. The user always checks and can change everything."""
    mine = _digits(s.get("tax_id"))
    issuer, buyer = found.get("issuer_tax", ""), found.get("buyer_tax", "")
    cands = [c for c in (found.get("tax_candidates") or []) if c]
    if not issuer and cands:                          # a plain text invoice: our number first means we issued it, the other number is the client
        others = [c for c in cands if not (mine and _digits(c) == mine)]
        if mine and _digits(cands[0]) == mine:
            issuer, buyer = cands[0], (others[0] if others else "")
        else:
            issuer = others[0] if others else ""
    direction, party, ptax = "expense", found.get("party_name", ""), ""
    if mine and _digits(issuer) == mine:
        direction, ptax = "income", buyer
        party = found.get("buyer_name", "") if found.get("buyer_name") else ""
    else:
        ptax = issuer
    known = {}
    for x in records.list_suppliers():
        if x.get("tax"):
            known[x["tax"]] = x["name"]
    for c in load("clients.json", []):
        for k in (c.get("uid"), c.get("vat")):
            if k:
                known.setdefault(re.sub(r"\s", "", str(k)).upper(), c.get("name", ""))
    for r in records.list_records():
        if r.get("party_tax"):
            known[r["party_tax"]] = r["party"]
    pt = re.sub(r"\s", "", str(ptax or "")).upper()
    if pt and not party:
        party = known.get(pt) or known.get("PT" + pt) or known.get(pt.replace("PT", "", 1), "") or _name_cache.get(pt, "")
    if not party and direction == "expense" and not pt:
        party = _name_from_header(found.get("header_lines"))
    elif not party and direction == "expense":
        hn = _name_from_header(found.get("header_lines"))
        party = hn if hn and _COMPANY.search(hn) else ""
    return {"direction": direction, "party": party, "party_tax": pt, "date": found.get("doc_date", ""), "number": found.get("number", ""),
            "amount": found.get("total", ""), "currency": found.get("currency", ""), "vat": found.get("vat", ""),
            "atcud": found.get("atcud", ""), "source": found.get("source", "manual"), "cancelled": bool(found.get("cancelled"))}


def _lookup_name(pt, s):
    """For a tax number nobody has seen yet: ask the EU VAT service once, quietly, so the name fills in by itself."""
    if not pt or pt in _name_cache or len(_digits(pt)) < 8:
        return
    m = re.fullmatch(r"([A-Z]{2})?([A-Z0-9]{8,12})", pt)
    if not m or (m.group(1) and m.group(1) not in records.EU27 and m.group(1) != "EL"):
        _name_cache[pt] = ""
        return
    r = records.vies_check(m.group(1) or (s.get("reg_country") or "PT"), m.group(2), timeout=6, log=False)
    name = (r.get("name") or "").strip() if r.get("ok") and r.get("valid") else ""
    if name and name.isupper():
        name = name.title().replace(" Lda", " Lda").replace(" Sa", " SA")
    _name_cache[pt] = name if r.get("ok") else _name_cache.get(pt, "")
    if not r.get("ok"):
        _name_cache.pop(pt, None)                   # offline: try again next time


def _read_worker():
    _reading["running"] = True
    try:
        while True:
            todo = [(n, k) for n, k in ((x["name"], (x["name"], x["mtime"], x["size"])) for x in _inbox_raw()) if k not in _read_cache]
            if not todo:
                break
            name, key = todo[0]
            _reading["now"] = name
            try:
                import readers
                res = readers.read_document(os.path.join(INBOX, name))
                _read_cache[key] = {"found": res["found"], "has_text": res["has_text"], "qr": bool(res["qr"]), "ocr": bool(res.get("ocr"))}
                try:
                    k, sub = readers.classify_kind(res.get("text", ""), res["found"])
                    _read_cache[key].update(kind=k, subtype=sub, snippet=(res.get("text") or "")[:300])
                    if k == "payment":
                        _read_cache[key]["transfer"] = readers.parse_transfer(res.get("text") or "", get_settings().get("company_legal", ""))
                except Exception:
                    pass
                try:
                    sg = _suggest(res["found"], get_settings())
                    if sg["party_tax"] and not sg["party"]:
                        _lookup_name(sg["party_tax"], get_settings())
                except Exception:
                    pass
            except Exception as e:
                _read_cache[key] = {"found": {"source": "manual"}, "error": repr(e)[:100], "has_text": False, "qr": False}
    finally:
        _reading["now"] = ""
        _reading["running"] = False


def _inbox_raw():
    os.makedirs(INBOX, exist_ok=True)
    out = []
    for fn in os.listdir(INBOX):
        p = os.path.join(INBOX, fn)
        if os.path.isfile(p) and fn.lower().endswith(INBOX_EXT) and not fn.startswith("."):
            st = os.stat(p)
            out.append({"name": fn, "size": st.st_size, "mtime": int(st.st_mtime)})
    return sorted(out, key=lambda x: x["mtime"])


_sha_cache = {}


def _file_sha(f):
    k = (f["name"], f["mtime"], f["size"])
    if k not in _sha_cache:
        try:
            with open(os.path.join(INBOX, f["name"]), "rb") as fh:
                _sha_cache[k] = records.sha256(fh.read())
        except OSError:
            _sha_cache[k] = ""
    return _sha_cache[k]


def _inbox_list():
    s = get_settings()
    files, pending = _inbox_raw(), 0
    filed = {r["sha256"]: r for r in records.list_records() if r.get("sha256")}
    for f in files:
        r0 = filed.get(_file_sha(f))                 # the same file is already in the archive
        f["filed"] = {"party": r0["party"], "date": r0["date"], "number": r0.get("number", "")} if r0 else None
        res = _read_cache.get((f["name"], f["mtime"], f["size"]))
        if res is None:
            pending += 1
            f["suggest"] = None
        else:
            f["suggest"] = _suggest(res["found"], s)
            f["suggest"]["readable"] = bool(res["qr"] or res["has_text"] or res.get("ocr"))
            f["suggest"]["ocr"] = bool(res.get("ocr"))
            f["suggest"]["kind"] = res.get("kind", "invoice")
            f["suggest"]["subtype"] = res.get("subtype", "")
            if f["suggest"]["kind"] != "invoice":              # no supplier is read from a transfer slip or a contract
                f["suggest"]["party"] = f["suggest"]["party"] if f["suggest"]["party_tax"] else ""
            tf = res.get("transfer") or {}
            if f["suggest"]["kind"] == "payment" and tf:         # a bank receipt: who, how much, which way
                nm, tx = _match_party(tf.get("transfer_name", ""))
                f["suggest"]["party"], f["suggest"]["party_tax"] = nm or tf.get("transfer_name", ""), tx
                if tf.get("transfer_amount"):
                    f["suggest"]["amount"] = tf["transfer_amount"]
                f["suggest"]["direction"] = tf.get("direction", f["suggest"]["direction"])
            f["ready"] = bool(f["suggest"]["party"] and f["suggest"]["date"] and f["suggest"]["number"] and f["suggest"]["amount"] and f["suggest"]["currency"])
    if pending and not _reading["running"]:
        threading.Thread(target=_read_worker, daemon=True).start()
    return files, pending


@app.route("/api/inbox")
def inbox_api():
    files, pending = _inbox_list()
    return jsonify(files=files, folder=INBOX, pending=pending, reading_now=_reading["now"], ocr=__import__("readers").ocr_status())


@app.route("/api/diag")
def diag_api():
    """What this computer can read: every reading part is tested, so a problem shows its real cause."""
    import importlib
    rep = {"version": VERSION, "build": BUILD, "frozen": bool(getattr(sys, "frozen", False)), "inbox": INBOX, "parts": {}, "tests": {}, "files": []}
    for mod in ("pypdf", "pypdfium2", "zxingcpp", "PIL", "numpy", "cv2", "onnxruntime", "rapidocr_onnxruntime", "pillow_heif", "xlrd", "openpyxl", "segno"):
        try:
            m = importlib.import_module(mod)
            rep["parts"][mod] = "ok " + str(getattr(m, "__version__", ""))
        except Exception as e:
            rep["parts"][mod] = "MISSING: " + repr(e)[:90]
    try:
        import io as _io, segno, zxingcpp
        from PIL import Image
        buf = _io.BytesIO()
        segno.make("A:504499777*B:999999990*C:PT*D:FT*F:20260314*G:FT 2026/1*O:123.00", error="m").save(buf, kind="png", scale=4)
        res = zxingcpp.read_barcodes(Image.open(_io.BytesIO(buf.getvalue())).convert("L"))
        rep["tests"]["QR code"] = "ok" if res else "decoded nothing"
    except Exception as e:
        rep["tests"]["QR code"] = "FAILED: " + repr(e)[:100]
    try:
        import io as _io, pypdfium2 as pdfium
        from reportlab.pdfgen import canvas as _cv
        b = _io.BytesIO(); c = _cv.Canvas(b); c.drawString(50, 750, "test"); c.save()
        im = pdfium.PdfDocument(b.getvalue())[0].render(scale=1).to_pil()
        rep["tests"]["PDF pages as pictures"] = "ok %dx%d" % im.size
    except Exception as e:
        rep["tests"]["PDF pages as pictures"] = "FAILED: " + repr(e)[:100]
    try:
        import readers
        rep["tests"]["Text recognition (scans)"] = readers.ocr_status()
        rep["tests"]["iPhone photos (HEIC)"] = "ok" if readers.HEIC_OK else "not in this build"
    except Exception as e:
        rep["tests"]["Text recognition (scans)"] = "FAILED: " + repr(e)[:100]
    for f in _inbox_raw()[:30]:
        try:
            _png, _ = render_page(_inbox_path(f["name"]), 0, 400); pic = "picture ok"
        except Exception as e:
            pic = "PICTURE FAILED: " + (type(e).__name__ + ": " + str(e))[:120]
        rep["tests"]["Picture of " + f["name"][:40]] = pic
        c = _read_cache.get((f["name"], f["mtime"], f["size"]))
        rep["files"].append({"name": f["name"], "state": "waiting" if c is None else ("ERROR: " + c["error"] if c.get("error") else "read: text=%s qr=%s ocr=%s source=%s" % (c.get("has_text"), c.get("qr"), c.get("ocr"), (c.get("found") or {}).get("source")))})
    return jsonify(rep)


@app.route("/api/inbox/refresh", methods=["POST"])
def inbox_refresh_api():
    """Reads the files again that failed or gave nothing, and the whole list is rebuilt."""
    for k in [k for k, v in _read_cache.items() if v.get("error") or not (v.get("qr") or v.get("has_text"))]:
        _read_cache.pop(k, None)
    files, pending = _inbox_list()
    return jsonify(files=files, folder=INBOX, pending=pending, reading_now=_reading["now"], ocr=__import__("readers").ocr_status())


@app.route("/api/inbox/drafts", methods=["GET", "POST"])
def inbox_drafts_api():
    """What was typed in the inbox form stays on disk, so a restart does not lose it."""
    if request.method == "GET":
        names = {f["name"] for f in _inbox_raw()}
        return jsonify({k: v for k, v in load("inbox_drafts.json", {}).items() if k in names})
    d = jbody()
    with lock:
        save("inbox_drafts.json", {str(k): v for k, v in (d.get("edit") or {}).items() if isinstance(v, dict) and v})
    return jsonify(ok=True)


@app.route("/api/inbox/upload", methods=["POST"])
def inbox_upload():
    d = jbody()
    os.makedirs(INBOX, exist_ok=True)
    saved, skipped = [], []
    with lock:
        for f in d.get("files", []):
            name = os.path.basename(str(f.get("name") or "file")).strip() or "file"
            base, ext = os.path.splitext(name)
            if ext.lower() not in INBOX_EXT:
                skipped.append(name + ": only PDF and photos (jpg, png, heic, webp, tif) are accepted.")
                continue
            try:
                data = base64.b64decode(str(f.get("file_b64") or "").split(",")[-1])
            except Exception:
                skipped.append(name + ": could not read the file.")
                continue
            if not data or len(data) > records.MAX_FILE:
                skipped.append(name + ": empty or larger than 40 MB.")
                continue
            n, target = 1, os.path.join(INBOX, name)
            while os.path.exists(target):
                n += 1
                target = os.path.join(INBOX, "%s (%d)%s" % (base, n, ext))
            with open(target, "wb") as fh:
                fh.write(data)
            saved.append(os.path.basename(target))
    files, pending = _inbox_list()
    return jsonify(saved=saved, skipped=skipped, files=files, pending=pending)


@app.route("/manual/<code>")
def manual_file(code):
    """The user manual (PDF) stored inside the program, in English, French, Portuguese or Spanish."""
    code = code.upper()
    if code not in ("EN", "FR", "PT", "ES"):
        return "Unknown language.", 404
    name = "Production_Studio_Manual_%s.pdf" % code
    for base in (os.path.join(UPDATE_DIR, "static", "manual"), os.path.join(APP_DIR, "static", "manual"), os.path.join(RES_DIR, "static", "manual")):
        f = os.path.join(base, name)
        if os.path.isfile(f):
            return send_file(f, mimetype="application/pdf", as_attachment=bool(request.args.get("download")), download_name=name)
    return "The manual file is missing from this installation.", 404


@app.route("/archive-file")
def archive_file():
    t = _archive_target(request.args)
    if not t or not os.path.exists(t):
        return "", 404
    return send_file(t, conditional=True)


@app.route("/inbox-file/<path:name>")
def inbox_file(name):
    try:
        return send_file(_inbox_path(name), conditional=True)
    except records.RecordError as e:
        return _fail(e)


_PREV = {}


def _read_all(path, tries=5):
    last = None
    for i in range(tries):
        try:
            with open(path, "rb") as fh:
                data = fh.read()
            if data:
                return data
        except OSError as e:
            last = e
        time.sleep(0.25 * (i + 1))
    raise last or OSError("empty file")


def render_page(path, page, width=1300):
    """PNG of one page, drawn by the program so the preview looks the same in every window."""
    import io, readers
    st = os.stat(path)
    key = (path, st.st_size, st.st_mtime, page, width)
    if key in _PREV:
        return _PREV[key]
    data = _read_all(path)
    n = 1
    if path.lower().endswith(".pdf"):
        try:
            import pypdfium2 as pdfium
            with readers.PDF_LOCK:
                pdf = pdfium.PdfDocument(data)
                try:
                    n = len(pdf)
                    pg = pdf[min(max(page, 0), n - 1)]
                    w = pg.get_width()
                    bm = pg.render(scale=width / w if w else 1.5)
                    img = bm.to_pil().copy()
                    bm.close(); pg.close()
                finally:
                    pdf.close()
        except Exception as first:
            # This build has no page drawing part (older full version): scans and phone photos saved as PDF hold the picture itself
            try:
                import pypdf
                from PIL import Image
                rd = pypdf.PdfReader(io.BytesIO(data)); n = len(rd.pages)
                ims = rd.pages[min(max(page, 0), n - 1)].images
                if not ims:
                    raise first
                img = Image.open(io.BytesIO(ims[0].data)); img.load()
                img = img.convert("RGB"); img.thumbnail((width * 2, width * 3))
            except Exception:
                raise first
    else:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        img.thumbnail((width * 2, width * 3))
    bio = io.BytesIO(); img.convert("RGB").save(bio, "PNG", optimize=False)
    out = (bio.getvalue(), n)
    if len(_PREV) >= 40:
        _PREV.pop(next(iter(_PREV)))
    _PREV[key] = out
    return out


def page_count(path):
    if not path.lower().endswith(".pdf"):
        return 1
    try:
        import pypdfium2 as pdfium, readers
        data = _read_all(path)
        with readers.PDF_LOCK:
            pdf = pdfium.PdfDocument(data)
            try:
                return len(pdf)
            finally:
                pdf.close()
    except Exception:
        try:
            import io, pypdf
            return max(1, len(pypdf.PdfReader(io.BytesIO(_read_all(path))).pages))
        except Exception:
            return 1


@app.route("/api/pages")
def api_pages():
    try:
        p = _inbox_path(request.args.get("file", ""))
    except records.RecordError:
        return jsonify(pages=0)
    return jsonify(pages=page_count(p) if os.path.exists(p) else 0)


@app.route("/api/pagetest")
def api_pagetest():
    """Says why a page picture failed, in words, so the screen can show it."""
    try:
        p = _inbox_path(request.args.get("file", ""))
        png, _ = render_page(p, int(request.args.get("page", 0) or 0), 600)
        return jsonify(ok=True, bytes=len(png))
    except Exception as e:
        return jsonify(ok=False, error=(type(e).__name__ + ": " + str(e))[:300])


@app.route("/preview/inbox/<path:name>")
def preview_inbox(name):
    import io
    try:
        p = _inbox_path(name)
    except records.RecordError:
        return "", 404
    page = int(request.args.get("page", 0) or 0)
    w = int(request.args.get("w", 0) or 0)
    last = None
    for i in range(3):
        try:
            if w:
                from PIL import Image
                png, _ = render_page(p, page, max(300, w * 2))
                with Image.open(io.BytesIO(png)) as im:
                    im = im.convert("RGB"); im.thumbnail((w * 2, w * 3))
                    bio = io.BytesIO(); im.save(bio, "JPEG", quality=80)
                r = Response(bio.getvalue(), mimetype="image/jpeg"); r.headers["Cache-Control"] = "max-age=600"
                return r
            png, _ = render_page(p, page, 2200 if request.args.get("hd") else 1300)
            r = Response(png, mimetype="image/png"); r.headers["Cache-Control"] = "no-store"
            return r
        except Exception as e:
            last = e; time.sleep(0.3)
    print("preview failed:", os.path.basename(p), page, repr(last), flush=True)
    return "", 404


def _file_one(d, force=False):
    p = _inbox_path(d.get("file"))
    with open(p, "rb") as fh:
        data = fh.read()
    rec = records.add_record(d, data, os.path.basename(p), force=force, source="inbox")
    os.remove(p)
    return rec


@app.route("/api/inbox/file", methods=["POST"])
def inbox_file_it():
    d = jbody()
    with lock:
        try:
            return jsonify(_file_one(d, bool(d.get("force"))))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/payment-candidates")
def payment_candidates_api():
    a = request.args
    return jsonify(records.payment_candidates(a.get("amount", ""), a.get("party", ""), a.get("date", "")))


@app.route("/api/inbox/payment", methods=["POST"])
def inbox_payment():
    """A payment proof from the inbox: kept with the invoice it settles, which is marked as paid."""
    d = jbody()
    with lock:
        try:
            p = _inbox_path(d.get("file"))
            with open(p, "rb") as fh:
                data = fh.read()
            rec = records.attach_payment(str(d.get("record_id") or ""), data, os.path.basename(p), str(d.get("paid_date") or ""), d.get("mark_paid", True) is not False)
            os.remove(p)
            return jsonify(id=rec["id"], party=rec["party"], number=rec.get("number", ""))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/inbox/projectdoc", methods=["POST"])
def inbox_projectdoc():
    """A quote, contract, release or other document from the inbox: stored in a project."""
    d = jbody()
    with lock:
        try:
            p = _inbox_path(d.get("file"))
            with open(p, "rb") as fh:
                data = fh.read()
            title = re.sub(r"[\\/:*?\"<>|]", " ", str(d.get("title") or "")).strip()[:80]
            ext = os.path.splitext(p)[1]
            rec = records.add_project_file(str(d.get("project_id") or ""), data, (title + ext) if title else os.path.basename(p), d.get("note", ""))
            os.remove(p)
            return jsonify(id=rec["id"])
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/inbox/file-many", methods=["POST"])
def inbox_file_many():
    """Files several inbox files in one go. A duplicate or an error is reported per file and the file stays in the inbox."""
    d = jbody()
    done, failed = [], []
    with lock:
        for item in (d.get("items") if isinstance(d.get("items"), list) else []):
            if not isinstance(item, dict):
                continue
            try:
                _file_one(dict(item, project_id=item.get("project_id", d.get("project_id", "")), everyday=item.get("everyday", d.get("everyday", False)),
                               category=item.get("category") or d.get("category", "")))
                done.append(item.get("file"))
            except records.RecordError as e:
                failed.append({"file": item.get("file"), "error": str(e), "duplicate": bool(getattr(e, "duplicate", None))})
    files, pending = _inbox_list()
    return jsonify(done=done, failed=failed, files=files, pending=pending)


@app.route("/api/accountant/mark", methods=["POST"])
def accountant_mark():
    """Mark invoices as sent (or not) to the accountant by hand."""
    d = jbody()
    with lock:
        n = records.mark_sent(d.get("ids") or [], bool(d.get("sent", True)))
    return jsonify(ok=True, count=n)


@app.route("/api/inbox/discard", methods=["POST"])
def inbox_discard():
    d = jbody()
    with lock:
        try:
            p = _inbox_path(d.get("file"))
        except records.RecordError as e:
            return _fail(e)
        dest = os.path.join(records._cfg["archive"], "_Removed", "_Inbox")
        os.makedirs(dest, exist_ok=True)
        base, ext = os.path.splitext(os.path.basename(p))
        target = os.path.join(dest, "%s_%s%s" % (base, datetime.now().strftime("%Y%m%d-%H%M%S"), ext))
        os.replace(p, target)
    files, pending = _inbox_list()
    return jsonify(ok=True, files=files, pending=pending, undo=os.path.basename(target))


@app.route("/api/inbox/restore", methods=["POST"])
def inbox_restore():
    """Undo a discard: the file comes back from the _Removed folder into the inbox with its old name."""
    d = jbody()
    back = []
    with lock:
        src_dir = os.path.join(records._cfg["archive"], "_Removed", "_Inbox")
        for tok in d.get("tokens") or []:
            tok = os.path.basename(str(tok))
            src = os.path.join(src_dir, tok)
            if not tok or not os.path.isfile(src):
                continue
            base, ext = os.path.splitext(tok)
            base = re.sub(r"_\d{8}-\d{6}$", "", base)
            name, n = base + ext, 1
            while os.path.exists(os.path.join(INBOX, name)):
                n += 1
                name = "%s (%d)%s" % (base, n, ext)
            os.replace(src, os.path.join(INBOX, name))
            back.append(name)
    files, pending = _inbox_list()
    return jsonify(ok=True, restored=back, files=files, pending=pending)


@app.route("/api/party-name")
def party_name_api():
    """Looks up a company name from its tax number (VIES, free). Only on request, never silently."""
    tax = re.sub(r"[\s.\-]", "", request.args.get("tax", "")).upper()
    m = re.fullmatch(r"([A-Z]{2})?([A-Z0-9]{8,12})", tax)
    if not m:
        return jsonify(error="That tax number does not look right."), 400
    cc = m.group(1) or (get_settings().get("reg_country") or "PT")
    r = records.vies_check(cc, m.group(2))
    return jsonify(r)


# ---------- import of old projects from a folder (V2.3.0) ----------
IMP = {"job": None}
IMP_MAX_FILES = 5000
IMP_READ_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff")
IMP_IGNORE = ("thumbs.db", ".ds_store", "desktop.ini")


def _imp_files(folder):
    out = []
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith((".", "~")))
        for fn in sorted(files):
            if fn.startswith((".", "~$")) or fn.lower() in IMP_IGNORE:
                continue
            out.append(os.path.join(base, fn))
    return out


def _client_by_tax(tax):
    d = _digits(tax)
    if len(d) < 6:
        return None
    for c in load("clients.json", []):
        if d in (_digits(c.get("uid")), _digits(c.get("vat"))):
            return c
    return None


def _imp_scan(job, root):
    try:
        s = get_settings()
        names = sorted(n for n in os.listdir(root) if not n.startswith((".", "~")) and os.path.isdir(os.path.join(root, n)))
        loose = [n for n in os.listdir(root) if os.path.isfile(os.path.join(root, n)) and not n.startswith((".", "~"))]
        plan = []
        for n in names:
            files = _imp_files(os.path.join(root, n))
            plan.append({"name": n, "path": os.path.join(root, n), "files": files})
        job["total"] = sum(len(p["files"]) for p in plan)
        if job["total"] > IMP_MAX_FILES:
            job.update(status="error", error="That folder holds %d files. Choose a smaller folder (limit %d)." % (job["total"], IMP_MAX_FILES))
            return
        import readers
        out = []
        for p in plan:
            items, parties = [], {}
            for f in p["files"]:
                job["now"] = os.path.basename(f)
                size = os.path.getsize(f)
                item = {"rel": os.path.relpath(f, root).replace("\\", "/"), "name": os.path.relpath(f, p["path"]).replace("\\", "/"), "size": size, "action": "attach", "note": ""}
                if size > records.MAX_FILE:
                    item.update(action="skip", note="Larger than 40 MB")
                elif f.lower().endswith(IMP_READ_EXT):
                    try:
                        res = readers.read_document(f)
                        sg = _suggest(res["found"], s)
                        c = _client_by_tax(sg["party_tax"])
                        if c and not sg["party"]:
                            sg["party"] = c.get("name", "")
                        item["suggest"] = sg
                        if sg["amount"] and sg["currency"] and sg["date"]:
                            item["action"] = sg["direction"]
                            if sg["direction"] == "income" and sg["party"]:
                                parties[sg["party"]] = parties.get(sg["party"], 0) + 1
                        else:
                            item["note"] = "Not recognised as an invoice"
                    except Exception as e:
                        item["note"] = "Could not be read"
                items.append(item)
                job["done"] += 1
            parties.pop("", None)
            client = max(parties, key=parties.get) if parties else ""
            existing = next((x for x in records.list_projects() if records.norm(x["title"]) == records.norm(p["name"])), None)
            out.append({"name": p["name"], "title": p["name"], "client": client or (existing or {}).get("client", ""), "status": "Done",
                        "exists": bool(existing), "files": items})
        job.update(status="done", projects=out, loose=len(loose), now="")
    except Exception as e:
        job.update(status="error", error="The scan stopped: " + repr(e)[:120])


# ---------------------------------------------------------------- V3.4.0: media manager
# Drives (SSD, HDD, NAS) are registered once and recognised by a small marker file on the drive, so they are found again
# on any computer. A scan lists what is on a drive (names and sizes, no content). Copies are always checked with a
# checksum. Nothing is moved or deleted unless the screen says so and you confirm.
import hashlib
import sqlite3

MEDIA_LOCK = threading.RLock()
MEDIA_JOB = {"job": None}
MEDIA_MARK = ".eiger-drive"
MEDIA_STD = ("01_Footage", "02_Audio", "03_Stills", "04_Graphics", "05_Music", "06_Exports", "07_Resolve", "08_Docs")
MEDIA_KINDS = {"video": {"mp4", "mov", "mxf", "braw", "r3d", "avi", "mkv", "mts", "m2ts", "m4v", "mpg", "crm", "ari"},
               "photo": {"jpg", "jpeg", "png", "cr2", "cr3", "nef", "arw", "raf", "dng", "heic", "tif", "tiff", "gif", "psd", "orf", "rw2"},
               "audio": {"wav", "mp3", "aif", "aiff", "flac", "m4a", "bwf", "ogg"},
               "project": {"drp", "drt", "prproj", "fcpxml", "fcpbundle", "aep", "dra"},
               "doc": {"pdf", "docx", "xlsx", "txt", "pptx", "csv"}}
MEDIA_SKIP_DIRS = {"$recycle.bin", "system volume information", ".trashes", ".spotlight-v100", ".fseventsd", ".temporaryitems", "__macosx", "_duplicates_to_review"}
MEDIA_SKIP_FILES = {".ds_store", "thumbs.db", "desktop.ini", MEDIA_MARK}


def _md_path():
    return os.path.join(DATA, "media.db")


def _md():
    con = sqlite3.connect(_md_path(), timeout=30)
    con.row_factory = sqlite3.Row
    con.executescript("""
CREATE TABLE IF NOT EXISTS drives(id TEXT PRIMARY KEY, label TEXT, kind TEXT, notes TEXT, last_root TEXT, last_seen TEXT, last_scan TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS files(drive TEXT, rel TEXT, size INTEGER, mtime REAL, kind TEXT, hash TEXT, PRIMARY KEY(drive, rel));
CREATE INDEX IF NOT EXISTS files_sn ON files(size);
CREATE TABLE IF NOT EXISTS media_projects(project_id TEXT PRIMARY KEY, drive TEXT, rel_root TEXT);
CREATE TABLE IF NOT EXISTS offloads(id INTEGER PRIMARY KEY, project_id TEXT, day TEXT, card TEXT, source TEXT, files INTEGER, bytes INTEGER, started TEXT, finished TEXT, status TEXT, dests TEXT);
CREATE TABLE IF NOT EXISTS checkouts(id INTEGER PRIMARY KEY, project_id TEXT, drive TEXT, rel TEXT, local TEXT, status TEXT, created TEXT, back TEXT);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
""")
    if "name" not in [r[1] for r in con.execute("PRAGMA table_info(files)")]:       # V3.8.0: the lower case file name, so duplicates are found by an index
        con.execute("ALTER TABLE files ADD COLUMN name TEXT")
        con.executemany("UPDATE files SET name=? WHERE drive=? AND rel=?", [(os.path.basename(r[1]).lower(), r[0], r[1]) for r in con.execute("SELECT drive, rel FROM files").fetchall()])
        con.commit()
    con.execute("CREATE INDEX IF NOT EXISTS files_sn2 ON files(size, name)")
    return con


def _mj():
    return MEDIA_JOB["job"]


def _m_kind(name):
    ext = os.path.splitext(name)[1].lower().lstrip(".")
    for k, s in MEDIA_KINDS.items():
        if ext in s:
            return k
    return "other"


def _m_hash(path, quick=False):
    h = hashlib.blake2b(digest_size=20)
    try:
        size = os.path.getsize(path)
        with open(_mv_lp(path), "rb") as f:
            if quick and size > 8 * 1048576:
                h.update(f.read(4 * 1048576))
                f.seek(max(0, size - 4 * 1048576))
                h.update(f.read(4 * 1048576))
                h.update(str(size).encode())
            else:
                while True:
                    b = f.read(4 * 1048576)
                    if not b:
                        break
                    h.update(b)
    except OSError:
        return ""
    return h.hexdigest()


def _m_mounts():
    out = []
    if os.name == "nt":
        import string
        out = [c + ":\\" for c in string.ascii_uppercase if os.path.exists(c + ":\\")]
    elif sys.platform == "darwin":
        out = [os.path.join("/Volumes", x) for x in os.listdir("/Volumes")] if os.path.isdir("/Volumes") else []
    else:
        for b in ("/media", "/run/media", "/mnt"):
            if os.path.isdir(b):
                for x in os.listdir(b):
                    p = os.path.join(b, x)
                    out.append(p)
                    if os.path.isdir(p):
                        out += [os.path.join(p, y) for y in os.listdir(p)]
    return [p for p in out if os.path.isdir(p)]


def _m_marker(root):
    try:
        with open(os.path.join(root, MEDIA_MARK), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _m_locate(d):
    """Where is this drive on this computer right now? '' when it is not connected."""
    cands = [d["last_root"]] if d["last_root"] else []
    cands += _m_mounts()
    for c in cands:
        m = _m_marker(c) if c and os.path.isdir(c) else None
        if m and m.get("id") == d["id"]:
            return c
    return ""


def _m_drive_view(d):
    root = _m_locate(d)
    out = {k: d[k] for k in ("id", "label", "kind", "notes", "last_scan", "last_seen")}
    out["online"] = bool(root)
    out["root"] = root or d["last_root"] or ""
    if root:
        try:
            u = shutil.disk_usage(root)
            out["free"], out["total"] = u.free, u.total
        except OSError:
            pass
    return out


@app.route("/api/media/drives")
def media_drives():
    with MEDIA_LOCK:
        con = _md()
        try:
            res = []
            for d in con.execute("SELECT * FROM drives ORDER BY label").fetchall():
                v = _m_drive_view(d)
                s = con.execute("SELECT COUNT(*), COALESCE(SUM(size),0) FROM files WHERE drive=?", (d["id"],)).fetchone()
                v["files"], v["bytes"] = s[0], s[1]
                v["by_kind"] = {r[0]: [r[1], r[2]] for r in con.execute("SELECT kind, COUNT(*), COALESCE(SUM(size),0) FROM files WHERE drive=? GROUP BY kind", (d["id"],))}
                res.append(v)
            return jsonify(drives=res, system=sys.platform)
        finally:
            con.close()


@app.route("/api/media/drive/add", methods=["POST"])
def media_drive_add():
    d = jbody()
    root = str(d.get("path") or "").strip().strip('"')
    label = str(d.get("label") or "").strip()[:60]
    if not root or not os.path.isdir(root):
        return jsonify(error="That folder was not found. Connect the drive first."), 400
    if not label:
        return jsonify(error="Give the drive a name, for example EV-ARCH-01."), 400
    mk = _m_marker(root)
    did = (mk or {}).get("id") or uuid.uuid4().hex[:12]
    try:
        with open(os.path.join(root, MEDIA_MARK), "w", encoding="utf-8") as f:
            json.dump({"id": did, "label": label, "program": "Production Studio"}, f)
    except OSError as e:
        return jsonify(error="The drive cannot be written to: " + str(e)[:80]), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            old = con.execute("SELECT 1 FROM drives WHERE id=?", (did,)).fetchone()
            if old:
                con.execute("UPDATE drives SET label=?, kind=?, notes=?, last_root=?, last_seen=? WHERE id=?",
                            (label, d.get("kind") or "ssd", str(d.get("notes") or "")[:300], root, datetime.now().isoformat(timespec="seconds"), did))
            else:
                con.execute("INSERT INTO drives(id,label,kind,notes,last_root,last_seen,created) VALUES(?,?,?,?,?,?,?)",
                            (did, label, d.get("kind") or "ssd", str(d.get("notes") or "")[:300], root, datetime.now().isoformat(timespec="seconds"), datetime.now().isoformat(timespec="seconds")))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True, id=did)


@app.route("/api/media/open", methods=["POST"])
def media_open():
    """Opens the media folder of a project in the file manager."""
    pid = str(jbody().get("project") or "")
    with MEDIA_LOCK:
        con = _md()
        try:
            root, why = _m_proj_root(con, pid)
        finally:
            con.close()
    if not root or not os.path.isdir(root):
        return jsonify(error=why or "Folder not found."), 404
    try:
        if os.name == "nt":
            os.startfile(root)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", root])
        else:
            subprocess.Popen(["xdg-open", root])
    except Exception as e:
        return jsonify(error=str(e)[:80]), 500
    return jsonify(ok=True)


@app.route("/api/media/drive/remove", methods=["POST"])
def media_drive_remove():
    did = str(jbody().get("id") or "")
    with MEDIA_LOCK:
        con = _md()
        try:
            con.execute("DELETE FROM files WHERE drive=?", (did,))
            con.execute("DELETE FROM drives WHERE id=?", (did,))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)       # the drive and its files are untouched; only the list in this program is cleared


@app.route("/api/media/drive/scan", methods=["POST"])
def media_drive_scan():
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    did = str(jbody().get("id") or "")
    with MEDIA_LOCK:
        con = _md()
        try:
            d = con.execute("SELECT * FROM drives WHERE id=?", (did,)).fetchone()
        finally:
            con.close()
    if not d:
        return jsonify(error="Drive not found."), 404
    root = _m_locate(d)
    if not root:
        return jsonify(error="This drive is not connected to this computer."), 400
    job = {"kind": "scan", "status": "working", "done": 0, "total": 0, "now": "", "drive": did, "failed": []}
    MEDIA_JOB["job"] = job
    threading.Thread(target=_m_scan_run, args=(job, did, root), daemon=True).start()
    return jsonify(ok=True)


def _m_scan_run(job, did, root, prefix=""):
    """Reads names and sizes of a whole drive, or of one folder of it (prefix), into the index."""
    try:
        rows_ = []
        start = os.path.join(root, *prefix.split("/")) if prefix else root
        for dp, dn, fs in os.walk(start):
            dn[:] = [x for x in dn if x.lower() not in MEDIA_SKIP_DIRS]
            job["now"] = dp[-60:]
            for f in fs:
                if f.lower() in MEDIA_SKIP_FILES or f.startswith("._"):
                    continue
                p = os.path.join(dp, f)
                try:
                    st = os.stat(_mv_lp(p))
                except OSError:
                    job["failed"].append(p[-80:])
                    continue
                rows_.append((did, os.path.relpath(p, root).replace("\\", "/"), st.st_size, st.st_mtime, _m_kind(f), "", f.lower()))
                job["done"] += 1
        with MEDIA_LOCK:
            con = _md()
            try:
                like = _m_like(prefix + "/") if prefix else "%"
                old = {r[0]: r[1] for r in con.execute("SELECT rel, hash FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\'", (did, like))}   # keep the checksums of unchanged files
                oldm = {r[0]: (r[1], r[2]) for r in con.execute("SELECT rel, size, mtime FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\'", (did, like))}
                con.execute("DELETE FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\'", (did, like))
                keep = []
                for r in rows_:
                    h = old.get(r[1], "") if oldm.get(r[1]) == (r[2], r[3]) else ""
                    keep.append(r[:5] + (h, r[6]))
                con.executemany("INSERT OR REPLACE INTO files(drive,rel,size,mtime,kind,hash,name) VALUES(?,?,?,?,?,?,?)", keep)
                con.execute("UPDATE drives SET last_scan=?, last_seen=?, last_root=? WHERE id=?",
                            (datetime.now().isoformat(timespec="seconds"), datetime.now().isoformat(timespec="seconds"), root, did))
                con.commit()
            finally:
                con.close()
        job.update(status="done", total=len(rows_))
    except Exception as e:
        job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))


def _m_like(prefix):
    """A LIKE pattern for everything that starts with prefix (use with ESCAPE backslash)."""
    return prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


@app.route("/api/media/job")
def media_job():
    return jsonify(_mj() or {"status": "none"})


@app.route("/api/media/drive/folders", methods=["POST"])
def media_folders():
    d = jbody()
    did, pre = str(d.get("id") or ""), str(d.get("path") or "").strip("/")
    with MEDIA_LOCK:
        con = _md()
        try:
            like = (pre + "/") if pre else ""
            rs = con.execute("SELECT rel, size, kind FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\'", (did, like.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")).fetchall()
        finally:
            con.close()
    groups, files = {}, []
    for r in rs:
        rest = r["rel"][len(like):]
        if "/" in rest:
            g = groups.setdefault(rest.split("/")[0], {"name": rest.split("/")[0], "files": 0, "bytes": 0})
            g["files"] += 1
            g["bytes"] += r["size"]
        else:
            files.append({"name": rest, "size": r["size"], "kind": r["kind"]})
    return jsonify(path=pre, folders=sorted(groups.values(), key=lambda x: -x["bytes"]), files=sorted(files, key=lambda x: -x["size"])[:200])


def _m_dup_groups(min_bytes):
    """Files that share a size and a name, on one drive or on several."""
    with MEDIA_LOCK:
        con = _md()
        try:
            labels = {r["id"]: r["label"] for r in con.execute("SELECT id, label FROM drives")}
            rs = con.execute("SELECT drive, rel, size, mtime, kind, hash FROM files WHERE size>=? AND size IN (SELECT size FROM files WHERE size>=? GROUP BY size HAVING COUNT(*)>1)", (min_bytes, min_bytes)).fetchall()
        finally:
            con.close()
    # V3.11.0: the same content under another name is a duplicate too. Files with a checked content are grouped by it; the others by name,
    # and when one size holds several names that were not checked yet they form one group "same size, other names" until the check
    base = lambda r: os.path.basename(r["rel"]).lower()
    buckets = {}
    for r in rs:
        buckets.setdefault(r["size"], []).append(r)
    g = {}
    for size, fl in buckets.items():
        byhash, used = {}, set()
        for r in fl:
            if r["hash"]:
                byhash.setdefault(r["hash"], []).append(r)
        for h, v in byhash.items():
            if len(v) > 1 and len({base(x) for x in v}) > 1:
                g[(size, "#" + h)] = v
                used.update((x["drive"], x["rel"]) for x in v)
        rest = [r for r in fl if (r["drive"], r["rel"]) not in used]
        nohash = [r for r in rest if not r["hash"]]
        if len(nohash) > 1 and len({base(x) for x in nohash}) > 1:
            g[(size, "*")] = nohash
            rest = [r for r in rest if r["hash"]]
        for r in rest:
            g.setdefault((size, base(r)), []).append(r)
    return [(k, v, labels) for k, v in g.items() if len(v) > 1]


@app.route("/api/media/dups", methods=["POST"])
def media_dups():
    mv = jbody().get("min_mb")
    mb = 1.0 if mv in (None, "") else float(mv)               # 0 means every size (it used to fall back to 1)
    out, wasted = [], 0
    for (size, name), fl, labels in _m_dup_groups(int(mb * 1048576)):
        hs = {f["hash"] for f in fl if f["hash"]}
        verified = len(hs) == 1 and all(f["hash"] for f in fl)
        shown = os.path.basename(fl[0]["rel"]) if name[:1] in ("#", "*") else name
        out.append({"key": "%d|%s" % (size, name), "name": shown, "size": size, "kind": fl[0]["kind"], "verified": verified, "differs": len(hs) > 1,
                    "renamed": name[:1] in ("#", "*"),
                    "files": [{"drive": f["drive"], "label": labels.get(f["drive"], "?"), "rel": f["rel"], "mtime": f["mtime"]} for f in fl]})
        wasted += size * (len(fl) - 1)
    out.sort(key=lambda x: -(x["size"] * (len(x["files"]) - 1)))
    return jsonify(groups=out[:3000], total=len(out), wasted=wasted, truncated=len(out) > 3000)


def _m_abs(con, drive, rel):
    d = con.execute("SELECT * FROM drives WHERE id=?", (drive,)).fetchone()
    root = _m_locate(d) if d else ""
    return os.path.join(root, *rel.split("/")) if root else ""


@app.route("/api/media/dups/verify", methods=["POST"])
def media_dups_verify():
    """Checks the content of the files of the given groups (full checksum) and remembers it."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    keys = jbody().get("keys") or []
    jbody_all = bool(jbody().get("all"))
    job = {"kind": "verify", "status": "working", "done": 0, "total": 0, "now": "", "failed": []}
    MEDIA_JOB["job"] = job

    def run():
        try:
            groups = {"%d|%s" % (k[0], k[1]): v for k, v, _ in _m_dup_groups(0)}
            todo = [f for k in keys for f in groups.get(k, [])]
            if jbody_all:                                   # V3.11.0: also every file that shares a size with another, whatever its name
                seen = {(f["drive"], f["rel"]) for f in todo}
                for v in groups.values():
                    todo += [f for f in v if (f["drive"], f["rel"]) not in seen and not seen.add((f["drive"], f["rel"]))]
            job["total"] = len(todo)
            with MEDIA_LOCK:
                con = _md()
                try:
                    for f in todo:
                        pth = _m_abs(con, f["drive"], f["rel"])
                        job["now"] = os.path.basename(f["rel"])
                        if not pth or not os.path.isfile(pth):
                            job["failed"].append("%s (drive not connected)" % f["rel"][-60:])
                        else:
                            h = _m_hash(pth)
                            if h:
                                con.execute("UPDATE files SET hash=? WHERE drive=? AND rel=?", (h, f["drive"], f["rel"]))
                        job["done"] += 1
                    con.commit()
                finally:
                    con.close()
            job["status"] = "done"
        except Exception as e:
            job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))
    threading.Thread(target=run, daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/media/dups/act", methods=["POST"])
def media_dups_act():
    """Remove chosen copies of a duplicate group. A copy is only removed when another copy with the same checksum stays."""
    d = jbody()
    key, items, action = str(d.get("key") or ""), d.get("items") or [], d.get("action") or "move"
    groups = {"%d|%s" % (k[0], k[1]): v for k, v, _ in _m_dup_groups(0)}
    fl = groups.get(key)
    if not fl:
        return jsonify(error="This group is not in the scan any more. Scan again."), 400
    gone = {(i.get("drive"), i.get("rel")) for i in items}
    keep = [f for f in fl if (f["drive"], f["rel"]) not in gone]
    if not keep:
        return jsonify(error="Keep at least one copy."), 400
    done, skipped = [], []
    with MEDIA_LOCK:
        con = _md()
        try:
            kp = next(((p, f) for f in keep for p in [_m_abs(con, f["drive"], f["rel"])] if p and os.path.isfile(p)), None)
            if not kp:
                return jsonify(error="The copy you keep is not connected. Connect its drive first."), 400
            kh = _m_hash(kp[0])
            for f in fl:
                if (f["drive"], f["rel"]) not in gone:
                    continue
                p = _m_abs(con, f["drive"], f["rel"])
                if not p or not os.path.isfile(p):
                    skipped.append(f["rel"] + " (drive not connected)")
                    continue
                if _m_hash(p) != kh or not kh:
                    skipped.append(f["rel"] + " (content differs, left alone)")
                    continue
                try:
                    if action == "delete":
                        to_recycle_bin(p)
                    else:
                        root = _m_locate(con.execute("SELECT * FROM drives WHERE id=?", (f["drive"],)).fetchone())
                        dst = os.path.join(root, "_Duplicates_to_review", *f["rel"].split("/"))
                        os.makedirs(os.path.dirname(_mv_lp(dst)), exist_ok=True)
                        shutil.move(_mv_lp(p), _mv_lp(dst))
                    con.execute("DELETE FROM files WHERE drive=? AND rel=?", (f["drive"], f["rel"]))
                    done.append(f["rel"])
                except Exception as e:
                    skipped.append("%s (%s)" % (f["rel"], str(e)[:50]))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True, done=done, skipped=skipped)


@app.route("/api/media/single", methods=["POST"])
def media_single():
    """Media files that exist in one place only: no second copy on any registered drive."""
    kinds = tuple(jbody().get("kinds") or ("video", "photo", "audio", "project"))
    with MEDIA_LOCK:
        con = _md()
        try:
            labels = {r["id"]: r["label"] for r in con.execute("SELECT id, label FROM drives")}
            allr = con.execute("SELECT drive, rel, size, kind, hash FROM files WHERE size>0").fetchall()
            ndr = con.execute("SELECT COUNT(*) FROM drives").fetchone()[0]
        finally:
            con.close()
    grp = {}
    for r in allr:
        grp.setdefault((r["size"], os.path.basename(r["rel"]).lower()), []).append(r)
    rs, assumed = [], 0
    for k, fl in grp.items():
        for r in fl:
            if r["kind"] not in kinds:
                continue
            others = [o for o in fl if o is not r]
            if not others:
                rs.append(r)
            elif r["hash"] and all(o["hash"] and o["hash"] != r["hash"] for o in others):
                rs.append(r)             # same name and size, but the content was checked and it is another file
            elif not (r["hash"] and any(o["hash"] == r["hash"] for o in others)):
                assumed += 1             # counted as copied because of name and size, content not checked
    # by drive and folder, two levels down
    g = {}
    for r in rs:
        # only treat as single when no other file of the same size AND name exists (the SQL above is the quick filter)
        parts = r["rel"].split("/")
        top = "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) > 1 else "")
        e = g.setdefault((r["drive"], top), {"drive": r["drive"], "label": labels.get(r["drive"], "?"), "folder": top, "files": 0, "bytes": 0})
        e["files"] += 1
        e["bytes"] += r["size"]
    out = sorted(g.values(), key=lambda x: -x["bytes"])
    return jsonify(folders=out[:300], files=len(rs), bytes=sum(r["size"] for r in rs), drives=ndr, assumed=assumed)


# ---------------------------------------------------------------- V3.8.0: the file manager on the registered drives
def _m_rel(rel):
    """A path inside a drive, with forward slashes and nothing that can climb out of it."""
    parts = [x for x in str(rel or "").replace("\\", "/").split("/") if x]
    if any(x in (".", "..") for x in parts):
        raise ValueError("That path is not allowed.")
    return "/".join(parts)


def _m_safe_name(name):
    name = str(name or "").strip()
    if not name or name in (".", "..") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or name.lower() == MEDIA_MARK:
        raise ValueError("That name is not allowed. Avoid / \\ : * ? \" < > |")
    return name[:120]


def _m_root_of(con, did):
    d = con.execute("SELECT * FROM drives WHERE id=?", (did,)).fetchone()
    return (_m_locate(d) if d else ""), d


def _m_join(root, rel):
    p = os.path.normpath(os.path.join(root, *rel.split("/"))) if rel else os.path.normpath(root)
    r, q = os.path.normcase(os.path.abspath(root)), os.path.normcase(os.path.abspath(p))
    if q != r and not q.startswith(r.rstrip("\\/") + os.sep):
        raise ValueError("That path is not on the drive.")
    return p


def _m_unique(folder, name):
    base, ext = os.path.splitext(name) if not os.path.isdir(os.path.join(folder, name)) else (name, "")
    cand, n = name, 1
    while os.path.exists(os.path.join(folder, cand)):
        n += 1
        cand = "%s %d%s" % (base, n, ext)
    return cand


def _m_reprefix(con, did, old, new, did2=None):
    """After a rename or a move on one drive: every indexed file below old now lives below new. Project folders follow."""
    cut = len(old) + 1
    con.execute("UPDATE files SET rel=? || substr(rel, ?) WHERE drive=? AND (rel=? OR rel LIKE ? ESCAPE '\\')", (new, cut, did, old, _m_like(old + "/")))
    con.execute("UPDATE media_projects SET rel_root=? || substr(rel_root, ?) WHERE drive=? AND (rel_root=? OR rel_root LIKE ? ESCAPE '\\')", (new, cut, did, old, _m_like(old + "/")))


def _m_forget(con, did, rel):
    con.execute("DELETE FROM files WHERE drive=? AND (rel=? OR rel LIKE ? ESCAPE '\\')", (did, rel, _m_like(rel + "/")))
    con.execute("DELETE FROM media_projects WHERE drive=? AND (rel_root=? OR rel_root LIKE ? ESCAPE '\\')", (did, rel, _m_like(rel + "/")))


@app.route("/api/media/fs/list", methods=["POST"])
def media_fs_list():
    """One folder of a drive: its folders and files, as they are on the drive now when it is connected, with the index counts."""
    d = jbody()
    did = str(d.get("drive") or "")
    try:
        path = _m_rel(d.get("path"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            root, dr = _m_root_of(con, did)
            if not dr:
                return jsonify(error="Drive not found."), 404
            like = _m_like(path + "/") if path else "%"
            rs = con.execute("SELECT rel, size, kind, mtime, name FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\'", (did, like)).fetchall()
            cnt = {(r[0], r[1]): r[2] for r in con.execute(
                "SELECT size, name, COUNT(*) FROM files WHERE size>0 AND (size, name) IN (SELECT size, name FROM files WHERE drive=? AND rel LIKE ? ESCAPE '\\') GROUP BY size, name HAVING COUNT(*)>1", (did, like))}
            links = {r["rel_root"]: r["project_id"] for r in con.execute("SELECT * FROM media_projects WHERE drive=?", (did,))}
            here = None
            for rr, pid in links.items():
                if path == rr or path.startswith(rr + "/"):
                    here = pid
        finally:
            con.close()
    cut = len(path) + 1 if path else 0
    folders, idx_files = {}, {}
    for r in rs:
        rest = r["rel"][cut:]
        if "/" in rest:
            g = folders.setdefault(rest.split("/")[0], {"name": rest.split("/")[0], "files": 0, "bytes": 0, "dups": 0, "indexed": True})
            g["files"] += 1
            g["bytes"] += r["size"]
            if (r["size"], r["name"]) in cnt:
                g["dups"] += 1
        else:
            idx_files[rest] = r
    files, stale, online = [], 0, bool(root)
    disk_dirs, disk_files = set(), {}
    if online:
        try:
            with os.scandir(_m_join(root, path)) as it:
                for e in it:
                    if e.name.startswith("._") or e.name.lower() in MEDIA_SKIP_FILES:
                        continue
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if e.name.lower() not in MEDIA_SKIP_DIRS:
                                disk_dirs.add(e.name)
                        elif e.is_file():
                            st = e.stat()
                            disk_files[e.name] = (st.st_size, st.st_mtime)
                    except OSError:
                        pass
        except OSError:
            online = False
    if online:
        for n in disk_dirs:
            folders.setdefault(n, {"name": n, "files": None, "bytes": None, "dups": 0, "indexed": False})
        for n in list(folders):
            if folders[n]["indexed"] and n not in disk_dirs:
                stale += 1
        for n, (sz, mt) in disk_files.items():
            ix = idx_files.get(n)
            files.append({"name": n, "size": sz, "mtime": mt, "kind": _m_kind(n), "copies": cnt.get((sz, n.lower()), 1), "indexed": bool(ix and ix["size"] == sz)})
        stale += len([n for n in idx_files if n not in disk_files])
    else:
        for n, r in idx_files.items():
            files.append({"name": n, "size": r["size"], "mtime": r["mtime"], "kind": r["kind"], "copies": cnt.get((r["size"], r["name"]), 1), "indexed": True})
    for n, g in folders.items():
        g["project"] = links.get((path + "/" + n) if path else n, "")
    return jsonify(path=path, online=online, drive=did, folders=list(folders.values()), files=files, stale=stale, project=here or "", last_scan=dr["last_scan"] or "")


@app.route("/api/media/fs/search", methods=["POST"])
def media_fs_search():
    d = jbody()
    q = str(d.get("q") or "").strip().lower()
    if len(q) < 2:
        return jsonify(files=[], total=0)
    kinds = [k for k in (d.get("kinds") or []) if k in MEDIA_KINDS or k == "other"]
    sql = "SELECT drive, rel, size, kind, mtime FROM files WHERE lower(rel) LIKE ? ESCAPE '\\'"
    par = ["%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"]
    if d.get("drive"):
        sql += " AND drive=?"
        par.append(str(d["drive"]))
    if kinds:
        sql += " AND kind IN (%s)" % ",".join("?" * len(kinds))
        par += kinds
    with MEDIA_LOCK:
        con = _md()
        try:
            labels = {r["id"]: r["label"] for r in con.execute("SELECT id, label FROM drives")}
            tot = con.execute(sql.replace("SELECT drive, rel, size, kind, mtime", "SELECT COUNT(*)"), par).fetchone()[0]
            rs = con.execute(sql + " ORDER BY size DESC LIMIT 400", par).fetchall()
        finally:
            con.close()
    return jsonify(total=tot, files=[{"drive": r["drive"], "label": labels.get(r["drive"], "?"), "rel": r["rel"], "size": r["size"], "kind": r["kind"], "mtime": r["mtime"]} for r in rs])


@app.route("/api/media/fs/mkdir", methods=["POST"])
def media_fs_mkdir():
    d = jbody()
    try:
        did, path, name = str(d.get("drive") or ""), _m_rel(d.get("path")), _m_safe_name(d.get("name"))
        with MEDIA_LOCK:
            con = _md()
            try:
                root, dr = _m_root_of(con, did)
            finally:
                con.close()
        if not root:
            return jsonify(error="This drive is not connected to this computer."), 400
        full = _m_join(root, (path + "/" if path else "") + name)
        if os.path.exists(full):
            return jsonify(error="A folder or file with that name already exists."), 400
        os.makedirs(_mv_lp(full))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except OSError as e:
        return jsonify(error="The folder could not be made: " + str(e)[:80]), 500
    return jsonify(ok=True, rel=(path + "/" if path else "") + name)


@app.route("/api/media/fs/rename", methods=["POST"])
def media_fs_rename():
    d = jbody()
    try:
        did, rel, name = str(d.get("drive") or ""), _m_rel(d.get("rel")), _m_safe_name(d.get("name"))
        if not rel:
            return jsonify(error="Choose a file or folder."), 400
        if os.path.basename(rel).lower() == MEDIA_MARK:
            return jsonify(error="That file marks the drive and cannot be renamed."), 400
        with MEDIA_LOCK:
            con = _md()
            try:
                root, dr = _m_root_of(con, did)
                if not root:
                    return jsonify(error="This drive is not connected to this computer."), 400
                src = _m_join(root, rel)
                new = (rel.rsplit("/", 1)[0] + "/" if "/" in rel else "") + name
                dst = _m_join(root, new)
                if not os.path.exists(_mv_lp(src)):
                    return jsonify(error="It is not on the drive any more. Refresh the folder."), 404
                if os.path.exists(_mv_lp(dst)) and os.path.normcase(src) != os.path.normcase(dst):
                    return jsonify(error="Something with that name is already there."), 400
                os.rename(_mv_lp(src), _mv_lp(dst))
                _m_reprefix(con, did, rel, new)
                con.execute("UPDATE files SET name=? WHERE drive=? AND rel=?", (name.lower(), did, new))
                con.commit()
            finally:
                con.close()
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except OSError as e:
        return jsonify(error="It could not be renamed: " + str(e)[:80]), 500
    return jsonify(ok=True, rel=new)


@app.route("/api/media/fs/delete", methods=["POST"])
def media_fs_delete():
    """Sends files and folders to the Recycle Bin (Trash). The index forgets them."""
    items = jbody().get("items") or []
    done, skipped = [], []
    for it in items:
        try:
            did, rel = str(it.get("drive") or ""), _m_rel(it.get("rel"))
            if not rel or os.path.basename(rel).lower() == MEDIA_MARK:
                skipped.append("%s (not allowed)" % (rel or "drive"))
                continue
            with MEDIA_LOCK:
                con = _md()
                try:
                    root, dr = _m_root_of(con, did)
                finally:
                    con.close()
            if not root:
                skipped.append(rel + " (drive not connected)")
                continue
            p = _m_join(root, rel)
            if not os.path.exists(_mv_lp(p)):
                skipped.append(rel + " (not there any more)")
            else:
                to_recycle_bin(p)
                done.append(rel)
            with MEDIA_LOCK:
                con = _md()
                try:
                    _m_forget(con, did, rel)
                    con.commit()
                finally:
                    con.close()
        except Exception as e:
            skipped.append("%s (%s)" % (it.get("rel"), str(e)[:60]))
    return jsonify(ok=True, done=done, skipped=skipped)


def _m_launch(args):
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    subprocess.Popen(args, **kw)


@app.route("/api/media/fs/open", methods=["POST"])
def media_fs_open():
    """mode "folder" (default): shows the folder, with the file selected when it is one. mode "file": opens the file in its own program."""
    d = jbody()
    mode = "file" if d.get("mode") == "file" else "folder"
    try:
        did, rel = str(d.get("drive") or ""), _m_rel(d.get("rel"))
        with MEDIA_LOCK:
            con = _md()
            try:
                root, dr = _m_root_of(con, did)
            finally:
                con.close()
        if not root:
            return jsonify(error="This drive is not connected to this computer."), 400
        p = _m_join(root, rel)
        if not os.path.exists(p):
            return jsonify(error="It is not on the drive any more. Refresh the folder."), 404
        if mode == "file" and os.path.isfile(p):
            if os.name == "nt":
                os.startfile(p)
            else:
                _m_launch(["open" if sys.platform == "darwin" else "xdg-open", p])
        elif os.path.isfile(p):
            if os.name == "nt":
                _m_launch(["explorer", "/select," + os.path.normpath(p)])
            elif sys.platform == "darwin":
                _m_launch(["open", "-R", p])
            else:
                _m_launch(["xdg-open", os.path.dirname(p)])
        else:
            if os.name == "nt":
                os.startfile(p)
            else:
                _m_launch(["open" if sys.platform == "darwin" else "xdg-open", p])
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=str(e)[:80]), 500
    return jsonify(ok=True)


THUMB_SEM = threading.Semaphore(2)


def _m_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    for c in (os.path.join(APP_DIR, "ffmpeg.exe"), os.path.join(APP_DIR, "ffmpeg"), "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if os.path.isfile(c):
            return c
    return ""


def _m_video_frame(p, w):
    """One picture from the first seconds of a video: ffmpeg when the computer has it, else the PyAV decoder when it is built in."""
    from PIL import Image
    ff = _m_ffmpeg()
    if ff:
        for ss in ("1", "0"):
            try:
                kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
                r = subprocess.run([ff, "-v", "error", "-ss", ss, "-i", p, "-frames:v", "1", "-vf", "scale=%d:-2" % w, "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True, timeout=25, **kw)
                if r.returncode == 0 and len(r.stdout) > 200:
                    return r.stdout
            except Exception:
                pass
    try:
        import av
        with av.open(p) as c:
            vs = c.streams.video[0]
            try:
                if vs.time_base and vs.duration and vs.duration * vs.time_base > 3:
                    c.seek(int(1 / vs.time_base), stream=vs)
            except Exception:
                pass
            for fr in c.decode(vs):
                im = fr.to_image()
                im.thumbnail((w, w))
                import io as _io
                b = _io.BytesIO()
                im.convert("RGB").save(b, "JPEG", quality=80)
                return b.getvalue()
    except Exception:
        pass
    return b""


@app.route("/api/media/thumb")
def media_thumb():
    """A small picture of a photo or video on a registered drive, cached. 404 when there is none (audio, raw formats, no decoder)."""
    try:
        did, rel = str(request.args.get("drive") or ""), _m_rel(request.args.get("rel"))
        w = max(48, min(1000, int(request.args.get("w") or 120)))
    except (ValueError, TypeError):
        return "", 400
    with MEDIA_LOCK:
        con = _md()
        try:
            root, dr = _m_root_of(con, did)
        finally:
            con.close()
    if not root:
        return "", 404
    try:
        p = _m_join(root, rel)
        st = os.stat(p)
    except (ValueError, OSError):
        return "", 404
    kind = _m_kind(rel)
    if kind not in ("photo", "video") or not os.path.isfile(p):
        return "", 404
    import hashlib
    key = hashlib.sha1(("%s|%s|%d|%d|%d" % (did, rel, st.st_size, int(st.st_mtime), w)).encode()).hexdigest()
    cd = os.path.join(DATA, "thumbs")
    cf = os.path.join(cd, key + ".jpg")
    hdr = {"Cache-Control": "private, max-age=86400"}
    if os.path.isfile(cf):
        return Response(open(cf, "rb").read(), mimetype="image/jpeg", headers=hdr)
    data = b""
    with THUMB_SEM:
        try:
            if kind == "photo":
                from PIL import Image, ImageOps
                import io as _io
                with Image.open(p) as im:
                    im = ImageOps.exif_transpose(im)
                    im.thumbnail((w, w))
                    b = _io.BytesIO()
                    im.convert("RGB").save(b, "JPEG", quality=80)
                    data = b.getvalue()
            else:
                data = _m_video_frame(p, w)
        except Exception:
            data = b""
    if not data:
        return "", 404
    try:
        os.makedirs(cd, exist_ok=True)
        open(cf, "wb").write(data)
    except OSError:
        pass
    return Response(data, mimetype="image/jpeg", headers=hdr)


@app.route("/api/media/fs/refresh", methods=["POST"])
def media_fs_refresh():
    """Reads one folder again (names and sizes), after something changed outside this program."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    try:
        did, path = str(d.get("drive") or ""), _m_rel(d.get("path"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            root, dr = _m_root_of(con, did)
        finally:
            con.close()
    if not root:
        return jsonify(error="This drive is not connected to this computer."), 400
    job = {"kind": "scan", "status": "working", "done": 0, "total": 0, "now": "", "drive": did, "failed": []}
    MEDIA_JOB["job"] = job
    threading.Thread(target=_m_scan_run, args=(job, did, root, path), daemon=True).start()
    return jsonify(ok=True)


def _m_walk_files(p):
    """(absolute file, path inside the item) for a file or a whole folder."""
    if os.path.isfile(_mv_lp(p)):
        return [(p, os.path.basename(p))]
    out = []
    for dp, dn, fs in os.walk(p):
        dn[:] = [x for x in dn if x.lower() not in MEDIA_SKIP_DIRS]
        for f in fs:
            if f.lower() in MEDIA_SKIP_FILES or f.startswith("._") or f.endswith(".part"):
                continue
            a = os.path.join(dp, f)
            out.append((a, os.path.relpath(a, os.path.dirname(p)).replace("\\", "/")))
    return out


@app.route("/api/media/fs/move", methods=["POST"])
def media_fs_move():
    """Moves or copies files and folders to a folder of a registered drive. Inside one drive a move is a rename. Between drives, and for a
    copy, every file is copied and its checksum compared; a source is removed only when all its files arrived."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    mode = "copy" if d.get("mode") == "copy" else "move"
    dest = d.get("dest") or {}
    try:
        ddid, dpath = str(dest.get("drive") or ""), _m_rel(dest.get("path"))
        items = [(str(i.get("drive") or ""), _m_rel(i.get("rel"))) for i in (d.get("items") or [])]
    except ValueError as e:
        return jsonify(error=str(e)), 400
    if not items:
        return jsonify(error="Choose what to move."), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            droot, ddr = _m_root_of(con, ddid)
            roots = {did: _m_root_of(con, did)[0] for did in {i[0] for i in items}}
        finally:
            con.close()
    if not droot:
        return jsonify(error="The destination drive is not connected."), 400
    plan, need = [], 0
    for did, rel in items:
        if not rel or os.path.basename(rel).lower() == MEDIA_MARK:
            return jsonify(error="The drive itself cannot be moved."), 400
        if not roots.get(did):
            return jsonify(error="A source drive is not connected."), 400
        if did == ddid and (dpath == rel or dpath.startswith(rel + "/")):
            return jsonify(error="A folder cannot go inside itself."), 400
        if did == ddid and mode == "move" and (rel.rsplit("/", 1)[0] if "/" in rel else "") == dpath:
            continue                                       # already there
        src = _m_join(roots[did], rel)
        if not os.path.exists(_mv_lp(src)):
            return jsonify(error="%s is not on the drive any more. Refresh the folder." % os.path.basename(rel)), 400
        same = did == ddid
        if not (same and mode == "move"):
            need += sum(os.path.getsize(_mv_lp(a)) for a, _ in _m_walk_files(src))
        plan.append((did, rel, src, same))
    if not plan:
        return jsonify(error="They are already in that folder."), 400
    try:
        if need and shutil.disk_usage(droot).free < need * 1.01 + 50 * 1048576:
            return jsonify(error="The destination drive has not enough free space (%d MB needed)." % (need // 1048576)), 400
    except OSError:
        pass
    ddir = _m_join(droot, dpath)
    os.makedirs(_mv_lp(ddir), exist_ok=True)
    job = {"kind": "move", "status": "working", "done": 0, "total": 0, "now": "", "failed": [], "results": [], "mode": mode}
    MEDIA_JOB["job"] = job

    def run():
        try:
            for did, rel, src, same in plan:
                name = _m_unique(ddir, os.path.basename(rel))
                new = (dpath + "/" if dpath else "") + name
                dst = os.path.join(ddir, name)
                job["now"] = name
                try:
                    if same and mode == "move":
                        shutil.move(_mv_lp(src), _mv_lp(dst))
                        with MEDIA_LOCK:
                            con = _md()
                            try:
                                _m_reprefix(con, did, rel, new)
                                if os.path.isfile(_mv_lp(dst)):
                                    con.execute("UPDATE files SET name=? WHERE drive=? AND rel=?", (name.lower(), did, new))
                                con.commit()
                            finally:
                                con.close()
                        job["results"].append({"name": name, "ok": True})
                        job["done"] += 1
                        continue
                    files = _m_walk_files(src)
                    job["total"] += len(files)
                    bad, rows_ = 0, []
                    for a, sub in files:
                        job["now"] = os.path.basename(a)
                        target = os.path.join(ddir, name, *sub.split("/")[1:]) if os.path.isdir(_mv_lp(src)) else dst
                        ok, msg = _m_copy_verified(a, target)
                        job["done"] += 1
                        if not ok:
                            bad += 1
                            job["failed"].append("%s (%s)" % (os.path.basename(a), msg))
                            continue
                        st = os.stat(_mv_lp(target))
                        relf = os.path.relpath(target, droot).replace("\\", "/")
                        rows_.append((ddid, relf, st.st_size, st.st_mtime, _m_kind(target), msg, os.path.basename(target).lower()))
                    with MEDIA_LOCK:
                        con = _md()
                        try:
                            con.executemany("INSERT OR REPLACE INTO files(drive,rel,size,mtime,kind,hash,name) VALUES(?,?,?,?,?,?,?)", rows_)
                            con.commit()
                        finally:
                            con.close()
                    if mode == "move" and not bad:
                        for a, _ in files:
                            os.remove(_mv_lp(a))
                        for b, dn, fs in os.walk(src, topdown=False):
                            if not os.listdir(b):
                                try:
                                    os.rmdir(b)
                                except OSError:
                                    pass
                        with MEDIA_LOCK:
                            con = _md()
                            try:
                                _m_forget(con, did, rel)
                                con.commit()
                            finally:
                                con.close()
                    job["results"].append({"name": name, "ok": not bad, "failed": bad})
                except Exception as e:
                    job["failed"].append("%s (%s)" % (name, str(e)[:60]))
                    job["results"].append({"name": name, "ok": False})
            job["status"] = "problem" if job["failed"] else "done"
        except Exception as e:
            job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))
    threading.Thread(target=run, daemon=True).start()
    return jsonify(ok=True)


def _m_hash_cached(con, did, rel, path):
    """The checksum of a file; the stored one is used only when the file has the same size and time as when it was stored."""
    row = con.execute("SELECT size, mtime, hash FROM files WHERE drive=? AND rel=?", (did, rel)).fetchone()
    try:
        st = os.stat(_mv_lp(path))
    except OSError:
        return ""
    if row and row["hash"] and row["size"] == st.st_size and abs((row["mtime"] or 0) - st.st_mtime) < 1:
        return row["hash"]
    h = _m_hash(path)
    if h and row:
        con.execute("UPDATE files SET hash=?, size=?, mtime=? WHERE drive=? AND rel=?", (h, st.st_size, st.st_mtime, did, rel))
        con.commit()
    return h


@app.route("/api/media/dups/bulk", methods=["POST"])
def media_dups_bulk():
    """Many groups at once. Each group names the copies that stay and the copies to remove (move to a review folder, or the Recycle Bin).
    A copy goes only when a copy that stays has exactly the same content."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    action = "delete" if d.get("action") == "delete" else "move"
    plan = [g for g in (d.get("plan") or []) if g.get("keep") and g.get("remove")]
    if not plan:
        return jsonify(error="Nothing is marked for removal."), 400
    job = {"kind": "dups", "status": "working", "done": 0, "total": sum(len(g["remove"]) for g in plan), "now": "", "failed": [], "removed": 0, "freed": 0, "action": action}
    MEDIA_JOB["job"] = job

    def run():
        try:
            for g in plan:
                with MEDIA_LOCK:
                    con = _md()
                    try:
                        keeper, kh = None, ""
                        for k in g["keep"]:
                            root, _dr = _m_root_of(con, str(k.get("drive")))
                            if not root:
                                continue
                            try:
                                kp = _m_join(root, _m_rel(k.get("rel")))
                            except ValueError:
                                continue
                            if os.path.isfile(_mv_lp(kp)):
                                kh = _m_hash_cached(con, str(k.get("drive")), _m_rel(k.get("rel")), kp)
                                if kh:
                                    keeper = k
                                    break
                    finally:
                        con.close()
                for f in g["remove"]:
                    did, rel = str(f.get("drive")), _m_rel(f.get("rel"))
                    job["now"] = os.path.basename(rel)
                    job["done"] += 1
                    if not keeper:
                        job["failed"].append("%s (the copy that stays is not connected)" % rel[-70:])
                        continue
                    try:
                        with MEDIA_LOCK:
                            con = _md()
                            try:
                                root, _dr = _m_root_of(con, did)
                                if not root:
                                    job["failed"].append("%s (drive not connected)" % rel[-70:])
                                    continue
                                p = _m_join(root, rel)
                                if not os.path.isfile(_mv_lp(p)):
                                    job["failed"].append("%s (not there any more)" % rel[-70:])
                                    continue
                                if (did, rel) == (str(keeper.get("drive")), _m_rel(keeper.get("rel"))) or _m_hash_cached(con, did, rel, p) != kh:
                                    job["failed"].append("%s (content differs, left alone)" % rel[-70:])
                                    continue
                                size = os.path.getsize(_mv_lp(p))
                                if action == "delete":
                                    to_recycle_bin(p)
                                else:
                                    dst = os.path.join(root, "_Duplicates_to_review", *rel.split("/"))
                                    os.makedirs(os.path.dirname(_mv_lp(dst)), exist_ok=True)
                                    shutil.move(_mv_lp(p), _mv_lp(dst))
                                con.execute("DELETE FROM files WHERE drive=? AND rel=?", (did, rel))
                                con.commit()
                                job["removed"] += 1
                                job["freed"] += size
                            finally:
                                con.close()
                    except Exception as e:
                        job["failed"].append("%s (%s)" % (rel[-60:], str(e)[:50]))
            job["status"] = "problem" if job["failed"] else "done"
        except Exception as e:
            job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))
    threading.Thread(target=run, daemon=True).start()
    return jsonify(ok=True)


# ---- projects: folder structure, offload with checksum, check out and check in
def _m_project(pid):
    import arc_core
    con = arc_core.db()
    try:
        p = arc_core.get_property(con, arc_pid(pid)) if arc_pid(pid) else None
        if not p:
            return None
        days = [d["day"] for d in arc_core.shoot_days(con, p)]
    finally:
        con.close()
    return {"id": pid, "ref": p["ref"], "title": p.get("address") or p["ref"], "days": days}


def _m_safe(s):
    return re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(s))).strip(" .")[:60] or "Project"


@app.route("/api/media/projects")
def media_projects():
    pr = arc_projects()
    with MEDIA_LOCK:
        con = _md()
        try:
            links = {r["project_id"]: dict(r) for r in con.execute("SELECT * FROM media_projects")}
            labels = {r["id"]: r["label"] for r in con.execute("SELECT id, label FROM drives")}
            offs = {}
            for r in con.execute("SELECT project_id, COUNT(*), COALESCE(SUM(bytes),0) FROM offloads WHERE status='done' GROUP BY project_id"):
                offs[r[0]] = [r[1], r[2]]
        finally:
            con.close()
    for p in pr:
        l = links.get(p["id"])
        p["media"] = {"drive": l["drive"], "label": labels.get(l["drive"], "?"), "rel": l["rel_root"]} if l else None
        p["offloads"] = offs.get(p["id"], [0, 0])
    return jsonify(projects=pr, work_dir=_m_work_dir())


@app.route("/api/media/project/structure", methods=["POST"])
def media_structure():
    d = jbody()
    pid, did = str(d.get("project") or ""), str(d.get("drive") or "")
    pr = _m_project(pid)
    if not pr:
        return jsonify(error="Choose a project."), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            dr = con.execute("SELECT * FROM drives WHERE id=?", (did,)).fetchone()
            root = _m_locate(dr) if dr else ""
            if not root:
                return jsonify(error="Choose a connected drive."), 400
            base = str(d.get("base") or "Projects").strip("/\\") or "Projects"
            rel = "/".join([_m_safe(base), _m_safe(pr["ref"] + " " + pr["title"])])
            cams = [_m_safe(c) for c in (d.get("cams") or ["A-Cam", "B-Cam", "Audio"]) if str(c).strip()]
            days = [x for x in (d.get("days") or pr["days"]) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(x))]
            made = []
            for sub in MEDIA_STD:
                os.makedirs(os.path.join(root, *rel.split("/"), sub), exist_ok=True)
                made.append(rel + "/" + sub)
            for i, day in enumerate(sorted(days), 1):
                for c in cams:
                    pth = os.path.join(root, *rel.split("/"), "01_Footage", "%s_Day%02d" % (day, i), c)
                    os.makedirs(pth, exist_ok=True)
                    made.append("%s/01_Footage/%s_Day%02d/%s" % (rel, day, i, c))
            con.execute("INSERT OR REPLACE INTO media_projects(project_id, drive, rel_root) VALUES(?,?,?)", (pid, did, rel))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True, rel=rel, made=len(made), days=len(days))


@app.route("/api/media/project/link", methods=["POST"])
def media_link():
    d = jbody()
    with MEDIA_LOCK:
        con = _md()
        try:
            if d.get("unlink"):
                con.execute("DELETE FROM media_projects WHERE project_id=?", (str(d.get("project")),))
            else:
                con.execute("INSERT OR REPLACE INTO media_projects(project_id, drive, rel_root) VALUES(?,?,?)", (str(d.get("project")), str(d.get("drive")), str(d.get("rel") or "").strip("/")))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)


def _m_proj_root(con, pid):
    l = con.execute("SELECT * FROM media_projects WHERE project_id=?", (pid,)).fetchone()
    if not l:
        return None, "This project has no media folder yet. Create the folders first."
    dr = con.execute("SELECT * FROM drives WHERE id=?", (l["drive"],)).fetchone()
    root = _m_locate(dr) if dr else ""
    if not root:
        return None, "The drive of this project is not connected."
    return os.path.join(root, *l["rel_root"].split("/")), ""


def _m_copy_verified(src, dst, job=None):
    """Copy one file, then compare the checksum of both. Returns (ok, message)."""
    os.makedirs(os.path.dirname(_mv_lp(dst)), exist_ok=True)
    tmp = _mv_lp(dst) + ".part"
    h = hashlib.blake2b(digest_size=20)
    with open(_mv_lp(src), "rb") as a, open(tmp, "wb") as b:
        while True:
            c = a.read(4 * 1048576)
            if not c:
                break
            h.update(c)
            b.write(c)
    os.replace(tmp, _mv_lp(dst))
    try:
        shutil.copystat(_mv_lp(src), _mv_lp(dst))
    except OSError:
        pass
    if _m_hash(dst) != h.hexdigest():
        return False, "checksum differs"
    return True, h.hexdigest()


def _m_files_of(folder):
    out = []
    for dp, dn, fs in os.walk(folder):
        dn[:] = [x for x in dn if x.lower() not in MEDIA_SKIP_DIRS]
        for f in fs:
            if f.lower() in MEDIA_SKIP_FILES or f.startswith("._") or f.endswith(".part"):
                continue
            out.append(os.path.join(dp, f))
    return out


@app.route("/api/media/offload", methods=["POST"])
def media_offload():
    """Copy a card (or any folder) to one or more places, check every file, and log it for the shoot day."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    src = str(d.get("source") or "").strip().strip('"')
    pid, day, card = str(d.get("project") or ""), str(d.get("day") or ""), _m_safe(d.get("card") or "Card")
    dests = [str(x).strip().strip('"') for x in (d.get("dests") or []) if str(x).strip()]
    if not os.path.isdir(src):
        return jsonify(error="The card or folder was not found."), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            if not dests and pid:
                root, why = _m_proj_root(con, pid)
                if not root:
                    return jsonify(error=why), 400
                dests = [os.path.join(root, "01_Footage", day or datetime.now().strftime("%Y-%m-%d"), card)]
        finally:
            con.close()
    if not dests:
        return jsonify(error="Choose where to copy to."), 400
    job = {"kind": "offload", "status": "working", "done": 0, "total": 0, "now": "", "failed": [], "results": []}
    MEDIA_JOB["job"] = job
    threading.Thread(target=_m_offload_run, args=(job, src, dests, pid, day, card), daemon=True).start()
    return jsonify(ok=True)


def _m_offload_run(job, src, dests, pid, day, card):
    try:
        files = _m_files_of(src)
        job["total"] = len(files) * len(dests)
        size = sum(os.path.getsize(_mv_lp(f)) for f in files)
        started = datetime.now().isoformat(timespec="seconds")
        res = []
        for dst in dests:
            free = shutil.disk_usage(dst if os.path.isdir(dst) else os.path.dirname(os.path.abspath(dst)) if os.path.isdir(os.path.dirname(os.path.abspath(dst))) else os.path.expanduser("~")).free
            ok_n, bad = 0, []
            if free < size:
                bad.append("not enough free space")
            else:
                for f in files:
                    rel = os.path.relpath(f, src)
                    job["now"] = os.path.basename(f)
                    try:
                        okc, msg = _m_copy_verified(f, os.path.join(dst, rel))
                    except OSError as e:
                        okc, msg = False, str(e)[:60]
                    if okc:
                        ok_n += 1
                    else:
                        bad.append("%s (%s)" % (rel, msg))
                    job["done"] += 1
            res.append({"dest": dst, "ok": ok_n, "failed": bad[:20], "verified": not bad and ok_n == len(files)})
        job["results"] = res
        st = "done" if all(r["verified"] for r in res) else "problem"
        with MEDIA_LOCK:
            con = _md()
            try:
                con.execute("INSERT INTO offloads(project_id,day,card,source,files,bytes,started,finished,status,dests) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (pid, day, card, src, len(files), size, started, datetime.now().isoformat(timespec="seconds"), st, json.dumps(res)))
                con.commit()
            finally:
                con.close()
        job.update(status="done" if st == "done" else "problem", files=len(files), bytes=size)
    except Exception as e:
        job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))


@app.route("/api/media/offloads", methods=["POST"])
def media_offloads():
    pid = str(jbody().get("project") or "")
    with MEDIA_LOCK:
        con = _md()
        try:
            rs = con.execute("SELECT * FROM offloads WHERE project_id=? ORDER BY id DESC", (pid,)).fetchall() if pid else con.execute("SELECT * FROM offloads ORDER BY id DESC LIMIT 200").fetchall()
        finally:
            con.close()
    out = []
    for r in rs:
        dests = json.loads(r["dests"] or "[]")
        nv = sum(1 for x in dests if x.get("verified"))
        out.append({"id": r["id"], "project": r["project_id"], "day": r["day"], "card": r["card"], "files": r["files"], "bytes": r["bytes"], "finished": r["finished"],
                    "status": r["status"], "copies": nv, "dests": [x["dest"] for x in dests], "can_wipe": nv >= 2})
    return jsonify(offloads=out)


def _m_work_dir():
    with MEDIA_LOCK:
        con = _md()
        try:
            r = con.execute("SELECT v FROM kv WHERE k='work_dir'").fetchone()
        finally:
            con.close()
    return r[0] if r else os.path.join(documents_dir(), "Production Studio", "Working")


@app.route("/api/media/workdir", methods=["POST"])
def media_workdir():
    v = str(jbody().get("path") or "").strip().strip('"')
    if not v:
        return jsonify(error="Type a folder."), 400
    try:
        os.makedirs(v, exist_ok=True)
    except OSError as e:
        return jsonify(error="That folder cannot be used: " + str(e)[:60]), 400
    with MEDIA_LOCK:
        con = _md()
        try:
            con.execute("INSERT OR REPLACE INTO kv(k,v) VALUES('work_dir',?)", (v,))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)


@app.route("/api/media/checkout", methods=["POST"])
def media_checkout():
    """Copy a project's footage from the drive to the fast local folder, every file checked."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    pid = str(d.get("project") or "")
    subs = [s for s in (d.get("folders") or ["01_Footage", "02_Audio"]) if s in MEDIA_STD]
    pr = _m_project(pid)
    with MEDIA_LOCK:
        con = _md()
        try:
            root, why = _m_proj_root(con, pid)
            l = con.execute("SELECT * FROM media_projects WHERE project_id=?", (pid,)).fetchone()
        finally:
            con.close()
    if not root or not pr:
        return jsonify(error=why or "Choose a project."), 400
    local = os.path.join(_m_work_dir(), _m_safe(pr["ref"] + " " + pr["title"]))
    job = {"kind": "checkout", "status": "working", "done": 0, "total": 0, "now": "", "failed": [], "local": local}
    MEDIA_JOB["job"] = job

    def run():
        try:
            todo = []
            for s in subs:
                for f in _m_files_of(os.path.join(root, s)):
                    todo.append((f, os.path.join(local, s, os.path.relpath(f, os.path.join(root, s)))))
            need = sum(os.path.getsize(_mv_lp(a)) for a, b in todo if not os.path.isfile(_mv_lp(b)))
            os.makedirs(local, exist_ok=True)
            if shutil.disk_usage(local).free < need:
                raise OSError("Not enough free space on this computer: %d MB needed." % (need // 1048576))
            job["total"] = len(todo)
            for a, b in todo:
                job["now"] = os.path.basename(a)
                if os.path.isfile(_mv_lp(b)) and os.path.getsize(_mv_lp(b)) == os.path.getsize(_mv_lp(a)):
                    job["done"] += 1
                    continue
                okc, msg = _m_copy_verified(a, b)
                if not okc:
                    job["failed"].append("%s (%s)" % (os.path.relpath(a, root), msg))
                job["done"] += 1
            with MEDIA_LOCK:
                con = _md()
                try:
                    con.execute("INSERT INTO checkouts(project_id, drive, rel, local, status, created) VALUES(?,?,?,?,?,?)",
                                (pid, l["drive"], l["rel_root"], local, "out" if not job["failed"] else "problem", datetime.now().isoformat(timespec="seconds")))
                    con.commit()
                finally:
                    con.close()
            job["status"] = "done" if not job["failed"] else "problem"
        except Exception as e:
            job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))
    threading.Thread(target=run, daemon=True).start()
    return jsonify(ok=True, local=local)


@app.route("/api/media/checkouts", methods=["POST"])
def media_checkouts():
    with MEDIA_LOCK:
        con = _md()
        try:
            rs = [dict(r) for r in con.execute("SELECT * FROM checkouts WHERE status IN ('out','problem') ORDER BY id DESC")]
        finally:
            con.close()
    return jsonify(checkouts=rs)


@app.route("/api/media/checkin", methods=["POST"])
def media_checkin():
    """Send new and changed files from the local folder back to the drive. Nothing on the drive is deleted. The local copy is
    only cleared when asked and when every file is on the drive with the same content."""
    if _mj() and _mj().get("status") == "working":
        return jsonify(error="Another job is running. Wait for it to finish."), 400
    d = jbody()
    cid = int(d.get("id") or 0)
    clear = bool(d.get("clear"))
    with MEDIA_LOCK:
        con = _md()
        try:
            c = con.execute("SELECT * FROM checkouts WHERE id=?", (cid,)).fetchone()
            root, why = _m_proj_root(con, c["project_id"]) if c else (None, "Check-out not found.")
        finally:
            con.close()
    if not root:
        return jsonify(error=why), 400
    job = {"kind": "checkin", "status": "working", "done": 0, "total": 0, "now": "", "failed": [], "sent": 0, "cleared": False}
    MEDIA_JOB["job"] = job

    def run():
        try:
            local = c["local"]
            files = _m_files_of(local)
            job["total"] = len(files)
            allok = True
            for f in files:
                rel = os.path.relpath(f, local)
                dst = os.path.join(root, rel)
                job["now"] = os.path.basename(f)
                same = os.path.isfile(_mv_lp(dst)) and os.path.getsize(_mv_lp(dst)) == os.path.getsize(_mv_lp(f)) and abs(os.path.getmtime(_mv_lp(dst)) - os.path.getmtime(_mv_lp(f))) < 2
                if not same:
                    if os.path.isfile(_mv_lp(dst)) and _m_hash(dst) == _m_hash(f):
                        same = True
                    else:
                        okc, msg = _m_copy_verified(f, dst)
                        if not okc:
                            job["failed"].append("%s (%s)" % (rel, msg))
                            allok = False
                        else:
                            job["sent"] += 1
                job["done"] += 1
            if clear and allok:
                for f in files:           # last check before anything local is removed: same content on the drive
                    dst = os.path.join(root, os.path.relpath(f, local))
                    if not os.path.isfile(_mv_lp(dst)) or _m_hash(dst) != _m_hash(f):
                        allok = False
                        job["failed"].append(os.path.relpath(f, local) + " (not safely on the drive, local copy kept)")
                        break
                if allok:
                    to_recycle_bin(local)
                    job["cleared"] = True
            with MEDIA_LOCK:
                con = _md()
                try:
                    con.execute("UPDATE checkouts SET status=?, back=? WHERE id=?", ("in" if (allok and clear) else "out", datetime.now().isoformat(timespec="seconds"), cid))
                    con.commit()
                finally:
                    con.close()
            job["status"] = "done" if not job["failed"] else "problem"
        except Exception as e:
            job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))
    threading.Thread(target=run, daemon=True).start()
    return jsonify(ok=True)


# ---- DaVinci Resolve (Studio): through the scripting interface Blackmagic provides
def _resolve_app():
    """Returns (resolve, error). Needs DaVinci Resolve Studio running on this computer."""
    paths = []
    if os.environ.get("RESOLVE_SCRIPT_API"):
        paths.append(os.path.join(os.environ["RESOLVE_SCRIPT_API"], "Modules"))
    if os.name == "nt":
        paths.append(os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "Blackmagic Design", "DaVinci Resolve", "Support", "Developer", "Scripting", "Modules"))
        lib = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
    elif sys.platform == "darwin":
        paths.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
        lib = "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
    else:
        paths.append("/opt/resolve/Developer/Scripting/Modules")
        lib = "/opt/resolve/libs/Fusion/fusionscript.so"
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", lib)
    for p in paths:
        if os.path.isdir(p) and p not in sys.path:
            sys.path.append(p)
    try:
        import DaVinciResolveScript as dvr
    except ImportError:
        return None, "DaVinci Resolve's scripting module was not found. Install DaVinci Resolve Studio on this computer."
    try:
        app_ = dvr.scriptapp("Resolve")
    except Exception as e:
        return None, "Could not reach DaVinci Resolve: " + str(e)[:80]
    if not app_:
        return None, "DaVinci Resolve is not running, or external scripting is off. In Resolve: Preferences > System > General > External scripting using: Local."
    return app_, ""


@app.route("/api/media/resolve/status")
def media_resolve_status():
    r, why = _resolve_app()
    if not r:
        return jsonify(ok=False, error=why)
    try:
        return jsonify(ok=True, product=r.GetProductName(), version=r.GetVersionString())
    except Exception as e:
        return jsonify(ok=False, error=str(e)[:100])


@app.route("/api/media/resolve/send", methods=["POST"])
def media_resolve_send():
    """Creates the project in Resolve (or opens it), bins like the folders, imports the footage, makes the stringout and edit timelines."""
    pid = str(jbody().get("project") or "")
    pr = _m_project(pid)
    with MEDIA_LOCK:
        con = _md()
        try:
            root, why = _m_proj_root(con, pid)
        finally:
            con.close()
    if not pr or not root:
        return jsonify(error=why or "Choose a project."), 400
    r, why = _resolve_app()
    if not r:
        return jsonify(error=why), 400
    try:
        name = _m_safe(pr["ref"] + " " + pr["title"])
        pm = r.GetProjectManager()
        proj = pm.LoadProject(name) or pm.CreateProject(name)
        if not proj:
            return jsonify(error="Resolve would not create the project. Close any open dialog in Resolve and try again."), 400
        mp = proj.GetMediaPool()
        top = mp.GetRootFolder()
        imported, bins = 0, []
        for sub in ("01_Footage", "02_Audio", "03_Stills", "04_Graphics", "05_Music"):
            base = os.path.join(root, sub)
            if not os.path.isdir(base):
                continue
            sb = mp.AddSubFolder(top, sub)
            mp.SetCurrentFolder(sb or top)
            kids = sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x))) if sub == "01_Footage" else []
            targets = [(k, os.path.join(base, k), False) for k in kids]
            loose = [os.path.join(base, x) for x in sorted(os.listdir(base)) if os.path.isfile(os.path.join(base, x)) and not x.startswith(".")]
            if loose or not targets:
                targets.insert(0, ("", base, True))
            for kname, kp, only_loose in targets:
                fl = loose if only_loose else _m_files_of(kp)
                if not fl:
                    continue
                if kname:
                    f2 = mp.AddSubFolder(sb, kname)
                    mp.SetCurrentFolder(f2 or sb)
                items = mp.ImportMedia(fl) or []
                imported += len(items)
                bins.append("%s/%s" % (sub, kname) if kname else sub)
                mp.SetCurrentFolder(sb or top)
        mp.SetCurrentFolder(top)
        tl = []
        for tn in ("%s STRINGOUT" % pr["ref"], "%s EDIT" % pr["ref"]):
            if mp.CreateEmptyTimeline(tn):
                tl.append(tn)
        exp = os.path.join(root, "06_Exports")
        os.makedirs(exp, exist_ok=True)
        proj.SetRenderSettings({"TargetDir": exp})
        return jsonify(ok=True, project=name, imported=imported, bins=bins, timelines=tl, exports=exp)
    except Exception as e:
        return jsonify(error="Resolve answered with an error: %s %s" % (type(e).__name__, str(e)[:120])), 400


@app.route("/api/media/resolve/render", methods=["POST"])
def media_resolve_render():
    """Queues a render with the output folder and file name set for the deliverable. Nothing to choose by hand in Resolve."""
    d = jbody()
    pid, name = str(d.get("project") or ""), _m_safe(d.get("name") or "")
    ver = _m_safe(d.get("version") or "V1")
    pr = _m_project(pid)
    with MEDIA_LOCK:
        con = _md()
        try:
            root, why = _m_proj_root(con, pid)
        finally:
            con.close()
    if not pr or not root or not name:
        return jsonify(error=why or "Choose a project and a deliverable."), 400
    r, why = _resolve_app()
    if not r:
        return jsonify(error=why), 400
    try:
        proj = r.GetProjectManager().GetCurrentProject()
        if not proj:
            return jsonify(error="No project is open in Resolve."), 400
        exp = os.path.join(root, "06_Exports")
        os.makedirs(exp, exist_ok=True)
        custom = "%s_%s_%s" % (_m_safe(pr["ref"]), name, ver)
        ok = proj.SetRenderSettings({"TargetDir": exp, "CustomName": custom})
        if d.get("preset"):
            proj.LoadRenderPreset(str(d["preset"]))
            proj.SetRenderSettings({"TargetDir": exp, "CustomName": custom})
        job = proj.AddRenderJob()
        if not job:
            return jsonify(error="Resolve did not queue the render. Check that a timeline is open and has clips."), 400
        if d.get("start"):
            proj.StartRendering(job)
        return jsonify(ok=True, file=custom, folder=exp, started=bool(d.get("start")), settings_ok=bool(ok))
    except Exception as e:
        return jsonify(error="Resolve answered with an error: %s %s" % (type(e).__name__, str(e)[:120])), 400


@app.route("/api/media/exports", methods=["POST"])
def media_exports():
    """Files in the project's 06_Exports folder, matched to the deliverables of the project."""
    import arc_core
    pid = str(jbody().get("project") or "")
    with MEDIA_LOCK:
        con = _md()
        try:
            root, why = _m_proj_root(con, pid)
        finally:
            con.close()
    if not root:
        return jsonify(error=why), 400
    c = arc_core.db()
    try:
        dl = arc_core.deliverables(c, arc_pid(pid))
    finally:
        c.close()
    out = []
    exp = os.path.join(root, "06_Exports")
    for f in (sorted(os.listdir(exp)) if os.path.isdir(exp) else []):
        p = os.path.join(exp, f)
        if not os.path.isfile(p) or f.startswith("."):
            continue
        low = f.lower()
        match = next((x for x in dl if _m_safe(x["name"]).lower() in low), None)
        out.append({"file": f, "size": os.path.getsize(p), "mtime": datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="minutes"), "deliverable": match["id"] if match else None,
                    "linked": bool(match and f in (match.get("note") or ""))})
    return jsonify(files=out, deliverables=[{"id": x["id"], "name": x["name"], "version": x.get("version") or ""} for x in dl], folder=exp)


@app.route("/api/media/exports/link", methods=["POST"])
def media_exports_link():
    """Writes the file name into the deliverable's note, so the project shows which file is which deliverable."""
    import arc_core
    d = jbody()
    pid, fn, did = str(d.get("project") or ""), str(d.get("file") or ""), int(d.get("deliverable") or 0)
    c = arc_core.db()
    try:
        x = next((q for q in arc_core.deliverables(c, arc_pid(pid)) if q["id"] == did), None)
    finally:
        c.close()
    if not x or not fn:
        return jsonify(error="Choose a deliverable."), 400
    note = (x.get("note") or "")
    if fn not in note:
        note = (note + "\n" if note else "") + "File: " + fn
    try:
        arc_core.save_deliverable(arc_pid(pid), {"id": did, "name": x["name"], "version": x.get("version"), "rounds_used": x.get("rounds_used"), "rounds_incl": x.get("rounds_incl"),
                                                 "due": x.get("due"), "delivered": x.get("delivered"), "approved": x.get("approved"), "note": note[:500]})
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


# ---------------------------------------------------------------- V3.3.0: move everything to another computer
# One package (a zip) holds the data of the program (clients, numbering, price list, documents made, settings), the archive
# with its database and, if wanted, the files. On the other computer (Windows or Mac) the package is read, the folders are
# chosen again, and every stored path is rewritten to the new places. Nothing on the old computer is changed or deleted.
MOVE = {"job": None, "info": None}
MOVE_DIRS = ("data", "pricelist", "documents", "invoices_pdf", "languages", "fonts")
MOVE_ILLEGAL = '<>:"|?*'


def _mv_win(p):
    return bool(re.match(r"^[A-Za-z]:[\\/]", p)) or p.startswith("\\\\")


def _mv_lp(p):
    """Windows: allow paths longer than 260 characters."""
    p = os.path.abspath(p)
    if os.name == "nt" and len(p) > 240 and not p.startswith("\\\\?\\"):
        return "\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p
    return p


def _mv_roots():
    import arc_core
    lib = arc_core.library()
    out = {"home": APP_DIR, "archive": ARCHIVE, "inbox": INBOX, "exports": EXPORTS}
    if os.path.abspath(lib) != os.path.abspath(ARCHIVE):
        out["library"] = lib
    return out


def _mv_pairs(pairs):
    """[(old, new)] normalised with forward slashes, longest old first."""
    ps = [(str(a).replace("\\", "/").rstrip("/"), str(b)) for a, b in pairs if a and b]
    return sorted(ps, key=lambda x: -len(x[0]))


def _mv_map(v, pairs):
    """v is a stored text. If it starts with an old folder, give it back under the new one (and the new system's separators)."""
    if not isinstance(v, str) or len(v) < 2:
        return v
    nv = v.replace("\\", "/")
    low = nv.lower()
    for old, new in pairs:
        ol = old.lower()
        if low == ol or low.startswith(ol + "/"):
            res = new.rstrip("/\\") + nv[len(old):]
            return res.replace("/", "\\") if _mv_win(new) else res.replace("\\", "/")
    return v


def _mv_walk(o, pairs, hits=None):
    if isinstance(o, str):
        n = _mv_map(o, pairs)
        if hits is not None and n != o:
            hits[0] += 1
        return n
    if isinstance(o, list):
        return [_mv_walk(x, pairs, hits) for x in o]
    if isinstance(o, dict):
        return {k: _mv_walk(x, pairs, hits) for k, x in o.items()}
    return o


def _mv_pathlike(v):
    return isinstance(v, str) and len(v) > 3 and (re.match(r"^[A-Za-z]:[\\/]", v) or v.startswith(("/", "\\\\")) and v.count("/") + v.count("\\") >= 2)


def _mv_base(p):
    """The part of a path that changes from one computer to the next: a drive letter, /Volumes/Name, /Users/name."""
    q = p.replace("\\", "/")
    m = re.match(r"^([A-Za-z]:)/", q)
    if m:
        return m.group(1).upper()
    if q.startswith("//"):
        return "//" + "/".join(q[2:].split("/")[:2])
    parts = q.split("/")
    if len(parts) > 2 and parts[1] in ("Volumes", "Users", "home", "mnt", "media"):
        return "/" + "/".join(parts[1:3])
    return "/" + parts[1] if len(parts) > 1 else q


def _mv_json_files(root):
    for dp, dn, fs in os.walk(root):
        for f in fs:
            if f.endswith(".json"):
                yield os.path.join(dp, f)


def _mv_strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for x in o:
            yield from _mv_strings(x)
    elif isinstance(o, dict):
        for x in o.values():
            yield from _mv_strings(x)


def _mv_db_cols(con):
    out = []
    for name, sql in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
        if "VIRTUAL" in (sql or "").upper():
            continue
        for c in con.execute('PRAGMA table_info("%s")' % name.replace('"', '""')).fetchall():
            if str(c[2]).upper() in ("", "TEXT") or "CHAR" in str(c[2]).upper():
                out.append((name, c[1]))
    return out


_MV_WHERE = "typeof(\"{c}\")='text' AND length(\"{c}\")>3 AND (substr(\"{c}\",2,2) IN (':\\',':/') OR substr(\"{c}\",1,1) IN ('/','\\'))"


def _mv_db_paths(dbfile):
    """Every stored text in the database that looks like a full path."""
    import sqlite3
    found = []
    con = sqlite3.connect(dbfile)
    try:
        for t, c in _mv_db_cols(con):
            try:
                for (v,) in con.execute('SELECT "%s" FROM "%s" WHERE %s' % (c, t, _MV_WHERE.format(c=c))):
                    if _mv_pathlike(v):
                        found.append(v)
            except Exception:
                continue
    finally:
        con.close()
    return found


def _mv_db_remap(dbfile, pairs):
    import sqlite3
    n = 0
    con = sqlite3.connect(dbfile)
    try:
        for t, c in _mv_db_cols(con):
            try:
                rows = con.execute('SELECT rowid, "%s" FROM "%s" WHERE %s' % (c, t, _MV_WHERE.format(c=c))).fetchall()
            except Exception:
                continue
            for rid, v in rows:
                nv = _mv_map(v, pairs)
                if nv != v:
                    con.execute('UPDATE "%s" SET "%s"=? WHERE rowid=?' % (t, c), (nv, rid))
                    n += 1
        con.commit()
    finally:
        con.close()
    return n


def _mv_size(path):
    tot = 0
    for dp, dn, fs in os.walk(path):
        dn[:] = [d for d in dn if d not in ("_trash", "update", "__pycache__", "_before_move")]
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return tot


@app.route("/api/move/estimate")
def move_estimate():
    r = _mv_roots()
    home = sum(_mv_size(os.path.join(APP_DIR, d)) for d in MOVE_DIRS)
    return jsonify(home=home, archive=_mv_size(r["archive"]) if os.path.isdir(r["archive"]) else 0,
                   inbox=_mv_size(r["inbox"]) if os.path.isdir(r["inbox"]) else 0, exports=EXPORTS, system=sys.platform)


@app.route("/api/move/export", methods=["POST"])
def move_export():
    if MOVE["job"] and MOVE["job"].get("status") in ("working",):
        return jsonify(error="Another move is running."), 400
    d = jbody()
    out_dir = str(d.get("folder") or "").strip().strip('"') or EXPORTS
    files = bool(d.get("files", True))
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as e:
        return jsonify(error="That folder cannot be used: " + str(e)[:80]), 400
    name = "ProductionStudio-move-%s.zip" % datetime.now().strftime("%Y-%m-%d_%H%M%S")
    job = {"kind": "export", "status": "working", "done": 0, "total": 0, "now": "", "path": os.path.join(out_dir, name), "failed": [], "files": files}
    MOVE["job"] = job
    threading.Thread(target=_mv_export_run, args=(job,), daemon=True).start()
    return jsonify(ok=True)


def _mv_export_run(job):
    import sqlite3, tempfile, zipfile
    import arc_core
    try:
        roots = _mv_roots()
        todo = []              # (source file, name inside the zip)

        def add_tree(src, prefix, skip=()):
            if not os.path.isdir(src):
                return
            for dp, dn, fs in os.walk(src):
                dn[:] = [x for x in dn if x not in ("_trash", "update", "__pycache__", "_before_move") and x not in skip]
                for f in fs:
                    if f.endswith((".tmp", ".lock")) or f.startswith("archive.db"):
                        continue
                    sp = os.path.join(dp, f)
                    todo.append((sp, prefix + "/" + os.path.relpath(sp, src).replace("\\", "/")))
        for dname in MOVE_DIRS:
            add_tree(os.path.join(APP_DIR, dname), "home/" + dname)
        if os.path.isfile(os.path.join(APP_DIR, "logo.png")):
            todo.append((os.path.join(APP_DIR, "logo.png"), "home/logo.png"))
        tmp = tempfile.mkdtemp(prefix="psmove_")
        dbs = []
        for key in ("archive", "library"):
            if key not in roots:
                continue
            dbf = os.path.join(roots[key], "_archive", "archive.db")
            if os.path.isfile(dbf):          # a consistent copy, even while the program has the database open
                dst = os.path.join(tmp, key + ".db")
                a = sqlite3.connect(dbf)
                b = sqlite3.connect(dst)
                a.backup(b)
                a.close()
                b.close()
                dbs.append(dst)
                todo.append((dst, key + "/_archive/archive.db"))
            if job["files"]:
                add_tree(roots[key], key, skip=())
        if job["files"] and os.path.isdir(roots["inbox"]):
            add_tree(roots["inbox"], "inbox")
        # which full paths outside these folders are stored (footage drives and so on)?
        known = [v for v in roots.values()]
        ext = {}
        strings = []
        for jf in _mv_json_files(os.path.join(APP_DIR, "data")):
            try:
                with open(jf, encoding="utf-8") as f:
                    strings += [s for s in _mv_strings(json.load(f)) if _mv_pathlike(s)]
            except Exception:
                pass
        for dbf in dbs:
            strings += _mv_db_paths(dbf)
        kn = [k.replace("\\", "/").lower().rstrip("/") for k in known]
        for s in strings:
            q = s.replace("\\", "/").lower()
            if any(q == k or q.startswith(k + "/") for k in kn):
                continue
            b = _mv_base(s)
            e = ext.setdefault(b, {"base": b, "count": 0, "example": s})
            e["count"] += 1
        manifest = {"format": 1, "program": "Production Studio", "version": VERSION, "system": sys.platform, "created": datetime.now().isoformat(timespec="seconds"),
                    "roots": roots, "files_included": job["files"], "external": sorted(ext.values(), key=lambda x: -x["count"])[:30],
                    "has_library": "library" in roots}
        job["total"] = len(todo)
        with zipfile.ZipFile(job["path"] + ".part", "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            for sp, nm in todo:
                job["now"] = os.path.basename(sp)
                try:
                    z.write(sp, nm)
                except OSError as e:
                    job["failed"].append("%s (%s)" % (sp, str(e)[:60]))
                job["done"] += 1
        os.replace(job["path"] + ".part", job["path"])
        for dbf in dbs:
            try:
                os.remove(dbf)
            except OSError:
                pass
        job.update(status="done", size=os.path.getsize(job["path"]), external=manifest["external"])
    except Exception as e:
        job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:160]))


@app.route("/api/move/status")
def move_status():
    j = MOVE["job"]
    return jsonify(j or {"status": "none"})


@app.route("/api/move/pick", methods=["POST"])
def move_pick():
    w = WINDOW.get("w")
    if not w:
        return jsonify(error="No file window here. Type or paste the path."), 400
    try:
        import webview
        r = w.create_file_dialog(webview.OPEN_DIALOG, file_types=("Move package (*.zip)",))
    except Exception as e:
        return jsonify(error="The file window could not open: " + repr(e)[:80]), 400
    return jsonify(path=(r[0] if r else ""))


@app.route("/api/move/inspect", methods=["POST"])
def move_inspect():
    import zipfile
    p = str(jbody().get("path", "")).strip().strip('"')
    if not p or not os.path.isfile(p):
        return jsonify(error="That file was not found."), 400
    try:
        with zipfile.ZipFile(p) as z:
            man = json.loads(z.read("manifest.json").decode("utf-8"))
            total = sum(i.file_size for i in z.infolist())
            n = len(z.infolist())
    except (KeyError, zipfile.BadZipFile, ValueError):
        return jsonify(error="This is not a Production Studio move package."), 400
    if man.get("program") != "Production Studio":
        return jsonify(error="This is not a Production Studio move package."), 400
    here = {"archive": DEFAULT_ARCHIVE, "inbox": DEFAULT_INBOX, "exports": DEFAULT_EXPORTS}
    cur = {"archive": ARCHIVE, "inbox": INBOX, "exports": EXPORTS}
    newer = False
    try:
        newer = tuple(int(x) for x in str(man.get("version", "0")).split(".")[:3]) > tuple(int(x) for x in VERSION.split(".")[:3])
    except ValueError:
        pass
    has_data = bool(load("clients.json", [])) or bool(load("docs.json", [])) or os.path.isfile(os.path.join(ARCHIVE, "_archive", "archive.db"))
    return jsonify(ok=True, manifest=man, files=n, bytes=total, here=cur, defaults=here, system=sys.platform, newer=newer, has_data=has_data)


@app.route("/api/move/import", methods=["POST"])
def move_import():
    if MOVE["job"] and MOVE["job"].get("status") == "working":
        return jsonify(error="Another move is running."), 400
    d = jbody()
    p = str(d.get("path", "")).strip().strip('"')
    if not os.path.isfile(p):
        return jsonify(error="That file was not found."), 400
    tg = d.get("targets") or {}
    for k in ("archive", "inbox", "exports"):
        v = str(tg.get(k) or "").strip().strip('"')
        if not v:
            return jsonify(error="Choose the %s folder." % k), 400
        tg[k] = v
    job = {"kind": "import", "status": "working", "done": 0, "total": 0, "now": "", "failed": [], "remapped": 0}
    MOVE["job"] = job
    threading.Thread(target=_mv_import_run, args=(job, p, tg, d.get("media") or []), daemon=True).start()
    return jsonify(ok=True)


def _mv_import_run(job, pkg, tg, media):
    import shutil, zipfile
    try:
        with zipfile.ZipFile(pkg) as z:
            man = json.loads(z.read("manifest.json").decode("utf-8"))
            names = [i for i in z.infolist() if i.filename != "manifest.json" and not i.is_dir()]
            job["total"] = len(names)
            need = sum(i.file_size for i in names)
            for k in ("archive", "inbox"):
                os.makedirs(tg[k], exist_ok=True)
            free = shutil.disk_usage(tg["archive"]).free
            if need > free:
                raise OSError("Not enough free space in %s: %d MB needed, %d MB free." % (tg["archive"], need // 1048576, free // 1048576))
            old = man.get("roots") or {}
            # what is on this computer now is kept aside, never overwritten
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            aside = os.path.join(APP_DIR, "_before_move", stamp)
            for dname in MOVE_DIRS:
                src = os.path.join(APP_DIR, dname)
                if os.path.isdir(src) and os.listdir(src):
                    os.makedirs(aside, exist_ok=True)
                    shutil.move(src, os.path.join(aside, dname))
                os.makedirs(src, exist_ok=True)
            for k in ("archive", "inbox"):
                for dbp in (os.path.join(tg[k], "_archive", "archive.db"),):
                    if os.path.isfile(dbp):
                        os.makedirs(aside, exist_ok=True)
                        shutil.copy2(dbp, os.path.join(aside, k + "_archive.db"))
            dest = {"home": APP_DIR, "archive": tg["archive"], "library": tg["archive"] if not man.get("has_library") else tg.get("library") or tg["archive"], "inbox": tg["inbox"]}
            win = os.name == "nt"
            for i in names:
                parts = i.filename.split("/")
                base = dest.get(parts[0])
                if base is None:
                    continue
                rel = parts[1:]
                if win:
                    rel = [("".join("_" if c in MOVE_ILLEGAL else c for c in x)).rstrip(" .") or "_" for x in rel]
                tp = os.path.join(base, *rel)
                if os.path.commonpath([os.path.abspath(base), os.path.abspath(tp)]) != os.path.abspath(base):
                    job["failed"].append(i.filename + " (outside the folder)")
                    continue
                job["now"] = parts[-1]
                try:
                    os.makedirs(os.path.dirname(_mv_lp(tp)), exist_ok=True)
                    with z.open(i) as s, open(_mv_lp(tp), "wb") as o:
                        shutil.copyfileobj(s, o, 1 << 20)
                    if os.path.getsize(_mv_lp(tp)) != i.file_size:
                        raise OSError("size differs")
                except OSError as e:
                    job["failed"].append("%s (%s)" % ("/".join(parts[1:]), str(e)[:50]))
                job["done"] += 1
        # every stored path now points to this computer
        pairs = [(old.get("archive"), tg["archive"]), (old.get("library"), tg["archive"]), (old.get("inbox"), tg["inbox"]), (old.get("exports"), tg["exports"]), (old.get("home"), APP_DIR)]
        pairs += [(m.get("from"), m.get("to")) for m in media if str(m.get("from") or "").strip() and str(m.get("to") or "").strip()]
        pairs = _mv_pairs(pairs)
        hits = [0]
        for jf in _mv_json_files(os.path.join(APP_DIR, "data")):
            try:
                with open(jf, encoding="utf-8") as f:
                    obj = json.load(f)
                new = _mv_walk(obj, pairs, hits)
                if new != obj:
                    with open(jf, "w", encoding="utf-8") as f:
                        json.dump(new, f, ensure_ascii=False, indent=2)
            except Exception:
                job["failed"].append(os.path.basename(jf) + " (settings file could not be read)")
        dbf = os.path.join(tg["archive"], "_archive", "archive.db")
        if os.path.isfile(dbf):
            hits[0] += _mv_db_remap(dbf, pairs)
        # where the program looks on the next start
        st = load("storage.json", {})
        for key, val, dflt in (("archive_dir", tg["archive"], DEFAULT_ARCHIVE), ("inbox_dir", tg["inbox"], DEFAULT_INBOX), ("exports_dir", tg["exports"], DEFAULT_EXPORTS)):
            st[key] = "" if os.path.abspath(val) == os.path.abspath(dflt) else val
        save("storage.json", st)
        try:
            import arc_core
            with open(arc_core.settings_path(), encoding="utf-8") as f:
                a = json.load(f)
            a.update(library=tg["archive"], inbox=tg["inbox"], export_dir=tg["exports"])
            with open(arc_core.settings_path(), "w", encoding="utf-8") as f:
                json.dump(a, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        os.makedirs(tg["exports"], exist_ok=True)
        job.update(status="done", remapped=hits[0], aside=aside if os.path.isdir(aside) else "")
    except Exception as e:
        job.update(status="error", error="%s %s" % (type(e).__name__, str(e)[:200]))


@app.route("/api/import/pick", methods=["POST"])
def import_pick():
    w = WINDOW.get("w")
    if not w:
        return jsonify(error="No folder window here. Type or paste the folder path."), 400
    try:
        import webview
        r = w.create_file_dialog(webview.FOLDER_DIALOG)
    except Exception as e:
        return jsonify(error="The folder window could not open: " + repr(e)[:80]), 400
    return jsonify(path=(r[0] if r else ""))


@app.route("/api/import/scan", methods=["POST"])
def import_scan():
    root = str((jbody()).get("path", "")).strip().strip('"')
    if not root or not os.path.isdir(root):
        return jsonify(error="That folder was not found."), 400
    job = {"status": "scanning", "root": root, "total": 0, "done": 0, "now": "", "projects": []}
    IMP["job"] = job
    threading.Thread(target=_imp_scan, args=(job, root), daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/import/status")
def import_status():
    job = IMP["job"]
    if not job:
        return jsonify(status="none")
    return jsonify(job)


def _inside(root, rel):
    p = os.path.realpath(os.path.join(root, rel))
    r = os.path.realpath(root)
    return p if (p == r or p.startswith(r + os.sep)) and os.path.isfile(p) else None


@app.route("/api/import/run", methods=["POST"])
def import_run():
    d = jbody()
    job = IMP["job"]
    if not job or job.get("status") != "done":
        return jsonify(error="Scan a folder first."), 400
    root = job["root"]
    res = {"projects": 0, "projects_existing": 0, "clients": 0, "invoices": 0, "attached": 0, "duplicates": [], "failed": []}
    s = get_settings()
    with lock:
        for pj in d.get("projects", []):
            if not pj.get("include", True):
                continue
            title, client = str(pj.get("title", "")).strip(), str(pj.get("client", "")).strip()
            status = pj.get("status") if pj.get("status") in records.STATUSES else "Done"
            try:
                existing = next((x for x in records.list_projects() if records.norm(x["title"]) == records.norm(title)), None)
                if existing:
                    res["projects_existing"] += 1
                    proj = existing
                else:
                    proj = records.save_project({"title": title, "client": client, "status": status, "notes": "Imported from " + job["root"]})
                    res["projects"] += 1
            except records.RecordError as e:
                res["failed"].append("%s: %s" % (title, e))
                continue
            clients = load("clients.json", [])
            if client and not any(records.norm(c.get("name", "")) == records.norm(client) for c in clients):
                tax = next((f.get("party_tax") for f in pj.get("files", []) if f.get("action") == "income" and f.get("party_tax")), "")
                cc = re.match(r"[A-Z]{2}", tax or "")
                clients.append({"id": uuid.uuid4().hex[:10], "name": client, "uid": "", "vat": tax or "", "street": "", "number": "", "pcode": "", "city": "",
                                "country": cc.group(0) if cc else (s.get("reg_country") or ""), "lang": s.get("ui_lang", "en"), "imported": True})
                clients.sort(key=lambda x: x["name"].lower())
                save("clients.json", clients)
                res["clients"] += 1
            for f in pj.get("files", []):
                act = f.get("action")
                if act not in ("income", "expense", "attach"):
                    continue
                path = _inside(root, str(f.get("rel", "")))
                if not path:
                    res["failed"].append("%s: file not found" % f.get("rel"))
                    continue
                with open(path, "rb") as fh:
                    data = fh.read()
                try:
                    if act == "attach":
                        h = records.sha256(data)
                        same = False
                        for pf in records.list_files(proj["id"]):
                            try:
                                with open(records.archive_path(pf["file"]), "rb") as ex:
                                    same = records.sha256(ex.read()) == h
                            except OSError:
                                same = False
                            if same:
                                break
                        if same:
                            res["duplicates"].append("%s: already attached to this project" % f.get("rel"))
                            continue
                        records.add_project_file(proj["id"], data, os.path.basename(path), "Imported")
                        res["attached"] += 1
                    else:
                        rec = {k: f.get(k, "") for k in ("date", "number", "amount", "currency", "vat", "party_tax", "category")}
                        rec.update(direction=act, party=str(f.get("party", "")).strip() or (client if act == "income" else ""), project_id=proj["id"])
                        records.add_record(rec, data, os.path.basename(path), source="import")
                        res["invoices"] += 1
                except records.RecordError as e:
                    (res["duplicates"] if getattr(e, "duplicate", None) else res["failed"]).append("%s: %s" % (f.get("rel"), e))
    return jsonify(res)


@app.route("/api/records", methods=["POST"])
def record_add_api():
    d = jbody()
    with lock:
        try:
            return jsonify(records.add_record(d, _b64(d), d.get("filename", ""), force=bool(d.get("force"))))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/record/<rid>")
def record_get_api(rid):
    r = records.get_record(rid)
    return jsonify(r) if r else (jsonify(error="Invoice not found."), 404)


@app.route("/api/record/<rid>", methods=["POST"])
def record_update_api(rid):
    d = jbody()
    with lock:
        try:
            return jsonify(records.update_record(rid, d, _b64(d), d.get("filename", "")))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/record/<rid>", methods=["DELETE"])
def record_delete_api(rid):
    with lock:
        try:
            records.delete_record(rid)
        except records.RecordError as e:
            return _fail(e)
    return jsonify(ok=True)


def _archive_target(d):
    """The file on disk behind an Archive line (invoice, document, tax receipt, uploaded file, payment proof)."""
    rel = ""
    if d.get("kind") == "document":
        h = next((x for x in load("docs.json", []) if x["number"] == d.get("id")), None)
        target = os.path.join(DOCS, os.path.basename(h["file"])) if h and h.get("file") else ""
    else:
        if d.get("kind") == "tax":
            f = {"file": (load("taxes.json", {}).get(d.get("id", ""), {}) or {}).get("receipt", "")}
        elif d.get("kind") == "file":
            f = next((x for x in records.list_files() if x["id"] == d.get("id")), None)
        elif d.get("kind") == "payment":
            r0 = records.get_record(d.get("id", ""))
            f = {"file": (r0 or {}).get("payment_file", "")}
        else:
            f = records.get_record(d.get("id", ""))
        rel = f["file"] if f else ""
        target = records.archive_path(rel) if rel else ""
        if target and not os.path.abspath(target).startswith(os.path.abspath(records._cfg["archive"])):
            target = ""
    return target


@app.route("/api/archive/open", methods=["POST"])
def archive_open_api():
    d = jbody()
    target = _archive_target(d)
    if d.get("folder") and target:
        target = os.path.dirname(target)
    if not target or not os.path.exists(target):
        return jsonify(error="File not found."), 404
    return _open_path(target)


@app.route("/api/archive/pages")
def archive_pages_api():
    t = _archive_target(request.args)
    return jsonify(pages=page_count(t) if t and os.path.exists(t) else 0)


@app.route("/api/archive/pagetest")
def archive_pagetest_api():
    try:
        t = _archive_target(request.args)
        if not t or not os.path.exists(t):
            return jsonify(ok=False, error="File not found.")
        png, _ = render_page(t, int(request.args.get("page", 0) or 0), 600)
        return jsonify(ok=True, bytes=len(png))
    except Exception as e:
        return jsonify(ok=False, error=(type(e).__name__ + ": " + str(e))[:300])


@app.route("/preview/archive")
def preview_archive():
    t = _archive_target(request.args)
    if not t or not os.path.exists(t):
        return "", 404
    page = int(request.args.get("page", 0) or 0)
    last = None
    for _i in range(3):
        try:
            png, _ = render_page(t, page, 2200 if request.args.get("hd") else 1300)
            r = Response(png, mimetype="image/png"); r.headers["Cache-Control"] = "max-age=300"
            return r
        except Exception as e:
            last = e; time.sleep(0.3)
    print("archive preview failed:", os.path.basename(t), page, repr(last), flush=True)
    return "", 404


@app.route("/api/search")
def search_api():
    a = request.args
    return jsonify(records.search(q=a.get("q", ""), typ=a.get("type", ""), party=a.get("party", ""), project=a.get("project", ""),
                                  category=a.get("category", ""), date_from=a.get("from", ""), date_to=a.get("to", ""),
                                  everyday=a.get("everyday") == "1", no_receipt=a.get("no_receipt") == "1", sent=a.get("sent", ""),
                                  currency=a.get("currency", ""), check=a.get("check", ""), sort=a.get("sort", "date"),
                                  desc=a.get("desc", "1") != "0"))


@app.route("/api/check-counts")
def check_counts_api():
    return jsonify(records.check_counts())


def _write_export(data, name):
    os.makedirs(EXPORTS, exist_ok=True)
    path = os.path.join(EXPORTS, name)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


@app.route("/api/records/excel", methods=["POST"])
def records_excel_api():
    d = jbody()
    f = d.get("filters") or {}
    try:
        data, name = records.list_excel(ids=d.get("ids") or None, q=f.get("q", ""), typ=f.get("type", ""), party=f.get("party", ""),
                                        project=f.get("project", ""), category=f.get("category", ""), date_from=f.get("from", ""), date_to=f.get("to", ""),
                                        everyday=bool(f.get("everyday")), no_receipt=bool(f.get("no_receipt")), currency=f.get("currency", ""),
                                        check=f.get("check", ""), sent=f.get("sent", ""))
        return jsonify(file=name, path=_write_export(data, name), folder=EXPORTS)
    except records.RecordError as e:
        return _fail(e)


@app.route("/api/accountant/zip", methods=["POST"])
def accountant_zip_api():
    """The ticked invoices as a zip for the accountant. With the accountant's list read (token) the list is the answer."""
    import records as acclist
    d = jbody()
    s = get_settings()
    tok = d.get("token") or ""
    reply = None
    if tok:
        def reply(sent, names):
            rq = acclist.REQ.get(tok) or {}
            asked = {it.get("doc_id") for it in rq.get("items", []) if it.get("doc_id")}
            by = {x["id"]: x for x in acclist._docs()}
            extra = [by[i] for i in sent if i not in asked and i in by]
            return acclist.request_reply(tok, sent, names, extra, lang=s.get("ui_lang", "en"), date_format=s.get("date_format", "DD/MM/YYYY"),
                                         company=s.get("company_legal", ""))
    with lock:
        try:
            r = records.accountant_zip(d.get("ids", []), reply, d.get("label", ""))
        except (records.RecordError, ValueError) as e:
            return _fail(e)
    return jsonify(r)


@app.route("/api/accountant/list", methods=["POST"])
def accountant_list_api():
    """Reads the accountant's list (an Excel, CSV or pasted lines) and looks for each invoice in the archive."""
    import records as acclist
    d = jbody()
    try:
        data = base64.b64decode(str(d.get("file_b64") or "").split(",")[-1]) if d.get("file_b64") else b""
        r = acclist.check_request(d.get("filename", ""), data, d.get("text", ""), d.get("cols") or None, d.get("sheets") or None)
        return jsonify(r)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error="That list could not be read: " + repr(e)[:120]), 400


@app.route("/api/party/all")
def party_all_api():
    a = request.args
    return jsonify(records.party_all(a.get("name", ""), a.get("tax", ""), a.get("kind", "")))


@app.route("/api/party/zip", methods=["POST"])
def party_zip_api():
    d = jbody()
    try:
        return jsonify(records.party_zip(d.get("name", ""), d.get("tax", ""), d.get("kind", "")))
    except records.RecordError as e:
        return _fail(e)


# ---------- Invoice Archive extras (V2.4.0): categories, batch edit, check, suppliers, import of other programs' data
@app.route("/api/categories", methods=["GET", "POST"])
def categories_api():
    if request.method == "GET":
        return jsonify(records.category_counts())
    d = jbody()
    with lock:
        try:
            n = records.category_edit(d.get("action"), d.get("name", ""), d.get("new", ""))
        except records.RecordError as e:
            return _fail(e)
    return jsonify(ok=True, changed=n)


@app.route("/api/records/batch", methods=["POST"])
def records_batch_api():
    d = jbody()
    with lock:
        try:
            return jsonify(changed=records.batch_update(d.get("ids", []), d.get("fields", {})))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/archive/check")
def archive_check_api():
    return jsonify(records.check_archive())


@app.route("/api/parties")
def parties_api():
    """Everyone met so far: clients (with details), suppliers (with details), and names that only appear on invoices."""
    recs = records.list_records()
    cnt = {}
    for r in recs:
        k = ("client" if r["direction"] == "income" else "supplier", r["party"])
        c = cnt.setdefault(k, {"docs": 0, "last": ""})
        c["docs"] += 1
        c["last"] = max(c["last"], r["date"])
    last = records.last_categories()
    out, seen = [], set()
    for c in load("clients.json", []):
        k = ("client", c["name"]); seen.add(k)
        out.append({"kind": "client", "name": c["name"], "tax": c.get("vat") or c.get("uid", ""), "address": " ".join(x for x in (c.get("street", ""), c.get("number", ""), c.get("pcode", ""), c.get("city", "")) if x),
                    "country": c.get("country", ""), "id": c["id"], "docs": cnt.get(k, {}).get("docs", 0), "last": cnt.get(k, {}).get("last", ""), "category": ""})
    for x in records.list_suppliers():
        k = ("supplier", x["name"]); seen.add(k)
        out.append({"kind": "supplier", "name": x["name"], "tax": x.get("tax", ""), "address": x.get("address", ""), "country": x.get("country", ""), "id": x["id"],
                    "docs": cnt.get(k, {}).get("docs", 0), "last": cnt.get(k, {}).get("last", ""), "category": last.get(x["name"], "")})
    for (kind, name), c in cnt.items():
        if (kind, name) not in seen:
            out.append({"kind": kind, "name": name, "tax": "", "address": "", "country": "", "id": "", "docs": c["docs"], "last": c["last"], "category": last.get(name, "") if kind == "supplier" else ""})
    out.sort(key=lambda x: x["name"].lower())
    return jsonify(out)


@app.route("/api/supplier", methods=["POST"])
def supplier_save_api():
    with lock:
        try:
            return jsonify(records.save_supplier(jbody()))
        except records.RecordError as e:
            return _fail(e)


# --- reading another program's data: SQLite databases, Excel, CSV, JSON, Word, text, vCard
_COLS = {
    "name": ("name", "nome", "nom", "company", "companyname", "empresa", "societe", "raisonsociale", "razaosocial", "legalname", "legal_name", "partyname", "party_name", "supplier", "supplier_name", "fornecedor", "client", "clientname", "cliente", "customer", "shortname", "short_name", "denominacion", "firma"),
    "tax": ("tax", "taxid", "tax_id", "taxkey", "tax_key", "nif", "nipc", "vat", "vatnumber", "vatid", "uid", "ide", "cif", "nie", "partytax", "party_tax", "numerofiscal", "contribuinte", "tva", "ustid"),
    "address": ("address", "morada", "adresse", "direccion", "street", "rua", "location", "endereco"),
    "city": ("city", "town", "cidade", "ville", "localidade", "localite", "ciudad"),
    "pcode": ("postcode", "zip", "zipcode", "postalcode", "codigopostal", "cp", "npa", "codepostal"),
    "country": ("country", "pais", "pays", "countrycode"),
    "email": ("email", "mail", "e-mail", "correio"),
    "kind": ("kind", "type", "tipo", "genre", "category", "role", "direction"),
}


def _colkey(h):
    return re.sub(r"[^a-z0-9_]", "", records.norm(h).replace(" ", ""))


def _map_header(headers):
    m = {}
    keys = [_colkey(h) for h in headers]
    for field, names in _COLS.items():
        for i, k in enumerate(keys):
            if k in names and i not in m.values():
                m[field] = i
                break
    return m


def _kind_of(v, default):
    t = records.norm(v)
    if any(w in t for w in ("client", "cliente", "customer", "income", "sale", "venda", "vente", "receita", "ingreso")):
        return "client"
    if any(w in t for w in ("supplier", "fornecedor", "fournisseur", "proveedor", "expense", "purchase", "compra", "achat", "despesa", "gasto", "vendor")):
        return "supplier"
    return default


def _rows_from_table(headers, rows, default_kind):
    hm = _map_header(headers)
    out = []
    if "name" not in hm:
        if not rows:
            return out
        hm, rows = {"name": 0, "tax": 1 if len(headers) > 1 else None}, [list(headers)] + rows
        hm = {k: v for k, v in hm.items() if v is not None}
    for r in rows:
        g = lambda f: str(r[hm[f]]).strip() if f in hm and hm[f] < len(r) and r[hm[f]] is not None else ""
        name = re.sub(r"\s+", " ", g("name"))
        if not name or len(name) < 2:
            continue
        addr = " ".join(x for x in (g("address"), g("pcode"), g("city")) if x)
        out.append({"kind": _kind_of(g("kind"), default_kind), "name": name, "tax": re.sub(r"[\s.\-]", "", g("tax")).upper()[:20], "address": addr, "country": g("country").upper()[:2], "email": g("email")})
    return out


# A small reader for SQLite files written in plain Python. The program does not carry Python's own sqlite3 module,
# and an update cannot add one, so the database is read directly. Read only; WAL files are applied when given.
def _sq_varint(b, i):
    n = 0
    for k in range(9):
        c = b[i + k]
        if k == 8:
            return (n << 8) | c, i + 9
        n = (n << 7) | (c & 0x7F)
        if not c & 0x80:
            return n, i + k + 1


class _SQ:
    def __init__(self, data, wal=None):
        import struct
        self.st = struct
        if data[:15] != b"SQLite format 3":
            raise ValueError("not a SQLite database")
        self.data = data
        self.ps = struct.unpack(">H", data[16:18])[0] or 65536
        self.usable = self.ps - data[20]
        self.enc = struct.unpack(">I", data[56:60])[0] or 1
        self.over = {}
        if wal and len(wal) >= 32:
            self._wal(wal)

    def _wal(self, w):
        st = self.st
        magic, _v, ps, _seq, s1, s2 = st.unpack(">IIIIII", w[:24])
        if magic not in (0x377F0682, 0x377F0683) or ps != self.ps:
            return
        pend, pos = {}, 32
        while pos + 24 + ps <= len(w):
            pgno, commit, f1, f2 = st.unpack(">IIII", w[pos:pos + 16])
            if (f1, f2) != (s1, s2) or pgno == 0:
                break
            pend[pgno] = w[pos + 24:pos + 24 + ps]
            if commit:
                self.over.update(pend)
                pend = {}
            pos += 24 + ps

    def page(self, n):
        if n in self.over:
            return self.over[n]
        return self.data[(n - 1) * self.ps:n * self.ps]

    def _text(self, raw):
        return raw.decode({1: "utf-8", 2: "utf-16-le", 3: "utf-16-be"}.get(self.enc, "utf-8"), "replace")

    def _record(self, p):
        st = self.st
        hl, i = _sq_varint(p, 0)
        types, end = [], hl
        while i < end:
            v, i = _sq_varint(p, i)
            types.append(v)
        out, pos = [], hl
        for ty in types:
            if ty == 0:
                out.append(None)
            elif ty in (1, 2, 3, 4, 5, 6):
                ln = {1: 1, 2: 2, 3: 3, 4: 4, 5: 6, 6: 8}[ty]
                out.append(int.from_bytes(p[pos:pos + ln], "big", signed=True)); pos += ln
            elif ty == 7:
                out.append(st.unpack(">d", p[pos:pos + 8])[0]); pos += 8
            elif ty == 8:
                out.append(0)
            elif ty == 9:
                out.append(1)
            else:
                ln = (ty - 12) // 2 if ty % 2 == 0 else (ty - 13) // 2
                raw = p[pos:pos + ln]; pos += ln
                out.append(raw if ty % 2 == 0 else self._text(raw))
        return out

    def _payload(self, pg, off, total):
        st, u = self.st, self.usable
        x = u - 35
        if total <= x:
            return pg[off:off + total]
        m = ((u - 12) * 32 // 255) - 23
        k = m + ((total - m) % (u - 4))
        local = k if k <= x else m
        buf = bytearray(pg[off:off + local])
        nxt = st.unpack(">I", pg[off + local:off + local + 4])[0]
        while nxt and len(buf) < total:
            op = self.page(nxt)
            nxt = st.unpack(">I", op[:4])[0]
            buf += op[4:4 + min(u - 4, total - len(buf))]
        return bytes(buf)

    def rows(self, root, depth=0):
        """Yields (rowid, values) of a table b-tree."""
        st = self.st
        if depth > 40:
            return
        pg = self.page(root)
        hb = 100 if root == 1 else 0
        kind = pg[hb]
        n = st.unpack(">H", pg[hb + 3:hb + 5])[0]
        if kind == 0x0D:
            for c in range(n):
                off = st.unpack(">H", pg[hb + 8 + 2 * c:hb + 10 + 2 * c])[0]
                total, i = _sq_varint(pg, off)
                rid, i = _sq_varint(pg, i)
                yield rid, self._record(self._payload(pg, i, total))
        elif kind == 0x05:
            for c in range(n):
                off = st.unpack(">H", pg[hb + 12 + 2 * c:hb + 14 + 2 * c])[0]
                yield from self.rows(st.unpack(">I", pg[off:off + 4])[0], depth + 1)
            yield from self.rows(st.unpack(">I", pg[hb + 8:hb + 12])[0], depth + 1)

    def tables(self):
        """{table name: (column names, root page)}"""
        out = {}
        for _rid, r in self.rows(1):
            if len(r) >= 5 and r[0] == "table" and r[4]:
                sql = r[4]
                body = sql[sql.index("(") + 1:sql.rindex(")")]
                parts, depth, cur = [], 0, ""
                for ch in body:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                    if ch == "," and depth == 0:
                        parts.append(cur); cur = ""
                    else:
                        cur += ch
                parts.append(cur)
                cols = []
                for p in parts:
                    w = p.strip().split()
                    if w and w[0].upper() not in ("PRIMARY", "UNIQUE", "FOREIGN", "CHECK", "CONSTRAINT"):
                        cols.append(w[0].strip('"`[]'))
                out[r[1]] = (cols, r[3])
        return out

    def table_rows(self, name):
        cols, root = self.tables()[name]
        res = []
        for rid, v in self.rows(root):
            v = list(v) + [None] * (len(cols) - len(v))
            if v and v[0] is None and cols and cols[0].lower() == "id":
                v[0] = rid
            res.append(dict(zip(cols, v)))
        return cols, res


def _parse_sqlite(data, default_kind, extra=None):
    wal = next((b for n, b in (extra or []) if n.lower().endswith("-wal")), None)
    db = _SQ(data, wal)
    tabs = db.tables()
    out, notes = [], []
    clean = lambda v: re.sub(r"[\s.\-]", "", str(v or "")).upper()
    if "documents" in tabs and "suppliers" in tabs:     # the Invoice Archive program
        notes.append("Invoice Archive database recognised")
        for r in db.table_rows("suppliers")[1]:
            nm = str(r.get("legal_name") or r.get("short_name") or "").strip()
            if nm:
                out.append({"kind": "supplier", "name": nm, "tax": clean(r.get("tax_key")), "address": r.get("address") or "", "country": str(r.get("country") or "").upper()[:2], "email": ""})
        docs = [r for r in db.table_rows("documents")[1] if not r.get("removed")]
        seen = set()
        for r in docs:
            nm = str(r.get("party_name") or "").strip()
            key = (r.get("kind"), nm, clean(r.get("party_tax")))
            if nm and key not in seen:
                seen.add(key)
                out.append({"kind": "client" if r.get("kind") == "income" else "supplier", "name": nm, "tax": clean(r.get("party_tax")), "address": "", "country": "", "email": ""})
        notes.append("%d invoices in that database. Only names and details are taken, no invoice files." % len(docs))
    else:
        for t, (cols, _root) in tabs.items():
            if "name" in _map_header(cols):
                rows = [[r.get(c) for c in cols] for r in db.table_rows(t)[1][:20000]]
                out += _rows_from_table(cols, rows, "client" if re.search(r"client|custom|cliente", t, re.I) else default_kind)
        notes.append("tables: " + ", ".join(tabs))
    return out, notes


def _parse_any(filename, data, default_kind, extra=None):
    ext = os.path.splitext(filename or "")[1].lower()
    notes, out = [], []
    if data[:15] == b"SQLite format 3" or ext in (".db", ".sqlite", ".sqlite3"):
        return _parse_sqlite(data, default_kind, extra)
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        for ws in wb.worksheets:
            rows = [list(r) for r in ws.iter_rows(values_only=True) if any(c not in (None, "") for c in r)]
            if len(rows) > 1:
                kind = "client" if re.search(r"client|custom|cliente", ws.title, re.I) else default_kind
                out += _rows_from_table([str(c or "") for c in rows[0]], rows[1:], kind)
        return out, notes
    if ext == ".json":
        j = json.loads(data.decode("utf-8-sig"))
        def walk(o, kind):
            res = []
            if isinstance(o, list):
                dicts = [x for x in o if isinstance(x, dict)]
                if dicts:
                    hs = sorted({k for x in dicts for k in x})
                    res += _rows_from_table(hs, [[x.get(h) if not isinstance(x.get(h), (dict, list)) else "" for h in hs] for x in dicts], kind)
                for x in o:
                    if isinstance(x, (dict, list)):
                        res += [r for r in walk(x, kind) if r not in res] if not isinstance(x, dict) else []
            elif isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, (list, dict)):
                        res += walk(v, "client" if re.search(r"client|custom", k, re.I) else ("supplier" if re.search(r"supplier|vendor|forn", k, re.I) else kind))
            return res
        return walk(j, default_kind), notes
    if ext == ".docx":
        import docx
        d = docx.Document(io.BytesIO(data))
        for t in d.tables:
            rows = [[c.text.strip() for c in r.cells] for r in t.rows]
            if len(rows) > 1:
                out += _rows_from_table(rows[0], rows[1:], default_kind)
        if not out:
            for p in d.paragraphs:
                if p.text.strip():
                    out += _rows_from_table(["name", "tax"], [[x.strip() for x in re.split(r"[;\t|]", p.text, 1)] + [""]], default_kind)
        return out, notes
    if ext == ".vcf":
        for card in data.decode("utf-8", "ignore").split("BEGIN:VCARD")[1:]:
            fn = re.search(r"^ORG[^:]*:(.*)$", card, re.M) or re.search(r"^FN[^:]*:(.*)$", card, re.M)
            em = re.search(r"^EMAIL[^:]*:(.*)$", card, re.M)
            if fn:
                out.append({"kind": default_kind, "name": fn.group(1).replace(";", " ").strip(), "tax": "", "address": "", "country": "", "email": em.group(1).strip() if em else ""})
        return out, notes
    text = None
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("This file type cannot be read.")
    import csv
    try:
        dialect = csv.Sniffer().sniff(text[:4000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    if len(rows) > 1:
        out = _rows_from_table(rows[0], rows[1:], default_kind)
    return out, notes


def _mark_existing(rows):
    clients = load("clients.json", [])
    sups = records.list_suppliers()
    res, seen = [], set()
    for r in rows:
        key = (r["kind"], records.norm(r["name"]), r["tax"])
        if key in seen:
            continue
        seen.add(key)
        if r["kind"] == "client":
            ex = any(records.norm(c["name"]) == records.norm(r["name"]) or (r["tax"] and r["tax"] in (re.sub(r"[\s.\-]", "", str(c.get("vat", ""))).upper(), re.sub(r"[\s.\-]", "", str(c.get("uid", ""))).upper())) for c in clients)
        else:
            ex = any(records.norm(c["name"]) == records.norm(r["name"]) or (r["tax"] and r["tax"] == c.get("tax")) for c in sups)
        res.append(dict(r, exists=ex, include=not ex))
    return res


@app.route("/api/parties/import/parse", methods=["POST"])
def parties_import_parse():
    """Reads a dropped file in memory. Nothing is written to disk by this step."""
    d = jbody()
    try:
        data = base64.b64decode(str(d.get("file_b64") or "").split(",")[-1])
    except Exception:
        return jsonify(error="The file could not be read."), 400
    if not data or len(data) > 200 * 1024 * 1024:
        return jsonify(error="The file is empty or too large."), 400
    try:
        extra = []
        for x in d.get("extra") or []:
            try:
                extra.append((str(x.get("name", "")), base64.b64decode(str(x.get("b64") or "").split(",")[-1])))
            except Exception:
                pass
        rows, notes = _parse_any(d.get("filename", ""), data, "supplier", extra)
    except Exception as e:
        return jsonify(error="This file could not be converted: " + repr(e)[:100]), 400
    if not rows and data[:15] == b"SQLite format 3" and data[18:19] == b"\x02" and not d.get("extra"):
        return jsonify(error="This database looks empty because its newest data sits in the files archive.db-wal and archive.db-shm next to it. Close Invoice Archive and try again, or select all the archive.db files together (Ctrl+click) when you choose the file."), 400
    if not rows:
        return jsonify(error="No clients or suppliers were found in that file. It needs a column with names (Name, Nome, Nom, Company...)."), 400
    return jsonify(rows=_mark_existing(rows)[:5000], notes=notes)


@app.route("/api/parties/import/apply", methods=["POST"])
def parties_import_apply():
    d = jbody()
    s = get_settings()
    nc = ns = 0
    with lock:
        clients = load("clients.json", [])
        for r in d.get("rows", []):
            if not r.get("include"):
                continue
            name = re.sub(r"\s+", " ", str(r.get("name", ""))).strip()
            if not name:
                continue
            if r.get("kind") == "client":
                ex = next((c for c in clients if records.norm(c["name"]) == records.norm(name)), None)
                if ex:      # an earlier import left the tax number empty: fill it in
                    if r.get("tax") and not ex.get("uid") and not ex.get("vat"):
                        ex["vat" if re.match(r"[A-Z]{2}", r["tax"]) else "uid"] = r["tax"]
                        nc += 1
                    continue
                cc = (r.get("country") or "").upper()[:2]
                clients.append({"id": uuid.uuid4().hex[:10], "name": name, "uid": "" if re.match(r"[A-Z]{2}", r.get("tax", "")) else r.get("tax", ""), "vat": r.get("tax", "") if re.match(r"[A-Z]{2}", r.get("tax", "")) else "", "street": r.get("address", ""), "house_num": "", "pcode": "", "city": "",
                                "country": cc or (s.get("reg_country") or ""), "lang": s.get("ui_lang", "en"), "imported": True})
                nc += 1
            else:
                records.save_supplier({"name": name, "tax": r.get("tax", ""), "address": r.get("address", ""), "country": r.get("country", ""), "email": r.get("email", ""), "source": "import"})
                ns += 1
        clients.sort(key=lambda x: x["name"].lower())
        save("clients.json", clients)
    return jsonify(clients=nc, suppliers=ns)


# ---------- import of a whole Invoice Archive library (V2.5.0)
IAI = {"job": None}


def _ia_find(path):
    """The library folder (the one that holds _archive) and the archive.db inside it, from whatever the person chose."""
    p = os.path.abspath(path)
    cands = [p, os.path.dirname(p)] if os.path.basename(p).lower() == "_archive" or os.path.isfile(p) else [p]
    for c in cands:
        db = c if os.path.isfile(c) and c.lower().endswith(".db") else os.path.join(c, "archive.db" if os.path.basename(c).lower() == "_archive" else os.path.join("_archive", "archive.db"))
        if os.path.isfile(db):
            lib = os.path.dirname(os.path.dirname(db))
            return lib, db
    return None, None


def _ia_read(db):
    data = open(db, "rb").read()
    wal = open(db + "-wal", "rb").read() if os.path.isfile(db + "-wal") else None
    return _SQ(data, wal)


@app.route("/api/iaimport/scan", methods=["POST"])
def iaimport_scan():
    lib, db = _ia_find(str((jbody()).get("path", "")).strip().strip('"'))
    if not db:
        return jsonify(error="No archive.db was found there. Choose the folder of your Invoice Archive library (the one that contains the folder _archive)."), 400
    try:
        sq = _ia_read(db)
        tabs = sq.tables()
        if "documents" not in tabs:
            return jsonify(error="This database has no invoices table."), 400
        comps = {r["id"]: r for r in sq.table_rows("companies")[1]} if "companies" in tabs else {}
        docs = [r for r in sq.table_rows("documents")[1] if not r.get("removed")]
    except Exception as e:
        return jsonify(error="The database could not be read: " + repr(e)[:100]), 400
    out = []
    for cid in sorted({d.get("company_id") for d in docs}, key=lambda x: (x is None, x)):
        mine = [d for d in docs if d.get("company_id") == cid]
        size, missing = 0, 0
        for d in mine:
            f = _inside(lib, str(d.get("rel_path") or ""))
            if f:
                size += os.path.getsize(f)
            else:
                missing += 1
        yrs = sorted({str(d.get("doc_date") or "")[:4] for d in mine if d.get("doc_date")})
        out.append({"id": cid, "name": (comps.get(cid) or {}).get("name") or ("Company %s" % cid), "tax": (comps.get(cid) or {}).get("tax_id") or "",
                    "count": len(mine), "income": sum(1 for d in mine if d.get("kind") == "income"), "expense": sum(1 for d in mine if d.get("kind") != "income"),
                    "missing": missing, "size": size, "years": (yrs[0] + "-" + yrs[-1]) if yrs else ""})
    try:
        free = shutil.disk_usage(records._cfg["archive"] if os.path.isdir(records._cfg["archive"]) else APP_DIR).free
    except Exception:
        free = 0
    IAI["job"] = {"status": "ready", "library": lib, "db": db, "docs": docs}
    return jsonify(library=lib, companies=out, free=free)


def _ia_run(job, cid):
    res = {"filed": 0, "duplicates": 0, "already": 0, "nofile": 0, "failed": [], "clients": 0, "suppliers": 0}
    job.update(status="running", done=0, result=res)
    try:
        s = get_settings()
        mine = [d for d in job["docs"] if d.get("company_id") == cid]
        job["total"] = len(mine)
        refs = {r.get("ref") for r in records.list_records() if r.get("ref")}
        seen_p = set()
        for d in mine:
            job["done"] += 1
            ref = "ia:%s:%s" % (cid, d.get("id"))
            if ref in refs:
                res["already"] += 1
                continue
            kind = "income" if d.get("kind") == "income" else "expense"
            party = re.sub(r"\s+", " ", str(d.get("party_name") or "")).strip() or ("Unknown client" if kind == "income" else "Unknown supplier")
            path = _inside(job["library"], str(d.get("rel_path") or ""))
            body = {"direction": kind, "date": d.get("doc_date"), "party": party, "number": d.get("number") or "", "amount": d.get("total") or "0",
                    "currency": (d.get("currency") or s.get("default_currency") or "EUR"), "vat": d.get("vat") or "", "category": d.get("category") or "",
                    "description": d.get("note") or "", "party_tax": d.get("party_tax") or ""}
            data, name = None, ""
            if path:
                try:
                    if os.path.getsize(path) <= records.MAX_FILE:
                        data, name = open(path, "rb").read(), os.path.basename(path)
                except OSError:
                    pass
            if not data:
                res["nofile"] += 1
            with lock:
                try:
                    records.add_record(body, data, name, source="ia-import", ref=ref)
                    res["filed"] += 1
                except records.RecordError as e:
                    if getattr(e, "duplicate", None):
                        res["duplicates"] += 1
                    elif len(res["failed"]) < 50:
                        res["failed"].append("%s %s: %s" % (d.get("doc_date"), party, e))
                    continue
                key = (kind, records.norm(party))
                if key not in seen_p:
                    seen_p.add(key)
                    tax = re.sub(r"[\s.\-]", "", str(d.get("party_tax") or "")).upper()
                    if kind == "income":
                        cl = load("clients.json", [])
                        if not any(records.norm(c["name"]) == records.norm(party) for c in cl):
                            cl.append({"id": uuid.uuid4().hex[:10], "name": party, "uid": "" if re.match(r"[A-Z]{2}", tax) else tax, "vat": tax if re.match(r"[A-Z]{2}", tax) else "",
                                       "street": "", "house_num": "", "pcode": "", "city": "", "country": tax[:2] if re.match(r"[A-Z]{2}", tax) else (s.get("reg_country") or ""), "lang": s.get("ui_lang", "en"), "imported": True})
                            cl.sort(key=lambda x: x["name"].lower())
                            save("clients.json", cl)
                            res["clients"] += 1
                    elif not any(records.norm(x["name"]) == records.norm(party) for x in records.list_suppliers()):
                        records.save_supplier({"name": party, "tax": tax, "address": "", "country": tax[:2] if re.match(r"[A-Z]{2}", tax) else "", "source": "ia-import"})
                        res["suppliers"] += 1
        job["status"] = "done"
    except Exception as e:
        job.update(status="error", error="The import stopped: " + repr(e)[:120])


@app.route("/api/iaimport/run", methods=["POST"])
def iaimport_run():
    job = IAI["job"]
    if not job or job.get("status") not in ("ready", "done"):
        return jsonify(error="Scan a library first."), 400
    cid = (jbody()).get("company_id")
    threading.Thread(target=_ia_run, args=(job, cid), daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/iaimport/status")
def iaimport_status():
    j = IAI["job"]
    if not j:
        return jsonify(status="none")
    return jsonify({k: v for k, v in j.items() if k != "docs"})


# ---------- storage: where the archive files live (V2.5.0)
STO = {"job": None}


def _tree_size(root, limit=200000):
    n = size = 0
    for base, _d, files in os.walk(root):
        for fn in files:
            try:
                size += os.path.getsize(os.path.join(base, fn))
            except OSError:
                pass
            n += 1
            if n >= limit:
                return n, size
    return n, size


@app.route("/api/storage")
def storage_api():
    cur = records._cfg["archive"]
    ok = os.path.isdir(cur)
    n, size = _tree_size(cur) if ok else (0, 0)
    free = total = 0
    if ok:
        try:
            u = shutil.disk_usage(cur)
            free, total = u.free, u.total
        except OSError:
            pass
    home = docs_home()
    return jsonify(inbox=INBOX, exports=EXPORTS, in_documents=os.path.abspath(cur).startswith(os.path.abspath(home)), home=home, archive=cur, default=DEFAULT_ARCHIVE, reachable=ok, files=n, size=size, free=free, total=total, custom=os.path.abspath(cur) != os.path.abspath(DEFAULT_ARCHIVE))


def _set_dirs(archive=None, inbox=None, exports=None):
    """Switch the folders the program works from and remember them."""
    global ARCHIVE, INBOX, EXPORTS
    st = load("storage.json", {})
    for key, val, dflt in (("archive_dir", archive, DEFAULT_ARCHIVE), ("inbox_dir", inbox, DEFAULT_INBOX), ("exports_dir", exports, DEFAULT_EXPORTS)):
        if val is None:
            continue
        st[key] = "" if os.path.abspath(val) == os.path.abspath(dflt) else val
    if archive is not None:
        ARCHIVE = archive
        records._cfg["archive"] = archive
    if inbox is not None:
        INBOX = inbox
    if exports is not None:
        EXPORTS = exports
        records._cfg["exports"] = exports
    save("storage.json", st)


def _copy_tree(job, pairs):
    """Copy every file of each (src, dst) pair, checking sizes. Nothing is deleted from the old folders."""
    todo = []
    for src, dst in pairs:
        if os.path.isdir(src):
            for base, _d, files in os.walk(src):
                for fn in files:
                    todo.append((os.path.join(base, fn), os.path.join(dst, os.path.relpath(os.path.join(base, fn), src))))
    job["total"] = len(todo)
    for f, target in todo:
        job["now"] = os.path.basename(f)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isfile(target) and os.path.getsize(target) == os.path.getsize(f):
            job["done"] += 1
            continue
        tmp = target + ".part"
        shutil.copy2(f, tmp)
        if os.path.getsize(tmp) != os.path.getsize(f):
            raise OSError("The copy of %s is incomplete" % os.path.basename(f))
        os.replace(tmp, target)
        job["done"] += 1


def docs_home():
    return os.path.join(documents_dir(), "Production Studio")


def _home_job(job, home):
    try:
        new = {"archive": os.path.join(home, "Archive"), "inbox": os.path.join(home, "Inbox"), "exports": os.path.join(home, "Exports")}
        pairs = [(a, b) for a, b in ((ARCHIVE, new["archive"]), (INBOX, new["inbox"]), (EXPORTS, new["exports"])) if os.path.abspath(a) != os.path.abspath(b)]
        _copy_tree(job, pairs)
        for d in new.values():
            os.makedirs(d, exist_ok=True)
        with lock:
            _set_dirs(new["archive"], new["inbox"], new["exports"])
        st = load("storage.json", {})
        st["home"] = "documents"
        save("storage.json", st)
        job.update(status="done", now="", old=[a for a, _b in pairs])
    except Exception as e:
        job.update(status="error", error="Stopped, nothing was switched. The old folders are unchanged. " + repr(e)[:140])


def start_home_migration(auto=False):
    """Move the archive, the inbox and the exports into Documents/Production Studio (copy first, switch after the check)."""
    if STO["job"] and STO["job"].get("status") == "running":
        return False
    home = docs_home()
    job = {"status": "running", "total": 0, "done": 0, "now": "", "target": home, "auto": auto}
    STO["job"] = job
    threading.Thread(target=_home_job, args=(job, home), daemon=True).start()
    return True


def auto_home():
    """First start after V2.9.0 on Windows: bring everything to Documents, unless the folders were already chosen by hand."""
    if not getattr(sys, "frozen", False) or os.name != "nt":
        return
    st = load("storage.json", {})
    if st.get("home") or any(str(st.get(k) or "").strip() for k in ("archive_dir", "inbox_dir", "exports_dir")):
        return
    try:
        start_home_migration(auto=True)
    except Exception as e:
        print("home move skipped:", repr(e)[:100], flush=True)


@app.route("/api/storage/home", methods=["POST"])
def storage_home():
    if not start_home_migration():
        return jsonify(error="A move is already running."), 400
    return jsonify(ok=True)


def _set_archive(path):
    global ARCHIVE
    ARCHIVE = path
    records._cfg["archive"] = path
    st = load("storage.json", {})
    st["archive_dir"] = "" if os.path.abspath(path) == os.path.abspath(DEFAULT_ARCHIVE) else path
    save("storage.json", st)


def _sto_move(job, src, dst, copy_files):
    try:
        todo = []
        for base, dirs, files in os.walk(src):
            for fn in files:
                todo.append(os.path.join(base, fn))
        job["total"] = len(todo)
        for f in todo:
            rel = os.path.relpath(f, src)
            target = os.path.join(dst, rel)
            job["now"] = rel
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if os.path.isfile(target) and os.path.getsize(target) == os.path.getsize(f):
                job["done"] += 1
                continue
            tmp = target + ".part"
            shutil.copy2(f, tmp)
            if os.path.getsize(tmp) != os.path.getsize(f):
                raise OSError("The copy of %s is incomplete" % rel)
            os.replace(tmp, target)
            job["done"] += 1
        with lock:
            _set_archive(dst)
        job.update(status="done", now="", old=src)
    except Exception as e:
        job.update(status="error", error="Stopped, nothing was switched. The old folder is unchanged. " + repr(e)[:140])


@app.route("/api/storage/set", methods=["POST"])
def storage_set():
    d = jbody()
    new = str(d.get("path", "")).strip().strip('"')
    mode = d.get("mode", "move")
    cur = records._cfg["archive"]
    if not new or not os.path.isabs(new):
        return jsonify(error="Enter the full path of a folder, for example D:\\Archive or \\\\server\\share\\Archive."), 400
    a, b = os.path.abspath(new), os.path.abspath(cur)
    if a == b:
        return jsonify(error="That is the folder already in use."), 400
    if a.startswith(b + os.sep) or b.startswith(a + os.sep):
        return jsonify(error="Choose a folder that is not inside the current archive folder, and not one that contains it."), 400
    try:
        os.makedirs(a, exist_ok=True)
        probe = os.path.join(a, ".write_test")
        with open(probe, "w") as fh:
            fh.write("ok")
        os.remove(probe)
    except OSError as e:
        return jsonify(error="That folder cannot be used (not reachable or not writable): " + repr(e)[:100]), 400
    if mode == "use":
        with lock:
            _set_archive(a)
        return jsonify(ok=True, switched=True)
    if STO["job"] and STO["job"].get("status") == "running":
        return jsonify(error="A move is already running."), 400
    free = shutil.disk_usage(a).free
    n, size = _tree_size(cur) if os.path.isdir(cur) else (0, 0)
    if size * 1.05 > free:
        return jsonify(error="Not enough free space there: the archive needs %d MB, the folder has %d MB free." % (size // 1048576, free // 1048576)), 400
    job = {"status": "running", "total": 0, "done": 0, "now": "", "target": a}
    STO["job"] = job
    threading.Thread(target=_sto_move, args=(job, cur, a, True), daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/storage/status")
def storage_status():
    return jsonify(STO["job"] or {"status": "none"})


@app.route("/api/party/rename", methods=["POST"])
def party_rename_api():
    d = jbody()
    with lock:
        try:
            n = records.rename_party(d.get("kind", "client"), d.get("old", ""), d.get("new", ""))
        except records.RecordError as e:
            return _fail(e)
    return jsonify(changed=n)


@app.route("/api/export/accounting", methods=["POST"])
def export_accounting_api():
    d = jbody()
    with lock:
        try:
            return jsonify(records.accounting_export(d.get("from", ""), d.get("to", ""), d.get("direction", "both")))
        except records.RecordError as e:
            return _fail(e)



# ---------------------------------------------------------------- taxes: regions, VAT rates, obligations (V2.1.0)

@app.route("/api/regions")
def regions_api():
    return jsonify(records.country_list())


@app.route("/api/rates/refresh", methods=["POST"])
def rates_refresh_api():
    r = records.refresh_rates()
    return (jsonify(r), 200) if r.get("ok") else (jsonify(r), 502)


@app.route("/api/vat-suggest")
def vat_suggest_api():
    return jsonify(records.vat_suggest(get_settings(), request.args.get("country", ""), request.args.get("business", "1") != "0"))


@app.route("/api/vies", methods=["POST"])
def vies_api():
    d = jbody()
    r = records.vies_check(d.get("country", ""), d.get("number", ""))
    return (jsonify(r), 200) if r.get("ok") else (jsonify(r), 502)


@app.route("/api/taxes")
def taxes_api():
    s = get_settings()
    year = int(request.args.get("year") or date.today().year)
    with lock:
        if not s.get("tax_start"):
            s["tax_start"] = date.today().replace(day=1).isoformat()
            save("settings.json", s)
    return jsonify(configured=records.tax_profile_ok(s), country=s.get("reg_country", ""), year=year, tax_start=s["tax_start"],
                   items=records.tax_list(s, year), custom=load("tax_custom.json", []), entity=s.get("entity_type", ""),
                   vat_registered=s.get("vat_registered", False))


@app.route("/api/taxes/upcoming")
def taxes_upcoming_api():
    s = get_settings()
    if not records.tax_profile_ok(s):
        return jsonify([])
    if not s.get("tax_start"):
        s["tax_start"] = date.today().replace(day=1).isoformat()
    return jsonify(records.tax_upcoming(s))


@app.route("/api/taxes/item", methods=["POST"])
def taxes_item_api():
    d = jbody()
    with lock:
        try:
            return jsonify(records.tax_update(d.get("key", ""), d))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/taxes/receipt", methods=["POST"])
def taxes_receipt_api():
    d = jbody()
    with lock:
        try:
            return jsonify(records.tax_receipt(d.get("key", ""), _b64(d), d.get("filename", "")))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/taxes/receipt/remove", methods=["POST"])
def taxes_receipt_remove_api():
    with lock:
        records.tax_receipt_remove((jbody()).get("key", ""))
    return jsonify(ok=True)


@app.route("/api/taxes/custom", methods=["POST"])
def taxes_custom_api():
    with lock:
        try:
            return jsonify(records.tax_custom_save(jbody()))
        except records.RecordError as e:
            return _fail(e)


@app.route("/api/taxes/custom/<cid>", methods=["DELETE"])
def taxes_custom_delete_api(cid):
    with lock:
        records.tax_custom_delete(cid)
    return jsonify(ok=True)


@app.route("/api/taxes/workpaper", methods=["POST"])
def taxes_workpaper_api():
    d = jbody()
    with lock:
        try:
            return jsonify(records.vat_workpaper(d.get("from", ""), d.get("to", "")))
        except records.RecordError as e:
            return _fail(e)


@app.route("/manual")
def manual():
    return send_from_directory(os.path.join(RES_DIR, "static"), "manual.pdf")


@app.route("/pdf/<path:name>")
def pdf(name):
    return send_from_directory(OUT, name)


# ---------- phone: shoots for Eiger Monitor ----------
# A shotlist becomes a small file, the shoot pack, that the camera monitor app on the phone opens. The results come back the same way.
# Nothing uses the internet. The door on the local Wi-Fi exists only while the code is on the screen, needs a secret in its address, and closes by itself.
PHONE = {"srv": None, "tok": "", "kind": "", "pack": b"", "name": "", "got": 0, "result": None, "error": "", "until": 0, "project": "", "url": ""}
PHONE_LOGS = [("flog2c", "Fujifilm F-Log2 C"), ("flog2", "Fujifilm F-Log2"), ("flog", "Fujifilm F-Log"), ("slog3", "Sony S-Log3"), ("clog3", "Canon C-Log3"),
              ("vlog", "Panasonic V-Log"), ("nlog", "Nikon N-Log"), ("rec709", "No log")]
PHONE_MAX = 300 * 1024 * 1024


def phone_dir(*p):
    d = os.path.join(DATA, "phone", *p)
    os.makedirs(d, exist_ok=True)
    return d


def phone_shot_name(r, i):
    """What the camera operator reads: the numbers, then the note if it is short, otherwise the kind of shot."""
    g = lambda k: str(r.get(k) or "").strip()
    num_ = ".".join(x for x in (g("scene"), g("shot")) if x) or str(i + 1)
    kind = ", ".join(x for x in ("" if g("stype") in ("", "-") else g("stype"), g("size"), g("location")) if x)
    note = g("notes")
    return (num_ + "  " + (note if note and len(note) <= 48 else kind)).strip()[:90], " / ".join(x for x in ((note if len(note) > 48 else ""), (kind if note and len(note) <= 48 else ""), g("move"), g("duration")) if x)[:300]


def phone_shots(form):
    base_fps = int(re.sub(r"\D", "", str(form.get("cam_fps") or "25")) or 25)
    base_f = str(form.get("cam_format") or "16:9")
    out = []
    for i, r in enumerate(form.get("rows") or []):
        if not any(str(r.get(k) or "").strip() for k in ("scene", "shot", "location", "notes", "duration")) and str(r.get("stype") or "-") == "-":
            continue                                    # an empty row with its dropdowns is not a shot
        own = str(r.get("cam") or "")
        fps, fmt = re.search(r"(\d+)p", own), re.search(r"\d+:\d+|2\.39", own)
        n, note = phone_shot_name(r, i)
        out.append({"row": i, "n": n, "notes": note, "fps": int(fps.group(1)) if fps else base_fps, "f": fmt.group(0) if fmt else base_f,
                    "scene": str(r.get("scene") or ""), "shot": str(r.get("shot") or ""), "sound": str(r.get("sound") or "") == "YES"})
    return out


def phone_pack(form, number, project_id, lut=""):
    """Returns (file name, bytes, shots). Every shot keeps its own identity when the shotlist is changed and sent again."""
    shots = phone_shots(form)
    if not shots:
        raise ValueError("Write at least one shot first: a number, a location or a note.")
    book = load("phone_shoots.json", {})
    b = book.get(number) or {"id": uuid.uuid4().hex[:12], "shots": []}
    old = list(b["shots"])

    def take(test):
        for o in old:
            if test(o):
                old.remove(o)
                return o["id"]
        return ""
    keyed = [s for s in shots]
    for s in keyed:                                    # the same scene and shot number is the same shot, then the same name, then the same row
        s["id"] = take(lambda o: (s["scene"] or s["shot"]) and (o["scene"], o["shot"], o["n"]) == (s["scene"], s["shot"], s["n"]))
    for test in (lambda s, o: s["shot"] and (o["scene"], o["shot"]) == (s["scene"], s["shot"]), lambda s, o: o["n"] == s["n"], lambda s, o: o["row"] == s["row"] and not s["shot"] and not o["shot"]):
        for s in keyed:
            if not s["id"]:
                s["id"] = take(lambda o: test(s, o))
    for s in keyed:
        s["id"] = s["id"] or uuid.uuid4().hex[:10]
    title = str(form.get("production_title") or form.get("project_title") or number).strip()[:120]
    client = str(form.get("client") or "").strip()
    if arc_pid(project_id):
        p = next((x for x in arc_projects() if x["id"] == project_id), None)
        client = client or (p or {}).get("client", "")
    fps = int(re.sub(r"\D", "", str(form.get("cam_fps") or "25")) or 25)
    log = next((k for k, v in PHONE_LOGS if v == form.get("cam_log")), "flog2c")
    doc = {"type": "eiger-shoot", "format": 1, "id": b["id"], "number": number, "project": title, "client": client, "date": str(form.get("date") or ""), "log": log,
           "fps": min(fps, 30) if fps <= 30 else 25, "multi": bool(form.get("cam_multi")), "made": datetime.now().isoformat(timespec="seconds"),
           "shots": [{k: s[k] for k in ("id", "n", "notes", "fps", "f", "scene", "shot", "sound")} for s in keyed]}
    import zipfile
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("shoot.json", json.dumps(doc, ensure_ascii=False))
        f = os.path.join(phone_dir("luts"), os.path.basename(lut)) if lut else ""
        if f and os.path.isfile(f):
            z.write(f, "luts/" + os.path.basename(f))
    b.update(shots=[{k: s[k] for k in ("id", "scene", "shot", "n", "row")} for s in keyed], project_id=project_id or b.get("project_id", ""), project=title, lang=form.get("lang") or "en",
             client=client, sent=datetime.now().isoformat(timespec="seconds"))
    book[number] = b
    save("phone_shoots.json", book)
    name = re.sub(r"\s+", " ", re.sub(r"[^\w .-]", " ", title)).strip()[:60] or "Shoot"
    return name + " - shoot.zip", o.getvalue(), len(keyed)


def phone_addresses():
    """The addresses of this computer on local networks, the one that is really in use first."""
    import ipaddress
    out = []
    for probe in ("192.168.255.255", "10.255.255.255", "8.8.8.8"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((probe, 9))                       # nothing is sent, it only asks the system which address it would use
            out.append(s.getsockname()[0])
        except OSError:
            pass
        finally:
            s.close()
    out.reverse()
    try:
        out += [x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    ok = []
    for a in out:
        ip = ipaddress.ip_address(a)
        if a not in ok and ip.is_private and not ip.is_loopback:
            ok.append(a)
    return ok


def phone_stop():
    srv, PHONE["srv"], PHONE["tok"], PHONE["pack"] = PHONE["srv"], None, "", b""
    if srv:
        threading.Thread(target=lambda: (srv.shutdown(), srv.server_close()), daemon=True).start()


def phone_start(kind, pack=b"", name="", project=""):
    import http.server
    import secrets
    phone_stop()
    tok = secrets.token_urlsafe(9)

    class H(http.server.BaseHTTPRequestHandler):
        timeout = 60

        def log_message(self, *a):
            pass

        def _end(self, code, body=b"", ctype="text/plain", extra=()):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _mine(self, k):
            import hmac
            return PHONE["tok"] == tok and PHONE["kind"] == k and time.time() < PHONE["until"] and hmac.compare_digest(self.path.encode(), ("/%s/%s" % (k, tok)).encode())

        def do_GET(self):
            if not self._mine("p"):
                return self._end(404)
            self._end(200, PHONE["pack"], "application/zip", [("Content-Disposition", 'attachment; filename="shoot.zip"')])
            PHONE["got"] += 1

        def do_POST(self):
            if not self._mine("r"):
                return self._end(404)
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= PHONE_MAX:
                return self._end(413)
            data = self.rfile.read(n)
            try:
                PHONE["result"] = phone_results(data, PHONE["project"])
                PHONE["got"] += 1
                self._end(200, b"{}", "application/json")
            except ValueError as e:
                PHONE["error"] = str(e)
                self._end(400)
            except Exception as e:
                print("phone results:", repr(e), flush=True)
                PHONE["error"] = "The results could not be read."
                self._end(500)

    class S(http.server.ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = os.name != "nt"
    srv = None
    for port in (8765, 8766, 8767, 0):
        try:
            srv = S(("0.0.0.0", port), H)
            break
        except OSError:
            continue
    if not srv:
        raise ValueError("The connection could not be opened. Save the file instead.")
    PHONE.update(srv=srv, tok=tok, kind=kind, pack=pack, name=name, got=0, result=None, error="", until=time.time() + 900, project=project or "")
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def expire():
        if PHONE["srv"] is srv:
            phone_stop()
    t = threading.Timer(905, expire)
    t.daemon = True
    t.start()
    return [phone_code("http://%s:%d/%s/%s" % (a, srv.server_address[1], kind, tok)) for a in phone_addresses()]


def phone_code(url):
    import segno
    b = io.BytesIO()
    segno.make(url, error="m").save(b, kind="svg", scale=6, border=3, xmldecl=False, svgns=True, light="#ffffff")
    return {"url": url, "qr": "data:image/svg+xml;base64," + base64.b64encode(b.getvalue()).decode()}


PHONE_WORDS = {"en": ("Shots filmed", "Shot", "Good take", "Takes", "Length", "Notes", "Not filmed", "{a} of {b} planned shots were filmed, in {c} takes."),
               "pt": ("Planos filmados", "Plano", "Take bom", "Takes", "Duração", "Notas", "Não filmados", "Foram filmados {a} de {b} planos previstos, em {c} takes."),
               "fr": ("Plans tournés", "Plan", "Bonne prise", "Prises", "Durée", "Notes", "Non tournés", "{a} plans tournés sur {b} prévus, en {c} prises."),
               "es": ("Planos rodados", "Plano", "Toma buena", "Tomas", "Duración", "Notas", "No rodados", "Se rodaron {a} de {b} planos previstos, en {c} tomas.")}


def phone_results(data, project_id=""):
    """Takes the results of a shoot: the stills go to the media of the project, the report to its documents, the takes to the shotlist."""
    import zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > 2 * PHONE_MAX:
            raise ValueError("The file is too large.")
        w = json.loads(z.read("wrap.json").decode("utf-8"))
        shots = [s for s in w["shots"] if isinstance(s, dict) and isinstance(s.get("takes"), list)]
        sid = re.sub(r"[^A-Za-z0-9_-]", "", str(w["id"]))[:40]
        if w.get("type") != "eiger-wrap" or not sid:
            raise KeyError
    except (zipfile.BadZipFile, KeyError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("This file does not come from the Eiger Monitor app.")
    folder = phone_dir(sid)
    open(os.path.join(folder, "wrap.json"), "w", encoding="utf-8").write(json.dumps(w, ensure_ascii=False, indent=1))
    stills = []
    for n in z.namelist():
        b = os.path.basename(n)
        if n in ("markers.edl", "report.pdf"):
            with open(os.path.join(folder, b), "wb") as f:
                f.write(z.read(n))
        elif n == "stills/" + b and re.fullmatch(r"[A-Za-z0-9._-]+\.jpg", b):
            raw = z.read(n)
            if raw[:3] == b"\xff\xd8\xff":
                p = os.path.join(phone_dir(sid, "stills"), b)
                with open(p, "wb") as f:
                    f.write(raw)
                stills.append(p)
    with lock:
        book = load("phone_shoots.json", {})
        number = next((k for k, v in book.items() if v.get("id") == sid), "")
        e = book.get(number) if number else None
        if project_id and arc_pid(project_id):
            pid = project_id
        else:
            pid = (e or {}).get("project_id") or ""
        if pid and not any(p["id"] == pid for p in arc_projects()):
            pid = ""
        takes = sum(len(s["takes"]) for s in shots)
        done = [s for s in shots if s.get("done")]
        res = {"id": sid, "number": number, "project_id": pid, "project": str(w.get("project") or ""), "client": str(w.get("client") or ""), "filmed": len(done), "planned": len(shots), "takes": takes,
               "missing": [str(s.get("n") or "") for s in shots if not s.get("done")], "stills": len(stills), "saved_stills": 0, "when": datetime.now().isoformat(timespec="seconds"), "lang": (e or {}).get("lang") or "en"}
        if number:
            docs = load("docs.json", [])                # the Take column of the shotlist shows how many takes there are
            h = next((x for x in docs if x["number"] == number), None)
            by = {s.get("id"): s for s in shots}
            if h:
                rows_ = (h.get("form") or {}).get("rows") or []
                for s in e["shots"]:
                    if s["row"] < len(rows_) and s["id"] in by and by[s["id"]]["takes"]:
                        rows_[s["row"]]["take"] = str(len(by[s["id"]]["takes"]))
                save("docs.json", docs)
            e["result"] = res
        else:
            number = "PHONE-" + sid
            book[number] = {"id": sid, "shots": [], "project_id": pid, "project": res["project"], "client": res["client"], "sent": "", "lang": "en", "result": res}
            res["number"] = number
        save("phone_shoots.json", book)
    if arc_pid(pid):
        import arc_core
        if stills:
            try:
                bid = arc_core.new_media_batch(arc_pid(pid), "", False, "Eiger Monitor, " + res["project"])
                for p in stills:
                    try:
                        if arc_core.import_media(arc_pid(pid), p, bid).get("id"):
                            res["saved_stills"] += 1
                    except (ValueError, OSError) as x:
                        print("phone still:", repr(x), flush=True)
            except Exception as x:
                print("phone stills:", repr(x), flush=True)
        rp = os.path.join(folder, "report.pdf")
        if os.path.isfile(rp):
            nice = os.path.join(folder, (re.sub(r"[^\w .-]", " ", res["project"]).strip()[:60] or "Shoot") + " - shoot report.pdf")
            shutil.copyfile(rp, nice)
            arc_file_copy(nice, {"family": "property", "property_id": arc_pid(pid), "doc_type": "prop_other", "doc_date": date.today().isoformat(), "party_name": res["client"], "note": "Eiger Monitor"}, "SHOOT-" + sid)
    return res


def phone_report_form(sid):
    """What the takes fill into a production report. The person still writes the report."""
    w = json.load(open(os.path.join(phone_dir(sid), "wrap.json"), encoding="utf-8"))
    e = next((v for v in load("phone_shoots.json", {}).values() if v.get("id") == sid), {})
    L = PHONE_WORDS.get(e.get("lang"), PHONE_WORDS["en"])
    sh = [s for s in w["shots"] if s["takes"] or not w.get("open")]
    filmed = [s for s in sh if s["takes"]]
    c = lambda x: re.sub(r"[|\r\n]+", " ", str(x or "")).strip()
    lines = [" | ".join((L[1], L[2], L[3], L[4], L[5]))]
    for s in filmed:
        g = next((t for t in s["takes"] if t.get("good")), s["takes"][-1])
        sec = float(g.get("sec") or 0)
        lines.append(" | ".join((c(s["n"]), str(g.get("k") or "") if g.get("good") else "-", str(len(s["takes"])), "%d:%02d" % (sec // 60, sec % 60), c("; ".join(t["flag"] for t in s["takes"] if t.get("flag"))) or "-")))
    first = min((t["start"] for s in filmed for t in s["takes"]), default="")
    secs = [{"heading": L[0], "body": L[7].format(a=sum(1 for s in sh if s.get("done")), b=len(sh), c=sum(len(s["takes"]) for s in sh)), "table": "\n".join(lines), "subs": []}]
    miss = [c(s["n"]) for s in sh if not s.get("done")]
    if miss:
        secs.append({"heading": L[6], "body": "\n".join("- " + m for m in miss), "table": "", "subs": []})
    return {"project_title": e.get("project") or w.get("project") or "", "client": e.get("client") or w.get("client") or "", "lang": e.get("lang") or "en", "subtitle": w.get("project") or "", "date": first[:10], "sections": secs}


# ----- the footage: which clip is which take
CLIP_EXT = (".mov", ".mp4", ".m4v", ".mxf")


def clip_info(p):
    """(start, seconds) out of the header of a MOV or MP4 file, without any other program. None when it says nothing."""
    import struct
    try:
        size = os.path.getsize(p)
        with open(p, "rb") as f:
            def atoms(a, end):
                while a + 8 <= end:
                    f.seek(a)
                    h = f.read(8)
                    if len(h) < 8:
                        return
                    n, k, hd = struct.unpack(">I", h[:4])[0], h[4:], 8
                    if n == 1:
                        n, hd = struct.unpack(">Q", f.read(8))[0], 16
                    elif n == 0:
                        n = end - a
                    if n < hd:
                        return
                    yield k, a + hd, a + n
                    a += n
            for k, a, b in atoms(0, size):
                if k == b"moov":
                    for k2, a2, b2 in atoms(a, min(b, size)):
                        if k2 == b"mvhd":
                            f.seek(a2)
                            d = f.read(32)
                            if d[0] == 1:
                                cr, scale, dur = struct.unpack(">Q", d[4:12])[0], struct.unpack(">I", d[20:24])[0], struct.unpack(">Q", d[24:32])[0]
                            else:
                                cr, scale, dur = struct.unpack(">I", d[4:8])[0], struct.unpack(">I", d[12:16])[0], struct.unpack(">I", d[16:20])[0]
                            if not cr or not scale:
                                return None
                            return datetime(1904, 1, 1) + timedelta(seconds=cr), dur / scale
    except (OSError, struct.error, OverflowError, IndexError):
        pass
    return None


def match_clips(clips, takes):
    """clips: [(name, start, seconds)], takes: [(start, seconds, key)]. The clock of the camera may be in another time zone or some
    seconds off: the shift that fits the most takes wins. A clip is used once, and nothing is guessed when it does not fit."""
    best = (0, 0.0, [])
    cand = set()
    for _, c, _s in clips:
        for t, _x, _k in takes:
            d = (t - c).total_seconds()
            if abs(d) <= 15 * 3600:
                cand.add(round(d))
    ok_len = lambda cs, ts: any(abs(cs / q - ts) <= max(3.0, ts * .25) for q in (1, 2, 4, 5))      # slow motion is longer in the file
    for o in cand:
        used, got, err = set(), [], 0.0
        for t, sec, key in takes:
            hit = None
            for i, (n, c, cs) in enumerate(clips):
                e = abs((c + timedelta(seconds=o) - t).total_seconds())
                if i not in used and e <= 6 and ok_len(cs, sec) and (hit is None or e < hit[0]):
                    hit = (e, i)
            if hit:
                used.add(hit[1])
                err += hit[0]
                got.append((key, hit[1]))
        if (len(got), -err) > (best[0], -best[1]):
            best = (len(got), err, got)
    need = 1 if len(takes) == 1 else max(2, -(-len(takes) // 3))      # one lucky fit among many takes proves nothing
    return best[2] if best[0] >= need else []


def phone_match(sid, folder):
    w = json.load(open(os.path.join(phone_dir(sid), "wrap.json"), encoding="utf-8"))
    takes = []
    for s in w["shots"]:
        for t in s["takes"]:
            try:
                takes.append((datetime.fromisoformat(t["start"]), float(t.get("sec") or 0), (s, t)))
            except (ValueError, KeyError):
                pass
    clips, seen, named = [], 0, []
    own = {str(k[1].get("file") or "").lower(): k for _, _, k in takes if k[1].get("file")}      # filmed by the phone itself: the take knows the name of its file
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith((".", "$"))]
        for n in files:
            if n.lower().endswith(CLIP_EXT) and not n.startswith("."):
                seen += 1
                if n.lower() in own:
                    named.append((own.pop(n.lower()), len(clips)))
                    clips.append((n, None, 0))
                    continue
                x = clip_info(os.path.join(root, n))
                if x:
                    clips.append((n, x[0], x[1]))
                if seen >= 5000:
                    break
    if not seen:
        raise ValueError("There are no video files in this folder.")
    done, by_time = [id(k[1]) for k, _ in named], [i for i, c in enumerate(clips) if c[1]]
    got = named + [(k, by_time[i]) for k, i in match_clips([clips[i] for i in by_time], [t for t in takes if id(t[2][1]) not in done])]
    if not got:
        raise ValueError("No clip fits the times of this shoot. Check that it is the right folder.")
    out = os.path.join(EXPORTS, (re.sub(r"[^\w .-]", " ", str(w.get("project") or "")).strip()[:60] or "Shoot") + " - Resolve clips.csv")
    os.makedirs(EXPORTS, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        c = csv.writer(f)
        c.writerow(["File Name", "Description", "Scene", "Shot", "Take", "Keywords", "Comments"])
        for (s, t), i in sorted(got, key=lambda g: clips[g[1]][0]):
            c.writerow([clips[i][0], s.get("n") or "", s.get("scene") or "", s.get("shot") or s.get("n") or "", t.get("k") or "", ",".join(x for x in ("Good take" if t.get("good") else "", s.get("f") or "", "%sp" % s.get("fps") if s.get("fps") else "") if x), t.get("flag") or ""])
    return {"matched": len(got), "takes": len(takes), "clips": seen, "file": os.path.basename(out)}


@app.route("/api/phone/send", methods=["POST"])
def phone_send_api():
    d = jbody()
    try:
        with lock:
            name, pack, n = phone_pack(d.get("form") or {}, str(d.get("number") or "").strip() or ref_for("SHTLST"), str(d.get("project_id") or ""), str(d.get("lut") or ""))
        if d.get("file"):
            os.makedirs(EXPORTS, exist_ok=True)
            with open(os.path.join(EXPORTS, name), "wb") as f:
                f.write(pack)
            return jsonify(file=name, shots=n)
        return jsonify(codes=phone_start("p", pack, name), shots=n)
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.route("/api/phone/receive", methods=["POST"])
def phone_receive_api():
    try:
        return jsonify(codes=phone_start("r", project=str(jbody().get("project_id") or "")))
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.route("/api/phone/open", methods=["POST"])
def phone_open_api():
    d = jbody()
    try:
        return jsonify(result=phone_results(base64.b64decode(str(d.get("data") or "")), str(d.get("project_id") or "")))
    except ValueError as e:
        return jsonify(error=str(e) if "Eiger" in str(e) or "large" in str(e) else "This file does not come from the Eiger Monitor app."), 400


@app.route("/api/phone/status")
def phone_status_api():
    return jsonify(open=bool(PHONE["srv"]), got=PHONE["got"], result=PHONE["result"], error=PHONE["error"])


@app.route("/api/phone/stop", methods=["POST"])
def phone_stop_api():
    phone_stop()
    return jsonify(ok=True)


@app.route("/api/phone/report/<sid>")
def phone_report_api(sid):
    try:
        return jsonify(form=phone_report_form(re.sub(r"[^A-Za-z0-9_-]", "", sid)))
    except (OSError, KeyError, ValueError):
        return jsonify(error="The results of this shoot are not here."), 404


@app.route("/api/phone/match", methods=["POST"])
def phone_match_api():
    d = jbody()
    folder = str(d.get("folder") or "")
    if not folder:
        w = WINDOW.get("w")
        if not w:
            return jsonify(error="Open the program in its own window to choose a folder."), 400
        import webview
        r = w.create_file_dialog(webview.FOLDER_DIALOG)
        if not r:
            return jsonify(cancelled=True)
        folder = r[0] if isinstance(r, (list, tuple)) else r
    try:
        return jsonify(phone_match(re.sub(r"[^A-Za-z0-9_-]", "", str(d.get("id") or "")), folder))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except OSError:
        return jsonify(error="The results of this shoot are not here."), 404


@app.route("/api/phone/luts", methods=["GET", "POST"])
def phone_luts_api():
    p = phone_dir("luts")
    if request.method == "POST":
        d = jbody()
        try:
            raw = base64.b64decode(str(d.get("data") or ""))
        except ValueError:
            raw = b""
        name = re.sub(r"[^\w .-]", "_", os.path.basename(str(d.get("name") or "")), flags=re.A).strip(" .")
        if not name.lower().endswith(".cube") or b"LUT_" not in raw[:20000] or len(raw) > 40 * 1024 * 1024:
            return jsonify(error="This is not a .cube file."), 400
        with open(os.path.join(p, name), "wb") as f:
            f.write(raw)
    return jsonify(luts=sorted(x for x in os.listdir(p) if x.lower().endswith(".cube")))


# ---------- window ----------
# ---------------------------------------------------------------- V3.0.0: Projects and Archive (the Property Investor engine)
# The archive engine (arc_app, arc_core) runs in this program on its own local port and is shown in a frame of the window,
# on the Projects and Archive tabs. It files into the same archive and inbox folders, takes the company, the language
# and the date format from Settings here, and asks this window to open Documents or Billing for a project.
ARC = {"port": 0, "error": ""}
ARC_DATE = {"DD/MM/YYYY": "DMY", "MM/DD/YYYY": "MDY", "YYYY-MM-DD": "YMD", "DD.MM.YYYY": "DMY"}


def arc_env():
    os.environ.update(PS_HOME=APP_DIR, PS_RES=RES_DIR, PS_ARCHIVE=ARCHIVE, PS_INBOX=INBOX)


def arc_sync(s=None):
    """Settings of this program that the archive uses: company, language, date format, where the files go."""
    if not ARC["port"]:
        return
    try:
        import arc_core
        s = s or get_settings()
        a = arc_core.get_settings()
        lang = (s.get("ui_lang") or "en")[:2]
        lang = lang if lang in ("pt", "en") else "en"
        comp = dict(a.get("company") or {})
        if s.get("company_legal"):
            comp["name"] = s["company_legal"]
        if s.get("tax_id"):
            comp["nipc"] = s["tax_id"]
        if s.get("legal_address"):
            comp["hq"] = s["legal_address"]
        mk = ["CH"] if s.get("issuer_region") == "CH" or (s.get("reg_country") or "").upper() == "CH" else ["PT"] if (s.get("reg_country") or "PT").upper() in ("PT", "", "XX") else ["EU"]
        if mk == ["PT"] and s.get("bills_swiss"):
            mk = ["PT", "CH"]
        want = {"ui_lang": lang, "markets": mk, "date_format": ARC_DATE.get(s.get("date_format") or "", "DMY"), "setup_done": True, "company_done": True,
                "starter_done": True, "uses_mediator": False, "impic_quarter_alert": False, "company": comp, "library": ARCHIVE, "inbox": INBOX,
                "export_dir": EXPORTS}
        if not a.get("folder_lang"):
            want["folder_lang"] = lang
        if any(a.get(k) != v for k, v in want.items()):
            a.update(want)
            arc_core.save_settings(a)
        con = arc_core.db(a)
        try:
            arc_core.ensure_default_company(con, lang)
            arc_core.sync_company(con, a)
            row = con.execute("SELECT id, country, currency FROM companies ORDER BY id LIMIT 1").fetchone()
            ctry = (s.get("reg_country") or "").upper()
            ctry = ctry if ctry in ("PT", "CH") else ("CH" if s.get("issuer_region") == "CH" else "PT" if ctry in ("", "XX") else "EU")
            cur = (s.get("default_currency") or "EUR").upper()
            if row and (row["country"] != ctry or row["currency"] != cur):
                con.execute("UPDATE companies SET country=?, currency=? WHERE id=?", (ctry, cur, row["id"]))
                con.commit()
        finally:
            con.close()
    except Exception as e:
        print("archive settings sync:", repr(e), flush=True)


def arc_start():
    """Starts the archive in the background: the window opens at once and the Projects and Archive tabs show
    "Starting..." until it answers. Any problem is kept (and written to studio.log) so the tab can show it."""
    if ARC.get("starting"):
        return
    ARC.update(starting=True, error="")
    threading.Thread(target=arc_boot, daemon=True).start()


def arc_boot():
    import traceback
    try:
        perf("archive engine: start")
        arc_env()
        import arc_app
        perf("archive engine: modules imported")
        port = 0
        for p in (47321, 47322, 47323):       # the same port every time, so the archive's screen remembers its choices
            try:
                sk = socket.socket()
                sk.bind(("127.0.0.1", p))
                sk.close()
                port = p
                break
            except OSError:
                continue
        port = port or free_port()

        def run():
            try:
                arc_app.serve(port)
            except BaseException:
                ARC["error"] = traceback.format_exc()[-1500:]
                print("archive engine stopped:", ARC["error"], flush=True)
        threading.Thread(target=run, daemon=True).start()
        if not wait_ready(port, 90):
            ARC["error"] = ARC["error"] or "The archive did not answer on port %d within 90 seconds." % port
            print("archive engine:", ARC["error"], flush=True)
            return
        perf("archive engine: answering")
        ARC["port"] = port
        records.LIST_HOOK = arc_records
        import arc_core
        arc_core.EXTRA_ALERTS = arc_tax_alerts
        arc_core.EXTRA_PARTIES["fn"] = _arc_extra_parties
        arc_core.PROJECT_HOOK["fn"] = lambda n, t: ensure_client(n, t)
        arc_app.OLDPROJ.update(scan=oldproj_scan, run=oldproj_run, status=oldproj_status)
        arc_app.PRICE_HOOK["roles"] = price_roles          # V4.5.0: Crew and gear picks a role and its rate from the price list
        if "w" in WINDOW and WINDOW.get("w"):
            arc_app.WINDOW["w"] = WINDOW["w"]
        arc_sync()
        def migrate_then_scan():
            arc_migrate()
            clients_from_projects()        # V4.2: clients of projects filed by an earlier version become saved clients
            cleanup_scan()                 # V3.0.3: old copies left by earlier versions
        threading.Thread(target=migrate_then_scan, daemon=True).start()
        print("archive engine ready on port", port, flush=True)
    except BaseException:
        ARC["error"] = traceback.format_exc()[-1500:]
        print("archive engine did not start:", ARC["error"], flush=True)
    finally:
        ARC["starting"] = False



# ---------------------------------------------------------------- V3.1.0: import old project folders
# One folder = one project (or a folder of project folders). Every document is read: our own references are kept
# as they were and the counters move past them, the client, the fee, the shoot and delivery dates, the payment terms
# and the invoices are taken from the documents. Nothing is filed before the review. Footage stays where it is.
OLDP = {"status": "idle"}
OLD_DOC_EXT = (".pdf", ".docx")
OLD_IMG_EXT = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff")
OLD_FOOT_EXT = (".mp4", ".mov", ".m4v", ".avi", ".mkv", ".mts", ".m2ts", ".mxf", ".braw", ".r3d", ".wav", ".aif", ".aiff",
                ".cr2", ".cr3", ".nef", ".arw", ".raf", ".dng", ".orf", ".rw2", ".prproj", ".drp", ".aep", ".psd")
REF_RX = re.compile(r"\bEV[-_ ]?(PROP|CLSHT|SHTLST|PRPT|INV|RLS|LSA|AUD|PROJ)[-_ ]?(\d{4})[-_ ]?(\d{2,5})\b", re.I)
OLD_TYPE_WORDS = [
    ("proposta", r"\bpropost|\bproposal\b|\bproposition\b|\bdevis\b|\borcamento\b|\bquote\b"),
    ("contrato", r"\bcontrat|\bagreement\b|\bacordo\b|\blicen[cs]e and service|\bprestacao de servic"),
    ("call_sheet", r"call ?sheet|folha de servic|feuille de service"),
    ("shotlist", r"shot ?list|lista de planos|decoupage"),
    ("release", r"\brelease\b|autoriza[cç][aã]o de (?:uso|imagem)|droit a l.image|cession de droit"),
    ("relatorio_producao", r"production report|relat[oó]rio de produ"),
    ("notas_audio", r"audio (?:notes|annotations)|notas de [aá]udio"),
    ("brief", r"\bbrief"),
    ("entrega", r"delivery (?:note|receipt)|comprovativo de entrega|bon de livraison"),
]
_OLD_CODE_TYPE = {"PROP": "proposta", "CLSHT": "call_sheet", "SHTLST": "shotlist", "PRPT": "relatorio_producao", "RLS": "release", "LSA": "contrato", "AUD": "notas_audio"}
_KW_SHOOT = r"rodagem|filmagem|grava[cç][aã]o|capta[cç][aã]o|shoot(?:ing)?|filming|production days?|tournage|prise de vue|jour de tournage|call ?sheet"
_KW_DELIV = r"entrega|delivery|livraison|deadline|prazo"
_KW_SIGN = r"adjudica|assinatura|signature|sign(?:ing|ed)|upfront|in advance|deposit|acompte|avance|confirma[cç]|reserva|booking|start"
_KW_END = r"entrega|delivery|livraison|final|conclus|completion|remaining|restante|solde|balance"


def _old_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".docx":
            import docx
            d = docx.Document(path)
            parts = [p.text for p in d.paragraphs]
            for t in d.tables:
                for r in t.rows:
                    parts.append(" | ".join(c.text for c in r.cells))
            for sec in d.sections:
                for p in sec.header.paragraphs + sec.footer.paragraphs:
                    parts.append(p.text)
            return "\n".join(parts)
        if ext == ".pdf":
            from pypdf import PdfReader
            r = PdfReader(path)
            return "\n".join((p.extract_text() or "") for p in r.pages[:8])
    except Exception as e:
        print("old project: not read", os.path.basename(path), repr(e)[:80], flush=True)
    return ""


def _plainx(t):
    import unicodedata
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


_MON = {"jan": 1, "janeiro": 1, "january": 1, "janvier": 1, "fev": 2, "feb": 2, "fevereiro": 2, "february": 2, "fevrier": 2, "mar": 3, "marco": 3, "march": 3, "mars": 3,
        "abr": 4, "apr": 4, "abril": 4, "april": 4, "avril": 4, "mai": 5, "maio": 5, "may": 5, "jun": 6, "junho": 6, "june": 6, "juin": 6, "jul": 7, "julho": 7,
        "july": 7, "juillet": 7, "ago": 8, "aug": 8, "agosto": 8, "august": 8, "aout": 8, "set": 9, "sep": 9, "setembro": 9, "september": 9, "septembre": 9,
        "out": 10, "oct": 10, "outubro": 10, "october": 10, "octobre": 10, "nov": 11, "novembro": 11, "november": 11, "novembre": 11, "dez": 12, "dec": 12,
        "dezembro": 12, "december": 12, "decembre": 12}
_DATE_RX = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\b|\b(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2})(?:st|nd|rd|th|er)?\s+(?:de\s+)?([a-z]{3,9})\.?\s+(?:de\s+)?(\d{4})\b")


def _dates_in(t):
    out = []
    for m in _DATE_RX.finditer(t):
        try:
            if m.group(1):
                y = int(m.group(3)); y = y + 2000 if y < 100 else y
                d = date(y, int(m.group(2)), int(m.group(1)))
            elif m.group(4):
                d = date(int(m.group(4)), int(m.group(5)), int(m.group(6)))
            else:
                mo = _MON.get(m.group(8)[:9]) or _MON.get(m.group(8)[:3])
                if not mo:
                    continue
                d = date(int(m.group(9)), mo, int(m.group(7)))
        except ValueError:
            continue
        if 2000 <= d.year <= date.today().year + 3:
            out.append((m.start(), d.isoformat()))
    return out


def _near(t, kw, span=90):
    """Dates written shortly after a keyword (shoot, delivery...)."""
    out = []
    for m in re.finditer(kw, t):
        seg = t[m.start(): m.end() + span]
        stop = re.search(_KW_DELIV if kw == _KW_SHOOT else _KW_SHOOT, seg[len(m.group(0)):])   # the next subject ends the list
        if stop:
            seg = seg[: len(m.group(0)) + stop.start()]
        out += [d for _, d in _dates_in(seg)]
    return out


def _money_in(t):
    """The largest total written in the text (the fee of a proposal or an agreement)."""
    best = 0
    for m in re.finditer(r"(?:total|valor|fee|honor[a-z]*|montant|prix|price|investimento|investment)[^\d\n]{0,40}?(\d{1,3}(?:[ .'’]\d{3})*(?:,\d{2})?|\d+(?:[.,]\d{2})?)", t):
        raw = m.group(1).replace(" ", "").replace("’", "").replace("'", "")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{2})?", raw):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", ".")
        try:
            v = float(raw)
        except ValueError:
            continue
        if 50 <= v <= 2000000 and v > best:
            best = v
    return best


def _terms_in(t):
    """Payment terms such as 50% at signing and 50% at delivery: [(pct, due_kind)]."""
    out = []
    for m in re.finditer(r"(\d{1,3}(?:[.,]\d+)?)\s?%", t):
        pct = float(m.group(1).replace(",", "."))
        if not 5 <= pct <= 100:
            continue
        ctx = t[max(0, m.start() - 30): m.end() + 30]
        if re.search(r"\b(iva|vat|tva|desconto|discount|rabais|remise|juros?|interest)\b", ctx):
            continue
        # the words right after the percentage say when ("50% at signing"); else the nearest words before it
        after, before = t[m.end(): m.end() + 45], t[max(0, m.start() - 45): m.start()]
        kind = ""
        for seg, pick in ((after, min), (before, max)):
            hits = [(mm.start(), k) for k, rx in (("delivery", _KW_END), ("signing", _KW_SIGN), ("shoot", _KW_SHOOT)) for mm in re.finditer(rx, seg)]
            if hits:
                kind = pick(hits)[1]
                break
        if kind and (pct, kind) not in out:
            out.append((pct, kind))
    tot = sum(p for p, _ in out)
    return out if 99 <= tot <= 101 and len(out) >= 2 else []


def _client_in(t):
    for rx in (r"(?:cliente|client|customer|à l'attention de|a l'attention de|attention|para|to)\s*[:\-]\s*([^\n|]{3,80})",
               r"(?:entre|between)\s+.{0,120}?\s+(?:e|and|et)\s+([A-Z][^,\n]{2,70}?)(?:,|\s+com sede|\s+with|\s+ayant)"):
        m = re.search(rx, t, re.I | re.S)
        if m:
            v = re.sub(r"\s+", " ", m.group(1)).strip(" .,;:")
            if v and not re.search(r"eiger", v, re.I):
                return v[:80]
    return ""


def _tax_in(t):
    m = re.search(r"\b(CHE[-\s]?\d{3}\.?\d{3}\.?\d{3})\b", t) or re.search(r"(?:NIF|NIPC|VAT|TVA|UID|IDE)\s*(?:n\.?[ºo°]?)?\s*[:\-]?\s*([A-Z]{0,3}\s?\d{8,12})", t, re.I)
    return re.sub(r"\s", "", m.group(1)).upper() if m else ""


def _project_roots(path):
    """A folder whose subfolders each hold documents is a folder of projects; otherwise it is one project."""
    try:
        subs = [os.path.join(path, d) for d in sorted(os.listdir(path)) if os.path.isdir(os.path.join(path, d)) and not d.startswith((".", "_"))]
        top_docs = [f for f in os.listdir(path) if f.lower().endswith(OLD_DOC_EXT)]
    except OSError:
        return [path]
    def has_docs(d):
        for b, _, fs in os.walk(d):
            if any(f.lower().endswith(OLD_DOC_EXT) for f in fs):
                return True
        return False
    proj = [d for d in subs if has_docs(d)]
    if len(proj) >= 2 and len(top_docs) <= 1:
        return proj
    return [path]


def _scan_project(root, s, known_sha):
    mine = _digits(s.get("tax_id"))
    p = {"folder": root, "name": os.path.basename(root.rstrip("\\/")), "docs": [], "invoices": [], "photos": [], "footage_n": 0, "footage_size": 0,
         "skipped_known": 0, "known_files": [], "refs": [], "shoot_days": [], "delivery": "", "fee": 0, "terms": [], "client": "", "client_tax": "", "currency": ""}
    texts = []
    files = []
    for b, dirs, fs in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fn in fs:
            files.append(os.path.join(b, fn))
    for f in sorted(files):
        OLDP["now"] = os.path.basename(f)
        ext = os.path.splitext(f)[1].lower()
        try:
            size = os.path.getsize(f)
        except OSError:
            continue
        if ext in OLD_FOOT_EXT or size > 300 * 1024 * 1024:
            p["footage_n"] += 1
            p["footage_size"] += size
            continue
        if ext in OLD_IMG_EXT:
            p["photos"].append(f)
            continue
        if ext not in OLD_DOC_EXT:
            continue
        try:
            sha = _sha(f)
        except OSError:
            continue
        if sha in known_sha:
            p["skipped_known"] += 1
            p["known_files"].append(f)
            continue
        txt = _old_text(f)
        low = _plainx(txt)
        name = _plainx(os.path.basename(f))
        refs = [(m.group(1).upper(), int(m.group(2)), int(m.group(3))) for m in REF_RX.finditer(os.path.basename(f) + "\n" + txt[:4000])]
        p["refs"] += [r for r in refs if r not in p["refs"]]
        dtype = ""
        own = [r for r in refs if r[0] in _OLD_CODE_TYPE]
        if own:
            dtype = _OLD_CODE_TYPE[own[0][0]]
        inv = None
        if ext == ".pdf" and (any(r[0] == "INV" for r in refs) or not dtype):
            try:
                import readers
                found = readers.read_document(f).get("found") or {}
                sg = _suggest(found, s)
                inv_word = re.search(r"\b(fatura|factura|facture|invoice|rechnung|recibo|receipt|nota de pagamento|payment notice|avis de paiement|quittance)\b", low[:600] + " " + name)
                if found.get("total") and (inv_word or any(r[0] == "INV" for r in refs)):
                    inv = sg
                    if any(r[0] == "INV" for r in refs) or (mine and _digits(found.get("issuer_tax")) == mine):
                        inv["direction"] = "income"
            except Exception as e:
                print("old project: invoice not read", os.path.basename(f), repr(e)[:80], flush=True)
        if inv:
            inv["file"] = f
            own_inv = [r for r in refs if r[0] == "INV"]
            if own_inv and (not inv.get("number") or inv["direction"] == "income"):
                inv["number"] = "EV-INV-%d-%04d" % (own_inv[0][1], own_inv[0][2])
            p["invoices"].append(inv)
            if inv["direction"] == "income":
                if inv.get("party") and not p["client"]:
                    p["client"] = inv["party"]
                if inv.get("party_tax") and not p["client_tax"]:
                    p["client_tax"] = inv["party_tax"]
                p["currency"] = p["currency"] or inv.get("currency") or ""
            continue
        if not dtype:
            for k, rx in OLD_TYPE_WORDS:
                if re.search(rx, name) or re.search(rx, low[:600]):
                    dtype = k
                    break
        dtype = dtype or "prop_other"
        dd = [d for _, d in _dates_in(low[:3000])]
        p["docs"].append({"file": f, "type": dtype, "date": dd[0] if dd else ""})
        texts.append((dtype, low))
        if dtype == "call_sheet" and dd:
            p["shoot_days"].append(dd[0])
    key = [t for d, t in texts if d in ("contrato", "proposta")] or [t for _, t in texts]
    for t in key:
        p["shoot_days"] += [d for d in _near(t, _KW_SHOOT) if d not in p["shoot_days"]]
        if not p["delivery"]:
            dl = _near(t, _KW_DELIV)
            p["delivery"] = dl[0] if dl else ""
        if not p["terms"]:
            p["terms"] = _terms_in(t)
        p["fee"] = p["fee"] or _money_in(t)
        if not p["currency"]:
            ch, eu = len(re.findall(r"\bchf\b|\bfr\.", t)), len(re.findall(r"\beur\b|€|\beuros?\b", t))
            p["currency"] = "CHF" if ch > eu else "EUR" if eu else ""
    raw = [t for d, t in texts if d in ("contrato", "proposta")]
    if not p["client"]:
        for d, path_t in [(x["type"], x["file"]) for x in p["docs"] if x["type"] in ("contrato", "proposta")]:
            c = _client_in(_old_text(path_t))
            if c:
                p["client"] = c
                break
    if not p["client_tax"]:
        for x in p["docs"]:
            if x["type"] in ("contrato", "proposta"):
                tx = _tax_in(_old_text(x["file"]))
                if tx and _digits(tx) != mine:
                    p["client_tax"] = tx
                    break
    if not p["fee"]:
        p["fee"] = round(sum(float(i.get("amount") or 0) for i in p["invoices"] if i["direction"] == "income"), 2)
    p["shoot_days"] = sorted(set(p["shoot_days"]))[:20]
    # the project's own references: an old project reference if there is one, the proposal reference
    proj = [r for r in p["refs"] if r[0] == "PROJ"]
    prop = [r for r in p["refs"] if r[0] == "PROP"]
    p["ref"] = "EV-PROJ-%d-%03d" % (proj[0][1], proj[0][2]) if proj else ""
    p["proposal_ref"] = "EV-PROP-%d-%04d" % (prop[0][1], prop[0][2]) if prop else ""
    title = re.sub(r"^\s*(\d{4}[-_. ]?\d{0,2}[-_. ]?\d{0,2}|EV[-_ ][A-Z]+[-_ ]\d{4}[-_ ]\d+)\s*[-_ ]*", "", p["name"]).strip(" -_") or p["name"]
    p["title"] = title.replace("_", " ")
    ok_inc = [i for i in p["invoices"] if i["direction"] == "income"]
    # Where the project stands is read from what the folder holds, as if it had started in Documents with a proposal:
    # only a proposal (or a brief, or quotes) means it is still at "Proposal sent"; a contract, a call sheet or a shoot date means it went ahead
    kinds = {x["type"] for x in p["docs"]}
    started = bool(kinds - {"proposta", "brief", "orcamento_fornecedor", "prop_other"}) or bool(p["invoices"])
    if ok_inc:
        p["stage"] = "closed"
    elif not started and ("proposta" in kinds or p["proposal_ref"]):
        p["stage"] = "proposta"
    elif p["shoot_days"] and p["shoot_days"][-1] < date.today().isoformat():
        p["stage"] = "pagamento"
    else:
        p["stage"] = "confirmado"
    # a proposal that has sat for months with nothing after it was most likely never accepted: it is offered as such (kept in the client's folder either way)
    p["age_days"] = 0
    if p["stage"] == "proposta":
        try:
            last = max(os.path.getmtime(x["file"]) for x in p["docs"]) if p["docs"] else 0
            p["age_days"] = int((time.time() - last) / 86400) if last else 0
            p["last_year"] = time.strftime("%Y", time.localtime(last)) if last else ""
        except (OSError, ValueError):
            pass
    p["ptype"] = "multi" if len(p["shoot_days"]) > 1 else "simple" if p["shoot_days"] else ""
    p["n_docs"], p["n_inv"], p["n_photos"] = len(p["docs"]), len(p["invoices"]), len(p["photos"])
    return p


def _arc_extra_parties():
    """Clients and suppliers saved in the shell, so the archive screens offer the same names and tax numbers."""
    out = [{"name": c.get("name", ""), "tax": c.get("vat") or c.get("uid") or ""} for c in load("clients.json", [])]
    out += [{"name": x.get("name", ""), "tax": x.get("tax", "")} for x in records.list_suppliers()]
    return out


def ensure_client(name, tax="", lang=""):
    """V4.2: a client typed anywhere (old project import, proposal, new project) is a saved client, so it autofills on documents and shows in
    Clients and suppliers. Never duplicates: matched by tax number, then by name. Returns True when a client was added."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if not name:
        return False
    tax = str(tax or "").strip()
    with lock:
        clients = load("clients.json", [])
        key = records.norm(name)
        tk = re.sub(r"[^A-Za-z0-9]", "", tax).upper()
        for c in clients:
            ct = re.sub(r"[^A-Za-z0-9]", "", str(c.get("vat") or c.get("uid") or "")).upper()
            if records.norm(c.get("name", "")) == key or (tk and ct and ct == tk):
                if tax and not (c.get("vat") or c.get("uid")):          # the name was known, the tax number is new
                    c["vat"] = tax
                    save("clients.json", clients)
                return False
        s = get_settings()
        cc = re.match(r"[A-Z]{2}", tk or "")
        clients.append({"id": uuid.uuid4().hex[:10], "name": name, "uid": "", "vat": tax, "street": "", "number": "", "pcode": "", "city": "",
                        "country": cc.group(0) if cc and tk[2:3].isdigit() else (s.get("reg_country") or ""), "lang": lang or s.get("ui_lang", "en"), "imported": True})
        clients.sort(key=lambda x: x["name"].lower())
        save("clients.json", clients)
        return True


def clients_from_projects():
    """Runs at every start: every client of a project (proposals, not accepted ones, old projects) becomes a saved client when it is not one yet.
    Safe to run again and again; what you already saved is never changed except for a missing tax number."""
    try:
        import arc_core
        con = arc_core.db()
        try:
            owners = [(r[0], r[1]) for r in con.execute("SELECT owner_name, owner_tax FROM properties WHERE COALESCE(owner_name,'')<>'' ORDER BY id")]
        finally:
            con.close()
        n = sum(1 for nm, tx in owners if ensure_client(nm, tx))
        if n:
            print("clients rebuilt from projects: %d added" % n, flush=True)
        return n
    except Exception as e:
        print("clients_from_projects:", repr(e)[:160], flush=True)
        return 0


def _saved_party_tax(name):
    n = records.norm(name or "")
    if not n:
        return ""
    for x in _arc_extra_parties():
        if x["tax"] and records.norm(x["name"]) == n:
            return x["tax"]
    return ""


def oldproj_scan(paths):
    OLDP.clear()
    OLDP.update(status="scanning", done=0, total=0, now="", projects=[])
    try:
        import arc_core
        s = get_settings()
        con = arc_core.db()
        try:
            known = {r[0] for r in con.execute("SELECT sha256 FROM documents WHERE removed=0")}
        finally:
            con.close()
        roots = []
        for pth in paths:
            if os.path.isdir(pth):
                roots += _project_roots(pth)
        OLDP["total"] = len(roots)
        out = []
        for r in roots:
            pr = _scan_project(r, s, known)
            pr["id"] = len(out)
            out.append(pr)
            OLDP["done"] += 1
        OLDP.update(status="ready", projects=out, now="")
    except Exception:
        import traceback
        print("old projects scan:", traceback.format_exc(), flush=True)
        OLDP.update(status="error", error="The folders could not be read.")


def _old_public(p):
    return {k: v for k, v in p.items() if k not in ("docs", "invoices", "photos", "known_files")} | {
        "doc_list": [{"name": os.path.relpath(d["file"], p["folder"]), "type": d["type"]} for d in p["docs"]][:80],
        "inv_list": [{"name": os.path.relpath(i["file"], p["folder"]), "direction": i["direction"], "party": i.get("party") or "", "amount": i.get("amount") or "",
                      "number": i.get("number") or "", "date": i.get("date") or ""} for i in p["invoices"]][:80],
        "refs": ["EV-%s-%d-%04d" % r for r in p["refs"]]}


def _old_to_inbox(path, pid, root):
    """A file of an old project that the import is not sure of: a copy goes to the inbox, tied to the project and with its folder as a hint.
    The original stays where it is. Returns True when the copy is there."""
    try:
        import arc_core, arc_app
        d = arc_core.inbox_dir()
        os.makedirs(d, exist_ok=True)
        base, ext = os.path.splitext(arc_core.clean_part(os.path.basename(path), " ") or "file.pdf")
        dest = arc_core.unique_path(d, base, ext.lower())
        shutil.copy2(path, dest)
        rel = os.path.dirname(os.path.relpath(path, root)).replace("\\", "/")
        arc_app.old_inbox_add(os.path.basename(dest), pid, rel if rel not in ("", ".") else "")
        return True
    except Exception as e:
        print("old project: could not send to the inbox", os.path.basename(path), repr(e)[:120], flush=True)
        return False


def _old_delete(p, paths, res):
    """The user chose to move, not copy: an original is deleted only when the archive (or the inbox) holds a file with exactly the same content.
    Footage, photos that were not copied and anything that could not be verified stay where they are. A dropped folder only has our own copies, so nothing is deleted."""
    if "_dropped_projects" in p["folder"]:
        res["notes"].append("originals kept: a dropped folder is a copy, delete the folder yourself")
        return
    import arc_core
    con = arc_core.db()
    try:
        have = {r[0] for r in con.execute("SELECT sha256 FROM documents WHERE removed=0")}
    finally:
        con.close()
    inbox = arc_core.inbox_dir()
    for fn in os.listdir(inbox) if os.path.isdir(inbox) else []:
        try:
            have.add(_sha(os.path.join(inbox, fn)))
        except OSError:
            pass
    gone = kept = 0
    for f in dict.fromkeys(paths):
        try:
            if _sha(f) in have:
                os.remove(f)
                gone += 1
            else:
                kept += 1
        except OSError:
            kept += 1
    for b, dirs, fs in os.walk(p["folder"], topdown=False):          # folders that are now empty go too, the project folder as well
        if not os.listdir(b):
            try:
                os.rmdir(b)
            except OSError:
                pass
    res["deleted"] = gone
    if kept:
        res["notes"].append("originals kept, not verified in the archive: %d" % kept)
    left = os.path.isdir(p["folder"]) and sum(len(fs) for _, _, fs in os.walk(p["folder"]))
    if left:
        res["notes"].append("still in the original folder (footage and files not imported): %d" % left)


def oldproj_run(choices, copy_photos=False, delete_originals=False):
    """Creates every chosen project with its own references, files its documents and invoices, sets the payment plan
    and the shoot days, closes the finished ones, and moves the counters past every number found."""
    import arc_core
    projects = {p["id"]: p for p in OLDP.get("projects") or []}
    OLDP.update(status="importing", done=0, total=len(choices), now="", results=[])
    s = get_settings()
    lang = (s.get("ui_lang") or "en")[:2]
    cid = arc_company_id()
    try:
        for ch in choices:
            p = projects.get(int(ch.get("id", -1)))
            if not p:
                continue
            OLDP["now"] = ch.get("title") or p["title"]
            res = {"title": ch.get("title") or p["title"], "ok": False, "notes": []}
            try:
                stage = ch.get("stage") or p["stage"]
                closed = stage == "closed"
                declined = stage == "declined"             # a proposal the client did not accept: filed like any other, then archived as not accepted
                body = {"ref": (ch.get("ref") or "").strip() or arc_core.next_ref(), "address": ch.get("title") or p["title"], "business": "flip",
                        "owner_name": ch.get("client") or "", "owner_tax": ch.get("client_tax") or _saved_party_tax(ch.get("client")), "price": str(ch.get("fee") or "") if ch.get("fee") else "", "price_src": "import" if ch.get("fee") else "",
                        "currency": (ch.get("currency") or p.get("currency") or "").upper()[:3], "proposal_ref": ch.get("proposal_ref") or "",
                        "stage": "pagamento" if closed else "proposta" if declined else stage, "ptype": ch.get("ptype") or "", "delivery_date": ch.get("delivery") or "",
                        "footage": p["folder"] if p["footage_n"] else "",
                        "note": ("Imported from a dropped folder: %s" % p["name"]) if "_dropped_projects" in p["folder"] else "Imported from %s" % p["folder"]}
                pid = arc_core.save_property_and_move(body)
                res["ref"], res["pid"] = body["ref"], pid
                ensure_client(body["owner_name"], body["owner_tax"])
                for d in ch.get("shoot_days") or []:
                    try:
                        arc_core.save_shoot_day(pid, {"day": d, "location": ""})
                    except ValueError:
                        pass
                n_doc = n_inv = n_ph = n_wait = 0
                filed_paths = []                               # originals that now live in the archive or the inbox
                for d in p["docs"]:
                    if d["type"] == "prop_other":              # the program could not tell what it is: it waits in the inbox for you
                        if _old_to_inbox(d["file"], pid, p["folder"]):
                            n_wait += 1
                            filed_paths.append(d["file"])
                            continue
                    if arc_file_copy(d["file"], {"family": "property", "property_id": pid, "doc_type": d["type"], "doc_date": d["date"] or date.today().isoformat(),
                                                 "note": os.path.basename(d["file"])}):
                        n_doc += 1
                        filed_paths.append(d["file"])
                    elif _old_to_inbox(d["file"], pid, p["folder"]):
                        n_wait += 1
                        filed_paths.append(d["file"])
                    else:
                        res["notes"].append("not filed: " + os.path.basename(d["file"]))
                for i in p["invoices"]:
                    f = {"family": "invoice", "kind": i["direction"], "doc_type": "invoice", "company_id": cid, "doc_date": i.get("date") or date.today().isoformat(),
                         "party_name": i.get("party") or (ch.get("client") if i["direction"] == "income" else "") or "?", "party_short": i.get("party") or "?",
                         "party_tax": i.get("party_tax") or (ch.get("client_tax") if i["direction"] == "income" else "") or "", "number": i.get("number") or "",
                         "total": i.get("amount") or "", "currency": i.get("currency") or body["currency"] or "", "vat": i.get("vat") or "",
                         "paid": closed, "atcud": i.get("atcud") or "", "property_id": pid}
                    try:
                        amt = float(str(i.get("amount") or "0").replace(",", "."))
                    except ValueError:
                        amt = 0
                    if amt < 5 and _old_to_inbox(i["file"], pid, p["folder"]):   # nothing read, or a figure that is surely not the total: you decide in the inbox
                        n_wait += 1
                        filed_paths.append(i["file"])
                        continue
                    if arc_file_copy(i["file"], f):
                        n_inv += 1
                        filed_paths.append(i["file"])
                        if amt < 5:
                            res["notes"].append("amount to check: " + os.path.basename(i["file"]) + (" (read as " + str(i.get("amount")) + ")" if i.get("amount") else " (no amount found)"))
                    elif _old_to_inbox(i["file"], pid, p["folder"]):
                        n_wait += 1
                        filed_paths.append(i["file"])
                    else:
                        res["notes"].append("invoice not filed: " + os.path.basename(i["file"]))
                if copy_photos:
                    for ph in p["photos"][:400]:
                        if arc_file_copy(ph, {"family": "property", "property_id": pid, "doc_type": "photos", "doc_date": date.today().isoformat(), "note": os.path.basename(ph)}):
                            n_ph += 1
                            filed_paths.append(ph)
                terms = ch.get("terms") if isinstance(ch.get("terms"), list) else p["terms"]
                if terms:
                    L = arc_core.PLAN_LABELS.get(lang, arc_core.PLAN_LABELS["en"])
                    arc_core.save_plan(pid, [{"label": L["Deposit"] if k == "signing" else L["Balance"] if k == "delivery" else L["Shoot"], "pct": str(pc), "due_kind": k}
                                             for pc, k in terms])
                if closed:
                    try:
                        when = sorted([d for d in (ch.get("shoot_days") or [])] + [i.get("date") for i in p["invoices"] if i.get("date")] +
                                      [ch.get("delivery") or ""])
                        when = [w for w in when if w]
                        arc_core.archive_process(pid, "done", lang, year=when[-1][:4] if when else None)
                    except Exception as e:
                        res["notes"].append("not closed: %r" % e)
                if declined:
                    try:
                        arc_core.archive_process(pid, "declined", lang, year=(p.get("last_year") or str(date.today().year)))
                    except Exception as e:
                        res["notes"].append("not archived as not accepted: %r" % e)
                for code, y, n in p["refs"]:            # the numbers already used are never given again
                    if code in s.get("numbering", {}):
                        if n >= int(s["numbering"][code]["next"]):
                            s["numbering"][code]["next"] = n + 1
                save("settings.json", s)
                res.update(ok=True, docs=n_doc, invoices=n_inv, photos=n_ph, inbox=n_wait)
                if delete_originals:
                    _old_delete(p, filed_paths + list(p.get("known_files") or []), res)
            except Exception as e:
                import traceback
                print("old project import:", traceback.format_exc(), flush=True)
                res["notes"].append(str(e) if isinstance(e, ValueError) else repr(e)[:160])
            OLDP["results"].append(res)
            OLDP["done"] += 1
        OLDP.update(status="done", now="")
        drop_root = os.path.join(DATA, "_dropped_projects")      # the copies of a dropped folder are filed now
        if os.path.isdir(drop_root):
            shutil.rmtree(drop_root, ignore_errors=True)
    except Exception:
        import traceback
        print("old projects import:", traceback.format_exc(), flush=True)
        OLDP.update(status="error", error="The import stopped. What was imported stays.")


def oldproj_status():
    o = dict(OLDP)
    if o.get("projects"):
        o["projects"] = [_old_public(p) for p in o["projects"]]
    return o


# ---------------------------------------------------------------- V3.0.3: old copies left by earlier versions
CLEAN = {"status": "idle"}
CLEAN_JUNK = ("thumbs.db", "desktop.ini", ".ds_store", "migration-report.txt")


def _inside(a, b):
    """True when folder a is b or inside b."""
    a, b = os.path.normcase(os.path.abspath(a)), os.path.normcase(os.path.abspath(b))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def cleanup_groups():
    """The folders earlier versions left behind: the archive, Inbox and Exports from before the move to Documents
    (V2.9.0 copied them and never removed the old ones), and the old archive set aside by V3.0.0 once it has moved.
    A folder in use is never one of them."""
    out = []
    in_use = (ARCHIVE, INBOX, EXPORTS)
    for kind, old in (("archive", DEFAULT_ARCHIVE), ("inbox", DEFAULT_INBOX), ("exports", DEFAULT_EXPORTS)):
        if os.path.isdir(old) and not any(_inside(old, u) or _inside(u, old) for u in in_use):
            out.append({"kind": kind, "path": old})
    before = os.path.join(ARCHIVE, "_Before V3.0.0")
    try:
        import arc_core
        migrated = bool(arc_core.get_settings().get("ps_migrated"))
    except Exception:
        migrated = False
    if migrated and os.path.isdir(before):
        out.append({"kind": "before", "path": before})
    return out


def _sha(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cleanup_scan():
    """Compares every file of the old copies with what the program uses now, by content. A file that is already
    there can go; a file found only in an old copy is kept (put back when the old copies are removed)."""
    CLEAN.clear()
    CLEAN.update(status="scanning", done=0, total=0)
    try:
        groups = cleanup_groups()
        files = []
        for g in groups:
            for base, dirs, fs in os.walk(g["path"]):
                for fn in fs:
                    files.append((g, os.path.join(base, fn)))
        if not files:
            CLEAN.update(status="none", groups=[])
            return
        CLEAN["total"] = len(files)
        known = set()
        try:
            import arc_core
            con = arc_core.db()
            try:
                known = {r[0] for r in con.execute("SELECT sha256 FROM documents WHERE COALESCE(sha256,'')<>''")}
            finally:
                con.close()
        except Exception as e:
            print("cleanup: archive hashes not read:", repr(e), flush=True)
        by_size = {}
        old_roots = [g["path"] for g in groups]
        for root in (ARCHIVE, INBOX, EXPORTS, os.path.join(os.path.dirname(ARCHIVE), "Recovered from old versions")):
            if not os.path.isdir(root):
                continue
            for base, dirs, fs in os.walk(root):
                dirs[:] = [d for d in dirs if not any(_inside(os.path.join(base, d), o) for o in old_roots)]
                for fn in fs:
                    p = os.path.join(base, fn)
                    try:
                        by_size.setdefault(os.path.getsize(p), []).append(p)
                    except OSError:
                        pass
        cur_hash = {}
        for g in groups:
            g.update(files=0, size=0, keep=[])
        for g, p in files:
            CLEAN["done"] += 1
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            g["files"] += 1
            g["size"] += size
            if size == 0 or os.path.basename(p).lower() in CLEAN_JUNK:
                continue
            same = by_size.get(size, [])
            if not same and not p.lower().endswith(FILE_TYPES_ARC):
                g["keep"].append(p)            # nothing of that size in use: certainly not there yet
                continue
            h = _sha(p)
            if h in known:
                continue
            found = False
            for q in same:
                if q not in cur_hash:
                    try:
                        cur_hash[q] = _sha(q)
                    except OSError:
                        cur_hash[q] = ""
                if cur_hash[q] == h:
                    found = True
                    break
            if not found:
                g["keep"].append(p)
        CLEAN.update(status="ready", groups=groups)
    except Exception as e:
        import traceback
        print("cleanup scan:", traceback.format_exc(), flush=True)
        CLEAN.update(status="error", error=repr(e)[:200])


FILE_TYPES_ARC = (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp")


def _free_name(folder, name):
    stem, ext = os.path.splitext(name)
    p, i = os.path.join(folder, name), 2
    while os.path.exists(p):
        p, i = os.path.join(folder, "%s (%d)%s" % (stem, i, ext)), i + 1
    return p


def to_recycle_bin(path):
    """Sends a folder to the Recycle Bin (Windows) or the Trash (Mac), so it can be put back. Windows asks first if
    the folder is too big for the Recycle Bin, instead of deleting it for good."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                        ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL), ("hNameMappings", ctypes.c_void_p),
                        ("lpszProgressTitle", wintypes.LPCWSTR)]
        op = SHFILEOPSTRUCTW(None, 3, os.path.abspath(path) + "\0", None, 0x40 | 0x10 | 0x400 | 0x4000, False, None, None)
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if r != 0 or op.fAnyOperationsAborted or os.path.exists(path):
            raise OSError("not moved to the Recycle Bin (code %s)" % r)
        return
    trash = os.path.expanduser("~/.Trash") if sys.platform == "darwin" else os.path.join(APP_DIR, "_trash")
    os.makedirs(trash, exist_ok=True)
    shutil.move(path, _free_name(trash, os.path.basename(path.rstrip("\\/"))))


def cleanup_run():
    """First puts back every file found only in an old copy (Inbox if the archive can read it, otherwise the folder
    Recovered from old versions next to the archive) and checks each copy, then sends the old copies to the Recycle
    Bin. If a file cannot be put back, nothing is removed."""
    groups = CLEAN.get("groups") or []
    CLEAN.update(status="cleaning", done=0, total=sum(len(g["keep"]) for g in groups))
    try:
        rec_root = os.path.join(os.path.dirname(ARCHIVE), "Recovered from old versions")
        kept = {"inbox": 0, "recovered": 0, "exports": 0}
        for g in groups:
            for p in g["keep"]:
                rel = os.path.relpath(p, g["path"])
                if g["kind"] == "exports":
                    dst = os.path.join(EXPORTS, "From old versions", rel)
                    k = "exports"
                elif p.lower().endswith(FILE_TYPES_ARC):
                    os.makedirs(INBOX, exist_ok=True)
                    dst = _free_name(INBOX, os.path.basename(p))
                    k = "inbox"
                else:
                    dst = os.path.join(rec_root, {"archive": "Archive", "inbox": "Inbox", "before": "Before V3.0.0"}[g["kind"]], rel)
                    k = "recovered"
                if os.path.exists(dst) and k != "inbox":
                    dst = _free_name(os.path.dirname(dst), os.path.basename(dst))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(p, dst)
                if os.path.getsize(dst) != os.path.getsize(p) or _sha(dst) != _sha(p):
                    raise OSError("copy check failed: " + p)
                kept[k] += 1
                CLEAN["done"] += 1
        removed, failed = [], []
        for g in groups:
            try:
                to_recycle_bin(g["path"])
                removed.append(g["path"])
            except Exception as e:
                failed.append("%s (%s)" % (g["path"], e))
        CLEAN.update(status="done", kept=kept, removed=removed, failed=failed, recovered=rec_root)
        print("cleanup:", kept, "removed", removed, "failed", failed, flush=True)
    except Exception as e:
        import traceback
        print("cleanup:", traceback.format_exc(), flush=True)
        CLEAN.update(status="error", error="Stopped, nothing was removed. " + repr(e)[:200])


@app.route("/api/cleanup")
def cleanup_api():
    c = dict(CLEAN)
    if c.get("groups"):
        c["groups"] = [{"kind": g["kind"], "path": g["path"], "files": g.get("files", 0), "size": g.get("size", 0),
                        "keep": len(g.get("keep", [])), "keep_names": [os.path.relpath(p, g["path"]) for p in g.get("keep", [])[:12]]}
                       for g in c["groups"]]
    return jsonify(c)


@app.route("/api/cleanup/run", methods=["POST"])
def cleanup_run_api():
    if CLEAN.get("status") != "ready":
        return jsonify(error="Nothing to clean."), 400
    threading.Thread(target=cleanup_run, daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/cleanup/scan", methods=["POST"])
def cleanup_scan_api():
    if CLEAN.get("status") in ("scanning", "cleaning"):
        return jsonify(ok=True)
    threading.Thread(target=cleanup_scan, daemon=True).start()
    return jsonify(ok=True)


ARC_DOC_TYPES = {"PROP": "proposta", "CLSHT": "call_sheet", "SHTLST": "shotlist", "PRPT": "relatorio_producao", "RLS": "release",
                 "LSA": "contrato", "AUD": "notas_audio"}
ARC_STATUS = {"open": "Open", "done": "Done", "withdrawn": "Archived", "declined": "Declined"}


def _arc():
    import arc_core as _c
    return _c


def arc_pid(project_id):
    """A project of the archive is written "a12" in the screens of this program (Documents, Billing)."""
    m = re.fullmatch(r"a(\d+)", str(project_id or "").strip())
    return int(m.group(1)) if m else 0


def arc_projects():
    if not ARC["port"]:
        return []
    import arc_core
    con = arc_core.db()
    try:
        out = []
        for p in arc_core.list_properties(con, include_closed=True):
            st = "Archived" if p.get("archived_year") and p["state"] == "done" else ARC_STATUS.get(p["state"], "Open")
            out.append({"id": "a%d" % p["id"], "ref": p["ref"], "title": p.get("address") or p["ref"], "client": p.get("owner_name") or "",
                        "client_tax": p.get("owner_tax") or "", "status": st, "stage": p.get("stage") or "", "currency": p.get("currency") or "", "fee": p.get("price") or ""})
        return out
    finally:
        con.close()


def arc_new_project(title, client="", client_tax="", proposal_ref="", fee="", currency=""):
    """A proposal made in Documents starts its project in the archive, at the stage Proposal sent."""
    import arc_core
    body = {"ref": arc_core.next_ref(), "address": (title or client or proposal_ref or "Project")[:120], "owner_name": client or "", "owner_tax": client_tax or "",
            "proposal_ref": proposal_ref or "", "price": fee or "", "price_src": ("proposal " + proposal_ref) if fee else "", "currency": (currency or "").upper()[:3], "business": "flip", "stage": "proposta"}
    pid = arc_core.save_property_and_move(body)
    con = arc_core.db()
    try:
        p = arc_core.get_property(con, pid)
    finally:
        con.close()
    if p:
        arc_core.make_process_folders(arc_core.get_settings(), p)
    return pid


def arc_records():
    """The invoices of the archive in the shape of the earlier records (for Taxes)."""
    import arc_core
    con = arc_core.db()
    try:
        cur = (con.execute("SELECT currency FROM companies ORDER BY id LIMIT 1").fetchone() or ["EUR"])[0] or "EUR"
        out = []
        for d in arc_core.rows(con.execute("SELECT * FROM documents WHERE removed=0 AND family='invoice'")):
            amt = arc_core._num(d.get("total"))
            if amt is None:
                continue
            vat = arc_core._num(d.get("vat"))
            out.append({"id": "a%d" % d["id"], "direction": "income" if d["kind"] == "income" else "expense", "date": d["doc_date"],
                        "party": d.get("party_name") or "", "party_tax": d.get("party_tax") or "", "number": d.get("number") or "",
                        "amount": "%.2f" % amt, "currency": (d.get("currency") or cur).upper(), "vat": "%.2f" % vat if vat is not None else "",
                        "category": d.get("category") or "", "project_id": "a%d" % d["property_id"] if d.get("property_id") else "",
                        "paid": bool(d.get("paid")), "sent": d.get("sent_at") or "", "file": d.get("rel_path") or "", "atcud": d.get("atcud") or ""})
        return out
    finally:
        con.close()


def arc_tax_alerts():
    """Tax deadlines of the next 14 days on the list of projects (they open the Taxes tab)."""
    s = get_settings()
    if not records.tax_profile_ok(s):
        return []
    if not s.get("tax_start"):
        s["tax_start"] = date.today().replace(day=1).isoformat()
    return [{"property_id": None, "kind": "tax", "ref": r["title"], "address": r["period"], "expires": r["due"], "left": r["days"],
             "state": "expired" if r["overdue"] else "soon"} for r in records.tax_upcoming(s)]


def arc_company_id():
    import arc_core
    con = arc_core.db()
    try:
        r = con.execute("SELECT id FROM companies ORDER BY id LIMIT 1").fetchone()
        return r[0] if r else None
    finally:
        con.close()


def arc_file_copy(path, f, number=""):
    """Files a copy of a file made by this program (a document from Documents, a payment notice from Billing) in the
    archive. The same number filed again (the document was made again) replaces the earlier copy."""
    if not ARC["port"] or not path or not os.path.exists(path):
        return None
    import arc_core
    import tempfile
    try:
        if number:
            con = arc_core.db()
            try:
                olds = [r[0] for r in con.execute("SELECT id FROM documents WHERE removed=0 AND number=? AND source='production-studio' AND "
                                                  "COALESCE(doc_type,'')=? AND family=?", (number, f.get("doc_type") or "", f.get("family") or "property"))]
            finally:
                con.close()
            for i in olds:
                try:
                    arc_core.remove_document(i, "replaced by a new version")
                except Exception as e:
                    print("archive: old copy not removed:", repr(e), flush=True)
        tmpd = tempfile.mkdtemp(prefix="ps_file_")
        tmp = os.path.join(tmpd, os.path.basename(path))
        shutil.copy2(path, tmp)
        r = arc_core.file_document(tmp, dict(f, number=number or f.get("number") or "", source="production-studio"), force=True)
        shutil.rmtree(tmpd, ignore_errors=True)
        return r
    except Exception as e:
        print("archive: could not file", os.path.basename(path), repr(e), flush=True)
        return None


def arc_migrate():
    """Once, on the first start of V3.0.0: everything the earlier Archive kept moves into the new one. The old folders
    are first set aside in "_Before V3.0.0" inside the archive folder (nothing is deleted), then every invoice, payment
    receipt, project, project file and generated document is filed again from there, with its project, supplier or
    client. A report of what moved and what could not is written next to the old folders."""
    import arc_core
    a = arc_core.get_settings()
    if a.get("ps_migrated"):
        return
    recs, projects = load("records.json", []), load("projects.json", [])
    docs, pfiles = load("docs.json", []), load("project_files.json", [])
    report, n = [], {"projects": 0, "invoices": 0, "receipts": 0, "files": 0, "docs": 0, "skipped": 0}
    old_root = os.path.join(ARCHIVE, "_Before V3.0.0")
    try:
        if recs or projects or pfiles:
            os.makedirs(old_root, exist_ok=True)
            for name in os.listdir(ARCHIVE):
                if name.startswith("_"):
                    continue
                shutil.move(os.path.join(ARCHIVE, name), os.path.join(old_root, name))
        old = lambda rel: os.path.join(old_root, *str(rel).split("/")) if rel else ""
        ids = {}
        st_map = {"Open": ("open", ""), "Done": ("done", ""), "Archived": ("done", "x")}
        for p in sorted(projects, key=lambda x: x.get("created") or ""):
            try:
                body = {"ref": arc_core.next_ref(), "address": p.get("title") or "Project", "owner_name": p.get("client") or "", "business": "flip",
                        "stage": "proposta", "note": p.get("notes") or "", "budget_total": p.get("budget") or "", "currency": p.get("currency") or ""}
                pid = arc_core.save_property_and_move(body)
                ids[p["id"]] = pid
                state, arch = st_map.get(p.get("status"), ("open", ""))
                if state == "done":
                    try:
                        arc_core.archive_process(pid, "done", (get_settings().get("ui_lang") or "en")[:2])
                    except Exception as e:
                        report.append("project %s: not closed (%r)" % (p.get("title"), e))
                n["projects"] += 1
            except Exception as e:
                report.append("project %s: %r" % (p.get("title"), e))
        cid = arc_company_id()
        by_rec = {}
        for r in recs:
            path = old(r.get("file"))
            if not path or not os.path.exists(path):
                n["skipped"] += 1
                report.append("invoice %s %s %s: no file, kept only in the old list" % (r.get("date"), r.get("party"), r.get("number")))
                continue
            f = {"family": "invoice", "kind": "income" if r.get("direction") == "income" else "expense", "doc_type": "invoice", "company_id": cid,
                 "doc_date": r.get("date") or date.today().isoformat(), "party_name": r.get("party") or "?", "party_short": r.get("party") or "?",
                 "party_tax": r.get("party_tax") or "", "number": r.get("number") or "", "total": r.get("amount") or "", "currency": r.get("currency") or "",
                 "vat": r.get("vat") or "", "category": r.get("category") or "", "paid": bool(r.get("paid")), "note": r.get("description") or "",
                 "atcud": r.get("atcud") or "", "property_id": ids.get(r.get("project_id")) or None}
            res = arc_file_copy(path, f)
            if not res or not res.get("id"):
                report.append("invoice %s %s %s: could not be filed" % (r.get("date"), r.get("party"), r.get("number")))
                continue
            by_rec[r["id"]] = res["id"]
            n["invoices"] += 1
            if r.get("sent"):
                con = arc_core.db()
                try:
                    con.execute("UPDATE documents SET sent_at=? WHERE id=?", (r["sent"], res["id"]))
                    con.commit()
                finally:
                    con.close()
            pp = old(r.get("payment_file"))
            if pp and os.path.exists(pp):
                g = {"family": "property", "doc_type": "comprovativo", "pay_dir": "in" if r.get("direction") == "income" else "out", "company_id": cid,
                     "party_name": r.get("party") or "?", "party_short": r.get("party") or "?", "party_tax": r.get("party_tax") or "", "total": r.get("amount") or "",
                     "currency": r.get("currency") or "", "doc_date": r.get("paid_date") or r.get("date"), "pays_id": res["id"],
                     "property_id": ids.get(r.get("project_id")) or None}
                if arc_file_copy(pp, g):
                    n["receipts"] += 1
                else:
                    report.append("payment receipt of %s %s: could not be filed" % (r.get("party"), r.get("number")))
        for f0 in pfiles:
            pid = ids.get(f0.get("project_id"))
            path = old(f0.get("file"))
            if not pid or not path or not os.path.exists(path):
                report.append("project file %s: no project or no file" % f0.get("name"))
                continue
            ext = os.path.splitext(path)[1].lower()
            if ext not in (".pdf", ".docx", ".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff"):
                report.append("project file %s: kind of file not kept by the archive (it stays in _Before V3.0.0)" % f0.get("name"))
                continue
            if arc_file_copy(path, {"family": "property", "property_id": pid, "doc_type": "prop_other", "doc_date": (f0.get("added") or "")[:10] or date.today().isoformat(),
                                    "note": f0.get("note") or f0.get("name") or ""}):
                n["files"] += 1
        for d in docs:
            pid = ids.get(d.get("project_id"))
            if pid:
                d["project_id"] = "a%d" % pid
                path = os.path.join(DOCS, d.get("file") or "")
                if d.get("code") in ARC_DOC_TYPES and os.path.exists(path):
                    if arc_file_copy(path, {"family": "property", "property_id": pid, "doc_type": ARC_DOC_TYPES[d["code"]],
                                            "doc_date": (d.get("saved") or "")[:10] or date.today().isoformat(), "note": d.get("label") or ""}, d.get("number") or ""):
                        n["docs"] += 1
        save("docs.json", docs)
        inv = load("invoices.json", [])
        for h in inv:
            if ids.get(h.get("project_id")):
                h["project_id"] = "a%d" % ids[h["project_id"]]
        save("invoices.json", inv)
        con = arc_core.db()
        try:
            for c in load("clients.json", []) + load("suppliers.json", []):
                tax = c.get("vat") or c.get("uid") or c.get("tax") or ""
                if c.get("name") and tax and arc_core.normalize_tax(tax):
                    try:
                        arc_core.party_save(arc_core._party_key(tax, c["name"]), c["name"], tax=tax, apply=False)
                    except Exception:
                        pass
        finally:
            con.close()
    except Exception as e:
        import traceback
        traceback.print_exc()
        report.append("stopped: %r" % e)
    a = arc_core.get_settings()
    a["ps_migrated"] = date.today().isoformat()
    a["ps_migration"] = n
    arc_core.save_settings(a)
    if os.path.isdir(old_root):
        with open(os.path.join(old_root, "migration-report.txt"), "w", encoding="utf-8") as fh:
            fh.write("Production Studio V3.0.0 moved the archive on %s\n%s\n\n%s\n" % (date.today().isoformat(), json.dumps(n), "\n".join(report) or "Everything moved."))
    print("archive migration:", n, len(report), "notes", flush=True)


# ---------------------------------------------------------------- V3.11.0: backups, update finder, notifications, accountant bundle, mileage
BACKUP = {"running": False, "last_error": ""}


def backup_cfg():
    s = get_settings()
    folder = (s.get("backup_folder") or "").strip() or os.path.join(EXPORTS, "backups")
    return {"every": s.get("backup_every") or "weekly", "folder": folder, "keep": max(1, int(s.get("backup_keep") or 7)),
            "last": s.get("backup_last") or "", "files": bool(s.get("backup_files", False))}


def backup_list(folder):
    try:
        names = sorted((n for n in os.listdir(folder) if n.startswith("ProductionStudio-backup-") and n.endswith(".zip")), reverse=True)
    except OSError:
        return []
    return [{"name": n, "size": os.path.getsize(os.path.join(folder, n)), "path": os.path.join(folder, n)} for n in names]


def backup_run():
    """Zips the data and the archive database into the backup folder and keeps the newest N."""
    if BACKUP["running"]:
        return {"ok": False, "error": "A backup is already running."}
    BACKUP["running"] = True
    try:
        cfg = backup_cfg()
        os.makedirs(cfg["folder"], exist_ok=True)
        name = "ProductionStudio-backup-%s.zip" % datetime.now().strftime("%Y-%m-%d_%H%M%S")
        job = {"kind": "export", "status": "working", "done": 0, "total": 0, "now": "", "path": os.path.join(cfg["folder"], name), "failed": [], "files": cfg["files"]}
        _mv_export_run(job)
        if job.get("status") == "error" or not os.path.exists(job["path"]):
            BACKUP["last_error"] = str(job.get("error") or "The backup could not be written.")
            return {"ok": False, "error": BACKUP["last_error"]}
        for old in backup_list(cfg["folder"])[cfg["keep"]:]:
            try:
                os.remove(old["path"])
            except OSError:
                pass
        with lock:
            st = load("settings.json", {})
            st["backup_last"] = datetime.now().isoformat(timespec="minutes")
            save("settings.json", st)
        BACKUP["last_error"] = ""
        _arc_backup_mark(last=datetime.now().isoformat(timespec="minutes"))
        return {"ok": True, "name": name, "path": job["path"]}
    except Exception as e:
        BACKUP["last_error"] = str(e)[:200]
        return {"ok": False, "error": BACKUP["last_error"]}
    finally:
        BACKUP["running"] = False


def _arc_backup_mark(last=None, every=None):
    """The archive screens show the same backup: its last time and whether the automatic backup is on."""
    if not ARC["port"]:
        return
    try:
        import arc_core
        ch = {}
        if last:
            ch["last_backup"] = last
        if every is not None:
            ch["auto_backup"] = every
        if ch:
            st = arc_core.get_settings(); st.update(ch); arc_core.save_settings(st)
    except Exception as e:
        print("backup mark:", repr(e), flush=True)


def backup_due():
    cfg = backup_cfg()
    if cfg["every"] == "off":
        return False
    if not cfg["last"]:
        return True
    try:
        age = datetime.now() - datetime.fromisoformat(cfg["last"])
    except ValueError:
        return True
    return age.days >= (1 if cfg["every"] == "daily" else 7)


def backup_loop():
    time.sleep(90)
    while True:
        try:
            if backup_due():
                r = backup_run()
                print("auto backup:", r, flush=True)
        except Exception as e:
            print("auto backup failed:", repr(e), flush=True)
        time.sleep(1800)


@app.route("/api/backup")
def backup_state():
    cfg = backup_cfg()
    return jsonify(cfg=cfg, list=backup_list(cfg["folder"])[:10], running=BACKUP["running"], error=BACKUP["last_error"])


@app.route("/api/backup/save", methods=["POST"])
def backup_save():
    d = jbody()
    if d.get("every") not in ("off", "daily", "weekly"):
        return jsonify(error="Choose off, daily or weekly."), 400
    try:
        keep = int(d.get("keep") or 7)
        if not 1 <= keep <= 60:
            raise ValueError
    except ValueError:
        return jsonify(error="Keep a number of backups from 1 to 60."), 400
    folder = str(d.get("folder") or "").strip().strip('"')
    if folder:
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as e:
            return jsonify(error="That folder cannot be used: " + str(e)[:80]), 400
    with lock:
        st = load("settings.json", {})
        st.update(backup_every=d["every"], backup_keep=keep, backup_folder=folder, backup_files=bool(d.get("files")))
        save("settings.json", st)
    _arc_backup_mark(every=d["every"])
    return jsonify(ok=True)


@app.route("/api/backup/run", methods=["POST"])
def backup_now():
    r = backup_run()
    return (jsonify(r), 200) if r.get("ok") else (jsonify(r), 400)


def _ver_tuple(v):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(v))
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def _update_dirs():
    """Folders where a downloaded UPDATE zip may be: the usual three, the same folders inside OneDrive or iCloud
    (Windows and Mac often move Desktop, Documents and Downloads there) and the folders Windows says are the user's own."""
    home = os.path.expanduser("~")
    names = ("Downloads", "Desktop", "Documents")
    out = [os.path.join(home, n) for n in names]
    try:
        for e in os.listdir(home):
            if e.lower().startswith("onedrive"):
                out += [os.path.join(home, e, n) for n in names]
        out += [os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs", n) for n in names]
    except OSError:
        pass
    if os.name == "nt":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
            for v in ("{374DE290-123F-4565-9164-39C4925E467B}", "Desktop", "Personal"):
                try:
                    out.append(os.path.expandvars(winreg.QueryValueEx(k, v)[0]))
                except OSError:
                    pass
        except Exception:
            pass
    seen, res = set(), []
    for d in out:
        key = os.path.normcase(os.path.abspath(d))
        if key not in seen and os.path.isdir(d):
            seen.add(key); res.append(d)
    return res


def update_candidates():
    """UPDATE zips of a newer version in Downloads, Desktop and Documents (also inside OneDrive and iCloud)."""
    out = []
    for base in _update_dirs():
        try:
            names = os.listdir(base)
        except OSError:
            continue
        for n in names:
            m = re.fullmatch(r"Production[ _-]?Studio[ _-]*V?(\d+\.\d+\.\d+)[ _-]*UPDATE(?:[ _-]*\(\d+\)|[ _-]+\d+|[ _-]*copy)?(?:\.zip)+", n, re.I)
            if m and _ver_tuple(m.group(1)) > _ver_tuple(VERSION):
                out.append({"name": n, "version": m.group(1), "path": os.path.join(base, n)})
    out.sort(key=lambda x: _ver_tuple(x["version"]), reverse=True)
    return out[:3]


@app.route("/api/update/found")
def update_found():
    return jsonify(found=update_candidates(), version=VERSION, looked=_update_dirs())


@app.route("/api/update/file")
def update_file():
    name = request.args.get("name", "")
    hit = next((c for c in update_candidates() if c["name"] == name), None)
    if not hit:
        return jsonify(error="That update file is not available."), 404
    return send_file(hit["path"], mimetype="application/zip")


@app.route("/api/notify")
def notify_api():
    """What needs attention now: the alerts of the projects, the money, a backup that failed, an update waiting."""
    items = []
    if ARC["port"]:
        try:
            import arc_core
            con = arc_core.db()
            try:
                items = arc_core.investor_alerts(con, arc_core.get_settings(), date.today())
            finally:
                con.close()
        except Exception as e:
            print("notify:", repr(e), flush=True)
    upd = update_candidates()
    return jsonify(alerts=items, update=upd[0] if upd else None, backup_error=BACKUP["last_error"], count=len(items) + (1 if upd else 0) + (1 if BACKUP["last_error"] else 0))


@app.route("/api/studio/bundle", methods=["POST"])
def studio_bundle():
    """The invoices of one month (issued and received) in one zip with a list, for the accountant."""
    d = jbody()
    try:
        y, m = int(d.get("year")), int(d.get("month"))
        if not (2000 <= y <= 2100 and 1 <= m <= 12):
            raise ValueError
    except (TypeError, ValueError):
        return jsonify(error="Choose a year and a month."), 400
    if not ARC["port"]:
        return jsonify(error="The archive is not running."), 400
    import arc_core
    ym = "%04d-%02d" % (y, m)
    ids = [x["id"] for x in arc_core.list_invoices() if str(x.get("doc_date") or "").startswith(ym)]
    if not ids:
        return jsonify(error="No invoices dated in that month."), 400
    try:
        r = arc_core.invoices_zip(ids, ym)
    except Exception as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, count=len(ids), **{k: v for k, v in (r or {}).items() if k in ("path", "files", "missing", "folder")})


@app.route("/api/studio/reveal", methods=["POST"])
def studio_reveal():
    p = str(jbody().get("path") or "")
    target = p if os.path.isdir(p) else os.path.dirname(p)
    if not os.path.isdir(target):
        return jsonify(error="Folder not found."), 404
    return _open_path(target)


@app.route("/api/studio/trips")
def studio_trips():
    if not ARC["port"]:
        return jsonify(trips=[], km=0, value=0, rate=0)
    import arc_core
    return jsonify(arc_core.trips_list(None, request.args.get("year") or None))


@app.route("/api/studio/trips.csv")
def studio_trips_csv():
    import arc_core, csv as _csv
    year = request.args.get("year") or None
    t = arc_core.trips_list(None, year)
    buf = io.StringIO()
    w = _csv.writer(buf, delimiter=";")
    w.writerow(["date", "project", "from", "to", "km", "round trip", "km total", "rate", "value", "note"])
    for r in sorted(t["trips"], key=lambda x: x["day"]):
        w.writerow([r["day"], r["ref"], r["from_place"], r["to_place"], str(r["km"]).replace(".", ","), "yes" if r["round_trip"] else "", str(r["km_total"]).replace(".", ","),
                    str(t["rate"]).replace(".", ","), ("%.2f" % r["value"]).replace(".", ","), r["note"]])
    w.writerow(["total", "", "", "", "", "", str(t["km"]).replace(".", ","), "", ("%.2f" % t["value"]).replace(".", ","), ""])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=mileage_%s.csv" % (year or "all")})


@app.route("/api/docfill/<code>/<pid>")
def docfill_api(code, pid):
    """V3.11.0: what a project fills into a call sheet or a shotlist (days, crew, kit, locations, deliverables)."""
    if not ARC["port"] or not arc_pid(pid) or code not in ("CLSHT", "SHTLST"):
        return jsonify(fill={})
    try:
        import arc_core
        return jsonify(fill=arc_core.docfill(arc_pid(pid), code))
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.route("/api/arc")
def arc_api():
    return jsonify(port=ARC["port"], error=ARC["error"], starting=bool(ARC.get("starting")))


@app.route("/api/arc/start", methods=["POST"])
def arc_restart_api():
    if not ARC["port"]:
        arc_start()
    return jsonify(port=ARC["port"], error=ARC["error"], starting=bool(ARC.get("starting")))


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def perf(label):
    """V4.3.3: one line per step of the start in startup_times.txt (next to studio.log): seconds since the program began."""
    try:
        t = time.time() - float(os.environ.get("PS_T0") or time.time())
        with open(os.path.join(APP_DIR, "startup_times.txt"), "a", encoding="utf-8") as f:
            f.write("%6.2fs  %s\n" % (t, label))
    except Exception:
        pass


def serve(port):
    import logging
    perf("shell server thread started")
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    auto_home()
    try:
        arc_start()
    except Exception as e:             # the rest of the program works without the archive
        import traceback
        print("archive engine did not start:", repr(e), flush=True)
        traceback.print_exc()
    threading.Thread(target=backup_loop, daemon=True).start()
    try:                                # V4.6.0: the blank stationery is made once per version, in the Templates folder
        stamp = os.path.join(TEMPLATES, ".version")
        if get_settings().get("setup_done") and (not os.path.exists(stamp) or open(stamp).read().strip() != VERSION):
            write_stationery()
            with open(stamp, "w") as f:
                f.write(VERSION)
        if get_settings().get("scan_watch"):         # the small script is rewritten after an update, so it always matches the program
            scan_helper_install()
    except Exception as e:
        print("stationery not written:", repr(e), flush=True)
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, threaded=True)


def wait_ready(port, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
            return True
        except OSError:
            time.sleep(0.2)
    return False


def message(text):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, "Production Studio", 0x10)
    else:
        print(text)


def find_chrome():
    if os.name == "nt":
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                p = os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")
                if os.path.exists(p):
                    return p
        return None
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if sys.platform == "darwin" and os.path.exists(mac):
        return mac
    return shutil.which("google-chrome") or shutil.which("chromium")


def chrome_window(url):
    chrome = find_chrome()
    if not chrome:
        return False
    subprocess.Popen([chrome, f"--app={url}", f"--user-data-dir={os.path.join(DATA, 'window_profile')}",
                      "--window-size=1400,900", "--no-first-run", "--no-default-browser-check"]).wait()
    return True


def selftest():
    """V3.11.0: `ProductionStudio --selftest` starts the program without a window, uses the main parts the way a person would
    (pages, languages, Word documents, the archive, the price list) and exits 0 only when all of them work. The build
    runs it on the finished Windows and Mac programs, so a package that starts but is missing a file never gets published."""
    import urllib.request
    lines, bad = [], []

    def step(name, fn):
        try:
            r = fn()
            ok = r is not False
        except Exception as e:
            ok, r = False, repr(e)
        lines.append(("ok    " if ok else "FAIL  ") + name + ("" if ok else " -> " + str(r)[:200]))
        if not ok:
            bad.append(name)

    port = free_port()
    threading.Thread(target=serve, args=(port,), daemon=True).start()
    if not wait_ready(port):
        lines.append("FAIL  the program did not start"); bad.append("start")
    else:
        base = f"http://127.0.0.1:{port}"
        get = lambda u, t=60: urllib.request.urlopen(base + u, timeout=t).read()
        post = lambda u, b: json.loads(urllib.request.urlopen(urllib.request.Request(base + u, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=90).read() or b"{}")
        step("main page", lambda: b"Production Studio" in get("/"))
        step("version", lambda: VERSION in get("/api/version").decode())
        step("document types", lambda: len(json.loads(get("/api/doctypes"))["codes"]) >= 7)
        step("languages", lambda: all(len(json.loads(get("/api/language/" + c)).get("strings", {})) > 50 for c in ("pt", "fr", "es")))
        step("price list", lambda: "rows" in json.loads(get("/api/pricelist")))
        for _ in range(60):
            if ARC.get("port"):
                break
            time.sleep(0.5)
        step("archive engine", lambda: bool(ARC.get("port")))
        if ARC.get("port"):
            ab = f"http://127.0.0.1:{ARC['port']}"
            step("archive page and script", lambda: b"<html" in urllib.request.urlopen(ab + "/", timeout=30).read().lower() and len(urllib.request.urlopen(ab + "/static/arc_i18n.js", timeout=30).read()) > 1000)
            step("archive state", lambda: isinstance(json.loads(urllib.request.urlopen(ab + "/api/state", timeout=30).read()), dict))
        def make_doc():
            r = post("/api/doc/PROP", {"client": "Self test", "project_title": "Self test", "language": "English", "currency": "EUR", "total": "100",
                                       "pack": [{"name": "Test", "detail": "", "qty": "1", "price": "100", "line": "100"}]})
            return bool(r.get("file")) and os.path.exists(os.path.join(DOCS, r["file"]))
        step("a Word document is built", make_doc)
        step("fonts are packaged", lambda: any(n.endswith(".ttf") for n in os.listdir(os.path.join(RES_DIR, "static", "fonts"))))
    out = "\n".join(lines) + ("\nSELFTEST FAILED: " + ", ".join(bad) if bad else "\nSELFTEST OK") + "\n"
    try:
        with open(os.path.join(APP_DIR, "selftest.txt"), "w", encoding="utf-8") as f:
            f.write(out)
    except Exception:
        pass
    try:
        print(out, flush=True)
    except Exception:
        pass
    os._exit(1 if bad else 0)


def main():
    if "--selftest" in sys.argv:
        selftest()
    try:
        open(os.path.join(APP_DIR, "startup_times.txt"), "w", encoding="utf-8").write("Production Studio V%s start, %s\n" % (VERSION, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    except Exception:
        pass
    perf("program code loaded (everything imported)")
    wait_for_previous()
    perf("previous copy gone")
    if getattr(sys, "frozen", False) or sys.stdout is None:
        sys.stdout = sys.stderr = open(os.path.join(APP_DIR, "studio.log"), "a", encoding="utf-8", buffering=1)
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    threading.Thread(target=serve, args=(port,), daemon=True).start()
    if not wait_ready(port):
        message("The program could not start. Details are in studio.log next to the program.")
        sys.exit(1)
    perf("shell answers on its port")
    shown = False
    try:
        import webview
        perf("webview imported")
        WINDOW["w"] = webview.create_window("Production Studio V" + VERSION, url, width=1400, height=900, min_size=(1000, 650), maximized=True, background_color="#000000")
        if "arc_app" in sys.modules:          # the archive asks this window for its save and open dialogs
            sys.modules["arc_app"].WINDOW["w"] = WINDOW["w"]
        perf("window created, starting it")
        webview.start(gui="edgechromium" if os.name == "nt" else None)
        shown = True
    except Exception as e:
        print("Own window not available:", repr(e))
    if not shown:
        shown = chrome_window(url)
    if not shown:
        webbrowser.open(url)
        print("The program is open in your browser. Close this window to quit.", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    os._exit(0)


if __name__ == "__main__":
    main()
