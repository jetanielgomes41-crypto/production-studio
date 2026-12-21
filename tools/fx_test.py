"""Project money in two currencies: costs and income are converted to the project's currency with the ECB rate of the document date.
Usage: python3 tools/fx_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


def main():
    tmp = tempfile.mkdtemp(prefix="fx_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    from reportlab.pdfgen import canvas
    for n in ("a", "b", "c", "d"):
        c = canvas.Canvas(os.path.join(tmp, n + ".pdf")); c.drawString(60, 800, "doc " + n); c.save()
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time
sys.path.insert(0, %r)
import studio, arc_core
from decimal import Decimal
STATE = {"online": True}
def fetch(cur, day):
    if not STATE["online"]: raise OSError("offline")
    return Decimal({"CHF": "0.9300", "USD": "1.1000"}[cur]), day
arc_core.FX_FETCH = fetch
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0051", "1500", "EUR")
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
T = %r
def f(**k):
    d = {"family": "invoice", "doc_type": "invoice", "company_id": cid, "property_id": pid, "currency": "EUR"}; d.update(k); return d
arc_core.file_document(T + "/a.pdf", f(kind="expense", party_name="Galp", number="G1", doc_date="2026-03-12", total="61.50"), force=True)
arc_core.file_document(T + "/b.pdf", f(kind="expense", party_name="Rent a Camera", number="R1", doc_date="2026-11-05", total="480.00", currency="CHF"), force=True)
arc_core.file_document(T + "/c.pdf", f(kind="income", party_name="Hotel Bellevue", number="FT1", doc_date="2026-11-20", total="1500.00"), force=True)
print("READY", pid, flush=True)
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        STATE["online"] = self.path.endswith("on"); self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", %d), H).serve_forever()
""" % (app, port, tmp, port + 1))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pid = None; t0 = time.time()
    while time.time() - t0 < 90:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            pid = int(l.split()[1]); break
    if not pid:
        print("FAIL  server did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(b, p, body=None):
        r = urllib.request.Request(b + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
    try:
        rq(base, "/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"})
        ab = "http://127.0.0.1:%d" % rq(base, "/api/arc")["port"]
        F = rq(ab, "/api/properties/%d" % pid)["finance"]
        check("a CHF cost is converted to the project currency (EUR)", abs(F["costs"] - (61.5 + round(480 / 0.93, 2))) < 0.02, F["costs"])
        check("the margin uses the converted costs", abs(F["margin"] - (1500 - F["costs"])) < 0.02, F["margin"])
        line = [l for l in F["lines"] if l["party"] == "Rent a Camera"][0]
        check("the line keeps the original amount and the rate", line["fx"] and line["fx"]["cur"] == "CHF" and line["fx"]["orig"] == 480.0 and abs(line["fx"]["rate"] - 1 / 0.93) < 0.0001, line)
        check("the summary counts what was converted", F["fx"]["converted"] == 1 and F["fx"]["missing"] == 0, F["fx"])
        # offline: a new day has no cached rate, the nearest known one is used and marked approx
        urllib.request.urlopen("http://127.0.0.1:%d/off" % (port + 1)); time.sleep(0.3)
        import sqlite3
        con = sqlite3.connect(os.path.join(app, "archive", "_archive", "archive.db")); con.row_factory = sqlite3.Row
        for d in con.execute("SELECT id FROM documents WHERE party_name LIKE 'Rent%'").fetchall():
            con.execute("UPDATE documents SET doc_date='2026-11-09' WHERE id=?", (d["id"],))
        con.commit(); con.close()
        F2 = rq(ab, "/api/properties/%d" % pid)["finance"]
        line2 = [l for l in F2["lines"] if l["party"] == "Rent a Camera"][0]
        check("offline, the nearest known rate is used and marked approximate", line2["fx"]["state"] == "approx" and F2["fx"]["approx"] == 1, line2)
        # USD never seen and offline: counted as typed, marked missing
        con = sqlite3.connect(os.path.join(app, "archive", "_archive", "archive.db"))
        con.execute("UPDATE documents SET currency='USD' WHERE party_name LIKE 'Rent%'"); con.commit(); con.close()
        F3 = rq(ab, "/api/properties/%d" % pid)["finance"]
        l3 = [l for l in F3["lines"] if l["party"] == "Rent a Camera"][0]
        check("with no rate at all the amount is counted as typed and flagged", l3["fx"]["state"] == "missing" and F3["fx"]["missing"] == 1 and abs(l3["amount"] - 480) < 0.01, l3)
        urllib.request.urlopen("http://127.0.0.1:%d/on" % (port + 1)); time.sleep(0.3)
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
