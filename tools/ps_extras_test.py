"""V3.11.0 program-side extras: automatic backup, update finder, notifications, accountant bundle, mileage log.
Usage: python3 tools/ps_extras_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket, zipfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


CHILD = r'''
import sys, threading, time, os
sys.path.insert(0, %(app)r)
os.environ["HOME"] = %(home)r; os.environ["USERPROFILE"] = %(home)r
import studio
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
import arc_core
from reportlab.pdfgen import canvas
pid = studio.arc_new_project("Aurora film", "Hotel Aurora", "", "EV-PROP-2026-0099", "3000", "EUR")
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
cv = canvas.Canvas(%(tmp)r + "/i.pdf"); cv.drawString(60, 800, "FT 2026/1"); cv.save()
arc_core.file_document(%(tmp)r + "/i.pdf", {"family": "invoice", "doc_type": "invoice", "company_id": cid, "kind": "income", "party_name": "Hotel Aurora", "number": "FT 2026/1", "doc_date": "2026-03-10", "total": "1230.00", "currency": "EUR"}, force=True)
print("PID %%d" %% pid, flush=True)
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="pe_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, "Downloads"))
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home, "tmp": tmp})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ok = False; pid = 0
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("PID"): pid = int(l.split()[1])
        if l.startswith("READY"): ok = True; break
        if not l and srv.poll() is not None: break
    if not ok:
        print("FAIL  child did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(p, body=None):
        r = urllib.request.Request(base + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999"})
        ab = "http://127.0.0.1:%d" % rq("/api/arc")[1]["port"]
        # backup
        bk = os.path.join(tmp, "bk")
        c, r = rq("/api/backup/save", {"every": "weekly", "keep": 2, "folder": bk, "files": False})
        check("backup settings are saved", c == 200, (c, r))
        c, r = rq("/api/backup/save", {"every": "monthly", "keep": 2})
        check("a wrong backup frequency is refused", c == 400, (c, r))
        for i in range(3):
            c, r = rq("/api/backup/run", {})
            check("backup %d is written" % (i + 1), c == 200 and os.path.exists(r.get("path", "")), (c, r))
            time.sleep(1.2)
        c, st = rq("/api/backup")
        check("only the newest 2 backups are kept", len(st["list"]) == 2, st)
        z = zipfile.ZipFile(st["list"][0]["path"])
        check("the backup zip holds the archive database", any(n.endswith("archive.db") for n in z.namelist()), z.namelist()[:10])
        check("the last backup time is stored", bool(st["cfg"]["last"]), st["cfg"])
        a0 = lambda p: json.loads(urllib.request.urlopen(ab + p, timeout=60).read())
        s0 = a0("/api/state")
        s0 = s0.get("settings", s0)
        check("the archive screens show the same last backup and the automatic setting", s0.get("last_backup") == st["cfg"]["last"] and s0.get("auto_backup") == "weekly", {k: s0.get(k) for k in ("last_backup", "auto_backup")})
        # update finder
        newer = os.path.join(home, "Downloads", "ProductionStudio-V9.9.9-UPDATE.zip"); open(newer, "wb").write(b"PK")
        open(os.path.join(home, "Downloads", "ProductionStudio-V0.0.1-UPDATE.zip"), "wb").write(b"PK")
        c, r = rq("/api/update/found")
        check("a newer UPDATE zip in Downloads is found, an older one is ignored", [x["version"] for x in r["found"]] == ["9.9.9"], r)
        data = urllib.request.urlopen(base + "/api/update/file?name=ProductionStudio-V9.9.9-UPDATE.zip").read()
        check("the found update file can be fetched", data == b"PK")
        c, r = rq("/api/update/file?name=../../etc/passwd")
        check("a name outside the list is refused", c == 404, (c, r))
        # notifications
        a = lambda p, b=None: json.loads(urllib.request.urlopen(urllib.request.Request(ab + p, json.dumps(b).encode() if b is not None else None, {"Content-Type": "application/json"}), timeout=60).read() or b"{}")
        a("/api/leads/save", {"company": "Hotel Aurora", "status": "contacted", "next_follow": "2020-01-01"})
        c, r = rq("/api/notify")
        check("the notification list has the due lead follow-up and the waiting update", any(x["kind"] == "followup" for x in r["alerts"]) and r["update"] and r["count"] >= 2, r)
        # mileage + bundle
        a("/api/trips/save", {"property_id": pid, "day": "2026-03-04", "from_place": "Geneva", "to_place": "Lausanne", "km": "62", "round_trip": True})
        c, t = rq("/api/studio/trips?year=2026")
        check("the mileage log lists the trip with round-trip km", c == 200 and len(t["trips"]) == 1 and t["km"] == 124, t)
        raw = urllib.request.urlopen(base + "/api/studio/trips.csv?year=2026").read().decode("utf-8-sig")
        check("the mileage CSV has the trip and a total", "Lausanne" in raw and raw.strip().splitlines()[-1].startswith("total"), raw[:300])
        c, r = rq("/api/studio/bundle", {"year": 2026, "month": 5})
        check("an empty month gives a clear message", c == 400 and "No invoices" in r.get("error", ""), (c, r))
        c, r = rq("/api/studio/bundle", {"year": 2026, "month": 3})
        check("the bundle of a month with an invoice is a zip with the PDF", c == 200 and r.get("count") == 1 and os.path.exists(r.get("path", "")) and any(n.endswith(".pdf") for n in zipfile.ZipFile(r["path"]).namelist()), (c, r))
        c, r = rq("/api/studio/bundle", {"year": "x", "month": 3})
        check("a wrong month is refused", c == 400, (c, r))
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
