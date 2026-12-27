import base64
import csv
import io
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import sys
import threading
import mimetypes
import time
import webbrowser
from datetime import date, timedelta

from flask import Flask, Response, jsonify, render_template, request, send_file

import arc_core as core
import arc_contracts as contracts
import arc_agreements as agreements
import arc_lookup as lk
import arc_readers as readers

def _own_status():
    """Production Studio decides whether its update folder is in use (PS_UPDATE_OK, set by app.py)."""
    upd = os.path.join(core.APP_DIR, "update")
    active = os.environ.get("PS_UPDATE_OK") == "1" and os.path.isdir(upd)
    return (upd if active else ""), {"active": active}


UPDATE_DIR, STATUS = _own_status()
app = Flask(__name__, template_folder=os.path.join(core.RES_DIR, "templates"), static_folder=None)
app.json.sort_keys = False
if UPDATE_DIR and os.path.isdir(os.path.join(UPDATE_DIR, "templates")):
    from jinja2 import ChoiceLoader, FileSystemLoader
    app.jinja_loader = ChoiceLoader([FileSystemLoader(os.path.join(UPDATE_DIR, "templates")), app.jinja_loader])


@app.route("/static/<path:name>")
def static_files(name):
    """Files in update/static replace the built-in ones while an update is active."""
    for base in ([os.path.join(UPDATE_DIR, "static")] if UPDATE_DIR else []) + [os.path.join(core.RES_DIR, "static")]:
        p = os.path.abspath(os.path.join(base, name))
        if p.startswith(os.path.abspath(base)) and os.path.isfile(p):
            return send_file(p, max_age=0)
    return "", 404
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024 * 1024     # V3.2: videos dropped on a process (larger ones: the file picker)
WINDOW = {"w": None}
# The version people see: V<major>.<minor>.<fix>. Major: a new generation of the program. Minor: new features.
# Fix: corrections only. Raised by hand for every release; the build date below it is set automatically.
APP_VERSION = "1.6.2"
read_cache = {}
uploads_for = {}       # inbox file name -> process it was dropped into (a drop inside a process screen)


def old_inbox_path(s=None):
    return os.path.join(core.library(s), "_archive", "inbox_old.json")


def old_inbox_load(s=None):
    """Inbox files that came from an old project import and wait for a decision: file name -> project id. Kept on disk, so a restart does not lose it."""
    try:
        with open(old_inbox_path(s), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def old_inbox_save(d, s=None):
    p = old_inbox_path(s)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, p)


def old_inbox_add(name, pid, hint=""):
    """Used by the old project import: a file it is not sure of waits in the inbox, tied to the project it created."""
    d = old_inbox_load()
    d[os.path.basename(name)] = int(pid)
    old_inbox_save(d)
    if hint:
        path_hint[os.path.basename(name)] = hint


def err(key, code=400, **extra):
    return jsonify(error=key, **extra), code


# ---------------------------------------------------------------- pages and fonts

@app.route("/")
def index():
    r = Response(render_template("arc_index.html", v=APP_VERSION + "-" + (current_build() or "0")))
    r.headers["Cache-Control"] = "no-store"
    return r


@app.after_request
def no_cache(resp):
    """The window must never keep an old copy of the screens or translations after an update."""
    if request.path.startswith(("/static/", "/api/", "/user-fonts.css")):
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


