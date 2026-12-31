"""V4.6.0: payment notice with the SEPA (EPC) QR, the payment link QR, the switch per notice and in Settings, and filing as income.
Usage: python3 -u tools/notice_test.py"""
import base64, json, os, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]), flush=True)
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
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def pdf_text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout


def main():
    import invoice_pdf
    p = invoice_pdf.epc_payload("Eiger Visuals", "PT50 0002 0123 1234 5678 9015 4", "bbpiptpl", "1200", "EV-INV-2026-0006")
    L = p.split("\n")
    check("EPC payload has the fixed lines", L[:4] == ["BCD", "002", "1", "SCT"] and L[4] == "BBPIPTPL" and L[6] == "PT50000201231234567890154" and L[7] == "EUR1200.00" and len(L) == 11, L)
    tmp = tempfile.mkdtemp(prefix="nt_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ok = False
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            ok = True; break
        if not l and srv.poll() is not None:
            break
    if not ok:
        print("FAIL  child did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(path, body=None):
        r = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        c, r = rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999", "bic": "BBPIPTPL"})
        check("setup", c == 200, r)
        orig = base64.b64encode(open("/tmp/n.pdf", "rb").read() if os.path.exists("/tmp/n.pdf") else b"%PDF-1.4\n%%EOF").decode()
        # a real one page PDF as the original
        from reportlab.pdfgen import canvas
        cv = canvas.Canvas(os.path.join(tmp, "orig.pdf")); cv.drawString(72, 700, "FT 2026/12 original"); cv.save()
        orig = base64.b64encode(open(os.path.join(tmp, "orig.pdf"), "rb").read()).decode()

        def notice(num, epc=True, cur="EUR"):
            return {"number": num, "date": "2026-12-31", "due": "2027-01-30", "lang": "pt", "currency": cur, "ref_currency": "EUR", "original_no": "FT 2026/12", "original_pdf": orig, "epc": epc,
                    "client": {"name": "Hotel X", "street": "Rua Y", "house_num": "2", "pcode": "1000", "city": "Lisboa", "country": "PT"},
                    "items": [{"desc": "Video", "amount": "1200.00"}], "tax_lines": []}
        c, r = rq("/api/invoice", notice("EV-INV-2026-0006")); check("notice with SEPA QR is made", c == 200, r)
        fn = None
        c, h = rq("/api/invoices"); fn = h[0]["file"] if isinstance(h, list) and h else None
        out = None
        for root, _d, files in os.walk(app):
            for f in files:
                if f == fn:
                    out = os.path.join(root, f)
        check("the PDF exists", bool(out), fn)
        txt = pdf_text(out)
        check("notice refers to the original invoice", "FT 2026/12" in txt and "não uma fatura" in txt, txt[:300])
        check("SEPA caption printed", "SEPA" in txt, txt[:600])
        c, r = rq("/api/invoice", notice("EV-INV-2026-0007", epc=False)); check("notice without QR is made", c == 200, r)
        c, h = rq("/api/invoices"); out2 = None
        for root, _d, files in os.walk(app):
            for f in files:
                if f == h[0]["file"]:
                    out2 = os.path.join(root, f)
        check("no SEPA caption when switched off for that notice", "SEPA" not in pdf_text(out2))
        c, st = rq("/api/settings"); st["epc_qr"] = False; rq("/api/settings", st)
        c, r = rq("/api/invoice", notice("EV-INV-2026-0008")); c, h = rq("/api/invoices"); out3 = None
        for root, _d, files in os.walk(app):
            for f in files:
                if f == h[0]["file"]:
                    out3 = os.path.join(root, f)
        check("no SEPA caption when switched off in Settings", "SEPA" not in pdf_text(out3))
        st["epc_qr"] = True; rq("/api/settings", st)
        c, r = rq("/api/invoice", notice("EV-INV-2026-0009", cur="CHF") | {"rate": "1.07", "rate_date": "2026-12-31"}); c, h = rq("/api/invoices")
        out4 = None
        for root, _d, files in os.walk(app):
            for f in files:
                if f == h[0]["file"]:
                    out4 = os.path.join(root, f)
        t4 = pdf_text(out4)
        check("CHF notice with a euro original carries the SEPA QR for the euro amount", c == 200 and out4 and "SEPA" in t4 and ("1.284,00" in t4 or "1 284,00" in t4 or "1\u202f284,00" in t4 or "1\xa0284,00" in t4), t4[:700])
        c, r = rq("/api/invoice", notice("EV-INV-2026-0010", cur="CHF", epc=False) | {"rate": "1.07", "rate_date": "2026-12-31"}); c, h = rq("/api/invoices"); out5 = None
        for root, _d, files in os.walk(app):
            for f in files:
                if f == h[0]["file"]:
                    out5 = os.path.join(root, f)
        check("the CHF notice has no SEPA QR when switched off for it", c == 200 and out5 and "SEPA" not in pdf_text(out5), r)
        # V4.7.8: a preview shows the notice without using the number or filing it
        c, before = rq("/api/invoices"); c, st0 = rq("/api/settings")
        c, r = rq("/api/invoice", notice("EV-INV-2026-0099", cur="CHF") | {"rate": "1.07", "rate_date": "2026-12-31", "preview": True}); check("a preview is made", c == 200 and r.get("preview") is True, r)
        c, after = rq("/api/invoices"); c, st1 = rq("/api/settings")
        check("a preview files nothing and keeps the counter", len(before) == len(after) and json.dumps(st0.get("numbering")) == json.dumps(st1.get("numbering")), (len(before), len(after)))
        req = urllib.request.Request(base + "/preview/notice"); pdfb = urllib.request.urlopen(req).read()
        check("the preview is a PDF with the notice and the original attached", pdfb.startswith(b"%PDF") and len(pdfb) > 3000, len(pdfb))
        # V4.7.9: a preview works with no original PDF, no original number and no rate
        bare = notice("EV-INV-2026-0098", cur="CHF") | {"preview": True, "original_pdf": "", "original_no": "", "rate": "", "rate_date": ""}
        c, r = rq("/api/invoice", bare); check("a preview needs no original, no original number, no rate", c == 200 and r.get("preview") is True, r)
        c, r = rq("/api/invoice", bare | {"preview": False}); check("the real notice still needs the original", c != 200, r)
        # V4.7.9: preview of Word documents: even an empty form, nothing filed, no number used
        c, docs0 = rq("/api/docs"); c, st2 = rq("/api/settings")
        for code in ("PROP", "RLS", "CLSHT", "PRPT"):
            c, r = rq("/api/docpreview/" + code, {"lang": "en"})
            if c != 200 and "LibreOffice" in str(r):
                check("document preview needs LibreOffice here (skipped)", True); break
            pdfb = urllib.request.urlopen(base + "/preview/doc").read() if c == 200 else b""
            check("preview of " + code + " is a PDF from an empty form", c == 200 and pdfb.startswith(b"%PDF"), r)
        c, docs1 = rq("/api/docs"); c, st3 = rq("/api/settings")
        check("document previews file nothing and keep the counters", len(docs0) == len(docs1) and json.dumps(st2.get("numbering")) == json.dumps(st3.get("numbering")))
        check("the white documents default to the Brand style", st3.get("style_PROP") == "Brand" and st3.get("style_PRPT") == "Brand", st3.get("style_PROP"))
        # filed as income
        dbs = []
        for root, _d, files in os.walk(app):
            for f in files:
                if f.endswith(".db") or f.endswith(".sqlite"):
                    dbs.append(os.path.join(root, f))
        found = 0
        for d in dbs:
            try:
                con = sqlite3.connect(d); rows = con.execute("SELECT kind, number FROM documents WHERE number LIKE 'EV-INV-2026-000%' AND removed=0").fetchall(); con.close(); found += len(rows)
                bad = [x for x in rows if x[0] != "income"]
            except Exception:
                continue
        check("notices without a project are filed as income", found >= 3 and not bad, (found, dbs))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


main()
