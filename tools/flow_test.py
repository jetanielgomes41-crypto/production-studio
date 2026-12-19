"""Real work flows, driven through the screen like a person (typing digits, clicking buttons). Run before every release:
    python3 tools/flow_test.py
Any failed step is printed and the exit code is 1. Runs on a copy of the program with its own empty data folder."""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, io
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 5096
FAILS = []


def check(name, ok, info=""):
    print(("ok    " if ok else "FAIL  ") + name + ((" -> " + str(info)) if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def main():
    tmp = tempfile.mkdtemp(prefix="flow_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", ".git", "update", "exports"))
    os.makedirs(os.path.join(app, "inbox"), exist_ok=True)
    from reportlab.pdfgen import canvas
    for fn, lines in (("fatura-galp.pdf", ["Galp Energia SA", "NIF: 504499777", "Fatura FT 2026/41", "Data: 12/03/2026", "Total a pagar: 61,50 EUR"]),
                      ("orcamento.pdf", ["Orcamento", "Proposta de producao de video", "Total: 4500,00 EUR"])):
        c = canvas.Canvas(os.path.join(app, "inbox", fn)); y = 800
        for l in lines:
            c.drawString(60, y, l); y -= 18
        c.save()
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, PORT))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % PORT

    def call(u, b=None, method=None):
        r = urllib.request.Request(base + u, json.dumps(b).encode() if b is not None else None, {"Content-Type": "application/json"}, method=method)
        try:
            return json.loads(urllib.request.urlopen(r).read() or b"{}")
        except urllib.error.HTTPError as e:
            return {"error": e.read().decode()[:200], "status": e.code}
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(base + "/api/version"); break
            except Exception:
                time.sleep(0.3)
        call("/api/settings", {"setup_done": True, "reg_country": "PT", "issuer_region": "EU", "tax_id": "PT509999999", "company_legal": "Eiger Visuals Lda", "iban": "PT50000201231234567890154", "date_format": "DD/MM/YYYY"})
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1500, "height": 950}); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
            pg.goto(base + "/"); pg.wait_for_timeout(2000)
            nav = lambda g, s=None: (pg.evaluate("i=>document.querySelectorAll('#gnav button')[i].click()", g), pg.wait_for_timeout(500), s is not None and pg.evaluate("i=>document.querySelectorAll('#sbar button')[i].click()", s), pg.wait_for_timeout(700))
            val = lambda sel: pg.evaluate("s=>Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').get.call(document.querySelector(s))", sel)
            for fmt in ("DD/MM/YYYY", "MM/DD/YYYY"):
                call("/api/settings", {"date_format": fmt}); pg.reload(); pg.wait_for_timeout(1800)
                # --- add an invoice in the Archive, typing digits only
                nav(2, 1); pg.evaluate("document.querySelector('#ar_toggle').click()"); pg.wait_for_timeout(300)
                pg.fill("#ar_party", "Flow Test Lda"); pg.fill("#ar_tax", "509123456"); pg.fill("#ar_number", "FT " + fmt[:2])
                pg.click("#ar_date"); pg.keyboard.type("0503" + "2026" if fmt.startswith("DD") else "0503" + "2026", delay=20)
                check("date mask builds the date by itself (%s)" % fmt, val("#ar_date") == ("05/03/2026"), val("#ar_date"))
                pg.fill("#ar_amount", "123,40"); pg.fill("#ar_cat", "Fuel")
                pg.click("#ar_save"); pg.wait_for_timeout(1500)
                msg = pg.inner_text("#ar_msg")
                check("add invoice saves (%s)" % fmt, "Saved" in msg, msg)
            items = call("/api/search?q=Flow%20Test")
            inv = [i for i in items if i["kind"] == "invoice"]
            check("both invoices are in the archive", len(inv) == 2, len(inv))
            d = sorted(i["date"] for i in inv)
            check("typed date stored right in both formats (5 March and 3 May)", d == ["2026-03-05", "2026-05-03"], d)
            check("amount 123,40 read as 123.40", all(abs(float(i["amount"]) - 123.40) < 0.001 for i in inv), [i["amount"] for i in inv])
            # --- edit inline
            call("/api/settings", {"date_format": "DD/MM/YYYY"}); pg.reload(); pg.wait_for_timeout(1800); nav(2, 1)
            pg.evaluate("[...document.querySelectorAll('#sr_rows tr')].find(r=>r.innerText.includes('Flow Test')).children[1].click()"); pg.wait_for_timeout(1200)
            pg.evaluate("[...document.querySelectorAll('#ar_info button')].find(b=>b.classList.contains('btn')).click()"); pg.wait_for_timeout(500)
            pg.fill("#ae_amount", "200"); pg.click("#ae_save"); pg.wait_for_timeout(1500)
            check("inline edit saved", any(abs(float(i["amount"]) - 200) < 0.001 for i in call("/api/search?q=Flow%20Test")), "")
            # --- file from the Inbox
            nav(2, 0); pg.wait_for_timeout(2500)
            pg.evaluate("[...document.querySelectorAll('#ib_rows .qth')].find(c=>c.innerText.includes('fatura-galp')).click()"); pg.wait_for_timeout(1500)
            check("inbox file selected shows a form with supplier first", pg.evaluate("[...document.querySelectorAll('#ib_f_inv label')].filter(l=>l.offsetParent).map(l=>l.textContent)[0]") in ("Supplier", "Client", "Fornecedor", "Fournisseur"), "")
            pg.fill("#ib_party", "Galp Test"); pg.fill("#ib_number", "FT 2026/41"); pg.fill("#ib_amount", "61,50")
            pg.click("#ib_date"); pg.keyboard.press("Control+A"); pg.keyboard.type("12032026", delay=20)
            check("inbox date mask", val("#ib_date") == "12/03/2026", val("#ib_date"))
            pg.click("#ib_file_one"); pg.wait_for_timeout(2500)
            got = [i for i in call("/api/search?q=Galp%20Test") if i["kind"] == "invoice"]
            check("filing from the inbox creates the invoice with the typed date", bool(got) and got[0]["date"] == "2026-03-12", got[:1])
            check("the file left the inbox", not os.path.exists(os.path.join(app, "inbox", "fatura-galp.pdf")))
            # --- Excel export keeps real dates
            ids = [i["id"] for i in call("/api/search?q=Test") if i["kind"] == "invoice"]
            r = call("/api/records/excel", {"ids": ids})
            if r.get("path"):
                from openpyxl import load_workbook
                c = load_workbook(r["path"]).active.cell(2, 1)
                check("Excel date is a real date in the chosen format", hasattr(c.value, "year") and c.number_format == "dd/mm/yyyy", (c.value, c.number_format))
            else:
                check("Excel export works", False, r)
            # --- delete
            for i in call("/api/search?q=Flow%20Test"):
                if i["kind"] == "invoice":
                    call("/api/record/" + i["id"], method="DELETE")
            check("delete removes the invoices", not [i for i in call("/api/search?q=Flow%20Test") if i["kind"] == "invoice"])
            check("no script errors on screen", not errs, errs[:3])
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall flows passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