def _font_family(path):
    import struct
    try:
        with open(path, "rb") as f:
            head = f.read(12)
            if head[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                return None
            n = struct.unpack(">H", head[4:6])[0]
            table = None
            for _ in range(n):
                rec = f.read(16)
                if rec[:4] == b"name":
                    table = struct.unpack(">II", rec[8:16])
            if not table:
                return None
            f.seek(table[0])
            data = f.read(table[1])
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
        return names.get(1), names.get(2, "Regular")
    except Exception:
        return None


@app.route("/user-fonts.css")
def user_fonts_css():
    """Fonts put in the 'fonts' folder next to the program override the bundled ones (for example a licensed Calibri)."""
    css = []
    try:
        for fn in sorted(os.listdir(core.USER_FONTS)):
            if fn.lower().endswith((".ttf", ".otf")):
                info = _font_family(os.path.join(core.USER_FONTS, fn))
                if info and info[0]:
                    bold = "bold" in (info[1] or "").lower()
                    italic = "italic" in (info[1] or "").lower()
                    css.append("@font-face{font-family:'%s';src:url('/user-font/%s');font-weight:%s;font-style:%s}"
                               % (info[0].replace("'", ""), fn, 700 if bold else 400, "italic" if italic else "normal"))
    except OSError:
        pass
    return Response("\n".join(css), mimetype="text/css")


@app.route("/user-font/<name>")
def user_font(name):
    return send_file(os.path.join(core.USER_FONTS, os.path.basename(name)))


# ---------------------------------------------------------------- state and settings

def safe(fn, *a):
    try:
        return fn(*a)
    except Exception:
        return ""


def state():
    s = core.get_settings()
    safe(contracts.list_templates, s)      # templates with their defaults (kinds, bold, header) for the screen
    base = {"settings": s, "library": core.library(s), "inbox": core.inbox_dir(s), "export_dir": core.export_dir(s),
            "data_dir": core.APP_DIR, "fonts_dir": core.USER_FONTS, "program": STATUS, "update_dir": os.path.join(core.APP_DIR, "update"),
            "can_install": can_install(), "installed": is_installed(), "install_target": install_target() if can_install() else "",
            "folder_words": core.folder_words(s), "ia_inbox": core.ia_inbox(s), "ocr": readers.ocr_status(), "heic": core.HEIC_OK,
            "has_logo": bool(safe(lambda: os.path.exists(contracts.logo_path(s)))),
            "video_ext": core.VIDEO_EXT, "image_ext": core.IMAGE_EXT, "raw_ext": core.RAW_EXT, "next_ref": safe(core.next_ref, s), "next_refs": safe(core.next_refs, s) or {},
            "businesses": core.businesses(s),
            "ref_prefix_used": safe(core.ref_prefix, s), "sources": contracts.SOURCES, "person_extra": core.PERSON_EXTRA, "exp_cats": core.EXP_CATS, "exp_cat_names": core.EXP_CAT_NAMES,
            "handlers": core.HANDLERS, "default_handlers": core.DEFAULT_HANDLERS, "providers": core.PROVIDERS, "unit_kinds": core.UNIT_KINDS,
            "al_channels": core.AL_CHANNELS, "imt_modes": core.IMT_MODES, "payment_means": core.PAYMENT_MEANS,
            "quarter_now": core.current_quarter(), "quarter_prev": core.previous_quarter(),
            "build_label": build_label(current_build(), s.get("date_format", "DMY")), "version": version_label()}
    problem = core.library_problem(s)
    if problem:                                   # the screen asks for another folder instead of failing silently
        print("Archive folder not writable:", problem, flush=True)
        return dict(base, library_error=problem, companies=[], years=[], backup_age=None)
    con = core.db(s)
    try:
        core.ensure_default_company(con, s.get("ui_lang") or "en")
        core.sync_company(con, s)
        comps = core.companies(con)
        years = core.years_available(con)
        counts = {r[0]: r[1] for r in con.execute("SELECT company_id, COUNT(*) FROM documents WHERE removed=0 GROUP BY company_id")}
        parties, cats = core.known_parties(con), core.known_categories(con)
        people_brief = [{"name": r[0], "tax": r[1] or ""} for r in con.execute("SELECT name, tax FROM people WHERE COALESCE(name,'')<>'' ORDER BY name")]
    finally:
        con.close()
    for c in comps:
        c["count"] = counts.get(c["id"], 0)
    return dict(base, library_error="", companies=comps, years=years, backup_age=core.backup_age_days(s), parties=parties,
                people_brief=people_brief, categories=cats, doc_types=core.doc_types_for(s), doc_spec=core.DOC_SPEC, markets=core.markets_of(s), **property_state(s))


renewal_checked = [""]


def property_state(s):
    """The properties with how complete their documents are, the alerts, and the lists the screens need."""
    if renewal_checked[0] != time.strftime("%Y-%m-%d %H"):       # renewal tasks: checked once an hour, not on every screen update
        renewal_checked[0] = time.strftime("%Y-%m-%d %H")
        try:
            core.renewal_tasks(s)
        except Exception as e:
            print("renewal tasks:", repr(e), flush=True)
    con = core.db(s)
    try:
        props = core.list_properties(con)
        for p in props:
            p["summary"] = core.property_summary(s, con, p)
            if p["state"] == "open" and not p.get("archived_year"):
                p["money"] = core.finance_brief(con, p, s)
            p["handlers_now"] = core.handlers_of(p, s)
    finally:
        con.close()
    lang = s.get("ui_lang") or "pt"
    return {"properties": props, "alerts": core.alerts(s), "prop_types": [x for x in core.PROP_TYPES if x[0] != "videos"], "stages": core.STAGES,
            "stage_names": core.STAGE_NAMES, "home_map": core.HOME_MAP, "all_stages": core.ALL_STAGES, "roles": core.ROLES, "check_keys": core.CHECK_KEYS,
            "stage_docs": {st: core.stage_docs(s, st) for st in core.ALL_STAGES}, "default_stage_docs": core.STAGE_DOCS,
            "stage_tasks": {st: core.stage_tasks(s, st) for st in core.ALL_STAGES},
            "default_stage_tasks": core.STAGE_TASKS.get(lang, core.STAGE_TASKS["en"]),
            "prop_words": core.prop_words(s), "prop_words_all": core.PROP_WORDS, "prop_type_names": core.PROP_TYPE_NAMES,
            "users": s.get("users") or [], "current_user": core.current_user(s),
            "rental_alerts": safe(core.rental_alerts) or {"late": 0, "lease": 0}, "rent_cats": core.RENT_MOVE_CATS,
            "rentals_brief": safe(rentals_brief) or [], "project_types": core.project_types(s), "due_kinds": core.DUE_KINDS}


def rentals_brief():
    con = core.db()
    try:
        return core.rows(con.execute("SELECT r.id, r.ref, r.address, r.property_id, r.unit_kind, r.unit_name, r.rent, r.start, r.end_date, "
                                     "p.name AS tenant FROM rentals r LEFT JOIN people p ON p.id=r.tenant_id WHERE r.active=1 ORDER BY r.ref"))
    finally:
        con.close()


def _studio_perf(label):
    try:
        sys.modules["__main__"].perf(label) if hasattr(sys.modules["__main__"], "perf") else sys.modules["studio"].perf(label)
    except Exception:
        pass


_FIRST = {"state": True}


@app.route("/api/perf", methods=["POST"])
def perf_mark():
    _studio_perf("screen: " + str((request.get_json(silent=True) or {}).get("m", ""))[:80])
    return jsonify(ok=True)


@app.route("/api/state")
def state_api():
    t0 = time.time()
    first = _FIRST["state"]
    stop = []
    seen = {}
    if first:                                       # V4.3.6: the first screen update is sampled every 50 ms (where is the program right now?) and the result goes to startup_times.txt
        me = threading.get_ident()

        def sample():
            try:
                while not stop:
                    fr = sys._current_frames().get(me)
                    chain = []
                    while fr is not None and len(chain) < 40:
                        chain.append("%s:%d %s" % (os.path.basename(fr.f_code.co_filename), fr.f_lineno, fr.f_code.co_name))
                        fr = fr.f_back
                    if chain:
                        key = " < ".join(chain[:6])
                        seen[key] = seen.get(key, 0) + 1
                    time.sleep(0.05)
            except Exception:
                pass
        try:
            threading.Thread(target=sample, daemon=True).start()
        except Exception:
            pass
    out = jsonify(state())
    stop.append(1)
    took = time.time() - t0
    if first:
        _FIRST["state"] = False
        _studio_perf("archive: first screen update took %.2fs" % took)
        try:
            for k, n in sorted(seen.items(), key=lambda kv: -kv[1])[:12]:
                _studio_perf("   %d x %s" % (n, k[:230]))
        except Exception:
            pass
    if took > 1.5:                                # V4.2.3: a slow screen update is written to studio.log, with how many projects and documents were behind it
        try:
            con = core.db()
            n = [con.execute("SELECT COUNT(*) FROM properties").fetchone()[0], con.execute("SELECT COUNT(*) FROM documents WHERE removed=0").fetchone()[0]]
            con.close()
            print("slow state: %.1fs for %d projects and %d documents" % (took, n[0], n[1]), flush=True)
        except Exception:
            print("slow state: %.1fs" % took, flush=True)
    return out


@app.route("/api/settings", methods=["POST"])
def settings_api():
    body = request.get_json() or {}
    with core.lock:
        s = core.get_settings()
        before = (s.get("library"), s.get("inbox"))
        for k, v in body.items():
            if k in core.DEFAULT_SETTINGS and k != "last_backup":
                s[k] = v
        if s.get("date_format") not in ("DMY", "MDY", "YMD"):
            s["date_format"] = "DMY"
        if s.get("month_folder") not in ("name", "number_name"):
            s["month_folder"] = "name"
        if not isinstance(s.get("project_types"), list) or not s["project_types"]:
            s["project_types"] = None
        else:
            s["project_types"] = [{"key": re.sub(r"[^a-z0-9_]", "", str(t.get("key") or "").lower())[:30] or "t%d" % i,
                                   "name": {k: str(v)[:60] for k, v in (t.get("name") or {}).items() if k in ("pt", "en", "fr")} if isinstance(t.get("name"), dict) else {"pt": str(t.get("name") or ""), "en": str(t.get("name") or "")},
                                   "off": [x for x in (t.get("off") or []) if x in core.CHECK_KEYS]}
                                  for i, t in enumerate(s["project_types"]) if isinstance(t, dict)]
        try:
            s["rounds_included"] = max(0, min(20, int(s.get("rounds_included") if s.get("rounds_included") not in (None, "") else 2)))
        except (TypeError, ValueError):
            s["rounds_included"] = 2
        for k in ("online_lookup", "setup_done", "backup_reminder", "auto_file", "ia_auto", "ia_auto_income", "uses_mediator", "impic_quarter_alert"):
            s[k] = bool(s[k])
        hd = s.get("handlers_default") if isinstance(s.get("handlers_default"), dict) else {}
        s["handlers_default"] = {k: v for k, v in hd.items() if k in core.ALL_STAGES and v in core.HANDLERS}
        for k, lo, hi, dflt in (("imt_resale_months", 1, 60, 12), ("siba_days", 1, 30, 3)):
            try:
                s[k] = max(lo, min(hi, int(s.get(k) or dflt)))
            except (TypeError, ValueError):
                s[k] = dflt
        try:
            s["alert_days"] = max(0, min(365, int(s.get("alert_days") or 30)))
        except (TypeError, ValueError):
            s["alert_days"] = 30
        if isinstance(s.get("stage_docs"), dict):
            s["stage_docs"] = {st: [x for x in v if x in core.CHECK_KEYS] for st, v in s["stage_docs"].items()
                               if st in core.ALL_STAGES and isinstance(v, list)}
        else:
            s["stage_docs"] = None
        if isinstance(s.get("stage_tasks"), dict):
            s["stage_tasks"] = {st: [str(x).strip()[:200] for x in v if str(x).strip()] for st, v in s["stage_tasks"].items()
                                if st in core.ALL_STAGES and isinstance(v, list)}
        else:
            s["stage_tasks"] = None
        users = []
        for u in s.get("users") or []:
            u = str(u).strip()[:40]
            if u and u not in users:
                users.append(u)
        s["users"] = users
        if s.get("current_user") not in users:
            s["current_user"] = users[0] if users else ""
        if "{" not in (s.get("prop_name_pattern") or ""):
            s["prop_name_pattern"] = core.DEFAULT_SETTINGS["prop_name_pattern"]
        if s["replace_char"] not in (" ", "-", "_"):
            s["replace_char"] = "-"
        if s.get("folder_lang") not in core.FOLDER_WORDS:
            s["folder_lang"] = ""
        if "{" not in (s["name_pattern"] or ""):
            s["name_pattern"] = core.DEFAULT_SETTINGS["name_pattern"]
        s["library"] = s["library"].strip() or core.DEFAULT_LIBRARY
        if not isinstance(s.get("company"), dict):
            s["company"] = {}
        s["company"] = {str(k)[:40]: str(v or "").strip()[:300] for k, v in s["company"].items()}
        codes = s.get("biz_codes") if isinstance(s.get("biz_codes"), dict) else {}
        s["biz_codes"] = {k: core.biz_code(v) for k, v in codes.items() if k in core.BUSINESSES and core.biz_code(v)}
        custom, seen = [], set(core.BUSINESSES)
        for x in (s.get("biz_custom") if isinstance(s.get("biz_custom"), list) else []):
            if not isinstance(x, dict) or x.get("base") not in core.STAGES:
                continue
            name = str(x.get("name") or "").strip()[:40]
            code = core.biz_code(x.get("code") or name)
            key = str(x.get("key") or "") or "x_" + code.lower()
            if not name or not code or key in seen:
                continue
            seen.add(key)
            custom.append({"key": key, "name": name, "code": code, "base": x["base"]})
        old = [x for x in (core.get_settings().get("biz_custom") or []) if x.get("key") not in seen]
        if old:                                   # a kind still used by a process is never removed
            con = core.db(s)
            try:
                used = {r[0] for r in con.execute("SELECT DISTINCT business FROM properties")}
            finally:
                con.close()
            custom += [x for x in old if x.get("key") in used]
        s["biz_custom"] = custom
        portals = s.get("listing_portals") if isinstance(s.get("listing_portals"), list) else []
        s["listing_portals"] = [str(x).strip()[:40] for x in portals if str(x).strip()][:20]
        try:
            s["video_warn_gb"] = max(0, min(500, float(s.get("video_warn_gb") or 0)))
        except (TypeError, ValueError):
            s["video_warn_gb"] = 2
        core.save_settings(s)
        if s.get("setup_done") and not core.library_problem(s):
            try:
                if not s.get("starter_done"):
                    contracts.make_starter()
                if not core.get_settings().get("cmi_done"):
                    contracts.make_cmi()
            except Exception as e:
                print("starter template:", repr(e), flush=True)
        if core.library_problem(s):
            return jsonify(dict(state(), warn="err_folder"))
    if (s.get("library"), s.get("inbox")) != before:     # only a new folder means the inbox must be read again
        read_cache.clear()
    if s.get("setup_done") and not core.library_problem(s) and core.reorganize_needed() and not core.REORG.get("running"):
        threading.Thread(target=core.reorganize_archive, daemon=True).start()      # the structure changed: the archive follows it
    return jsonify(state())


@app.route("/api/name-preview", methods=["POST"])
def name_preview():
    b = request.get_json() or {}
    s = core.get_settings()
    pattern = b.get("pattern") or s["name_pattern"]
    rep = b.get("replace_char", s["replace_char"])
    f = b.get("fields") or {"doc_date": "2026-11-03", "party_name": "EDP Comercial SA", "number": "FT 2026/123", "total": "45.60", "currency": "EUR"}
    return jsonify(name=core.build_name(pattern, dict(f, kind_label=core.kind_label(s, f.get("kind", "expense"))), rep,
                                        date_fmt=b.get("date_format") or s.get("date_format", "DMY")) + ".pdf")


@app.route("/api/companies", methods=["POST"])
def company_save():
    with core.lock:
        con = core.db()
        try:
            core.save_company(con, request.get_json() or {})
            con.commit()
        except ValueError as e:
            return err(str(e))
        except OSError:
            return err("err_folder")
        finally:
            con.close()
    return jsonify(state())


@app.route("/api/companies/<int:cid>", methods=["DELETE"])
def company_delete(cid):
    with core.lock:
        con = core.db()
        try:
            n = con.execute("SELECT COUNT(*) FROM documents WHERE company_id=?", (cid,)).fetchone()[0]
            if n:
                return err("err_company_has_docs")
            con.execute("DELETE FROM companies WHERE id=?", (cid,))
            con.commit()
        finally:
            con.close()
    return jsonify(state())


# ---------------------------------------------------------------- inbox

def inbox_files():
    d = core.inbox_dir()
    os.makedirs(d, exist_ok=True)
    out = []
    try:
        waiting = core.pending_delete_sweep()       # filed already, original still held open by Windows: not shown
    except Exception:
        waiting = set()
    for fn in sorted(os.listdir(d), key=lambda x: x.lower()):
        p = os.path.join(d, fn)
        if fn in waiting:
            continue
        if os.path.isfile(p) and fn.lower().endswith(core.FILE_TYPES) and not fn.startswith((".", "~")) and ".converting." not in fn:
            st = os.stat(p)
            out.append((fn, p, st.st_size, st.st_mtime))
    return out


_CLIENT_LINE = re.compile(r"^\s*(?:cliente|client|customer|kunde|destinat[a\u00e1]rio|exmo\.?\(s\)\.?\s*sr\.?\(s\)?\.?)\s*[:\-]\s*(.+?)(?:\s+(?:nif|nipc|vat|tva|uid|n[.\u00ba\u00b0]?\s*contribuinte)\b.*)?\s*$", re.I)


def client_from_text(lines):
    """The client named on an invoice you issued: the line that starts with Cliente, Client, Customer or Kunde."""
    for l in lines:
        m = _CLIENT_LINE.match(l)
        if m and len(m.group(1).strip()) >= 2:
            return m.group(1).strip()
    return ""


def suggestion(found, comps, con):
    """Works out company, expense or income, and the other party from what the reader found."""
    s = {"company_id": None, "kind": "expense", "party_tax": "", "party_name": "", "party_short": "", "party_legal": "",
         "known": False, "doc_date": found.get("doc_date", ""), "number": found.get("number", ""), "total": found.get("total", ""),
         "vat": found.get("vat", ""), "currency": found.get("currency", ""), "atcud": found.get("atcud", ""), "source": found.get("source", "manual"),
         "doc_type": core.doc_type_of(found.get("doc_type", ""))}
    issuer, buyer = found.get("issuer_tax", ""), found.get("buyer_tax", "")
    for c in comps:
        if c["tax_id"] and buyer and core.same_tax(c["tax_id"], buyer):
            s.update(company_id=c["id"], kind="expense")
            break
        if c["tax_id"] and issuer and core.same_tax(c["tax_id"], issuer):
            s.update(company_id=c["id"], kind="income")
            break
    if s["company_id"] is None:                  # V3.11.0: your own tax number is the first one printed and your name is at the top: you issued it
        cands = found.get("tax_candidates", [])
        top = " ".join((found.get("header_lines") or [])[:3]).lower()
        for c in comps:
            if c["tax_id"] and cands and core.same_tax(c["tax_id"], cands[0]) and any(n and n.lower() in top for n in (c.get("name"), c.get("short"))):
                s.update(company_id=c["id"], kind="income")
                break
    if s["company_id"] is None and len(comps) == 1:
        s["company_id"] = comps[0]["id"]
    if s["company_id"] is None:
        want = {"swiss_qr": "CH", "at_qr": "PT"}.get(found.get("source"))
        match = [c for c in comps if c["country"] == want]
        if len(match) == 1:
            s["company_id"] = match[0]["id"]
    company = next((c for c in comps if c["id"] == s["company_id"]), None)
    own = company["tax_id"] if company else ""
    if s["kind"] == "income":
        party = buyer
        s["party_name"] = found.get("buyer_name", "") or client_from_text(found.get("header_lines") or [])
        if not party:
            for t in found.get("tax_candidates", []):
                if not (own and core.same_tax(own, t)):
                    party = t
                    break
    else:
        party = issuer
        if not party:
            for t in found.get("tax_candidates", []):
                if not (own and core.same_tax(own, t)):
                    party = t
                    break
        s["party_name"] = found.get("party_name", "")
    tax = core.normalize_tax(party, company["country"] if company else "PT")
    if tax and s["company_id"] is None:
        match = [c for c in comps if c["country"] == tax["country"]]
        if len(match) == 1:
            s["company_id"] = match[0]["id"]
            company = match[0]
    if tax:
        s["party_tax"] = tax["display"]
        s["tax_valid"] = tax["valid"]
        sup = core.supplier(con, tax["key"])
        if sup:
            s["known"] = True
            s["party_legal"] = sup.get("legal_name") or ""
            s["party_short"] = sup.get("short_name") or core.suggest_short(sup.get("legal_name"))
            s["party_name"] = s["party_short"] or s["party_legal"]
    if s["company_id"] is None and comps:
        s["company_id"] = comps[0]["id"]
        company = comps[0]
    # Whatever the reader missed, the archive may know: the same tax number, the same name, or a known name
    # printed at the top of the invoice. Fills the name, the tax number and the last category used.
    known = core.known_parties(con)
    hit = None
    if s["party_tax"]:
        hit = next((p for p in known if p["tax"] and core.same_tax(p["tax"], s["party_tax"])), None)
    if not hit and s["party_name"]:
        hit = next((p for p in known if p["name"].lower() == s["party_name"].lower()), None)
    if not hit and not s["party_tax"]:
        text = " ".join(found.get("header_lines") or []).lower()
        for t in found.get("tax_candidates", []):
            hit = next((p for p in known if p["tax"] and core.same_tax(p["tax"], t) and not (own and core.same_tax(own, t))), None)
            if hit:
                break
        if not hit and text:
            hit = next((p for p in sorted(known, key=lambda p: -len(p["name"])) if len(p["name"]) >= 4 and p["name"].lower() in text), None)
    if hit:
        if not s["party_name"] or not s["known"]:
            s["party_name"] = s["party_short"] = hit["name"]
        if hit["tax"] and not s["party_tax"]:
            t2 = core.normalize_tax(hit["tax"], company["country"] if company else "PT")
            s["party_tax"] = t2["display"] if t2 else hit["tax"]
            s["tax_valid"] = t2["valid"] if t2 else None
        s["known"] = True
        s["category"] = hit.get("category") or ""
    if s["doc_type"] in ("invoice_receipt", "receipt", "simplified", "sale_slip"):
        s["paid"] = True                                   # these are only issued once paid
    if not s["party_name"]:
        guess = name_from_text(found.get("header_lines") or [])
        if guess:
            s["party_name"] = guess
            s["guessed"] = True
    if s["party_name"] and not s["party_short"]:
        s["party_short"] = s["party_name"] if len(s["party_name"]) <= 40 else core.suggest_short(s["party_name"])
    if not s["currency"]:
        s["currency"] = company["currency"] if company else "EUR"
    s["cancelled"] = bool(found.get("cancelled"))
    s["header_lines"] = found.get("header_lines", [])
    return s


COMPANY_END = re.compile(r"\b(lda\.?|limitada|s\.?\s?a\.?|sa|unipessoal|s[àa]rl|ag|gmbh|sas|sarl|s\.?l\.?u?\.?|ltd\.?|llc|inc\.?|bv|srl)\s*$", re.I)


def name_from_text(lines):
    """A company name printed at the top of the invoice text, used when no register gives one."""
    for line in lines[:6]:
        t = re.sub(r"\s+", " ", line).strip(" .,-")
        if 3 <= len(t) <= 70 and COMPANY_END.search(t) and not re.search(r"\d{5,}", t):
            return t
    return ""


def big_photo(filename):
    """A camera photo is large (3000 px and more); a scanned card or page is much smaller."""
    try:
        from PIL import Image
        with Image.open(os.path.join(core.inbox_dir(), filename)) as im:
            return max(im.size) >= 2000
    except Exception:
        return False


CAMERA_NAMES = re.compile(r"^(img|dsc|dscn|dscf|pxl|p\d{7}|gopr|dji|photo|foto|whatsapp image|image|imagem|screenshot_\d|_mg)", re.I)
SCAN_NAMES = re.compile(r"scan|digitaliz|documento|\bdoc\b|\bcc\b|cartao|cart[aã]o|passaporte|\bbi\b|identifica|recibo|contrato|declara", re.I)


def looks_like_paper(filename):
    """A scanned or photographed page is mostly white paper with little colour; a photo of a house is not."""
    try:
        from PIL import Image
        with Image.open(os.path.join(core.inbox_dir(), filename)) as im:
            hsv = im.convert("RGB").resize((96, 96)).convert("HSV")
            px = list(hsv.getdata())
        paper = sum(1 for h, sat, v in px if v > 210 and sat < 32)
        return paper / len(px) > 0.45
    except Exception:
        return False


def image_is_photo(filename):
    """An image with no text on it is a photo of the property, unless its name or its look says it is a scanned page
    (an ID card, a receipt): those stay for a human to say what they are."""
    ext = os.path.splitext(filename)[1].lower()
    name = os.path.splitext(os.path.basename(filename))[0]
    if ext in (".tif", ".tiff"):                       # scanners write TIF, cameras don't
        return False
    if CAMERA_NAMES.search(name):
        return not looks_like_paper(filename)
    if SCAN_NAMES.search(name):
        return False
    return big_photo(filename) or not looks_like_paper(filename)


def photo_date(filename):
    """The day a photo was taken (from the camera's data), or today."""
    try:
        from PIL import Image
        with Image.open(os.path.join(core.inbox_dir(), filename)) as im:
            ex = im.getexif()
            v = ex.get_ifd(0x8769).get(36867) or ex.get(306) or ""
        m = re.match(r"(\d{4}):(\d{2}):(\d{2})", str(v))
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    except Exception:
        pass
    return date.today().isoformat()


def invoice_by_reference(con, text):
    """The unpaid invoice whose number is written in the text of a payment proof (spaces, slashes and dashes ignored)."""
    norm = lambda v: re.sub(r"[^A-Z0-9]", "", (v or "").upper())
    t = norm(text)
    best = None
    for r in con.execute("SELECT id, kind, number, party_name FROM documents WHERE removed=0 AND family='invoice' AND COALESCE(paid,0)=0 AND COALESCE(number,'')<>''"):
        n = norm(r["number"])
        if len(n) >= 4 and n in t and (best is None or len(n) > best[0]):
            best = (len(n), dict(r))
    return best[1] if best else None


def transfer_suggestion(sug, text, con):
    """A payment or transfer receipt: who (the saved supplier, client or person when the bank's name matches one), the
    amount, the direction (our company as the receiver means we received), and the unpaid invoice it pays."""
    tr = readers.read_transfer(text)
    own = [core._name_words(r[0]) for r in con.execute("SELECT name FROM companies") if r[0]]
    is_own = lambda n: bool(n) and any(w and (w <= core._name_words(n) or core._name_words(n) <= w) for w in own)
    if tr.get("to") and is_own(tr["to"]):
        sug["pay_dir"], who = "in", tr.get("from") or ""
    elif not tr.get("to") and tr.get("from") and not is_own(tr["from"]):      # only the payer is named and it is not us: money came in
        sug["pay_dir"], who = "in", tr["from"]
    else:
        sug["pay_dir"], who = "out", (tr.get("to") if not is_own(tr.get("to")) else "") or ""
    ref = invoice_by_reference(con, text)                                    # V3.11.0: the invoice number is written on the proof
    if ref:
        sug["pay_dir"] = "in" if ref["kind"] == "income" else "out"
        sug["pays_id"], sug["pays_auto"] = ref["id"], True
        who = who or ref.get("party_name") or ""
    if tr.get("amount"):
        sug["total"] = str(tr["amount"]).replace(".", ",")
    tax = re.sub(r"\D", "", sug.get("party_tax") or "")
    known = core.match_party_name(con, who) if who else None
    if known:
        sug["party_name"] = sug["party_short"] = known["name"]
        sug["party_tax"] = sug.get("party_tax") or known.get("tax") or ""
    elif who:
        sug["party_name"] = sug["party_short"] = who.title() if who.isupper() else who
    amt = core._num(sug.get("total"))
    if amt and not sug.get("pays_id"):
        cands = core.invoices_for_payment(con, amt, sug.get("party_tax") or "", sug.get("party_short") or "", "income" if sug["pay_dir"] == "in" else "expense")
        same = [d for d in cands if d["same_party"]]
        pick = same[0] if len(same) == 1 else (cands[0] if len(cands) == 1 else None)
        if pick:
            sug["pays_id"], sug["pays_auto"] = pick["id"], True
            if not sug.get("party_short"):          # nobody read: the invoice says who it was
                sug["party_name"] = sug["party_short"] = pick["party_name"] or ""
                sug["party_tax"] = sug.get("party_tax") or pick.get("party_tax") or ""


def prop_suggestion(r, filename, sug, con):
    """Adds what a property document needs: invoice or property document, the kind of document, its property,
    its dates. The property is found from the matrix article, the land registry number, the reference or the address."""
    found = r.get("found") or {}
    prop = found.get("prop") or {}
    # V2.2: every file is a document of a process. An invoice (AT QR code) issued by the agency is the commission
    # invoice; any other invoice waits for a human to say what it is. Business accounting lives in Invoice Archive.
    if not prop.get("prop_type") and path_hint.get(filename):
        h = readers.classify_property("", path_hint[filename].replace("/", " ") + " x")
        if not h.get("prop_type"):
            hp = readers._plain(path_hint[filename])
            for k, pat in (("photos", r"\bfotos?\b|fotografias|\bphotos?\b|imagens"), ("id_owner", r"identifica|\bcc\b|cartao|documentos? pessoais|\bbi\b")):
                if re.search(pat, hp):
                    h = {"prop_type": k, "prop_score": 3}
                    break
        if h.get("prop_type"):
            prop = dict(prop, prop_type=h["prop_type"], prop_score=h.get("prop_score", 0))
    was_invoice = found.get("family") == "invoice"
    sug["family"] = "property"
    if was_invoice:                                   # the words of an invoice (mediação...) don't make it a contract
        # issued by the agency: the commission invoice; issued to it: an expense of the process
        prop = dict(prop, prop_type="fatura_comissao" if sug.get("kind") == "income" else "despesa")
        if not prop.get("doc_date") and sug.get("doc_date"):
            prop["doc_date"] = sug["doc_date"]
    old_pid = old_inbox_load().get(filename)
    sug["old_project"] = bool(old_pid)
    if old_pid:                                        # left by the old project import: that project
        pid, how = old_pid, "chosen"
    elif uploads_for.get(filename):                    # dropped inside a process: that process, whatever the text says
        pid, how = uploads_for[filename], "chosen"
    else:
        pid, how = core.match_property(con, {"artigo": prop.get("artigo"), "descricao": prop.get("descricao"),
                                              "filename": filename, "text": r.get("text") or "",
                                              "tax": sug.get("party_tax") or "", "name": sug.get("party_short") or sug.get("party_name") or ""})
    sug["property_id"] = pid
    sug["property_how"] = how
    sug["inv_type_guess"] = sug.get("doc_type") or "invoice"
    sug["prop_type_guess"] = prop.get("prop_type") or ""
    sug["artigo"] = prop.get("artigo") or ""
    sug["descricao"] = prop.get("descricao") or ""
    if sug["family"] == "property":
        if os.path.splitext(filename)[1].lower() in core.IMAGE_EXT and not r.get("has_text") and not prop.get("prop_type") \
                and image_is_photo(filename):
            prop = dict(prop, prop_type="photos")      # a large camera image without text: a photo of the property, not a scan
        sug["doc_type"] = core.buy_or_sell_type(prop.get("prop_type") or "", sug.get("property_id"), con)
        sug["doc_date"] = prop.get("doc_date") or sug.get("doc_date") or ""
        sug["provider"] = core.default_provider(con, sug.get("property_id"), sug["doc_type"])
        if sug["doc_type"] == "photos" and not prop.get("doc_date"):
            sug["doc_date"] = photo_date(filename)
        sug["expires"] = prop.get("expires") or ""
        if not sug["expires"] and sug["doc_type"] and sug["doc_date"]:
            sug["expires"] = core.default_expiry(sug["doc_type"], sug["doc_date"])
            sug["expires_auto"] = bool(sug["expires"])
        if sug["doc_type"] == "certidao_permanente" and sug["expires"] and not prop.get("doc_date"):
            sug["doc_date"] = core.add_months(sug["expires"], -6)   # the certificate shows its end; it runs 6 months
        sug["number"] = prop.get("number") or ""
        if was_invoice:                               # keep who issued it, the invoice number and the amount
            sug["party_name"] = sug["party_short"] = sug.get("party_short") or sug.get("party_name") or ""
            sug["number"] = sug["number"] or (r.get("found") or {}).get("number") or ""
            if sug["doc_type"] == "despesa" and not sug["party_short"]:     # the supplier: its name on top of the invoice
                first = next((l.strip() for l in (r.get("text") or "").splitlines() if len(l.strip()) > 2), "")
                sug["party_name"] = sug["party_short"] = first[:60] if not re.search(r"\d{4}", first) else ""
            if sug["doc_type"] == "despesa":
                sug["exp_cat"] = core.guess_exp_cat(dict(sug, note=(r.get("text") or "")[:600]))
            if sug["doc_type"] == "fatura_comissao" and not sug["party_short"] and sug.get("property_id"):
                # the invoice the agency issued: its client is the process's client (the owner; the buyer in a purchase)
                pp = core.process_people(con, sug["property_id"])
                pr = core.get_property(con, sug["property_id"]) or {}
                want = "buyer" if core.base_business(pr.get("business")) == "flip" else "tenant"
                who = next((x for x in pp if x["role"] == want), None) or (pp[0] if pp else None)
                if who:
                    sug["party_name"] = sug["party_short"] = who["name"]
                    sug["party_tax"] = sug.get("party_tax") or who.get("tax") or ""
        else:
            sug["party_name"] = sug["party_short"] = ""
        if sug["doc_type"] == "comprovativo":
            transfer_suggestion(sug, r.get("text") or "", con)
        sug["guessed"] = False
        # Sure enough to file without asking: the process is known for certain, and the kind of document is clear
        # (its title or file name says it, a photo, or an invoice with its tax QR code).
        structured = (r.get("found") or {}).get("source") in ("at_qr", "es_qr", "swiss_qr", "facturx")
        sug["sure"] = bool(sug["property_id"] and how in ("chosen", "artigo", "descricao", "ref") and sug["doc_type"]
                           and sug["doc_type"] != "prop_other"
                           and (prop.get("prop_score", 0) >= 3 or sug["doc_type"] == "photos" or (was_invoice and structured)))
    return sug


def ready_flags(sug):
    """Which fields still need a look before filing. An empty list means the row can be filed as it is.
    An accounting document is asked only for what its own kind needs (core.DOC_SPEC): a receipt or a slip has no invoice number."""
    if sug.get("family") == "property":
        if sug.get("doc_type") in core.INVOICE_PROP_TYPES:      # an invoice or a payment proof: the process is optional
            return core.row_need(sug)
        need = []
        if not sug.get("property_id"):
            need.append("property")
        if not sug.get("doc_type"):
            need.append("doc_type")
        return need                                   # no date is never a reason to wait (the file date is used)
    need = core.row_need(sug)
    if sug.get("guessed"):
        need.append("guessed")
    if sug.get("cancelled"):
        need.append("cancelled")
    return need


# Reading happens in one background worker, newest request first in line, so the list answers at once:
# files not read yet come back as "reading" and fill in on the next poll, one by one.
_read_lock = threading.Lock()
_read_wake = threading.Event()
_reading = {"now": ""}


def _read_one(key, p):
    try:
        r = readers.read_document(p)
    except Exception as e:
        import traceback
        print("read failed:", os.path.basename(p), repr(e), flush=True)
        traceback.print_exc()
        r = {"found": {"source": "manual"}, "sources": [], "has_text": False, "qr": [], "error": repr(e)[:150]}
    read_cache[key] = r


_first_seen = {}
_started = {"done": False}      # files already in the inbox when the program opens are read at once


def _reader_loop():
    while True:
        _read_wake.wait(2)
        _read_wake.clear()
        try:
            if library_problem_cached():
                continue
            now = time.time()
            for fn, p, size, mtime in inbox_files():
                key = (fn, size, int(mtime))
                if key in read_cache:
                    continue
                seen = _first_seen.setdefault(key, now - (5 if not _started["done"] else 0))
                if now - seen < 0.8:                      # just appeared: let the scanner or the copy finish
                    continue
                with _read_lock:
                    if key in read_cache:
                        continue
                    _reading["now"] = fn
                    t0 = time.time()
                    _read_one(key, p)
                    _reading["now"] = ""
                    print(f"read {fn}: {read_cache[key]['found'].get('source', '?')} in {time.time() - t0:.1f}s", flush=True)
                _first_seen.pop(key, None)
            _started["done"] = True
            if len(_first_seen) > 500:
                _first_seen.clear()
        except Exception as e:
            _reading["now"] = ""
            print("reader:", repr(e), flush=True)
            time.sleep(2)


_lib_check = {"t": 0.0, "problem": ""}


def library_problem_cached():
    """The write test touches the disk, so a good result is kept for 30 seconds; a problem is checked again each time."""
    now = time.time()
    if not _lib_check["problem"] and now - _lib_check["t"] < 30:
        return ""
    _lib_check.update(t=now, problem=core.library_problem(core.get_settings()))
    return _lib_check["problem"]


_reader = {"t": None}


def ensure_reader():
    """Starts the reader, and starts it again if it ever stopped."""
    t = _reader["t"]
    if t is None or not t.is_alive():
        if t is not None:
            print("reader restarted", flush=True)
        _reader["t"] = threading.Thread(target=_reader_loop, daemon=True)
        _reader["t"].start()
    _read_wake.set()


ensure_reader()



_unify = {"done": [], "ran": False}


def unify_in_background():
    """Once per start: one name and one folder per supplier/client (see core.unify_parties)."""
    def run():
        time.sleep(3)
        try:
            if library_problem_cached():
                return
            core.numbered_month_folders()
            if core.reorganize_needed():                  # the folder structure changed (a new build or Settings): every document follows it
                rep = core.reorganize_archive()
                print("archive reorganized:", {k: rep.get(k) for k in ("documents", "moved", "whole", "done")}, flush=True)
            res = core.unify_parties()
            _unify["done"] = res
            if res:
                print("unified:", res, flush=True)
        except Exception as e:
            print("unify failed:", repr(e), flush=True)
        _unify["ran"] = True
    threading.Thread(target=run, daemon=True).start()


@app.route("/api/archive/reorganize", methods=["POST"])
def archive_reorganize():
    """Settings: arrange the archive by the current folder structure now (also runs by itself when the structure changes)."""
    if core.REORG.get("running"):
        return jsonify(running=True, done=core.REORG["done"], total=core.REORG["total"])
    threading.Thread(target=core.reorganize_archive, daemon=True).start()
    time.sleep(0.2)
    return jsonify(running=True, done=core.REORG["done"], total=core.REORG["total"])


@app.route("/api/archive/reorganize/status")
def archive_reorganize_status():
    s = core.get_settings()
    return jsonify(running=bool(core.REORG.get("running")), done=core.REORG["done"], total=core.REORG["total"], report=core.REORG.get("report"),
                   needed=core.reorganize_needed(), last=s.get("archive_reorg") or {})


@app.route("/api/unify", methods=["POST"])
def unify_now():
    res = core.unify_parties()
    _unify["done"] = res
    return jsonify(merged=res)


@app.route("/api/unify/last")
def unify_last():
    r = _unify["done"]
    _unify["done"] = []
    return jsonify(ran=_unify["ran"], merged=r)


def already_filed(con, r, path, sug):
    """The same invoice already in the archive: the same file, or the same number from the same supplier/client."""
    if "sha256" not in r:
        try:
            r["sha256"] = core.sha256_file(path)
        except OSError:
            r["sha256"] = ""
    try:
        number = "" if sug.get("family") == "property" else (sug.get("number") or "").strip()
        hits = core.find_duplicates(con, sug.get("company_id"), sug.get("party_tax", ""), number, r["sha256"], sug.get("total"), str(sug.get("currency") or ""))
    except Exception:
        return None
    if not hits:
        return None
    d = con.execute("SELECT d.party_name, d.number, d.doc_date, d.sent_at, d.family, d.doc_type, d.total, d.currency, d.kind, d.rel_path, d.sha256, d.property_id, p.ref, p.address FROM documents d "
                    "LEFT JOIN properties p ON p.id=d.property_id WHERE d.id=?", (hits[0]["id"],)).fetchone()
    if not d:
        return None
    where = ""
    if d["property_id"]:
        where = ((d["ref"] or "") + (" " + d["address"] if d["address"] else "")).strip()
    base = {"id": hits[0]["id"], "number": d["number"], "date": d["doc_date"], "total": d["total"], "currency": d["currency"], "kind": d["kind"],
            "path": d["rel_path"], "project": where, "same_file": bool(r.get("sha256") and d["sha256"] == r.get("sha256")), "sent": bool(d["sent_at"])}
    if d["family"] == "property":
        lang = core.get_settings().get("ui_lang") or "pt"
        return dict(base, party=(d["ref"] or "") + " " + core.prop_type_name(d["doc_type"], lang), sent=False)
    return dict(base, party=d["party_name"])


@app.route("/api/inbox/similar", methods=["POST"])
def inbox_similar_api():
    """Entrada files whose read text has this supplier's NIF, or every word of its name: the program offers to give
    them the same supplier. Files already showing that NIF or name are left out by the caller."""
    b = request.get_json(force=True) or {}
    stop = {"lda", "sa", "unipessoal", "limitada", "com", "das", "dos", "de", "da", "do", "e", "the", "ltd"}
    words = [w for w in core.plain(b.get("name") or "").replace(",", " ").replace(".", " ").split() if len(w) >= 3 and w not in stop]
    tax = re.sub(r"\D", "", b.get("tax") or "")[-9:]
    skip = set(b.get("exclude") or [])
    if not words and len(tax) < 9:
        return jsonify(files=[])
    out = []
    for (fn, _sz, _mt), r in list(read_cache.items()):
        if fn in skip or not r:
            continue
        text = r.get("text") or ""
        if not text:
            continue
        hit = len(tax) == 9 and tax in re.sub(r"[\s.\-]", "", text)
        if not hit and words:
            pt = " " + re.sub(r"[^a-z0-9]+", " ", core.plain(text)) + " "
            hit = all((" " + w + " ") in pt for w in words)
        if hit:
            out.append(fn)
    return jsonify(files=sorted(set(out)))


@app.route("/api/inbox/draft", methods=["POST"])
def inbox_draft_api():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(ok=True, at=core.draft_set(b.get("file"), b.get("modified"), b.get("f")))
    except ValueError as e:
        return err(str(e))


@app.route("/api/inbox")
def inbox_api():
    force = request.args.get("force") == "1"
    if request.args.get("retry") == "1":           # Refresh: files whose reading failed are read again
        for k, v in list(read_cache.items()):
            if not v or v.get("error") or (not v.get("has_text") and not v.get("qr")):
                read_cache.pop(k, None)
    s0 = core.get_settings()
    if library_problem_cached():
        return jsonify(files=[], inbox=core.inbox_dir(s0), error="err_library")
    files = inbox_files()
    live = set()
    pending = 0
    s = core.get_settings()
    con = core.db(s)
    try:
        comps = core.companies(con)
        out = []
        for fn, p, size, mtime in files:
            key = (fn, size, int(mtime))
            live.add(key)
            r = read_cache.get(key)
            if r is None:
                # Safety net: if the background reader has not got to a file after a few seconds (or Refresh was
                # pressed), read it right here, so a file can never stay on "reading".
                waited = time.time() - _first_seen.get(key, time.time())
                if (force or waited > 6) and _read_lock.acquire(timeout=0.1 if not force else 30):
                    try:
                        if key not in read_cache:
                            _reading["now"] = fn
                            _read_one(key, p)
                            _reading["now"] = ""
                            print(f"read {fn} (direct)", flush=True)
                    finally:
                        _read_lock.release()
                    r = read_cache.get(key)
            if r is None:
                _first_seen.setdefault(key, time.time())
                pending += 1
                out.append({"file": fn, "size": size, "modified": int(mtime), "reading": True,
                            "read": {}, "suggest": {"source": "reading", "kind": "expense"}, "need": ["reading"]})
                continue
            groups = readers.split_groups(r.get("page_types") or [])
            if groups and split_file(p, groups, fn):          # several documents scanned in one file: one file each
                continue
            sug = suggestion(r["found"], comps, con)
            prop_suggestion(r, fn, sug, con)
            need = ready_flags(sug)
            dup = already_filed(con, r, p, sug)
            if dup:
                need.append("dup")
            out.append({"file": fn, "size": size, "modified": int(mtime), "reading": False, "dup": dup,
                        "read": {k: v for k, v in r.items() if k not in ("qr", "sha256", "text")}, "suggest": sug, "need": need})
        # parts of one scan belong to the same process: one part recognised (or already filed) tells it for the others
        known = dict(split_pid)
        for it in out:
            par = split_parent.get(it["file"])
            if par and not it["reading"] and it["suggest"].get("property_id"):
                known.setdefault(par, it["suggest"]["property_id"])
        for it in out:
            par, sg = split_parent.get(it["file"]), it["suggest"]
            if par and par in known and not it["reading"] and not sg.get("property_id"):
                sg["property_id"], sg["property_how"] = known[par], "sibling"
                sg["sure"] = bool(sg.get("doc_type") and sg["doc_type"] != "prop_other")
                it["need"] = [n for n in it["need"] if n != "property"]
    finally:
        con.close()
    try:
        drafts = core.drafts_load(s)
        for it in out:
            dr = drafts.get(it["file"])
            if dr and not it["reading"] and int(dr.get("modified") or 0) == it["modified"]:
                it["draft"], it["draft_at"] = dr.get("f") or {}, dr.get("at") or ""
        if drafts and not pending:
            core.drafts_prune({fn for fn, _p, _sz, _mt in files} | {it["file"] for it in out})
    except Exception as e:
        print("drafts:", e, flush=True)
    for k in list(read_cache):
        if k not in live:
            read_cache.pop(k, None)
    if pending:
        ensure_reader()
    for k in list(_first_seen):
        if k not in live:
            _first_seen.pop(k, None)
    try:                                               # files that left the inbox (filed or discarded) are forgotten
        om = old_inbox_load(s)
        if om and not pending:
            here = {fn for fn, _p, _sz, _mt in files}
            keep = {k: v for k, v in om.items() if k in here}
            if len(keep) != len(om):
                old_inbox_save(keep, s)
    except Exception as e:
        print("old inbox:", e, flush=True)
    return jsonify(files=out, inbox=core.inbox_dir(s), pending=pending, reading_now=_reading["now"])


# ---------------------------------------------------------------- installing an update file from inside the program

UPDATE_FILES = ("core.py", "lookup.py", "readers.py", "contracts.py", "agreements.py", "archive.py", "BUILD.txt")


def _update_members(files):
    """files: {path inside the zip or folder: bytes}. Returns {path in the update folder: bytes},
    or None when this is not an Property Investor update. A top folder around everything is fine."""
    names = [n.replace("\\", "/").lstrip("/") for n in files]
    data = {n.replace("\\", "/").lstrip("/"): b for n, b in files.items()}
    builds = [n for n in names if n == "BUILD.txt" or n.endswith("/BUILD.txt")]
    builds = [n for n in builds if (n[:-len("BUILD.txt")] + "archive.py") in data]
    if not builds:
        return None
    root = min(builds, key=len)[:-len("BUILD.txt")]          # the folder that holds BUILD.txt and archive.py
    keep = {}
    for n in names:
        if not n.startswith(root):
            continue
        rel = n[len(root):]
        if not rel or ".." in rel.split("/") or ":" in rel:
            continue
        if rel in UPDATE_FILES or rel.startswith(("templates/", "static/")):
            keep[rel] = data[n]
    return keep if "BUILD.txt" in keep and "archive.py" in keep else None


@app.route("/api/update/install", methods=["POST"])
def update_install():
    """Installs an update: the UPDATE zip itself, or the files of an unzipped update folder.
    Checks it, then puts it in the update folder. Nothing is changed when anything is wrong."""
    import io
    import zipfile
    files = {}
    for f in request.files.getlist("files") + request.files.getlist("file"):
        name = (f.filename or "").replace("\\", "/")
        raw = f.read()
        if name.lower().endswith(".zip"):
            try:
                zf = zipfile.ZipFile(io.BytesIO(raw))
                for n in zf.namelist():
                    if not n.endswith("/"):
                        files[n] = zf.read(n)
            except zipfile.BadZipFile:
                return err("upd_not_update")
        else:
            files[name] = raw
    keep = _update_members(files) if files else None
    if not keep:
        print("update refused, files:", list(files)[:12], flush=True)
        return err("upd_not_update")
    build = keep["BUILD.txt"].decode("utf-8", "replace").strip()
    m = re.search(r'^APP_VERSION = "([^"]+)"', keep["archive.py"].decode("utf-8", "replace"), re.M)
    version = "V" + m.group(1) if m else ""
    if not re.fullmatch(r"\d{8}-\d{6}", build):
        return err("upd_not_update")
    if build <= (STATUS.get("build") or "0"):
        return err("upd_older", version=version)
    if build == current_build():
        return err("upd_same", version=version)
    dst = os.path.join(core.APP_DIR, "update")
    try:
        os.makedirs(dst, exist_ok=True)
        # clear what an earlier update left (old files, a folder from a manual unzip); keep nothing but what is new
        for name in os.listdir(dst):
            pth = os.path.join(dst, name)
            for i in range(5):
                try:
                    shutil.rmtree(pth) if os.path.isdir(pth) else os.remove(pth)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(0.3)
        # BUILD.txt last: until it is written, a half-copied update is never used
        for rel in sorted(keep, key=lambda r: r == "BUILD.txt"):
            out = os.path.join(dst, *rel.split("/"))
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
        import traceback
        traceback.print_exc()
        return err("upd_failed", 500, detail=f"{e.strerror or e} ({getattr(e, 'filename', '') or dst})")
    print("update installed:", version, build, flush=True)
    return jsonify(ok=True, version=version, build_label=build_label(build, core.get_settings().get("date_format", "DMY")),
                   can_restart=getattr(sys, "frozen", False))


@app.route("/api/restart", methods=["POST"])
def restart():
    """Opens the program again a moment after this copy has closed, so the new update is used.
    The new copy is started by a small helper that waits ~2 seconds: two copies never share the window engine."""
    if not getattr(sys, "frozen", False):
        return err("upd_restart_manual")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PROPERTY_INVESTOR_", "_PYI_", "_MEIPASS")) and k != "PYINSTALLER_RESET_ENVIRONMENT"}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"           # the new copy is a fresh program, not a child of this one
    exe = sys.executable
    try:
        if os.name == "nt":
            # The new copy is told to wait until this one has closed (no cmd window, no quoting problems).
            subprocess.Popen([exe, "--after", str(os.getpid())], cwd=os.path.dirname(exe), env=env,
                             creationflags=0x00000008 | 0x00000200, close_fds=True)
        else:
            app_path = exe.split(".app/")[0] + ".app" if ".app/" in exe else exe
            subprocess.Popen(["/bin/sh", "-c", f'sleep 2; open -n "{app_path}"'], env=env, start_new_session=True)
    except OSError as e:
        print("restart failed:", repr(e), flush=True)
        return err("upd_restart_manual")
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


def _prop_unfiled(pid):
    """Files lying in the project's own folder that are not documents of the archive yet. They are read in place of being copied."""
    s = core.get_settings()
    con = core.db(s)
    try:
        p = core.get_property(con, pid)
        if not p:
            return None, None, []
        known = set()
        for d in core.rows(con.execute("SELECT * FROM documents WHERE removed=0")):
            for i in (0, 1, 2):
                try:
                    a = core.doc_abs(s, d, i)
                except Exception:
                    a = None
                if a:
                    known.add(os.path.normcase(os.path.abspath(a)))
    finally:
        con.close()
    root = core.property_folder(s, p)
    out = []
    if os.path.isdir(root):
        for dp, dn, fn in os.walk(root):
            dn[:] = [x for x in dn if not x.startswith(("_", "."))]
            for f in sorted(fn):
                if f.startswith((".", "~")) or not f.lower().endswith(core.FILE_TYPES):
                    continue
                full = os.path.join(dp, f)
                if os.path.normcase(os.path.abspath(full)) in known:
                    continue
                try:
                    out.append({"rel": os.path.relpath(full, root).replace("\\", "/"), "size": os.path.getsize(full)})
                except OSError:
                    pass
    return s, root, out[:300]


@app.route("/api/properties/<int:pid>/unfiled")
def prop_unfiled(pid):
    s, root, files = _prop_unfiled(pid)
    if s is None:
        return err("err_not_found", 404)
    return jsonify(files=files)


@app.route("/api/properties/<int:pid>/unfiled/read", methods=["POST"])
def prop_unfiled_read(pid):
    """Hands files that already lie in the project's folder to the reading queue. They are moved, not copied, so nothing exists twice:
    after reading, the archive files them in the project again."""
    s, root, files = _prop_unfiled(pid)
    if s is None:
        return err("err_not_found", 404)
    ok = {f["rel"] for f in files}
    d = core.inbox_dir()
    os.makedirs(d, exist_ok=True)
    saved = []
    for rel in (request.get_json() or {}).get("files") or []:
        if rel not in ok:
            continue
        src = os.path.join(root, *rel.split("/"))
        if os.path.commonpath([os.path.abspath(src), os.path.abspath(root)]) != os.path.abspath(root) or not os.path.isfile(src):
            continue
        base, ext = os.path.splitext(core.clean_part(os.path.basename(rel), " ") or "scan.pdf")
        dest = core.unique_path(d, base, ext.lower())
        try:
            shutil.move(src, dest)
        except OSError as e:
            return err("err_upload", 500, detail=str(e), saved=saved)
        saved.append(os.path.basename(dest))
        uploads_for[os.path.basename(dest)] = pid
        folder = os.path.dirname(rel)
        if folder:
            path_hint[os.path.basename(dest)] = folder
    return jsonify(saved=saved)


@app.route("/api/inbox/upload", methods=["POST"])
def inbox_upload():
    d = core.inbox_dir()
    try:
        os.makedirs(d, exist_ok=True)
    except OSError as e:
        return err("err_upload", 500, detail=f"{e.strerror or e}: {d}")
    saved, refused = [], []
    paths = request.form.getlist("paths")
    for i, f in enumerate(request.files.getlist("files")):
        name = os.path.basename(f.filename or "file")
        if not name.lower().endswith(core.FILE_TYPES):
            refused.append(name)
            continue
        base, ext = os.path.splitext(core.clean_part(name, " ") or "scan.pdf")
        dest = core.unique_path(d, base, ext.lower())
        try:
            f.save(dest)
        except OSError as e:
            print("Upload failed:", repr(e), flush=True)
            return err("err_upload", 500, detail=f"{e.strerror or e}: {d}", saved=saved)
        saved.append(os.path.basename(dest))
        folder = os.path.dirname((paths[i] if i < len(paths) else "") or "").replace("\\", "/")
        if folder:                                  # the folders it came from (an old process kept in folders) help tell what it is
            path_hint[os.path.basename(dest)] = folder
        try:
            if request.form.get("property"):
                uploads_for[os.path.basename(dest)] = int(request.form["property"])
        except ValueError:
            pass
    return jsonify(saved=saved, refused=refused)


def inbox_path(name):
    p = os.path.join(core.inbox_dir(), os.path.basename(name or ""))
    if not os.path.isfile(p):
        raise FileNotFoundError
    return p


@app.route("/inbox-file/<path:name>")
def inbox_file(name):
    try:
        return send_file(inbox_path(name), conditional=True)
    except FileNotFoundError:
        return "", 404


_PREVIEW_CACHE = {}          # (path, size, mtime, page) -> png; the last pages shown, so going back is instant
_PREVIEW_MAX = 40


def _read_bytes(path, tries=6):
    """The whole file in memory. Retries while a scanner, OneDrive or an antivirus still holds it."""
    last = None
    for i in range(tries):
        try:
            with open(path, "rb") as f:
                data = f.read()
            if data:
                return data
        except OSError as e:
            last = e
        time.sleep(0.25 * (i + 1))
    raise last or OSError("empty file")


def render_page(path, page, width=1100):
    """PNG of one page, so the preview looks the same in every window (Windows, Mac, browser)."""
    import io
    st = os.stat(path)
    key = (path, st.st_size, st.st_mtime, page, width)
    if key in _PREVIEW_CACHE:
        return _PREVIEW_CACHE[key]
    data = _read_bytes(path)
    if path.lower().endswith(".pdf"):
        import pypdfium2 as pdfium
        with readers.PDF_LOCK:                      # PDFium is not thread-safe
            pdf = pdfium.PdfDocument(data)
            try:
                n = len(pdf)
                pg = pdf[min(max(page, 0), n - 1)]
                w = pg.get_width()
                bm = pg.render(scale=width / w if w else 1.5)
                img = bm.to_pil().copy()               # own copy, so nothing points into PDFium memory later
                bm.close()
                pg.close()
            finally:
                pdf.close()
    else:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        img.thumbnail((width * 2, width * 3))
        n = 1
    bio = io.BytesIO()
    img.convert("RGB").save(bio, "PNG", optimize=False)
    out = (bio.getvalue(), n)
    if len(_PREVIEW_CACHE) >= _PREVIEW_MAX:
        _PREVIEW_CACHE.pop(next(iter(_PREVIEW_CACHE)))
    _PREVIEW_CACHE[key] = out
    return out


def page_count(path):
    if not path.lower().endswith(".pdf"):
        return 1
    try:
        import pypdfium2 as pdfium
        data = _read_bytes(path)
        with readers.PDF_LOCK:
            pdf = pdfium.PdfDocument(data)
            try:
                return len(pdf)
            finally:
                pdf.close()
    except Exception:
        return 1


def docx_picture(path, w=0):
    """A picture of the first page of a Word file (its text on a white page), for lists and side panels."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1240, 1754
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    font = None
    for f in ("Carlito-Regular.ttf", "DejaVuSans.ttf", "arial.ttf"):
        for base in (os.path.join(core.RES_DIR, "static", "fonts"), ""):
            try:
                font = ImageFont.truetype(os.path.join(base, f) if base else f, 26)
                break
            except OSError:
                continue
        if font:
            break
    font = font or ImageFont.load_default()
    y = 110
    import textwrap
    for line in contracts.text_lines(path, 120):
        for part in (textwrap.wrap(line, 78) or [""]):
            d.text((110, y), part, fill=(20, 20, 20), font=font)
            y += 36
            if y > H - 110:
                break
        if y > H - 110:
            break
    if w:
        im.thumbnail((w * 2, w * 3))
    bio = io.BytesIO()
    im.save(bio, "PNG")
    return bio.getvalue()


def _preview_response(path):
    page = int(request.args.get("page", 0))
    if path.lower().endswith(".docx"):
        r = Response(docx_picture(path, int(request.args.get("w", 0) or 0)), mimetype="image/png")
        r.headers["Cache-Control"] = "no-store"
        return r
    last = None
    for i in range(3):                              # a page that failed once usually works a moment later
        try:
            w = int(request.args.get("w", 0) or 0)
            if w and os.path.splitext(path)[1].lower() not in core.IMAGE_EXT:    # small picture of a PDF's first page
                from PIL import Image
                png, _ = render_page(path, page)
                with Image.open(io.BytesIO(png)) as im:
                    im = im.convert("RGB")
                    im.thumbnail((w * 2, w * 3))
                    bio = io.BytesIO()
                    im.save(bio, "JPEG", quality=80)
                r = Response(bio.getvalue(), mimetype="image/jpeg")
                r.headers["Cache-Control"] = "max-age=600"
                return r
            if w and os.path.splitext(path)[1].lower() in core.IMAGE_EXT:     # small picture for the photo strip
                from PIL import Image, ImageOps
                with Image.open(path) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail((w * 2, w * 2))
                    bio = io.BytesIO()
                    im.save(bio, "JPEG", quality=80)
                r = Response(bio.getvalue(), mimetype="image/jpeg")
                r.headers["Cache-Control"] = "max-age=3600"
                return r
            png, _ = render_page(path, page, 2600 if request.args.get("hd") else 1100)   # hd: sharp when zoomed in
            r = Response(png, mimetype="image/png")
            r.headers["Cache-Control"] = "no-store"
            return r
        except Exception as e:
            last = e
            time.sleep(0.3 * (i + 1))
    print("preview failed:", os.path.basename(path), page, repr(last), flush=True)
    return "", 404


@app.route("/preview/inbox/<path:name>")
def preview_inbox(name):
    try:
        p = inbox_path(name)
    except FileNotFoundError:
        return "", 404
    return _preview_response(p)


@app.route("/preview/doc/<int:doc_id>")
def preview_doc(doc_id):
    d = get_doc(doc_id)
    if not d:
        return "", 404
    return _preview_response(core.doc_abs(core.get_settings(), d))


@app.route("/api/pages")
def pages_api():
    if request.args.get("doc"):
        d = get_doc(int(request.args["doc"]))
        p = core.doc_abs(core.get_settings(), d) if d else ""
    else:
        try:
            p = inbox_path(request.args.get("file", ""))
        except FileNotFoundError:
            p = ""
    return jsonify(pages=page_count(p) if p and os.path.exists(p) else 0)


@app.route("/api/inbox/file", methods=["POST"])
def inbox_file_it():
    b = request.get_json() or {}
    try:
        p = inbox_path(b.get("file"))
    except FileNotFoundError:
        return err("err_file_missing", 404)
    try:
        r = core.file_document(p, b.get("fields") or {}, force=bool(b.get("force")))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    if "duplicate" in r:
        return jsonify(duplicate=r["duplicate"]), 409
    return jsonify(r)


@app.route("/api/inbox/file-many", methods=["POST"])
def inbox_file_many():
    """Files a list of inbox files in one go. Duplicates and errors are reported per file and left in the inbox."""
    out = []
    for item in (request.get_json() or {}).get("items", []):
        name = item.get("file")
        try:
            p = inbox_path(name)
            r = core.file_document(p, item.get("fields") or {}, force=bool(item.get("force")))
            if r.get("id") and split_parent.get(name):
                split_pid[split_parent[name]] = (item.get("fields") or {}).get("property_id")
            if "duplicate" in r:
                out.append({"file": name, "status": "duplicate", "duplicate": r["duplicate"]})
            else:
                out.append({"file": name, "status": "ok", "id": r["id"], "rel_path": r["rel_path"], "rel_path2": r["rel_path2"],
                            "advanced": r.get("advanced", ""), "property_id": (item.get("fields") or {}).get("property_id")})
        except FileNotFoundError:
            out.append({"file": name, "status": "error", "error": "err_file_missing"})
        except ValueError as e:
            out.append({"file": name, "status": "error", "error": str(e)})
        except PermissionError:
            out.append({"file": name, "status": "error", "error": "err_file_locked"})
        except OSError as e:
            out.append({"file": name, "status": "error", "error": "err_generic", "detail": str(e)})
    return jsonify(results=out)


@app.route("/api/inbox/discard", methods=["POST"])
def inbox_discard():
    b = request.get_json() or {}
    try:
        p = inbox_path(b.get("file"))
    except FileNotFoundError:
        return err("err_file_missing", 404)
    d = os.path.join(core.removed_dir(), "_Inbox")
    os.makedirs(d, exist_ok=True)
    base, ext = os.path.splitext(os.path.basename(p))
    dest = core.unique_path(d, base, ext)
    shutil.move(p, dest)
    con = core.db()
    try:
        core.log(con, None, "inbox_discarded", {"file": os.path.basename(p), "to": os.path.basename(dest)})
        con.commit()
    finally:
        con.close()
    return jsonify(ok=True, removed=os.path.basename(dest), file=os.path.basename(p))


@app.route("/api/inbox/restore", methods=["POST"])
def inbox_restore():
    """Undo of Discard: the file comes back from _Removed to the inbox under its old name."""
    b = request.get_json() or {}
    src_dir = os.path.join(core.removed_dir(), "_Inbox")
    src = os.path.abspath(os.path.join(src_dir, os.path.basename(b.get("removed", ""))))
    if not src.startswith(os.path.abspath(src_dir)) or not os.path.isfile(src):
        return err("err_file_missing", 404)
    base, ext = os.path.splitext(os.path.basename(b.get("file") or src))
    dest = core.unique_path(core.inbox_dir(), base, ext)
    shutil.move(src, dest)
    return jsonify(ok=True, file=os.path.basename(dest))


@app.route("/api/docs/<int:doc_id>/unfile", methods=["POST"])
def doc_unfile(doc_id):
    """Undo of filing: the invoice goes back to the inbox; the filed copies go to _Removed (nothing is deleted)."""
    s = core.get_settings()
    d = get_doc(doc_id)
    if not d or d.get("removed"):
        return err("err_not_found", 404)
    src = core.doc_abs(s, d, 2)
    if not (src and os.path.exists(src)):
        src = core.doc_abs(s, d, 1)
    if not (src and os.path.exists(src)):
        return err("err_file_missing", 404)
    base, ext = os.path.splitext(d.get("original_name") or os.path.basename(src))
    dest = core.unique_path(core.inbox_dir(s), base, os.path.splitext(src)[1] or ext)
    shutil.copy2(src, dest)
    core.make_writable(dest)
    try:
        core.remove_document(doc_id, "undo of filing")
    except Exception as e:
        os.remove(dest)
        return err("err_generic", 500, detail=str(e))
    if d.get("property_id"):                          # back in the inbox of the process it came from
        uploads_for[os.path.basename(dest)] = d["property_id"]
    return jsonify(ok=True, file=os.path.basename(dest))


@app.route("/api/docs/<int:doc_id>/restore", methods=["POST"])
def doc_restore(doc_id):
    try:
        return jsonify(core.restore_document(doc_id))
    except ValueError as e:
        return err(str(e))


@app.route("/api/lookup")
def lookup_api():
    s = core.get_settings()
    tax = core.normalize_tax(request.args.get("tax", ""), request.args.get("country", "PT"))
    if not tax:
        return err("err_tax_format")
    con = core.db(s)
    try:
        sup = core.supplier(con, tax["key"])
        if sup and sup.get("legal_name") and not request.args.get("refresh"):
            return jsonify(name=sup["legal_name"], short=sup.get("short_name") or core.suggest_short(sup["legal_name"]),
                           address=sup.get("address", ""), source="saved", tax=tax)
        r = lk.lookup(tax, s)
        if r.get("name"):
            short = (sup or {}).get("short_name") or core.suggest_short(r["name"])
            core.save_supplier(con, tax["key"], legal_name=r["name"], short_name=short, address=r.get("address", ""),
                               country=tax["country"], source=r.get("source"))
            con.commit()
            return jsonify(name=r["name"], short=short, address=r.get("address", ""), source=r.get("source"), tax=tax)
        return jsonify(error=r.get("error", "err_service"), detail=r.get("detail", ""), tax=tax), 404
    finally:
        con.close()


# ---------------------------------------------------------------- properties

@app.route("/api/properties", methods=["POST"])
def property_save():
    b = request.get_json() or {}
    new = not b.get("id")
    try:
        pid = core.save_property_and_move(b)
    except core.PartialMove as e:
        return jsonify(dict(state(), saved_id=e.pid, warn="err_prop_move_partial", failed=len(e.failed)))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    s = core.get_settings()
    con = core.db(s)
    try:
        p = core.get_property(con, pid)
        if b.get("owner_name") and b.get("owner_tax"):   # the client of the project joins the list of clients and suppliers
            try:
                core.party_save(core._party_key(b["owner_tax"], b["owner_name"]), b["owner_name"], tax=b["owner_tax"], apply=False)
            except Exception as e:
                print("project client not saved as party:", repr(e), flush=True)
    except ValueError:
        pass
    finally:
        con.close()
    if p and not p.get("archived_year"):
        core.make_process_folders(s, p)
    return jsonify(dict(state(), saved_id=pid))


@app.route("/api/properties/<int:pid>")
def property_detail(pid):
    s = core.get_settings()
    con = core.db(s)
    try:
        p = core.get_property(con, pid)
        if not p:
            return err("err_not_found", 404)
        docs = core.property_docs(con, pid)
        inv = core.property_invoices(con, pid)
        cl = core.checklist(s, p, docs, invoices=inv)
        summary = core.property_summary(s, con, p)
        core.sync_task_links(con, pid)
        tasks = core.process_tasks(con, pid)
        notes = core.rows(con.execute("SELECT * FROM notes WHERE property_id=? ORDER BY id DESC", (pid,)))
        people = core.process_people(con, pid)
        expenses = core.list_expenses(con, pid)
        listings = core.list_listings(con, pid)
        media = core.rows(con.execute("SELECT * FROM media_batches WHERE property_id=? ORDER BY id", (pid,)))
        hist = core.rows(con.execute("SELECT ts, action, detail, doc_id FROM audit WHERE detail LIKE ? ORDER BY id DESC LIMIT 600",
                                     ('%"property": ' + str(pid) + "%",)))
    finally:
        con.close()
    mine = []
    for h in hist:
        try:
            dd = json.loads(h["detail"] or "{}")
        except ValueError:
            continue
        if dd.get("property") == pid:
            mine.append({"ts": h["ts"], "action": h["action"], "user": dd.get("user", ""),
                         "what": dd.get("task") or dd.get("person") or dd.get("supplier") or dd.get("to") or (os.path.basename(dd.get("file", "")) if dd.get("file") else "")})
    totals = {}
    for d in inv:
        v = core.signed_total(d)
        if v is not None:
            k = (d["kind"], d["currency"] or "")
            totals[k] = totals.get(k, 0) + v
    waiting = [k[0] for k, r in list(read_cache.items()) if os.path.exists(os.path.join(core.inbox_dir(), k[0]))
               and uploads_for.get(k[0]) == pid]
    return jsonify(property=p, docs=docs, invoices=inv, checklist=cl, summary=summary, tasks=tasks, notes=notes, people=people,
                   totals=[{"kind": k[0], "currency": k[1], "sum": round(v, 2)} for k, v in sorted(totals.items())],
                   folder=core.property_folder(s, p), history=mine[:60], waiting=waiting, expenses=expenses, contracts=contracts.register(pid),
                   listings=listings, media=media, handlers=core.handlers_of(p, s),
                   studio=safe(studio_detail, pid) or {},
                   finance=safe(core.property_finance, pid) or {}, units=safe(rentals_brief) and [u for u in rentals_brief() if u["property_id"] == pid],
                   ia_inbox=core.ia_inbox(s), **production_detail(s, pid))


def studio_detail(pid):
    """V3.11.0: acceptance and signed copies, time entries, trips, the templates to apply."""
    con = core.db()
    try:
        tm = core.time_summary(con, pid)
    finally:
        con.close()
    return {"acceptance": core.acceptance(pid), "time": tm, "trips": core.trips_list(pid), "templates": [{"id": t["id"], "name": t["name"]} for t in core.templates_list()]}


def production_detail(s, pid):
    """V3.1: payment plan, shoot days (with crew booked elsewhere the same day), deliverables."""
    con = core.db(s)
    try:
        p = core.get_property(con, pid)
        days = core.shoot_days(con, p)
        clash = core.booking_conflicts(con, pid)
        for d in days:
            d["clash"] = clash.get(d["id"], [])
        ev = core.rows(con.execute("SELECT id, kind, title, day, done FROM cal_events WHERE property_id=? ORDER BY day, id", (pid,)))
        out = {"plan": core.plan_lines(con, p, s), "days": days, "deliverables": core.deliverables(con, pid), "events": ev,
               "fee_value": core._f(p.get("price")) or 0}
        if p.get("business") == core.OWN_BIZ:             # V4.4.0: an own production shows its budget, what was put in and what came back
            con.executescript(core.STUDIO_SCHEMA)
            out["own"] = core.own_summary(con, p)
            out["own_revenue"] = core.revenue_list(con, pid)
        return out
    finally:
        con.close()


# ---- V4.4.0: entities (sets of books), starting funds, owner money movements, revenue of own productions
@app.route("/api/books")
def books_api():
    try:
        return jsonify(core.books(request.args.get("entity") or None))
    except ValueError as e:
        return err(str(e))


@app.route("/api/entities/save", methods=["POST"])
def entity_save_api():
    try:
        return jsonify(ok=True, entities=core.entity_save(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/entities/open", methods=["POST"])
def entity_open_api():
    try:
        return jsonify(ok=True, entities=core.entity_open(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/owner-moves", methods=["POST"])
def move_save_api():
    try:
        return jsonify(ok=True, id=core.move_save(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/owner-moves/<int:i>", methods=["DELETE"])
def move_delete_api(i):
    core.move_delete(i)
    return jsonify(ok=True)


@app.route("/api/own-revenue", methods=["POST"])
def revenue_save_api():
    try:
        return jsonify(ok=True, id=core.revenue_save(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/own-revenue/<int:i>", methods=["DELETE"])
def revenue_delete_api(i):
    core.revenue_delete(i)
    return jsonify(ok=True)


@app.route("/api/calendar")
def calendar_api():
    frm, to = request.args.get("from", ""), request.args.get("to", "")
    try:
        date.fromisoformat(frm), date.fromisoformat(to)
    except ValueError:
        return err("err_date")
    try:
        only = int(request.args.get("project") or 0) or None
    except ValueError:
        only = None
    return jsonify(events=core.calendar_events(frm, to, None, only))


@app.route("/api/cal", methods=["POST"])
def calendar_save_api():
    try:
        i = core.save_cal_event(request.get_json() or {})
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True, id=i)


@app.route("/api/cal/<int:i>", methods=["DELETE"])
def calendar_del_api(i):
    core.delete_cal_event(i)
    return jsonify(ok=True)


@app.route("/api/cal/move", methods=["POST"])
def calendar_move_api():
    b = request.get_json() or {}
    try:
        core.calendar_move(b.get("source"), b.get("id"), b.get("day"))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/calendar/ics", methods=["POST"])
def calendar_ics_api():
    """Saves the calendar (two months back, a year ahead) as an .ics file in the Exports folder and shows it."""
    s = core.get_settings()
    t = date.today()
    ev = core.calendar_events((t - timedelta(days=62)).isoformat(), (t + timedelta(days=366)).isoformat(), s)
    folder = core.export_dir(s)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "Production Studio calendar.ics")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(core.calendar_ics(ev, s.get("ui_lang") or "en"))
    try:
        open_path(path, reveal=True)
    except Exception as e:
        print("calendar export: folder not shown", repr(e), flush=True)
    return jsonify(ok=True, path=path, events=len(ev))


PRICE_HOOK = {}       # V4.5.0: Production Studio's price list (roles and rates for Crew and gear)
OLDPROJ = {}          # V3.1: Production Studio's import of old project folders (scan, run, status)


@app.route("/api/oldproj")
def oldproj_api():
    if not OLDPROJ:
        return err("err_generic")
    return jsonify(OLDPROJ["status"]())


@app.route("/api/oldproj/scan", methods=["POST"])
def oldproj_scan_api():
    if not OLDPROJ:
        return err("err_generic")
    b = request.get_json() or {}
    paths = [x for x in (b.get("paths") or []) if isinstance(x, str) and x.strip()]
    if b.get("pick"):
        path, why = pick_dialog("folder")
        if not path:
            return jsonify(cancelled=True, why=why)
        paths = [path]
    if not paths:
        return err("err_folder")
    if OLDPROJ["status"]().get("status") in ("scanning", "importing"):
        return err("op_busy")
    threading.Thread(target=OLDPROJ["scan"], args=(paths,), daemon=True).start()
    return jsonify(ok=True, paths=paths)


@app.route("/api/oldproj/upload", methods=["POST"])
def oldproj_upload_api():
    """A project folder dropped on the window: its documents arrive here with their paths inside the folder, then the
    same reading as a chosen folder runs on them (footage is not sent: the program cannot know where it is kept)."""
    if not OLDPROJ:
        return err("err_generic")
    base = os.path.join(core.DATA, "_dropped_projects", time.strftime("%Y%m%d-%H%M%S"))
    files, rels = request.files.getlist("files"), request.form.getlist("rel")
    for i, f in enumerate(files):
        rel = (rels[i] if i < len(rels) else f.filename) or f.filename
        parts = [core.clean_part(x, " ") or "_" for x in re.split(r"[\\/]+", rel) if x not in ("", ".", "..")]
        if not parts:
            continue
        dst = os.path.join(base, *parts)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        f.save(dst)
    if not os.path.isdir(base):
        return err("err_folder")
    tops = [os.path.join(base, d) for d in sorted(os.listdir(base)) if os.path.isdir(os.path.join(base, d))]
    threading.Thread(target=OLDPROJ["scan"], args=(tops or [base],), daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/oldproj/run", methods=["POST"])
def oldproj_run_api():
    if not OLDPROJ:
        return err("err_generic")
    b = request.get_json() or {}
    if OLDPROJ["status"]().get("status") != "ready":
        return err("op_not_ready")
    threading.Thread(target=OLDPROJ["run"], args=(b.get("choices") or [], bool(b.get("copy_photos")), bool(b.get("delete_originals"))), daemon=True).start()
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/plan", methods=["POST"])
def plan_api(pid):
    b = request.get_json() or {}
    try:
        if b.get("preset"):
            lines = core.preset_plan(b["preset"], core.get_settings().get("ui_lang") or "en", b.get("months"), b.get("start") or "")
        else:
            lines = b.get("lines") or []
        core.save_plan(pid, lines)
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/paid", methods=["POST"])
def paid_api():
    b = request.get_json() or {}
    try:
        core.set_paid(b.get("kind") or "", int(b.get("id") or 0), bool(b.get("paid")))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/days", methods=["POST"])
def day_api(pid):
    try:
        i = core.save_shoot_day(pid, request.get_json() or {})
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True, id=i)


@app.route("/api/properties/<int:pid>/days/<int:did>/post", methods=["POST"])
def day_post_api(pid, did):
    b = request.get_json() or {}
    try:
        core.set_day_post(pid, did, b.get("step") or "", bool(b.get("done")))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/days/<int:did>", methods=["DELETE"])
def day_del_api(pid, did):
    core.delete_shoot_day(pid, did)
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/deliverables", methods=["POST"])
def deliv_api(pid):
    try:
        i = core.save_deliverable(pid, request.get_json() or {})
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True, id=i)


@app.route("/api/properties/<int:pid>/deliverables/<int:did>", methods=["DELETE"])
def deliv_del_api(pid, did):
    core.delete_deliverable(pid, did)
    return jsonify(ok=True)


@app.route("/api/agreements/spec")
def agreements_spec():
    return jsonify(dict(agreements.spec(core.get_settings().get("ui_lang") or "pt"), library=agreements.library()))


@app.route("/api/agreements/prefill", methods=["POST"])
def agreements_prefill():
    b = request.get_json(force=True) or {}
    if b.get("from_contract"):
        try:
            d = agreements.saved_data(int(b["from_contract"]))
        except (ValueError, TypeError):
            return err("err_not_found", 404)
        for k in ("sign_date",):
            d[k] = date.today().isoformat()
        return jsonify(d)
    kind = b.get("kind") if b.get("kind") in agreements.KINDS else "lease"
    return jsonify(agreements.prefill(kind, core._int(b.get("property_id")) or None, core._int(b.get("rental_id")) or None,
                                      core._int(b.get("person_id")) or None))


@app.route("/api/agreements/person/<int:person_id>")
def agreements_person(person_id):
    con = core.db()
    try:
        x = con.execute("SELECT * FROM people WHERE id=?", (person_id,)).fetchone()
    finally:
        con.close()
    if not x:
        return err("err_not_found", 404)
    return jsonify(agreements.person_fields(dict(x), request.args.get("prefix") or "t_"))


@app.route("/api/agreements/clauses", methods=["POST"])
def agreements_clauses():
    b = request.get_json(force=True) or {}
    return jsonify(clauses=agreements.default_clauses(b.get("kind") or "lease", b))


@app.route("/api/agreements/preview", methods=["POST"])
def agreements_preview():
    b = request.get_json(force=True) or {}
    labels = {f["key"]: f["label"] for sec in agreements.spec(core.get_settings().get("ui_lang") or "pt")[b.get("kind") or "lease"] for f in sec["fields"]}
    r = agreements.render(b)
    return jsonify(html=agreements.preview_html(r, labels), missing=[{"key": k, "label": labels.get(k, k)} for k in r["missing"]],
                   warnings=r["warnings"], refs=[x[2] for x in r["refs"]])


@app.route("/api/agreements/generate", methods=["POST"])
def agreements_generate():
    b = request.get_json(force=True) or {}
    try:
        r = agreements.generate(b)
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    return jsonify(r)


@app.route("/api/agreements/library", methods=["POST"])
def agreements_library_add():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(library=agreements.library_add(b.get("kind"), b.get("title"), b.get("text")))
    except ValueError as e:
        return err(str(e))


@app.route("/api/agreements/library/<lid>", methods=["DELETE"])
def agreements_library_del(lid):
    return jsonify(library=agreements.library_remove(lid))


@app.route("/api/properties/<int:pid>/handler", methods=["POST"])
def property_handler(pid):
    b = request.get_json(force=True) or {}
    try:
        core.set_handler(pid, b.get("stage"), b.get("handler"))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/budget", methods=["POST"])
def property_budget(pid):
    b = request.get_json(force=True) or {}
    try:
        core.save_budget(pid, b.get("budgets") or {})
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True, finance=core.property_finance(pid))


@app.route("/api/properties/<int:pid>/requests")
def property_requests(pid):
    try:
        return jsonify(core.missing_requests(pid, core.get_settings().get("ui_lang") or "pt"))
    except ValueError as e:
        return err(str(e))


@app.route("/api/bookings", methods=["POST"])
def booking_save():
    b = request.get_json(force=True) or {}
    try:
        bid = core.save_booking(b)
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True, id=bid)


@app.route("/api/bookings/<int:bid>", methods=["DELETE"])
def booking_delete(bid):
    core.delete_booking(bid)
    return jsonify(ok=True)


@app.route("/api/impic")
def impic_get():
    try:
        return jsonify(core.impic_rows(request.args.get("period") or core.previous_quarter()))
    except ValueError as e:
        return err(str(e))


@app.route("/api/impic.xlsx", methods=["POST"])
def impic_export():
    b = request.get_json(force=True) or {}
    try:
        kept = core.impic_xlsx(b.get("period") or core.previous_quarter(), core.get_settings().get("ui_lang") or "pt")
    except ValueError as e:
        return err(str(e))
    name = os.path.basename(kept)                    # a copy stays in the archive (_archive/IMPIC); this one is to work with
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        dest = core.unique_path(downloads_dir(), os.path.splitext(name)[0], ".xlsx")
    shutil.copyfile(kept, dest)
    return jsonify(ok=True, path=dest)


@app.route("/api/impic/mark", methods=["POST"])
def impic_mark():
    b = request.get_json(force=True) or {}
    try:
        core.impic_mark(b.get("period") or "", bool(b.get("sent", True)), b.get("note") or "")
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


# ---------------------------------------------------------------- expenses
@app.route("/api/types", methods=["POST"])
def types_add():
    b = request.get_json() or {}
    try:
        k = core.add_custom_type(b.get("name"), b.get("stage") or "")
    except ValueError as e:
        return err(str(e))
    return jsonify(key=k, state=state())


@app.route("/api/types/<key>", methods=["DELETE"])
def types_remove(key):
    try:
        core.remove_custom_type(key)
    except ValueError as e:
        return err(str(e))
    return jsonify(state())


# ---------------------------------------------------------------- contract templates
@app.route("/api/templates", methods=["POST"])
def template_add():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".docx"):
        return err("err_template_docx")
    tmpd = os.path.join(core.APP_DIR, "data", "tmp")
    os.makedirs(tmpd, exist_ok=True)
    tmp = os.path.join(tmpd, "upload_template.docx")
    f.save(tmp)
    try:
        t = contracts.add_template(tmp, request.form.get("name") or os.path.splitext(f.filename)[0], request.form.get("doc_type") or "prop_other")
    except Exception as e:
        print("template read failed:", repr(e), flush=True)
        return err("err_template_read", detail=str(e))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return jsonify(template=t, state=state())


@app.route("/api/templates/<tid>", methods=["POST"])
def template_save(tid):
    b = request.get_json() or {}
    b["id"] = tid
    return jsonify(template=contracts.save_template(b), state=state())


@app.route("/api/templates/<tid>", methods=["DELETE"])
def template_remove(tid):
    contracts.remove_template(tid)
    return jsonify(state())


@app.route("/api/templates/<tid>/preview", methods=["POST"])
def template_preview(tid):
    """The document with the values typed so far, as HTML, for the live preview."""
    b = request.get_json() or {}
    t = contracts.get_template(tid)
    if not t:
        return err("err_not_found", 404)
    vals = contracts.values_for(b.get("property_id") or None, fields=t.get("fields"), picked=(b.get("values") or {}).get("_picked"))
    if t.get("numbered"):
        con = core.db()
        try:
            n, y = contracts.next_number(con, tid)
        finally:
            con.close()
        vals["contract.number"] = f"{n:03d}/{y}"
        vals["contract.seq"], vals["contract.year"] = f"{n:03d}", str(y)
    vals.update({k: v for k, v in (b.get("values") or {}).items() if k != "_picked"})
    contracts.derive(vals, b.get("values"))
    return jsonify(html=contracts.preview_html(contracts.template_path(t), t["fields"], vals, highlight=b.get("highlight", True)), known=vals)


@app.route("/api/templates/<tid>/generate", methods=["POST"])
def template_generate(tid):
    b = request.get_json() or {}
    try:
        return jsonify(contracts.generate(tid, int(b.get("property_id") or 0) or None, b.get("values") or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/contracts/<int:cid>/html")
def contract_html(cid):
    p = contracts.contract_file(cid)
    if not p or not os.path.exists(p):
        return err("err_file_missing", 404)
    return jsonify(html=contracts.preview_html(p, [], {}, highlight=False))


@app.route("/api/contracts/<int:cid>/open", methods=["POST"])
def contract_open(cid):
    p = contracts.contract_file(cid)
    if not p or not os.path.exists(p):
        return err("err_file_missing", 404)
    open_path(p, reveal=bool((request.get_json() or {}).get("reveal")))
    return jsonify(ok=True)


@app.route("/api/contracts/<int:cid>/save-copy", methods=["POST"])
def contract_save_copy(cid):
    p = contracts.contract_file(cid)
    if not p or not os.path.exists(p):
        return err("err_file_missing", 404)
    name = os.path.basename(p)
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        base, ext = os.path.splitext(name)
        dest = core.unique_path(downloads_dir(), base, ext)
    shutil.copyfile(p, dest)
    core.make_writable(dest)
    return jsonify(path=dest)


@app.route("/api/contracts/<int:cid>/link", methods=["POST"])
def contract_link(cid):
    try:
        return jsonify(contracts.link_contract(cid, int((request.get_json() or {}).get("property_id") or 0)))
    except ValueError as e:
        return err(str(e))


@app.route("/api/templates/cmi-restore", methods=["POST"])
def cmi_restore():
    try:
        t = contracts.make_cmi_again()
        return jsonify(ok=True, id=t["id"])
    except Exception as e:
        print("CMI restore:", repr(e), flush=True)
        return err(str(e) if isinstance(e, ValueError) else "err_cmi_detail", detail=repr(e))


@app.route("/api/company/logo", methods=["GET", "POST", "DELETE"])
def company_logo():
    p = contracts.logo_path()
    if request.method == "GET":
        if not os.path.exists(p):
            return "", 404
        return send_file(p, mimetype="image/png", max_age=0)
    if request.method == "DELETE":
        if os.path.exists(p):
            core.make_writable(p)
            rem = core.removed_dir()
            os.makedirs(rem, exist_ok=True)
            shutil.move(p, core.unique_path(rem, "logo", ".png"))
        return jsonify(ok=True)
    f = request.files.get("file")
    if not f:
        return err("err_upload")
    try:
        return jsonify(contracts.save_logo(f.read()))
    except Exception as e:
        print("logo:", repr(e), flush=True)
        return err("err_logo")


@app.route("/api/contracts")
def contracts_list():
    return jsonify(contracts.register(int(request.args["property"]) if request.args.get("property") else None))


@app.route("/api/contracts.xlsx", methods=["POST"])
def contracts_xlsx():
    name = "Registo_de_contratos_" + date.today().isoformat() + ".xlsx"
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        base, ext = os.path.splitext(name)
        dest = core.unique_path(downloads_dir(), base, ext)
    with open(dest, "wb") as fh:
        fh.write(contracts.register_xlsx())
    return jsonify(path=dest)


@app.route("/api/docs/<int:doc_id>/html")
def doc_html(doc_id):
    """A filed Word file shown in the viewer."""
    d = get_doc(doc_id)
    p = core.doc_abs(core.get_settings(), d) if d else ""
    if not p or not p.lower().endswith(".docx") or not os.path.exists(p):
        return err("err_file_missing", 404)
    return jsonify(html=contracts.preview_html(p, [], {}, highlight=False))


@app.route("/api/listings", methods=["POST"])
def listing_save():
    try:
        return jsonify(core.save_listing(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/listings/<int:lid>", methods=["DELETE"])
def listing_delete(lid):
    core.delete_listing(lid)
    return jsonify(ok=True)


@app.route("/api/expenses", methods=["POST"])
def expense_save():
    try:
        return jsonify(core.save_expense(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/expenses/<int:eid>", methods=["DELETE"])
def expense_delete(eid):
    core.delete_expense(eid)
    return jsonify(ok=True)


@app.route("/api/expenses/with-file", methods=["POST"])
def expense_with_file():
    """A new expense with its receipt: the receipt is filed in the process (Despesas) and the expense made from it."""
    f = request.files.get("file")
    fields = json.loads(request.form.get("fields") or "{}")
    if not f or not f.filename:
        return err("err_upload")
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff"):
        return err("err_upload")
    tmpd = os.path.join(core.APP_DIR, "data", "tmp")
    os.makedirs(tmpd, exist_ok=True)
    tmp = core.unique_path(tmpd, core.clean_part(os.path.splitext(f.filename)[0], "_") or "recibo", ext)
    f.save(tmp)
    if not core.money_str(fields.get("amount")):
        os.remove(tmp)
        return err("err_amount")
    fd = {"property_id": fields.get("property_id"), "doc_type": "despesa", "doc_date": fields.get("exp_date") or date.today().isoformat(),
          "party_short": fields.get("supplier", ""), "party_name": fields.get("supplier", ""), "party_tax": fields.get("supplier_tax", ""),
          "total": fields.get("amount"), "exp_cat": fields.get("category"), "note": fields.get("note", ""), "expires": "", "number": ""}
    try:
        r = core.file_property_doc(tmp, fd, force=True)
    except ValueError as e:
        return err(str(e))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return jsonify(r)


@app.route("/api/docs/send-ia", methods=["POST"])
def docs_send_ia():
    try:
        return jsonify(core.send_docs_to_ia((request.get_json() or {}).get("ids") or []))
    except ValueError as e:
        return err(str(e))


@app.route("/api/expenses/send-ia", methods=["POST"])
def expense_send_ia():
    try:
        return jsonify(core.send_to_ia((request.get_json() or {}).get("ids") or []))
    except ValueError as e:
        return err(str(e))
    except OSError as e:
        return err("err_ia_copy", 500, detail=str(e))


# ---------------------------------------------------------------- V3.10.0: link what already exists instead of copying it
DOC_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp")
FOLDER_SCAN_MAX = 400


def _project_roots(p):
    """The folders a project's own papers can sit in: the footage folder, the folder it was imported from, and the one chosen by hand."""
    out = []
    cands = [p.get("footage") or "", p.get("source_folder") or ""]
    m = re.match(r"Imported from (.+)$", (p.get("note") or "").strip().splitlines()[0] if (p.get("note") or "").strip() else "")
    if m:
        cands.append(m.group(1).strip())
    for c in cands:
        c = (c or "").strip()
        if c and os.path.isdir(c) and os.path.realpath(c) not in [os.path.realpath(x) for x in out]:
            out.append(c)
    return out


def _doc_brief(d):
    return {"id": d["id"], "family": d.get("family") or "", "kind": d.get("kind") or "", "doc_type": d.get("doc_type") or "", "stage": d.get("stage") or "",
            "number": d.get("number") or "", "party_name": d.get("party_name") or "", "total": d.get("total") or "", "currency": d.get("currency") or "",
            "doc_date": d.get("doc_date") or "", "note": d.get("note") or "", "original_name": d.get("original_name") or "", "property_id": d.get("property_id"),
            "rel_path": d.get("rel_path") or ""}


def _unclassified(con, pid):
    out = []
    for d in core.rows(con.execute("SELECT * FROM documents WHERE removed=0 AND property_id=? AND family='property' AND COALESCE(doc_type,'') IN ('','prop_other') "
                                   "ORDER BY doc_date DESC, id DESC", (pid,))):
        out.append(_doc_brief(d))
    for d in core.rows(con.execute("SELECT * FROM documents WHERE removed=0 AND property_id=? AND family='invoice' AND (COALESCE(total,'') IN ('','0','0.0') "
                                   "OR COALESCE(party_name,'') IN ('','?')) ORDER BY doc_date DESC, id DESC", (pid,))):
        out.append(dict(_doc_brief(d), incomplete=True))
    return out


def _streams_sha(path):
    """The picture inside a PDF made from an image: the same picture gives the same value whatever the title and date of the PDF are."""
    import hashlib
    b = open(path, "rb").read()
    h = hashlib.sha256()
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", b, re.S):
        h.update(m.group(1))
    return h.hexdigest()


def _find_archive_doc(con, path):
    """The archive document that already is this file, or None. A PDF is matched by its content; a picture by its name and the picture inside."""
    if path.lower().endswith(".pdf"):
        try:
            if os.path.getsize(path) > 60 * 1024 * 1024:
                return None
            r = con.execute("SELECT * FROM documents WHERE removed=0 AND sha256=? ORDER BY id LIMIT 1", (core.sha256_file(path),)).fetchone()
        except OSError:
            return None
        return dict(r) if r else None
    tmpd = tempfile.mkdtemp(prefix="pf_")
    try:
        tmp = os.path.join(tmpd, "x.pdf")
        try:
            core.image_to_pdf(path, tmp)
        except Exception:
            return None
        key = _streams_sha(tmp)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    _pic_index(con)
    r = con.execute("SELECT d.* FROM documents d JOIN pic_keys k ON k.doc_id=d.id WHERE d.removed=0 AND k.key=? ORDER BY d.id LIMIT 1", (key,)).fetchone()
    return dict(r) if r else None


def _pic_index(con):
    """Once per document: the picture inside every archived document that started as an image, so a file in a folder can be recognised."""
    con.execute("CREATE TABLE IF NOT EXISTS pic_keys(doc_id INTEGER PRIMARY KEY, key TEXT)")
    s = core.get_settings()
    todo = core.rows(con.execute("SELECT * FROM documents WHERE removed=0 AND id NOT IN (SELECT doc_id FROM pic_keys) AND LOWER(COALESCE(original_name,'')) NOT LIKE '%.pdf' LIMIT 4000"))
    for d in todo:
        key = ""
        try:
            ap = core.doc_abs(s, d)
            if os.path.exists(ap) and ap.lower().endswith(".pdf"):
                key = _streams_sha(ap)
        except Exception:
            key = ""
        con.execute("INSERT OR REPLACE INTO pic_keys(doc_id, key) VALUES(?,?)", (d["id"], key))
    if todo:
        con.commit()


def _scan_roots(roots, con):
    files = []
    for r in roots:
        for dp, dn, fn in os.walk(r):
            dn[:] = [x for x in dn if not x.startswith(".") and x.lower() not in ("$recycle.bin", "__macosx")]
            if dp[len(r):].count(os.sep) >= 5:
                dn[:] = []
            for f in sorted(fn):
                if f.lower().endswith(DOC_EXT) and not f.startswith("."):
                    files.append(os.path.join(dp, f))
                    if len(files) >= FOLDER_SCAN_MAX:
                        return files, True
    return files, False


@app.route("/api/properties/<int:pid>/files")
def prop_files(pid):
    """What can be linked to a project: files of its own folders (with the archive document they already are, if any) and the unclassified ones."""
    con = core.db()
    try:
        p = core.get_property(con, pid)
        if not p:
            return err("err_not_found", 404)
        roots = _project_roots(p)
        paths, capped = _scan_roots(roots, con)
        items = []
        for path in paths:
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            row = _find_archive_doc(con, path)
            d = _doc_brief(row) if row else None
            base = next((r for r in roots if os.path.realpath(path).startswith(os.path.realpath(r))), roots[0] if roots else "")
            items.append({"path": path, "name": os.path.basename(path), "rel": os.path.relpath(path, base).replace("\\", "/"), "size": size, "doc": d,
                          "linked": bool(d and d["property_id"] == pid)})
        return jsonify(roots=roots, capped=capped, files=items, unclassified=_unclassified(con, pid),
                       types=[{"key": k, "stage": core.type_stage(k, p)} for k in core.PROP_TYPE_KEYS], stages=core.stages_of(p))
    finally:
        con.close()


@app.route("/api/properties/<int:pid>/folder", methods=["POST"])
def prop_set_folder(pid):
    """A folder to look in, chosen by hand: kept on the project."""
    path = ((request.get_json() or {}).get("path") or "").strip()
    if path and not os.path.isdir(path):
        return err("err_folder_missing")
    con = core.db()
    try:
        if "source_folder" not in [r[1] for r in con.execute("PRAGMA table_info(properties)")]:
            con.execute("ALTER TABLE properties ADD COLUMN source_folder TEXT")
        con.execute("UPDATE properties SET source_folder=? WHERE id=?", (path, pid))
        con.commit()
    finally:
        con.close()
    return jsonify(ok=True)


def _link_doc(pid, doc_id, as_, doc_type="", stage=""):
    con = core.db()
    try:
        d = con.execute("SELECT * FROM documents WHERE id=? AND removed=0", (doc_id,)).fetchone()
        if not d:
            raise ValueError("err_not_found")
        d = dict(d)
    finally:
        con.close()
    if as_ in ("cost", "income"):
        if d.get("family") != "invoice":
            raise ValueError("err_link_not_invoice")
        if d.get("kind") != ("expense" if as_ == "cost" else "income"):
            raise ValueError("err_link_wrong_kind")
        core.update_document(doc_id, {"property_id": pid})
    else:
        if d.get("family") != "property":
            raise ValueError("err_link_not_document")
        f = {"property_id": pid}
        if doc_type:
            f["doc_type"] = doc_type
        if stage:
            f["stage"] = stage
        core.update_document(doc_id, f)
    return doc_id


@app.route("/api/properties/<int:pid>/link", methods=["POST"])
def prop_link(pid):
    """Points an archive document at a project (its costs, its income or its documents). Nothing is copied."""
    b = request.get_json() or {}
    try:
        return jsonify(ok=True, id=_link_doc(pid, int(b.get("doc_id") or 0), b.get("as") or "doc", b.get("doc_type") or "", b.get("stage") or ""))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")


@app.route("/api/properties/<int:pid>/unlink", methods=["POST"])
def prop_unlink(pid):
    """An invoice stops belonging to the project and stays in the archive."""
    did = int((request.get_json() or {}).get("doc_id") or 0)
    con = core.db()
    try:
        d = con.execute("SELECT family, property_id FROM documents WHERE id=? AND removed=0", (did,)).fetchone()
    finally:
        con.close()
    if not d or d[0] != "invoice" or d[1] != pid:
        return err("err_not_found", 404)
    try:
        core.update_document(did, {"property_id": ""})
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/classify", methods=["POST"])
def prop_classify(pid):
    """Several unclassified documents at once: [{doc_id, doc_type, stage}]."""
    n = 0
    for x in (request.get_json() or {}).get("items") or []:
        try:
            core.update_document(int(x["doc_id"]), {k: x[k] for k in ("doc_type", "stage", "party_name", "total", "kind") if x.get(k)})
            n += 1
        except (ValueError, KeyError, PermissionError):
            continue
    return jsonify(ok=True, n=n)


@app.route("/api/properties/<int:pid>/file-path", methods=["POST"])
def prop_file_path(pid):
    """A file of the project's own folder: when the archive already holds the same content it is only linked, otherwise it is filed once."""
    b = request.get_json() or {}
    path = os.path.realpath(str(b.get("path") or ""))
    con = core.db()
    try:
        p = core.get_property(con, pid)
        if not p:
            return err("err_not_found", 404)
        if not any(path.startswith(os.path.realpath(r)) for r in _project_roots(p)) or not os.path.isfile(path):
            return err("err_path_outside")
        row = _find_archive_doc(con, path)
        row = [row["id"]] if row else None
        cid = core.first_company_id(con)
    finally:
        con.close()
    as_ = b.get("as") or "doc"
    try:
        if row:
            _link_doc(pid, row[0], as_, b.get("doc_type") or "", b.get("stage") or "")
            return jsonify(ok=True, id=row[0], linked=True)
        tmpd = tempfile.mkdtemp(prefix="pf_")
        tmp = os.path.join(tmpd, os.path.basename(path))
        shutil.copy2(path, tmp)
        try:
            if as_ in ("cost", "income"):
                f = {"family": "invoice", "kind": "expense" if as_ == "cost" else "income", "doc_type": "invoice", "company_id": cid, "property_id": pid,
                     "doc_date": b.get("date") or date.today().isoformat(), "party_name": b.get("party") or "?", "party_short": b.get("party") or "?",
                     "total": b.get("total") or "", "currency": p.get("currency") or "", "paid": bool(b.get("paid"))}
            else:
                f = {"family": "property", "property_id": pid, "doc_type": b.get("doc_type") or "prop_other", "doc_date": b.get("date") or date.today().isoformat(),
                     "note": os.path.basename(path)}
                if b.get("stage"):
                    f["stage"] = b["stage"]
            r = core.file_document(tmp, f, force=True)
        finally:
            shutil.rmtree(tmpd, ignore_errors=True)
        return jsonify(ok=True, id=(r or {}).get("id"), linked=False)
    except ValueError as e:
        return err(str(e))


@app.route("/api/properties/<int:pid>/expenses.xlsx", methods=["POST"])
def expenses_export(pid):
    data, p = core.expenses_xlsx(pid, (request.get_json() or {}).get("lang") or core.get_settings()["ui_lang"])
    name = core.clean_part(f"Despesas_{p['ref']}", "_") + ".xlsx"
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        base, ext = os.path.splitext(name)
        dest = core.unique_path(downloads_dir(), base, ext)
    with open(dest, "wb") as fh:
        fh.write(data)
    return jsonify(path=dest)


@app.route("/api/inbox/split", methods=["POST"])
def inbox_split():
    """A scan holding several documents: one PDF per page group, back in the inbox; the original goes to _Removed."""
    b = request.get_json() or {}
    try:
        p = inbox_path(b.get("file"))
    except FileNotFoundError:
        return err("err_file_missing", 404)
    if not p.lower().endswith(".pdf"):
        return err("err_split_pdf")
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(p)
    n = len(reader.pages)
    # parts: "1-2,3,4-6"; empty: one file per page
    spec = (b.get("parts") or "").replace(" ", "")
    groups = []
    try:
        for part in (spec.split(",") if spec else [str(i + 1) for i in range(n)]):
            a, _, z = part.partition("-")
            a, z = int(a), int(z or a)
            if not (1 <= a <= z <= n):
                raise ValueError
            groups.append(list(range(a - 1, z)))
    except ValueError:
        return err("err_split_parts")
    made = split_file(p, groups, os.path.basename(p))
    return jsonify(files=made, pages=n)


path_hint = {}             # inbox file -> the folders it was dropped from ("Processo X/Escrituras")
split_parent = {}          # file made by splitting a scan -> the scan it came from
split_pid = {}             # scan -> the process its parts were filed in


def split_file(p, groups, fn):
    """Writes one PDF per group of pages into the inbox (same process as the original), the original goes to _Removed."""
    try:
        from pypdf import PdfReader, PdfWriter
        reader = PdfReader(p)
    except Exception:
        return []
    base = os.path.splitext(os.path.basename(p))[0]
    made = []
    for g in groups:
        w = PdfWriter()
        for i in g:
            w.add_page(reader.pages[i])
        label = f"p{g[0] + 1}" + (f"-{g[-1] + 1}" if len(g) > 1 else "")
        out = core.unique_path(core.inbox_dir(), f"{base}_{label}", ".pdf")
        with open(out, "wb") as fh:
            w.write(fh)
        if uploads_for.get(fn):
            uploads_for[os.path.basename(out)] = uploads_for[fn]
        split_parent[os.path.basename(out)] = fn
        made.append(os.path.basename(out))
    d = os.path.join(core.removed_dir(), "_Inbox")
    os.makedirs(d, exist_ok=True)
    bb, ext = os.path.splitext(os.path.basename(p))
    shutil.move(p, core.unique_path(d, bb, ext))
    con = core.db()
    try:
        core.log(con, None, "inbox_split", {"file": fn, "into": made})
        con.commit()
    finally:
        con.close()
    print(f"split {fn} into {made}", flush=True)
    return made


@app.route("/api/properties/<int:pid>", methods=["DELETE"])
def property_delete(pid):
    try:
        core.delete_property(pid)
    except ValueError as e:
        return err(str(e))
    return jsonify(state())


@app.route("/api/properties/<int:pid>/stage", methods=["POST"])
def property_stage(pid):
    try:
        core.set_stage(pid, (request.get_json() or {}).get("stage"))
    except ValueError as e:
        return err(str(e))
    return jsonify(state())


@app.route("/api/properties/<int:pid>/archive", methods=["POST"])
def property_investor(pid):
    b = request.get_json() or {}
    try:
        r = core.archive_process(pid, b.get("state") or "done", b.get("lang") or core.get_settings().get("ui_lang") or "pt")
    except ValueError as e:
        return err(str(e))
    except OSError as e:
        return err("err_file_locked", detail=str(e))
    return jsonify(dict(state(), dossier=r.get("dossier", "")))


@app.route("/api/properties/<int:pid>/reopen", methods=["POST"])
def property_reopen(pid):
    try:
        core.reopen_process(pid)
        s = core.get_settings()
        con = core.db(s)
        try:
            core.make_process_folders(s, core.get_property(con, pid))
        finally:
            con.close()
    except ValueError as e:
        return err(str(e))
    except OSError as e:
        return err("err_file_locked", detail=str(e))
    return jsonify(state())


@app.route("/api/properties/<int:pid>/na", methods=["POST"])
def property_na(pid):
    """Marks one checklist document as not applicable for this process (or applicable again)."""
    b = request.get_json() or {}
    with core.lock:
        con = core.db()
        try:
            p = core.get_property(con, pid)
            if not p:
                return err("err_not_found", 404)
            na = [x for x in p["na"] if x != b.get("type")]
            if b.get("na"):
                na.append(b.get("type"))
            con.execute("UPDATE properties SET na=?, updated=? WHERE id=?", (json.dumps([x for x in na if x in core.CHECK_KEYS]), core.now(), pid))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/open", methods=["POST"])
def property_open(pid):
    s = core.get_settings()
    con = core.db(s)
    try:
        p = core.get_property(con, pid)
    finally:
        con.close()
    if not p:
        return err("err_not_found", 404)
    d = core.property_folder(s, p)
    try:
        os.makedirs(d, exist_ok=True)
        open_path(d)
    except Exception as e:
        return err("err_open", 500, detail=str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/dossier", methods=["POST"])
def property_dossier(pid):
    b = request.get_json() or {}
    try:
        r = core.export_dossier(pid, b.get("lang") or core.get_settings().get("ui_lang") or "pt", with_invoices=b.get("invoices", True) is not False)
    except ValueError as e:
        return err(str(e))
    return jsonify(path=r["path"], name=os.path.basename(r["path"]), count=r["count"], missing=r["missing"])


@app.route("/api/properties/<int:pid>/note", methods=["POST"])
def property_note(pid):
    try:
        core.add_note(pid, (request.get_json() or {}).get("text"))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/notes/<int:nid>", methods=["POST", "DELETE"])
def note_change(nid):
    try:
        core.change_note(nid, (request.get_json() or {}).get("text") if request.method == "POST" else None)
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/tasks", methods=["POST"])
def task_save():
    try:
        core.LAST_MOVE["stage"] = ""
        tid = core.save_task(request.get_json() or {})
    except ValueError as e:
        return err(str(e))
    return jsonify(id=tid, moved=core.LAST_MOVE["stage"])


@app.route("/api/tasks/<int:tid>", methods=["DELETE"])
def task_delete(tid):
    core.delete_task(tid)
    return jsonify(ok=True)


@app.route("/api/people")
def people_api():
    con = core.db()
    try:
        return jsonify(core.list_people(con, request.args.get("q", "").strip()))
    finally:
        con.close()


@app.route("/api/people", methods=["POST"])
def person_save():
    b = request.get_json() or {}
    try:
        person = core.save_person(b)
        if b.get("link_property"):
            core.link_person(int(b["link_property"]), person, b.get("role") or "other")
    except ValueError as e:
        return err(str(e))
    return jsonify(id=person)


@app.route("/api/people/<int:person_id>", methods=["DELETE"])
def person_delete(person_id):
    try:
        core.delete_person(person_id)
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/people", methods=["POST"])
def property_people(pid):
    b = request.get_json() or {}
    try:
        core.link_person(pid, int(b.get("person_id") or 0), b.get("role") or "other", on=b.get("on", True) is not False)
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/suppliers")
def suppliers_api():
    con = core.db()
    try:
        return jsonify(core.rows(con.execute("SELECT * FROM suppliers ORDER BY COALESCE(NULLIF(short_name,''), legal_name) COLLATE NOCASE")))
    finally:
        con.close()


@app.route("/api/parties")
def parties_api():
    return jsonify(core.parties_list())


@app.route("/api/parties", methods=["POST"])
def party_save_api():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(core.party_save(b.get("key") or "", b.get("name"), b.get("legal"), b.get("tax"), b.get("apply", True) is not False))
    except ValueError as e:
        return err(str(e))


@app.route("/api/suppliers", methods=["POST"])
def supplier_save():
    b = request.get_json() or {}
    with core.lock:
        con = core.db()
        try:
            core.save_supplier(con, b["tax_key"], short_name=str(b.get("short_name", "")).strip())
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)


# ---------------------------------------------------------------- archive

@app.route("/api/docs")
def docs_api():
    a = request.args
    return jsonify(core.list_documents(a.get("company"), a.get("year", ""), a.get("month", ""), a.get("kind", ""), a.get("q", "").strip(),
                                       removed=a.get("removed") == "1", family=a.get("family", ""), property_id=a.get("property") or None,
                                       person_id=a.get("person") or None, date_from=a.get("from", ""), date_to=a.get("to", "")))


@app.route("/api/docs/<int:doc_id>")
def doc_one_api(doc_id):
    d = core.get_document_full(doc_id)
    if not d:
        return err("err_nodoc", 404)
    d.pop("body", None)
    return jsonify(d)


@app.route("/api/docs/zip", methods=["POST"])
def docs_zip():
    """The chosen documents in one zip: the program asks where to save it (Downloads when there is no window)."""
    ids = (request.get_json() or {}).get("ids") or []
    if not ids:
        return err("err_nothing_to_export")
    s = core.get_settings()
    name = (request.get_json() or {}).get("name") or ("Documentos_" + date.today().isoformat())
    name = core.clean_part(name, s["replace_char"]) + ".zip"
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        base, ext = os.path.splitext(name)
        dest = core.unique_path(downloads_dir(), base, ext)
    try:
        return jsonify(core.zip_documents(ids, dest))
    except ValueError as x:
        return err(str(x))


def downloads_dir():
    d = os.path.join(os.path.expanduser("~"), "Downloads")
    return d if os.path.isdir(d) else os.path.expanduser("~")


@app.route("/api/docs/<int:doc_id>/print", methods=["POST"])
def doc_print(doc_id):
    d = get_doc(doc_id)
    p = core.doc_abs(core.get_settings(), d) if d else ""
    if not p or not os.path.exists(p):
        return err("err_file_missing", 404)
    try:
        if os.name == "nt":
            os.startfile(p, "print")
        elif sys.platform == "darwin":
            subprocess.Popen(["lp", p])
        else:
            subprocess.Popen(["lp", p])
    except Exception as x:
        return err("err_open", 500, detail=str(x))
    return jsonify(ok=True)


def get_doc(doc_id):
    con = core.db()
    try:
        r = con.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


@app.route("/doc-file/<int:doc_id>")
def doc_file(doc_id):
    d = get_doc(doc_id)
    if not d:
        return "", 404
    p = core.doc_abs(core.get_settings(), d)
    if not os.path.exists(p):
        return "", 404
    ext = os.path.splitext(p)[1].lower()
    if ext in (".heic", ".heif", ".tif", ".tiff") + core.RAW_EXT:       # a picture the screen cannot show: as JPEG
        try:
            from PIL import Image, ImageOps
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                bio = io.BytesIO()
                im.save(bio, "JPEG", quality=90)
            return Response(bio.getvalue(), mimetype="image/jpeg")
        except Exception as e:
            print("picture:", os.path.basename(p), repr(e), flush=True)
            return "", 404
    mt = {".mov": "video/quicktime", ".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".mkv": "video/x-matroska",
          ".heic": "image/heic"}.get(ext)
    return send_file(p, mimetype=mt or mimetypes.guess_type(p)[0] or "application/pdf", conditional=True)


@app.route("/api/docs/<int:doc_id>", methods=["POST"])
def doc_update(doc_id):
    try:
        return jsonify(core.update_document(doc_id, request.get_json() or {}))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")


@app.route("/api/docs/<int:doc_id>/remove", methods=["POST"])
def doc_remove(doc_id):
    try:
        core.remove_document(doc_id, (request.get_json() or {}).get("reason", ""))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    return jsonify(ok=True)


@app.route("/api/docs/<int:doc_id>/convert", methods=["POST"])
def doc_convert(doc_id):
    """Change what a filed document is: cost, income invoice, payment proof, project document or a party's document."""
    b = request.get_json() or {}
    mode = b.get("mode")
    f = dict(b.get("fields") or {})
    if mode in ("cost", "income"):
        f.update(family="invoice", kind="expense" if mode == "cost" else "income")
        f.setdefault("doc_type", "invoice")
        f["doc_type"] = f.get("doc_type") or "invoice"
    elif mode == "payment":
        f.update(family="property", doc_type="comprovativo")
    elif mode == "project":
        f.update(family="property")
        f.pop("to_party", None)
    elif mode == "party":
        f.update(family="property", to_party=True)
        f.pop("property_id", None)
    else:
        return err("err_value")
    try:
        return jsonify(core.convert_document(doc_id, f))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")


@app.route("/api/docs/removed")
def docs_removed():
    """Everything that was removed and can still be brought back: newest first, with when and why."""
    pid = request.args.get("property_id", type=int)
    q = (request.args.get("q") or "").strip().lower()
    con = core.db()
    try:
        out = []
        for d in core.rows(con.execute("SELECT * FROM documents WHERE removed=1 ORDER BY updated_at DESC, id DESC")):
            if pid and d.get("property_id") != pid:
                continue
            a = con.execute("SELECT ts, detail FROM audit WHERE doc_id=? AND action='removed' ORDER BY id DESC LIMIT 1", (d["id"],)).fetchone()
            reason = ""
            try:
                reason = (json.loads(a[1]) or {}).get("reason", "") if a else ""
            except (ValueError, TypeError):
                pass
            prop = core.get_property(con, d["property_id"]) if d.get("property_id") else None
            b = dict(_doc_brief(d), removed_at=(a[0] if a else d.get("updated_at") or ""), reason=reason, prop_ref=(prop or {}).get("ref", ""))
            hay = " ".join(str(b.get(k) or "") for k in ("number", "party_name", "original_name", "note", "prop_ref", "doc_type", "total")).lower()
            if q and q not in hay:
                continue
            out.append(b)
            if len(out) >= 300:
                break
        return jsonify(docs=out)
    finally:
        con.close()


@app.route("/api/docs/<int:doc_id>/purge", methods=["POST"])
def doc_purge(doc_id):
    """Delete for good a document that was removed before (it has to be in the removed list first)."""
    try:
        return jsonify(ok=True, files=core.purge_document(doc_id))
    except ValueError as e:
        return err(str(e), 404)


@app.route("/api/docs/purge-all", methods=["POST"])
def docs_purge_all():
    """Empty the removed list: every removed document, or only those of a project, and every discarded inbox file."""
    b = request.get_json() or {}
    pid = b.get("property_id"); n = 0; failed = 0
    con = core.db()
    try:
        ids = [r[0] for r in con.execute("SELECT id FROM documents WHERE removed=1" + (" AND property_id=?" if pid else ""), (int(pid),) if pid else ())]
    finally:
        con.close()
    for i in ids:
        try:
            core.purge_document(i); n += 1
        except Exception:
            failed += 1
    inb = 0
    if not pid and b.get("inbox", True):
        d = os.path.join(core.removed_dir(), "_Inbox")
        if os.path.isdir(d):
            for f in os.listdir(d):
                try:
                    os.remove(os.path.join(d, f)); inb += 1
                except OSError:
                    failed += 1
    return jsonify(ok=True, docs=n, inbox=inb, failed=failed)


@app.route("/api/inbox/discarded")
def inbox_discarded():
    """Files thrown away from the inbox: still in _Removed/_Inbox, can come back or be deleted for good."""
    d = os.path.join(core.removed_dir(), "_Inbox"); out = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d), key=lambda x: -os.path.getmtime(os.path.join(d, x))):
            p = os.path.join(d, f)
            if os.path.isfile(p):
                out.append({"name": f, "size": os.path.getsize(p), "at": time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))})
    return jsonify(files=out)


@app.route("/api/inbox/discarded/delete", methods=["POST"])
def inbox_discarded_delete():
    d = os.path.abspath(os.path.join(core.removed_dir(), "_Inbox")); n = 0
    for name in (request.get_json() or {}).get("names", []):
        p = os.path.abspath(os.path.join(d, os.path.basename(name)))
        if p.startswith(d) and os.path.isfile(p):
            os.remove(p); n += 1
    return jsonify(ok=True, n=n)


@app.route("/api/inbox/discarded/file")
def inbox_discarded_file():
    d = os.path.abspath(os.path.join(core.removed_dir(), "_Inbox"))
    p = os.path.abspath(os.path.join(d, os.path.basename(request.args.get("name", ""))))
    if not p.startswith(d) or not os.path.isfile(p):
        return err("err_file_missing", 404)
    return send_file(p)


@app.route("/api/docs/<int:doc_id>/read")
def doc_read_again(doc_id):
    """Reads the filed file again, the way the Inbox does, and returns what it found to fill the edit form."""
    d = get_doc(doc_id)
    if not d:
        return err("err_not_found")
    s = core.get_settings()
    p = core.doc_abs(s, d)
    if not (p and os.path.exists(p)):
        return err("err_file_missing")
    with _read_lock:
        try:
            r = readers.read_document(p)
        except Exception:
            return err("err_read_failed")
    found = r.get("found") or {}
    keep = ("doc_date", "number", "party_name", "party_tax", "total", "vat", "currency")
    return jsonify(found={k: found.get(k) for k in keep if found.get(k) not in (None, "")}, source=found.get("source", ""))


@app.route("/api/docs/bulk-remove", methods=["POST"])
def docs_bulk_remove():
    """Several documents at once (duplicates, files that do not belong). Nothing is deleted: the files move to _Removed and can be restored."""
    b = request.get_json() or {}
    done, failed = [], 0
    for x in b.get("ids") or []:
        try:
            core.remove_document(int(x), b.get("reason", ""))
            done.append(int(x))
        except (ValueError, PermissionError, TypeError):
            failed += 1
    return jsonify(ok=True, n=len(done), ids=done, failed=failed)


@app.route("/api/docs/bulk-restore", methods=["POST"])
def docs_bulk_restore():
    n = 0
    for x in (request.get_json() or {}).get("ids") or []:
        try:
            core.restore_document(int(x))
            n += 1
        except (ValueError, PermissionError, TypeError):
            continue
    return jsonify(ok=True, n=n)


@app.route("/api/docs/<int:doc_id>/history")
def doc_history(doc_id):
    con = core.db()
    try:
        return jsonify(core.rows(con.execute("SELECT ts, action, detail FROM audit WHERE doc_id=? ORDER BY id", (doc_id,))))
    finally:
        con.close()


def open_path(target, reveal=False):
    if os.name == "nt":
        if reveal and os.path.isfile(target):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(target)])
        else:
            os.startfile(target)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", target] if reveal and os.path.isfile(target) else ["open", target])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(target) if reveal and os.path.isfile(target) else target])


@app.route("/api/open", methods=["POST"])
def open_api():
    b = request.get_json() or {}
    s = core.get_settings()
    if b.get("doc"):
        d = get_doc(int(b["doc"]))
        target = core.doc_abs(s, d) if d else ""
    else:
        target = {"library": core.library(s), "inbox": core.inbox_dir(s), "export": core.export_dir(s), "fonts": core.USER_FONTS,
                  "backup": s.get("backup_dir", ""), "update": os.path.join(core.APP_DIR, "update")}.get(b.get("place"), "")
        if b.get("path"):
            p = os.path.abspath(b["path"])
            allowed = [core.export_dir(s), core.library(s)]
            if any(os.path.normcase(p).startswith(os.path.normcase(a)) for a in allowed):
                target = p
    if not target or not os.path.exists(target):
        return err("err_file_missing", 404)
    try:
        open_path(target, reveal=bool(b.get("reveal")))
    except Exception as e:
        return err("err_open", 500, detail=str(e))
    return jsonify(ok=True)


def pick_dialog(kind, filename="", start=""):
    w = WINDOW["w"]
    if not w:
        return None, "no_window"
    import webview
    try:
        if kind == "folder":
            r = w.create_file_dialog(webview.FOLDER_DIALOG, directory=start or "")
        else:
            r = w.create_file_dialog(webview.SAVE_DIALOG, directory=start or "", save_filename=filename)
    except Exception as e:
        return None, repr(e)
    if not r:
        return None, "cancelled"
    return (r[0] if isinstance(r, (list, tuple)) else r), None


def pick_media_files():
    """The system's own file window, several files at once: photos and videos are copied straight from where they are."""
    w = WINDOW["w"]
    if not w:
        return None, "no_window"
    import webview
    exts = ";".join("*" + e for e in core.IMAGE_EXT + core.VIDEO_EXT + core.RAW_EXT)
    try:
        r = w.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True, file_types=(f"Fotos e vídeos ({exts})", "*.*"))
    except Exception:
        try:
            r = w.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True)
        except Exception as e:
            return None, repr(e)
    if not r:
        return None, "cancelled"
    return list(r) if isinstance(r, (list, tuple)) else [r], None


@app.route("/api/properties/<int:pid>/media/pick", methods=["POST"])
def media_pick(pid):
    paths, e = pick_media_files()
    if not paths:
        return jsonify(cancelled=True, reason=e)
    out = []
    for x in paths:
        k = core.media_kind(x)
        try:
            size = os.path.getsize(x)
        except OSError:
            size = 0
        out.append({"path": x, "name": os.path.basename(x), "size": size, "kind": k})
    return jsonify(files=out)


@app.route("/api/properties/<int:pid>/media/import", methods=["POST"])
def media_import(pid):
    b = request.get_json() or {}
    if core.MEDIA_JOB.get("running"):
        return err("err_media_busy")
    paths = [x for x in (b.get("paths") or []) if os.path.isfile(x) and core.media_kind(x)]
    if not paths:
        return err("err_media_type")
    bid = core.new_media_batch(pid, b.get("author"), b.get("hired"), b.get("note"))
    return jsonify(core.run_media_job(pid, paths, bid))


@app.route("/api/properties/<int:pid>/media/upload", methods=["POST"])
def media_upload(pid):
    """Photos and videos dropped on a process: kept for a moment, then copied in like the ones picked from a folder."""
    if core.MEDIA_JOB.get("running"):
        return err("err_media_busy")
    tmpd = os.path.join(core.APP_DIR, "data", "tmp", "media")
    os.makedirs(tmpd, exist_ok=True)
    paths = []
    for f in request.files.getlist("files"):
        name = os.path.basename(f.filename or "")
        if not core.media_kind(name):
            continue
        base, ext = os.path.splitext(core.clean_part(name, " ") or "video.mp4")
        dest = core.unique_path(tmpd, base, ext.lower())
        f.save(dest)
        paths.append(dest)
    if not paths:
        return err("err_media_type")
    fields = json.loads(request.form.get("fields") or "{}")
    bid = core.new_media_batch(pid, fields.get("author"), fields.get("hired"), fields.get("note"))
    return jsonify(core.run_media_job(pid, paths, bid, keep_source=False))


@app.route("/api/media/job")
def media_job():
    return jsonify(core.MEDIA_JOB)


@app.route("/api/media/<int:bid>", methods=["POST"])
def media_batch_save(bid):
    b = request.get_json() or {}
    with core.lock:
        con = core.db()
        try:
            con.execute("UPDATE media_batches SET author=?, hired=?, note=?, expense_id=? WHERE id=?",
                        (str(b.get("author") or "")[:80], 1 if b.get("hired") else 0, str(b.get("note") or "")[:300],
                         int(b["expense_id"]) if b.get("expense_id") else None, bid))
            con.commit()
        finally:
            con.close()
    return jsonify(ok=True)


@app.route("/api/pick-folder", methods=["POST"])
def pick_folder():
    path, e = pick_dialog("folder", start=(request.get_json() or {}).get("start", ""))
    if not path:
        return jsonify(cancelled=True, reason=e)
    return jsonify(path=path)


@app.route("/api/docs/<int:doc_id>/save-copy", methods=["POST"])
def save_copy(doc_id):
    s = core.get_settings()
    d = get_doc(doc_id)
    if not d:
        return err("err_not_found", 404)
    src = core.doc_abs(s, d)
    if not os.path.exists(src):
        return err("err_file_missing", 404)
    name = os.path.basename(src)
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        base, ext = os.path.splitext(name)
        dest = core.unique_path(downloads_dir(), base, ext)
    shutil.copyfile(src, dest)        # a normal, writable copy: the archive original stays locked
    return jsonify(path=dest)


# ---------------------------------------------------------------- export, verify, backup

@app.route("/api/invoices")
def invoices_api():
    a = request.args
    out = core.list_invoices(a.get("from", ""), a.get("to", ""), a.get("kind", ""), a.get("pid") or None, a.get("q", ""))
    tot = {"income": 0.0, "expense": 0.0, "vat_out": 0.0, "vat_in": 0.0}
    for d in out:
        if d["amount"] is not None:
            tot[d["kind"]] += d["amount"]
        if d["vat_amount"] is not None:
            tot["vat_out" if d["kind"] == "income" else "vat_in"] += d["vat_amount"]
    return jsonify(invoices=out, totals=tot)


@app.route("/api/rentals/bulk", methods=["POST"])
def rentals_bulk():
    try:
        return jsonify(core.bulk_units(request.get_json(force=True) or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/invoices/picked")
def invoices_picked():
    return jsonify(ids=core.picked_ids(), invoices=core.picked_list())


@app.route("/api/invoices/picked", methods=["POST"])
def invoices_pick():
    b = request.get_json(force=True) or {}
    try:
        ids = core.picked_set(b.get("add") or [], b.get("remove") or [], bool(b.get("clear")))
    except (TypeError, ValueError):
        return err("err_value")
    return jsonify(ids=ids)


@app.route("/api/invoices/zip", methods=["POST"])
def invoices_zip_api():
    b = request.get_json(force=True) or {}
    try:
        r = core.invoices_zip(b.get("ids") or core.picked_ids(), b.get("label") or "", b.get("token") or "")
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")
    if b.get("clear", True):
        core.picked_set(clear=True)
    return jsonify(r)


@app.route("/api/invoices/link", methods=["POST"])
def invoices_link_api():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(core.link_payment(b.get("proof"), b.get("invoice")))
    except ValueError as e:
        return err(str(e))


@app.route("/api/related")
def related_api():
    return jsonify(core.related_docs(request.args.get("tax") or "", request.args.get("name") or ""))


@app.route("/api/invoices/for-payment")
def invoices_for_payment_api():
    """Unpaid invoices of this amount (same supplier or client first), for a payment receipt to say which one it pays."""
    con = core.db()
    try:
        return jsonify(invoices=core.invoices_for_payment(con, request.args.get("amount"), request.args.get("tax") or "",
                                                          request.args.get("name") or "", request.args.get("kind") or "expense"))
    finally:
        con.close()


@app.route("/api/invoices/bulk", methods=["POST"])
def invoices_bulk_api():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(core.invoices_bulk(b.get("ids") or [], b.get("set") or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/invoices/xlsx", methods=["POST"])
def invoices_xlsx_api():
    b = request.get_json(force=True) or {}
    try:
        return jsonify(core.invoices_list_xlsx(b.get("ids") or [], b.get("label") or ""))
    except ValueError as e:
        return err(str(e))
    except PermissionError:
        return err("err_file_locked")


@app.route("/api/invoices/request", methods=["POST"])
def invoices_request():
    """The accountant's list: an uploaded file (Excel, CSV, text) or text pasted in the window."""
    try:
        f = request.files.get("file")
        if f:
            return jsonify(core.check_request(f.filename or "", f.read(), ""))
        b = request.get_json(silent=True) or {}
        if b.get("forget"):                        # the list closed in Faturas: nothing of it is kept
            core.REQ.pop(b["forget"], None)
            return jsonify(ok=True)
        if b.get("token"):                         # the same list read again with the columns the user chose
            rq = core.REQ.get(b["token"])
            if not rq:
                raise ValueError("err_list_gone")
            return jsonify(core.check_request(rq["name"], rq.get("data") or b"", rq.get("text") or "", b.get("cols") or {}, b.get("sheets") or None))
        return jsonify(core.check_request("", b"", b.get("text") or ""))
    except ValueError as e:
        return err(str(e))
    except Exception as e:
        return err("err_list_read", detail=repr(e))


@app.route("/api/invoices/<int:doc_id>", methods=["POST"])
def invoice_save(doc_id):
    try:
        return jsonify(core.update_document(doc_id, request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


# ---------------------------------------------------------------- managed rentals (V4.1)

def _rent_call(fn, *a):
    try:
        out = fn(*a)
        return jsonify(out if isinstance(out, dict) else {"ok": True, "result": out})
    except ValueError as e:
        return err(str(e) if str(e).startswith("err_") else "err_amount")


@app.route("/api/rentals")
def rentals_api():
    a = request.args
    return jsonify(rentals=core.list_rentals(a.get("q", ""), int(a.get("owner") or 0) or None, a.get("ended") == "1"),
                   owners=core.owners_with_rentals())


@app.route("/api/rentals", methods=["POST"])
def rental_save():
    try:
        return jsonify(id=core.save_rental(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/rentals/<int:rid>")
def rental_get(rid):
    return _rent_call(core.get_rental, rid)


@app.route("/api/rentals/<int:rid>/end", methods=["POST"])
def rental_end(rid):
    return _rent_call(core.end_rental, rid, bool((request.get_json() or {}).get("on", True)))


@app.route("/api/rentals/from-process/<int:pid>")
def rental_from_process(pid):
    return _rent_call(core.rental_from_process, pid)


@app.route("/api/rentals/<int:rid>/month/<period>", methods=["POST"])
def rental_month(rid, period):
    return _rent_call(core.set_rent_month, rid, period, request.get_json() or {})


@app.route("/api/rentals/<int:rid>/moves", methods=["POST"])
def rental_move_add(rid):
    return _rent_call(core.add_rental_move, rid, request.get_json() or {})


@app.route("/api/rental-moves/<int:mid>", methods=["POST"])
def rental_move_save(mid):
    return _rent_call(core.update_rental_move, mid, request.get_json() or {})


@app.route("/api/owner-statement")
def owner_statement_api():
    a = request.args
    try:
        return jsonify(core.owner_statement(int(a.get("owner") or 0), a.get("from", ""), a.get("to", "")))
    except (ValueError, TypeError) as e:
        return err(str(e) if str(e).startswith("err_") else "err_period")


@app.route("/api/owner-report", methods=["POST"])
def owner_report_api():
    b = request.get_json() or {}
    try:
        r = contracts.make_owner_report(int(b.get("owner") or 0), b.get("from", ""), b.get("to", ""), str(b.get("note") or "").strip()[:2000],
                                        bool(b.get("attach")), core.get_settings().get("ui_lang") or "pt")
    except ValueError as e:
        return err(str(e) if str(e).startswith("err_") else "err_period")
    lib = core.library()
    r["docx_abs"] = os.path.join(lib, r["docx"].replace("/", os.sep))
    r["pdf_abs"] = os.path.join(lib, r["pdf"].replace("/", os.sep))
    return jsonify(r)


@app.route("/api/report-template", methods=["POST"])
def report_template_api():
    """Settings > Rentals: get a copy of the report template to change in Word, put a changed one back, or start again."""
    s = core.get_settings()
    path = contracts.report_template_path(s)
    if request.files.get("file"):
        f = request.files["file"]
        data = f.read()
        try:
            import docx
            d = docx.Document(io.BytesIO(data))
            if not any("[TABELAS]" in p.text for p in d.paragraphs):
                return err("err_tpl_tables")
        except Exception:
            return err("err_tpl_docx")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            core.make_writable(path)
        with open(path, "wb") as fh:
            fh.write(data)
        return jsonify(ok=True)
    b = request.get_json() or {}
    if b.get("reset"):
        if os.path.exists(path):
            core.make_writable(path)
            os.remove(path)
        contracts.ensure_report_template()
        return jsonify(ok=True)
    contracts.ensure_report_template()
    dest, e = pick_dialog("save", filename="Modelo relatorio de gestao.docx", start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        dest = core.unique_path(downloads_dir(), "Modelo relatorio de gestao", ".docx")
    shutil.copyfile(path, dest)
    return jsonify(path=dest)


@app.route("/api/reports")
def reports_api():
    a = request.args
    try:
        return jsonify(core.report(int(a.get("year") or date.today().year), a.get("from") or None, a.get("to") or None))
    except (ValueError, TypeError) as e:
        return err(str(e) if isinstance(e, ValueError) and str(e).startswith("err_") else "err_period")


@app.route("/api/reports.xlsx", methods=["POST"])
def reports_xlsx():
    b = request.get_json() or {}
    data = core.report_xlsx(int(b.get("year") or date.today().year), b.get("from") or None, b.get("to") or None,
                            "pt" if (core.get_settings().get("ui_lang") or "pt") in ("pt", "es") else "en")
    name = f"Relatorio {b.get('label') or b.get('year')}.xlsx".replace("/", "-")
    dest, e = pick_dialog("save", filename=name, start=downloads_dir())
    if e == "cancelled":
        return jsonify(cancelled=True)
    if not dest:
        dest = core.unique_path(downloads_dir(), os.path.splitext(name)[0], ".xlsx")
    with open(dest, "wb") as f:
        f.write(data)
    return jsonify(path=dest)


@app.route("/api/import-ia")
def import_ia_preview():
    try:
        return jsonify(core.ia_preview(request.args.get("path") or ""))
    except (OSError, ValueError) as e:
        return err("err_ia_read", detail=str(e))


@app.route("/api/import-ia", methods=["POST"])
def import_ia_start():
    try:
        return jsonify(core.import_ia((request.get_json(silent=True) or {}).get("path") or ""))
    except ValueError as e:
        return err(str(e))


@app.route("/api/import-ia/loose", methods=["POST"])
def import_ia_loose():
    """A folder or zip without Invoice Archive's data: its PDFs and pictures go to the inbox to be read and filed,
    with the folders they came from as a hint (the same as dropping the folder on the window)."""
    files, base = core.loose_files((request.get_json(silent=True) or {}).get("path") or "")
    d = core.inbox_dir()
    os.makedirs(d, exist_ok=True)
    n = 0
    for src in files:
        name = os.path.basename(src)
        stem, ext = os.path.splitext(core.clean_part(name, " ") or "scan.pdf")
        dest = core.unique_path(d, stem, ext.lower())
        try:
            shutil.copyfile(src, dest)
        except OSError:
            continue
        rel = os.path.relpath(os.path.dirname(src), base).replace("\\", "/")
        if rel and rel != ".":
            path_hint[os.path.basename(dest)] = rel
        n += 1
    return jsonify(copied=n)


@app.route("/api/pick-zip", methods=["POST"])
def pick_zip():
    w = WINDOW["w"]
    if not w:
        return jsonify(cancelled=True, reason="no_window")
    import webview
    try:
        r = w.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=("Zip (*.zip)",))
    except Exception:
        try:
            r = w.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False)
        except Exception as e:
            return jsonify(cancelled=True, reason=repr(e))
    if not r:
        return jsonify(cancelled=True)
    return jsonify(path=r[0] if isinstance(r, (list, tuple)) else r)


@app.route("/api/import-ia/job")
def import_ia_job():
    return jsonify(core.IMPORT_JOB)


@app.route("/api/export", methods=["POST"])
def export_api():
    b = request.get_json() or {}
    try:
        date.fromisoformat(b.get("from", ""))
        date.fromisoformat(b.get("to", ""))
    except ValueError:
        return err("err_date")
    if b["from"] > b["to"]:
        return err("err_period")
    try:
        r = core.export_zip(int(b.get("company")), b["from"], b["to"], b.get("kind", ""), b.get("lang") or core.get_settings()["ui_lang"],
                            label=str(b.get("label") or "")[:40], unsent_only=bool(b.get("unsent_only")),
                            clear_after=bool(b.get("clear_after")))
    except ValueError as e:
        return err(str(e))
    except (TypeError, KeyError):
        return err("err_company")
    return jsonify(path=r["path"], name=os.path.basename(r["path"]), count=r["count"], missing=r["missing"], cleared=r.get("cleared", 0),
                   email=r["company"].get("accountant_email", ""), accountant=r["company"].get("accountant_name", ""))


@app.route("/api/export/preview", methods=["POST"])
def export_preview():
    b = request.get_json() or {}
    try:
        docs = core.period_docs(int(b.get("company")), b.get("from", ""), b.get("to", ""), b.get("kind", ""), bool(b.get("unsent_only")))
    except (TypeError, ValueError):
        return jsonify(count=0, totals={}, waiting=0)
    totals = {}
    for d in docs:
        v = core.signed_total(d)
        if v is not None:
            k = (d["kind"], d["currency"] or "")
            totals[k] = totals.get(k, 0) + v
    # invoices of this period still sitting in the inbox (read, not filed): the month would go out incomplete
    a, z = b.get("from", ""), b.get("to", "")
    waiting = 0
    for r in list(read_cache.values()):
        if (r.get("found") or {}).get("family") == "property":
            continue
        if not any(k for k, v in read_cache.items() if v is r and os.path.exists(os.path.join(core.inbox_dir(), k[0]))):
            continue                                   # already filed, the list was not refreshed yet
        dd = (r.get("found") or {}).get("doc_date", "")
        if dd and a <= dd <= z:
            waiting += 1
    return jsonify(count=len(docs), waiting=waiting,
                   totals=[{"kind": k[0], "currency": k[1], "sum": round(v, 2)} for k, v in sorted(totals.items())])


@app.route("/api/mail", methods=["POST"])
def mail_api():
    import urllib.parse
    b = request.get_json() or {}
    url = "mailto:" + urllib.parse.quote(b.get("to", "")) + "?" + urllib.parse.urlencode(
        {"subject": b.get("subject", ""), "body": b.get("body", "")}, quote_via=urllib.parse.quote)
    webbrowser.open(url)
    return jsonify(ok=True)


@app.route("/api/open-url", methods=["POST"])
def open_url_api():
    url = str((request.get_json() or {}).get("url") or "")
    if not re.match(r"https?://", url, re.I):
        return err("err_url")
    webbrowser.open(url)
    return jsonify(ok=True)


@app.route("/api/verify", methods=["POST"])
def verify_api():
    return jsonify(core.verify_all())


@app.route("/api/backup", methods=["POST"])
def backup_api():
    try:
        return jsonify(core.backup_now())
    except ValueError as e:
        return err(str(e))
    except OSError as e:
        return err("err_backup_failed", detail=str(e))


# ---------------------------------------------------------------- window

def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def serve(port):
    try:
        _studio_perf("archive: serve begins")
        r = core.migrate_v1()
        if r.get("moved"):
            print("V2 layout: moved", r["moved"], "documents", flush=True)
    except Exception as e:
        print("V2 layout move failed:", repr(e), flush=True)

    def _index():
        try:
            n = core.index_bodies()
            if n:
                print("search: read", n, "documents", flush=True)
        except Exception as e:
            print("search index failed:", repr(e), flush=True)
    threading.Thread(target=_index, daemon=True).start()
    try:
        core.register_custom_types()
    except Exception as e:
        print("custom types:", repr(e), flush=True)
    try:
        if core.library(core.get_settings()) and core.get_settings().get("setup_done"):
            contracts.make_starter()
            contracts.make_cmi()
    except Exception as e:
        print("starter template:", repr(e), flush=True)
    _studio_perf("archive: preparation done, opening port")
    import logging
    import importlib.metadata as md
    try:                                   # Werkzeug 3.1.9 asks for its own version at start; a build without the
        md.version("werkzeug")             # package metadata would stop there and the window never opens
    except md.PackageNotFoundError:
        real = md.version
        md.version = lambda name: "3" if name.lower() == "werkzeug" else real(name)
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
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
        ctypes.windll.user32.MessageBoxW(0, text, "Property Investor", 0x10)
    else:
        print(text)


# ---------------------------------------------------------------- Windows install

INSTALL_TEXT = {
    "en": ("Install Property Investor on this computer?\n\nIt will be copied to:\n{dst}\n\nwith shortcuts on the desktop and in the Start menu. "
           "Your documents and settings are kept. The downloaded folder is not changed: keep it to install another computer.",
           "Property Investor is installed.\n\nThe downloaded folder is unchanged: keep it to install another computer, or delete it. To pin it to the taskbar, right-click its taskbar button > Pin to taskbar.",
           "The installation did not work:\n{err}\n\nThe program keeps running from where it is."),
    "pt": ("Instalar o Property Investor neste computador?\n\nVai ser copiado para:\n{dst}\n\ncom atalhos no ambiente de trabalho e no menu Iniciar. "
           "Os seus documentos e definições ficam guardados. A pasta transferida não é alterada: guarde-a para instalar noutro computador.",
           "O Property Investor está instalado.\n\nA pasta transferida fica igual: guarde-a para instalar noutro computador, ou apague-a. Para o fixar na barra de tarefas, clique com o botão direito no botão da barra > Afixar na barra de tarefas.",
           "A instalação não funcionou:\n{err}\n\nO programa continua a funcionar a partir de onde está."),
    "es": ("¿Instalar Property Investor en este ordenador?\n\nSe copiará en:\n{dst}\n\ncon accesos directos en el escritorio y en el menú Inicio. "
           "Sus documentos y ajustes se conservan. La carpeta descargada no cambia: guárdela para instalar otro ordenador.",
           "Property Investor está instalado.\n\nLa carpeta descargada no cambia: guárdela para instalar otro ordenador, o bórrela. Para anclarlo a la barra de tareas, haga clic derecho en su botón > Anclar a la barra de tareas.",
           "La instalación no ha funcionado:\n{err}\n\nEl programa sigue funcionando desde donde está."),
    "fr": ("Installer Property Investor sur cet ordinateur ?\n\nIl sera copié dans :\n{dst}\n\navec des raccourcis sur le bureau et dans le menu Démarrer. "
           "Vos documents et réglages sont conservés. Le dossier téléchargé ne change pas : gardez-le pour installer un autre ordinateur.",
           "Property Investor est installé.\n\nLe dossier téléchargé reste intact : gardez-le pour installer un autre ordinateur, ou supprimez-le. Pour l'épingler à la barre des tâches : clic droit sur son bouton > Épingler à la barre des tâches.",
           "L'installation n'a pas fonctionné :\n{err}\n\nLe programme continue depuis son emplacement actuel."),
}


def win_lang():
    lang = core.get_settings().get("ui_lang")
    if lang in INSTALL_TEXT:
        return lang
    try:
        import ctypes
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x16: "pt", 0x0A: "es", 0x0C: "fr"}.get(primary, "en")
    except Exception:
        return "en"


def install_target():
    return core.windows_home()


def can_install():
    """Property Investor installs itself; inside Production Studio the archive never does (Production Studio has
    its own install and update), so this code never runs there."""
    return os.name == "nt" and getattr(sys, "frozen", False) and not os.environ.get("PS_HOME")


def is_installed():
    if not can_install():
        return True
    here = os.path.normcase(os.path.abspath(os.path.dirname(sys.executable)))
    return here == os.path.normcase(os.path.abspath(install_target()))


def shortcut_name():
    """Property Investor V2.2.1: the shortcut carries the version in use."""
    return f"Property Investor {version_label()}"


def make_shortcuts(exe):
    """Desktop and Start menu shortcuts named with the version. Older Property Investor shortcuts that start this
    same program are removed first, so there is only ever one of each. A shortcut pinned to the taskbar is left
    alone (renaming it would unpin it); only its hover text is updated."""
    q = lambda x: x.replace("'", "''")                 # PowerShell single-quote escaping
    exe_q, dir_q, name_q = q(exe), q(os.path.dirname(exe)), q(shortcut_name())
    ps = (
        "$w = New-Object -ComObject WScript.Shell; "
        f"$exe = '{exe_q}'; "
        "foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) { "
        "  Get-ChildItem -LiteralPath $d -Filter 'Property Investor*.lnk' -ErrorAction SilentlyContinue | ForEach-Object { "
        "    try { if ($w.CreateShortcut($_.FullName).TargetPath -ieq $exe) { Remove-Item -LiteralPath $_.FullName -Force } } catch {} }; "
        f"  $s = $w.CreateShortcut((Join-Path $d '{name_q}.lnk')); "
        f"  $s.TargetPath = $exe; $s.WorkingDirectory = '{dir_q}'; $s.IconLocation = $exe + ',0'; "
        f"  $s.Description = '{name_q} by Eiger Visuals'; $s.Save() }}; "
        "$pin = Join-Path $env:APPDATA 'Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar'; "
        "Get-ChildItem -LiteralPath $pin -Filter '*.lnk' -ErrorAction SilentlyContinue | ForEach-Object { "
        "  try { $p = $w.CreateShortcut($_.FullName); if ($p.TargetPath -ieq $exe) { "
        f"    $p.Description = '{name_q} by Eiger Visuals'; $p.Save() }} }} catch {{}} }}"
    )
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   creationflags=0x08000000, timeout=60, check=False)


def refresh_shortcuts():
    """After an update (or a new version), rename the shortcuts once to the version now in use."""
    try:
        if not can_install() or not is_installed():
            return
        want = shortcut_name()
        s = core.get_settings()
        if s.get("shortcut_name") == want:
            return
        make_shortcuts(os.path.abspath(sys.executable))
        s = core.get_settings()
        s["shortcut_name"] = want
        core.save_settings(s)
        print("Shortcuts renamed:", want, flush=True)
    except Exception as e:
        print("Shortcut rename failed:", repr(e), flush=True)


def do_install():
    """Copies the program folder to the per-user programs folder, makes the shortcuts, starts the installed copy.
    Only reads the downloaded folder: it stays exactly as downloaded, ready to install another computer.
    The data, fonts and update folders already live in the installed folder and are never overwritten."""
    src = os.path.dirname(os.path.abspath(sys.executable))
    dst = install_target()
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        if name in ("data", "fonts", "update", "archive.log"):
            continue
        a, b = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(a):
            shutil.copytree(a, b, dirs_exist_ok=True)
        else:
            shutil.copy2(a, b)
    unblock_tree(dst)
    exe = os.path.join(dst, os.path.basename(sys.executable))
    make_shortcuts(exe)
    subprocess.Popen([exe], cwd=dst, creationflags=0x00000008 | 0x00000200)   # detached, own process group
    return dst


def offer_install():
    """First start on Windows from anywhere else: ask once. Returns True when the installed copy was started."""
    if not can_install() or is_installed() or core.get_settings().get("install_declined"):
        return False
    import ctypes
    txt = INSTALL_TEXT[win_lang()]
    answer = ctypes.windll.user32.MessageBoxW(0, txt[0].format(dst=install_target()), "Property Investor", 0x4 | 0x20 | 0x40000)
    if answer != 6:                                    # 6 = Yes
        s = core.get_settings()
        s["install_declined"] = True
        core.save_settings(s)
        return False
    try:
        do_install()
    except Exception as e:
        print("Install failed:", repr(e), flush=True)
        ctypes.windll.user32.MessageBoxW(0, txt[2].format(err=str(e)), "Property Investor", 0x30 | 0x40000)
        return False
    ctypes.windll.user32.MessageBoxW(0, txt[1], "Property Investor", 0x40 | 0x40000)
    return True


@app.route("/api/install", methods=["POST"])
def install_api():
    if not can_install():
        return err("err_install_windows")
    try:
        dst = do_install()
    except Exception as e:
        return err("err_install", detail=str(e))
    threading.Timer(1.5, lambda: os._exit(0)).start()     # the installed copy opens its own window
    return jsonify(path=dst)


def webview2_ok():
    """True when Microsoft's WebView2 runtime is installed. Without it pywebview falls back to the old
    Internet Explorer engine, which cannot run this program's screens, so the Edge app window is used instead."""
    if os.name != "nt":
        return True
    try:
        import winreg
    except ImportError:
        return False
    guid = r"{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    places = [(winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients\\" + guid),
              (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\EdgeUpdate\\Clients\\" + guid),
              (winreg.HKEY_CURRENT_USER, "SOFTWARE\\Microsoft\\EdgeUpdate\\Clients\\" + guid)]
    for root, key in places:
        try:
            with winreg.OpenKey(root, key) as k:
                pv, _ = winreg.QueryValueEx(k, "pv")
                if pv and pv != "0.0.0.0":
                    return True
        except OSError:
            continue
    return False


WV2_TEXT = {
    "en": ("Property Investor needs a free Microsoft component, WebView2, to show its own window. "
           "Install it now? It takes about a minute.", "WebView2 could not be installed. The program opens in an Edge window for now."),
    "pt": ("O Property Investor precisa de um componente gratuito da Microsoft, o WebView2, para mostrar a sua janela. "
           "Instalar agora? Demora cerca de um minuto.", "Não foi possível instalar o WebView2. Por agora o programa abre numa janela do Edge."),
    "es": ("Property Investor necesita un componente gratuito de Microsoft, WebView2, para mostrar su ventana. "
           "¿Instalarlo ahora? Tarda alrededor de un minuto.", "No se pudo instalar WebView2. Por ahora el programa se abre en una ventana de Edge."),
    "fr": ("Property Investor a besoin d'un composant gratuit de Microsoft, WebView2, pour afficher sa fenêtre. "
           "L'installer maintenant ? Cela prend environ une minute.", "WebView2 n'a pas pu être installé. Le programme s'ouvre pour l'instant dans une fenêtre Edge."),
}


def ensure_webview2():
    """Offers to install Microsoft's WebView2 runtime with the bootstrapper shipped in the program. True when it is there."""
    if webview2_ok():
        return True
    boot = os.path.join(core.RES_DIR, "vendor", "MicrosoftEdgeWebview2Setup.exe")
    if not os.path.exists(boot):
        print("WebView2 missing and no installer bundled", flush=True)
        return False
    import ctypes
    txt = WV2_TEXT[win_lang()]
    if ctypes.windll.user32.MessageBoxW(0, txt[0], "Property Investor", 0x4 | 0x20 | 0x40000) != 6:
        return False
    try:
        subprocess.run([boot, "/silent", "/install"], timeout=900, check=False)
    except Exception as e:
        print("WebView2 install failed:", repr(e), flush=True)
    ok = webview2_ok()
    if not ok:
        ctypes.windll.user32.MessageBoxW(0, txt[1], "Property Investor", 0x30 | 0x40000)
    print("WebView2 after install:", ok, flush=True)
    return ok


def write_log(*parts):
    """One line in archive.log in the program's data folder (inside Production Studio its output goes elsewhere,
    so errors are written here directly)."""
    line = " ".join(str(x) for x in parts)
    print(line, flush=True)
    if os.environ.get("PS_HOME"):
        try:
            with open(os.path.join(core.APP_DIR, "archive.log"), "a", encoding="utf-8") as fh:
                fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + line + "\n")
        except OSError:
            pass


@app.errorhandler(Exception)
def any_error(e):
    """A failing request answers with its real error (shown on the screen) and the full trace goes to archive.log."""
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e
    import traceback
    write_log("Request failed:", request.path, "\n" + traceback.format_exc())
    return jsonify(error="%s: %s" % (type(e).__name__, e)), 500


@app.route("/api/clientlog", methods=["POST"])
def clientlog_api():
    """Errors from the screen are written to archive.log, so a blank or broken screen can be diagnosed."""
    b = request.get_json(silent=True) or {}
    write_log("Screen error:", str(b.get("msg", ""))[:500], str(b.get("where", ""))[:200])
    return jsonify(ok=True)


def current_build():
    """The build in use: the update's when one is active, else the program's own. Shown in the window and the header."""
    b = STATUS.get("update") if STATUS.get("active") else STATUS.get("build")
    return b or ""


def build_label(b, fmt="DMY"):
    """The build stamp (UTC) shown in this computer's own time, for example 01/12/2026 11:51."""
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})", b or "")
    if not m:
        return ""
    import calendar
    from datetime import datetime
    t = datetime.fromtimestamp(calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0)))
    return core.format_date(t.strftime("%Y-%m-%d"), fmt, "/" if fmt != "YMD" else "-") + t.strftime(" %H:%M")


def version_label():
    return "V" + APP_VERSION


def window_title():
    label = build_label(current_build(), core.get_settings().get("date_format", "DMY"))
    return f"Property Investor {version_label()}  |  by Eiger Visuals" + (f"  |  {label}" if label else "")


def find_app_browser():
    """Edge or Chrome, which can show the program in its own window without browser tabs or address bar."""
    if os.name == "nt":
        cands = []
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
        return next((c for c in cands if os.path.exists(c)), None)
    if sys.platform == "darwin":
        for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
            if os.path.exists(c):
                return c
        return None
    return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("microsoft-edge")


def unblock_tree(folder):
    """Windows marks every file that came from the internet (the "Zone.Identifier" stream). The .NET part of the window
    engine refuses to load a marked DLL, and the own window then fails. Removing the mark is what "Unblock" does
    in the file's properties. Nothing else about the files changes."""
    if os.name != "nt":
        return 0
    n = 0
    for root, dirs, files in os.walk(folder):
        for f in files:
            try:
                os.remove(os.path.join(root, f) + ":Zone.Identifier")
                n += 1
            except OSError:
                pass
    return n


def unblock_self():
    """Once per build: unblock the program's own files (also when it runs from the downloaded folder)."""
    if not (os.name == "nt" and getattr(sys, "frozen", False)):
        return
    mark = os.path.join(core.DATA, "unblocked.txt")
    build = current_build()
    try:
        if open(mark, encoding="utf-8").read().strip() == build:
            return
    except OSError:
        pass
    n = unblock_tree(os.path.dirname(os.path.abspath(sys.executable)))
    print("Unblocked files:", n, flush=True)
    try:
        with open(mark, "w", encoding="utf-8") as f:
            f.write(build)
    except OSError:
        pass


last_hit = [time.time()]


@app.before_request
def _mark_hit():
    last_hit[0] = time.time()


def app_window(url):
    """Opens the program in an Edge or Chrome app window and waits until it is closed."""
    exe = find_app_browser()
    if not exe:
        return False
    profile = os.path.join(core.DATA, "window_profile")
    try:
        subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={profile}", "--window-size=1440,920",
                          "--no-first-run", "--no-default-browser-check", "--disable-features=Translate"]).wait()
        # Edge may hand the window to a copy of itself that is already running and return at once. The page asks
        # the program something every few seconds, so the program stays on until the window has been quiet for 30 s.
        while time.time() - last_hit[0] < 30:
            time.sleep(2)
        return True
    except Exception as e:
        print("App window failed:", repr(e), flush=True)
        return False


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


def main():
    wait_for_previous()
    unify_in_background()
    if getattr(sys, "frozen", False) or sys.stdout is None:
        sys.stdout = sys.stderr = open(os.path.join(core.APP_DIR, "archive.log"), "a", encoding="utf-8", buffering=1)
    try:                                   # a hard crash writes where it happened into archive.log
        import faulthandler
        faulthandler.enable(file=sys.stderr, all_threads=True)
    except Exception:
        pass
    print("--- start", version_label(), current_build(), time.strftime("%Y-%m-%d %H:%M:%S"), flush=True)
    try:
        unblock_self()
    except Exception as e:
        print("Unblock failed:", repr(e), flush=True)
    try:
        if offer_install():
            os._exit(0)
    except Exception as e:
        print("Install check failed:", repr(e), flush=True)
    try:
        core.ensure_dirs()
    except OSError:
        pass
    threading.Thread(target=refresh_shortcuts, daemon=True).start()
    port = int(os.environ.get("PROPERTY_INVESTOR_PORT") or 0) or free_port()
    url = f"http://127.0.0.1:{port}"
    threading.Thread(target=serve, args=(port,), daemon=True).start()
    if not wait_ready(port):
        message("The program could not start. Details are in " + os.path.join(core.APP_DIR, "archive.log"))
        sys.exit(1)
    shown = False
    print("Start:", sys.platform, "WebView2:", webview2_ok(), flush=True)
    try:
        if not ensure_webview2():
            raise RuntimeError("WebView2 runtime not installed; using the Edge app window")
        import webview
        WINDOW["w"] = webview.create_window(window_title(), url, width=1280, height=800, maximized=True,
                                            min_size=(1000, 640), background_color="#000000")
        webview.start(gui="edgechromium" if os.name == "nt" else None)
        shown = True
    except Exception as e:
        import traceback
        print("Own window not available:", repr(e), flush=True)
        traceback.print_exc()
    if not shown:
        shown = app_window(url)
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


# ---------------------------------------------------------------- V3.11.0: leads, acceptance, time, mileage, money, crew, templates, reports
def _sig():
    """The name under which a drafted message is signed: the first lines of the signature block set in Production Studio."""
    try:
        st = sys.modules.get("studio")
        lines = (st.get_settings().get("sign_lines") or []) if st else []
        return "\n".join(str(l) for l in lines[:2] if l) or "Eiger Visuals"
    except Exception:
        return "Eiger Visuals"


@app.route("/api/leads")
def leads_api():
    return jsonify(leads=core.leads_list(request.args.get("show") or "open"), status=list(core.LEAD_STATUS))


@app.route("/api/leads/<int:lid>")
def lead_api(lid):
    try:
        return jsonify(core.lead_get(lid))
    except ValueError as e:
        return err(str(e))


@app.route("/api/leads/save", methods=["POST"])
def lead_save_api():
    try:
        return jsonify(ok=True, id=core.save_lead(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/leads/<int:lid>", methods=["DELETE"])
def lead_del_api(lid):
    core.delete_lead(lid)
    return jsonify(ok=True)


@app.route("/api/leads/<int:lid>/log", methods=["POST"])
def lead_log_api(lid):
    b = request.get_json() or {}
    try:
        core.lead_log_add(lid, b.get("kind") or "note", b.get("text") or "", b.get("follow_days"), b.get("status"))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/leads/<int:lid>/draft")
def lead_draft_api(lid):
    try:
        return jsonify(core.lead_draft(lid, _sig()))
    except ValueError as e:
        return err(str(e))


@app.route("/api/leads/<int:lid>/link", methods=["POST"])
def lead_link_api(lid):
    core.lead_link(lid, int((request.get_json() or {}).get("property_id") or 0))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/accept", methods=["POST"])
def accept_api(pid):
    b = request.get_json() or {}
    try:
        if b.get("undo"):
            core.unaccept_project(pid)
            return jsonify(core.acceptance(pid))
        return jsonify(core.accept_project(pid, b.get("day") or ""))
    except ValueError as e:
        return err(str(e))


@app.route("/api/properties/<int:pid>/acceptance")
def acceptance_api(pid):
    try:
        return jsonify(core.acceptance(pid))
    except ValueError as e:
        return err(str(e))


@app.route("/api/properties/<int:pid>/valid", methods=["POST"])
def valid_api(pid):
    try:
        core.set_valid_until(pid, (request.get_json() or {}).get("day") or "")
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/documents/<int:did>/signed", methods=["POST"])
def signed_api(did):
    try:
        core.sign_document(did, bool((request.get_json() or {}).get("signed")))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/time")
def time_get_api(pid):
    con = core.db()
    try:
        return jsonify(core.time_summary(con, pid))
    finally:
        con.close()


@app.route("/api/properties/<int:pid>/time", methods=["POST"])
def time_api(pid):
    try:
        return jsonify(ok=True, id=core.save_time(pid, request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/properties/<int:pid>/time/<int:tid>", methods=["DELETE"])
def time_del_api(pid, tid):
    core.delete_time(pid, tid)
    return jsonify(ok=True)


@app.route("/api/trips")
def trips_api():
    pid = request.args.get("pid")
    return jsonify(core.trips_list(int(pid) if pid not in (None, "") else None, request.args.get("year") or None))


@app.route("/api/trips/save", methods=["POST"])
def trip_save_api():
    try:
        return jsonify(ok=True, id=core.save_trip(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/trips/<int:tid>", methods=["DELETE"])
def trip_del_api(tid):
    core.delete_trip(tid)
    return jsonify(ok=True)


@app.route("/api/trips.csv")
def trips_csv_api():
    t = core.trips_list(None, request.args.get("year") or None)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["date", "project", "from", "to", "km", "round trip", "km total", "rate", "value", "note"])
    for r in sorted(t["trips"], key=lambda x: x["day"]):
        w.writerow([r["day"], r["ref"], r["from_place"], r["to_place"], str(r["km"]).replace(".", ","), "yes" if r["round_trip"] else "", str(r["km_total"]).replace(".", ","),
                    str(t["rate"]).replace(".", ","), ("%.2f" % r["value"]).replace(".", ","), r["note"]])
    w.writerow(["total", "", "", "", "", "", str(t["km"]).replace(".", ","), "", ("%.2f" % t["value"]).replace(".", ","), ""])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=mileage_%s.csv" % (request.args.get("year") or "all")})


@app.route("/api/waiting")
def waiting_api():
    return jsonify(core.waiting())


@app.route("/api/pricelist/roles")
def price_roles_api():
    if not PRICE_HOOK:
        return jsonify(roles=[], tiers=[])
    try:
        return jsonify(**PRICE_HOOK["roles"]())
    except Exception as e:
        return jsonify(roles=[], tiers=[], error=str(e))


@app.route("/api/crew")
def crew_api():
    return jsonify(crew=core.crew_list())


@app.route("/api/crew/save", methods=["POST"])
def crew_save_api():
    try:
        return jsonify(ok=True, id=core.save_crew(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/crew/<int:i>", methods=["DELETE"])
def crew_del_api(i):
    core.delete_crew(i)
    return jsonify(ok=True)


@app.route("/api/gear")
def gear_api():
    return jsonify(gear=core.gear_list())


@app.route("/api/gear/save", methods=["POST"])
def gear_save_api():
    try:
        return jsonify(ok=True, id=core.save_gear(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/gear/<int:i>", methods=["DELETE"])
def gear_del_api(i):
    core.delete_gear(i)
    return jsonify(ok=True)


@app.route("/api/templates")
def templates_api():
    return jsonify(templates=core.templates_list(), types=core.project_types())


@app.route("/api/templates/save", methods=["POST"])
def template_save_api():
    try:
        return jsonify(ok=True, id=core.save_template(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/templates/<int:i>", methods=["DELETE"])
def template_del_api(i):
    core.delete_template(i)
    return jsonify(ok=True)


@app.route("/api/properties/<int:pid>/template", methods=["POST"])
def template_apply_api(pid):
    b = request.get_json() or {}
    try:
        if b.get("save_as"):
            return jsonify(ok=True, id=core.template_from_project(pid, str(b["save_as"]).strip()))
        return jsonify(ok=True, **core.apply_template(pid, int(b.get("template_id") or 0)))
    except ValueError as e:
        return err(str(e))


@app.route("/api/properties/<int:pid>/docfill/<code>")
def docfill_api(pid, code):
    try:
        return jsonify(core.docfill(pid, code))
    except ValueError as e:
        return err(str(e))


@app.route("/api/money")
def money_api():
    return jsonify(cash=core.cash_view(int(request.args.get("months") or 6)), receivables=core.receivables(), recurring=core.recurring_list(), due=core.recurring_due())


@app.route("/api/receivables/<int:did>/draft")
def dunning_draft_api(did):
    try:
        return jsonify(core.dunning_draft(did, request.args.get("lang") or "en", _sig()))
    except ValueError as e:
        return err(str(e))


@app.route("/api/receivables/<int:did>/sent", methods=["POST"])
def dunning_sent_api(did):
    return jsonify(ok=True, level=core.dunning_mark(did))


@app.route("/api/recurring/save", methods=["POST"])
def recurring_save_api():
    try:
        return jsonify(ok=True, id=core.save_recurring(request.get_json() or {}))
    except ValueError as e:
        return err(str(e))


@app.route("/api/recurring/<int:i>", methods=["DELETE"])
def recurring_del_api(i):
    core.delete_recurring(i)
    return jsonify(ok=True)


@app.route("/api/recurring/<int:i>/done", methods=["POST"])
def recurring_done_api(i):
    try:
        core.recurring_done(i, str((request.get_json() or {}).get("period") or ""))
    except ValueError as e:
        return err(str(e))
    return jsonify(ok=True)


@app.route("/api/statement/read", methods=["POST"])
def statement_read_api():
    b = request.get_json() or {}
    text = b.get("text") or ""
    if b.get("file_b64"):
        raw = base64.b64decode(b["file_b64"])
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    lines = core.parse_statement(text)
    if not lines:
        return err("err_statement")
    return jsonify(lines=core.match_statement(lines))


@app.route("/api/statement/apply", methods=["POST"])
def statement_apply_api():
    return jsonify(ok=True, paid=core.apply_statement((request.get_json() or {}).get("ids") or []))


@app.route("/api/insights")
def insights_api():
    y = request.args.get("year") or ""
    return jsonify(core.insights_report(int(y) if y.isdigit() else None))


@app.route("/api/insights/export", methods=["POST"])
def insights_export_api():
    """The reports of a year (or all years) as a PDF to print or an Excel file: everything on the Reports screen, money and the rest."""
    b = request.get_json() or {}
    y = str(b.get("year") or "")
    year = int(y) if y.isdigit() else None
    kind = "xlsx" if b.get("kind") == "xlsx" else "pdf"
    ins = core.insights_report(year)
    prof = core.profit_report(year or date.today().year) if year else None
    lang = (core.get_settings().get("ui_lang") or "en")[:2]
    base = ("Reports " if lang != "pt" else "Relatorio ") + (str(year) if year else "all years")
    out = os.path.join(core.export_dir(), core.clean_part(base, " ") + "." + kind)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        (_insights_pdf if kind == "pdf" else _insights_xlsx)(out, ins, prof, lang, year)
    except OSError as e:
        return err("err_file_locked", detail=str(e))
    try:
        open_path(out, reveal=True)
    except Exception as e:
        print("report export: file not shown", repr(e), flush=True)
    return jsonify(ok=True, path=out)


_IL = {"en": {"title": "Studio report", "all": "All years", "prop": "Proposals", "sent": "Sent", "acc": "Accepted", "dec": "Not accepted", "wait": "Waiting for an answer", "rate": "Acceptance rate",
              "days": "Average days to accept", "prod": "Production", "sd": "Shoot days", "shot": "Projects shot", "hrs": "Hours logged", "km": "Kilometres", "dlv": "Deliverables delivered",
              "rounds": "Revision rounds used", "money": "Money", "inc": "Income", "cost": "Costs", "mar": "Margin", "cats": "Costs by category", "cl": "Clients", "top": "Top clients",
              "rep": "Clients with more than one project", "month": "Months", "mp": "Proposals", "ma": "Accepted", "ms": "Shoot days", "pipe": "Active projects by stage", "typ": "Projects by type",
              "loc": "Locations", "prj": "Projects", "name": "Name", "n": "Number", "amount": "Amount", "page": "Page"},
       "pt": {"title": "Relatorio do estudio", "all": "Todos os anos", "prop": "Propostas", "sent": "Enviadas", "acc": "Aceites", "dec": "Nao aceites", "wait": "A aguardar resposta", "rate": "Taxa de aceitacao",
              "days": "Dias medios ate aceitar", "prod": "Producao", "sd": "Dias de rodagem", "shot": "Projetos filmados", "hrs": "Horas registadas", "km": "Quilometros", "dlv": "Entregas feitas",
              "rounds": "Rondas de revisao usadas", "money": "Dinheiro", "inc": "Receitas", "cost": "Custos", "mar": "Margem", "cats": "Custos por categoria", "cl": "Clientes", "top": "Melhores clientes",
              "rep": "Clientes com mais de um projeto", "month": "Meses", "mp": "Propostas", "ma": "Aceites", "ms": "Dias de rodagem", "pipe": "Projetos ativos por fase", "typ": "Projetos por tipo",
              "loc": "Locais", "prj": "Projetos", "name": "Nome", "n": "Numero", "amount": "Valor", "page": "Pagina"}}


def _insights_rows(ins, prof, L):
    t = _IL.get(L) or _IL["en"]
    P, D, M, C = ins["proposals"], ins["production"], ins["money"], ins["clients"]
    sec = [(t["prop"], [(t["sent"], P["sent"]), (t["acc"], P["accepted"]), (t["dec"], P["declined"]), (t["wait"], P["waiting"]),
                        (t["rate"], "-" if P["rate"] is None else "%d%%" % P["rate"]), (t["days"], "-" if P["avg_days"] is None else P["avg_days"])]),
           (t["prod"], [(t["sd"], D["shoot_days"]), (t["shot"], D["projects_shot"]), (t["hrs"], D["hours"]), (t["km"], D["km"]), (t["dlv"], D["deliverables"]), (t["rounds"], D["rounds"])]),
           (t["money"], [(t["inc"], "%.2f" % M["income"]), (t["cost"], "%.2f" % M["costs"]), (t["mar"], "%.2f" % M["margin"])]),
           (t["cl"], [(t["cl"], C["total"]), (t["rep"], C["repeat"])])]
    tabs = [(t["top"], [(c["name"], "%s | %d %s" % ("%.2f" % c["income"], c["projects"], t["prj"].lower())) for c in C["top"]]),
            (t["cats"], [(c["name"], "%.2f" % c["amount"]) for c in M["costs_by_category"]]),
            (t["pipe"], [(x["stage"] or "-", x["n"]) for x in ins["pipeline"]]),
            (t["typ"], [(x["name"], x["n"]) for x in ins["by_type"]]),
            (t["loc"], [(x["name"], x["days"]) for x in D["locations"]])]
    return t, sec, tabs


def _insights_pdf(path, ins, prof, L, year):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "fonts")
    try:
        pdfmetrics.registerFont(TTFont("Body", os.path.join(fd, "Carlito-Regular.ttf")))
        pdfmetrics.registerFont(TTFont("BodyB", os.path.join(fd, "Carlito-Bold.ttf")))
        fb, fbb = "Body", "BodyB"
    except Exception:
        fb, fbb = "Helvetica", "Helvetica-Bold"
    t, sec, tabs = _insights_rows(ins, prof, L)
    W, H = A4
    c = canvas.Canvas(path, pagesize=A4)
    state = {"y": 0, "page": 0}

    def head():
        state["page"] += 1
        c.setFillColorRGB(0, 0, 0); c.rect(0, H - 70, W, 70, fill=1, stroke=0)
        c.setFillColorRGB(1, 0, 0); c.rect(0, H - 74, W, 4, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1); c.setFont(fbb, 20); c.drawString(40, H - 38, t["title"].upper())
        c.setFont(fb, 11); c.setFillColorRGB(0.72, 0.72, 0.72); c.drawString(40, H - 56, str(year) if year else t["all"])
        c.setFont(fb, 9); c.setFillColorRGB(0.3, 0.3, 0.3); c.drawRightString(W - 40, 22, "%s %d" % (t["page"], state["page"]))
        state["y"] = H - 100

    def need(h):
        if state["y"] - h < 50:
            c.showPage(); head()

    def title(txt):
        need(60)
        c.setFillColorRGB(1, 0, 0); c.rect(40, state["y"] - 2, 4, 16, fill=1, stroke=0)
        c.setFillColorRGB(0, 0, 0); c.setFont(fbb, 13); c.drawString(50, state["y"], txt); state["y"] -= 22

    def line(a, b):
        need(16)
        c.setFont(fb, 10.5); c.setFillColorRGB(0.1, 0.1, 0.1); c.drawString(50, state["y"], str(a)[:70])
        c.setFont(fbb, 10.5); c.drawRightString(W - 50, state["y"], str(b)[:60])
        c.setStrokeColorRGB(0.85, 0.85, 0.85); c.line(50, state["y"] - 4, W - 50, state["y"] - 4); state["y"] -= 16

    head()
    for ttl, items in sec + tabs:
        if not items:
            continue
        title(ttl)
        for a, b in items:
            line(a, b)
        state["y"] -= 10
    if ins["months"]:
        title(t["month"])
        line("", "%s | %s | %s | %s | %s" % (t["mp"], t["ma"], t["ms"], t["inc"], t["cost"]))
        for mo in ins["months"]:
            line(mo["month"], "%d | %d | %d | %.0f | %.0f" % (mo["proposals"], mo["accepted"], mo["shoot_days"], mo["income"], mo["costs"]))
    if prof and prof.get("projects"):
        state["y"] -= 10; title(t["prj"] + " - " + t["mar"])
        for p in prof["projects"][:60]:
            line("%s  %s  (%s)" % (p["ref"], p["title"][:34], p["client"][:24]), "%.2f | %.2f | %.2f" % (p["income"], p["costs"], p["margin"]))
    c.save()


def _insights_xlsx(path, ins, prof, L, year):
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    t, sec, tabs = _insights_rows(ins, prof, L)
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = t["title"][:30]
    hd = PatternFill("solid", fgColor="000000"); hf = Font(bold=True, color="FFFFFF")
    ws.append([t["title"], str(year) if year else t["all"]])
    ws["A1"].font = Font(bold=True, size=14)
    for ttl, items in sec + tabs:
        ws.append([]); ws.append([ttl]); ws.cell(ws.max_row, 1).font = Font(bold=True, color="FF0000")
        for a, b in items:
            ws.append([a, b])
    w2 = wb.create_sheet(t["month"])
    w2.append(["", t["mp"], t["ma"], t["ms"], t["inc"], t["cost"]])
    for mo in ins["months"]:
        w2.append([mo["month"], mo["proposals"], mo["accepted"], mo["shoot_days"], mo["income"], mo["costs"]])
    w3 = wb.create_sheet(t["prj"])
    w3.append(["Ref", t["prj"], t["cl"], t["inc"], t["cost"], t["mar"]])
    for p in (prof or {}).get("projects", []):
        w3.append([p["ref"], p["title"], p["client"], p["income"], p["costs"], p["margin"]])
    for w in wb.worksheets:
        for cell in w[1]:
            if w is not ws:
                cell.fill = hd; cell.font = hf
        w.column_dimensions["A"].width = 38
        for col in "BCDEF":
            w.column_dimensions[col].width = 18
    wb.save(path)


@app.route("/api/profit")
def profit_api():
    return jsonify(core.profit_report(int(request.args.get("year") or date.today().year)))
