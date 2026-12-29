"""V4.5.1: discounts in the proposal (per line and on the whole project), the total always green and discounts red,
the same in the Word file and the PDF, the project fee after the discount, and the name sync in the price list page.
Usage: python3 -u tools/discount_test.py"""
import asyncio, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
from decimal import Decimal as D
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:500]), flush=True)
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


def amounts():
    import docs_build as db
    lines = [{"name": "A", "qty": "2", "price": "100", "disc": "10"}, {"name": "B", "qty": "1", "price": "50"}]
    a = db.proposal_amounts({"pack": lines, "proj_disc_type": "Percent", "proj_disc": "10"})
    check("a line discount lowers its line: 2 x 100 at 10 percent = 180, plus 50 = 230", a["subtotal"] == D("230"), a)
    check("a project discount of 10 percent takes 23.00 off, total 207.00", a["discount"] == D("23.00") and a["total"] == D("207.00"), a)
    a = db.proposal_amounts({"pack": lines, "proj_disc_type": "Amount", "proj_disc": "500"})
    check("an amount larger than the subtotal never makes the total negative", a["total"] == D("0") and a["discount"] == D("230.00"), a)
    a = db.proposal_amounts({"pack": lines, "total": "1000", "proj_disc_type": "Percent", "proj_disc": "20"})
    check("a general total typed by hand is the amount the project discount applies to", a["subtotal"] == D("1000") and a["total"] == D("800.00"), a)
    a = db.proposal_amounts({"pack": lines})
    check("no discount: total = sum of the lines", a["total"] == D("230") and a["discount"] == D("0"), a)
    a = db.proposal_amounts({"pack": [{"name": "A", "qty": "1", "price": "100", "disc": "250"}]})
    check("a line discount above 100 percent is capped at 100", a["total"] == D("0"), a)
    a = db.proposal_amounts({"pack": lines, "proj_disc_type": "Percent", "proj_disc": "33.333"})
    check("the discount is rounded to cents", a["discount"] == D("76.67") and a["total"] == D("153.33"), a)


def main():
    from docx import Document
    amounts()
    tmp = tempfile.mkdtemp(prefix="dc_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, "Downloads"))
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist"))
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

    def rq(p, body=None):
        r = urllib.request.Request(base + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=120).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        c, r = rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        docs = os.path.join(app, "documents")
        lines = [{"name": "Brand film", "detail": "", "qty": "2", "price": "100", "disc": "10", "line": ""}, {"name": "Photos", "detail": "", "qty": "1", "price": "50", "disc": "", "line": ""}]
        common = {"client": "Hotel Bellevue SA", "project_title": "Brand film", "language": "English", "currency": "EUR", "pack": lines, "proj_disc_type": "Percent", "proj_disc": "10",
                  "proj_disc_label": "Bundle discount", "pdf": True}

        def table_of(path):
            doc = Document(path)
            for t in doc.tables:
                if "SERVICE" in t.rows[0].cells[0].text.upper():
                    return t
            return None

        def color(cell, text):
            for p in cell.paragraphs:
                for r in p.runs:
                    if text in r.text and r.font.color is not None and r.font.color.rgb is not None:
                        return str(r.font.color.rgb)
            return None

        def fill(cell):
            shd = cell._tc.tcPr.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}shd") if cell._tc.tcPr is not None else None
            return shd.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill") if shd is not None else None

        # ---- itemized
        c, r = rq("/api/doc/PROP", dict(common, price_mode="Itemized: price per line and a total"))
        check("an itemized proposal with discounts is generated", c == 200, (c, r))
        path = os.path.join(docs, r["file"]); t = table_of(path)
        txt = [[x.text for x in row.cells] for row in t.rows] if t is not None else []
        check("the table has a discount column and the discount of the line is printed", t is not None and any("-10%" in " ".join(row) for row in txt), txt)
        last = t.rows[-1].cells; disc_row = t.rows[-2].cells; sub_row = t.rows[-3].cells
        check("subtotal, discount and total are the last three rows, with the right amounts", "230.00" in sub_row[-1].text and "23.00" in disc_row[-1].text and "207.00" in last[-1].text, txt[-3:])
        green = color(last[-1], "207.00")
        check("the total to pay is green, not red", green is not None and green.upper() not in ("FF0000", "C00000") and green.upper() == "2E9E5B", green)
        check("the discount is red and starts with a minus", color(disc_row[-1], "23.00") == "FF0000" and disc_row[-1].text.strip().startswith("-"), (disc_row[-1].text, color(disc_row[-1], "23.00")))
        check("the discount line carries its name and percent", "Bundle discount" in disc_row[0].text and "10%" in disc_row[0].text, disc_row[0].text)
        check("the total row is no longer a red band", fill(last[0]) not in ("FF0000", "C00000"), fill(last[0]))
        pdf = os.path.join(docs, os.path.splitext(r["file"])[0] + ".pdf")
        out = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout if os.path.exists(pdf) else ""
        check("the PDF shows the discount and the total after it", "23.00" in out and "207.00" in out and "Bundle discount" in out, out[-600:] if out else "no pdf")
        c, pj = rq("/api/arc")
        ab = "http://127.0.0.1:%d" % pj["port"]
        pid = str(r.get("project_id", "")).lstrip("a")
        prop = json.loads(urllib.request.urlopen(ab + "/api/properties/%s" % pid, timeout=30).read())
        fee = str((prop.get("property") or prop).get("price", ""))
        check("the project started by the proposal has the fee after the discount (207), also when no total was typed", fee.replace(",", ".").startswith("207"), fee)
        # ---- one general total
        c, r = rq("/api/doc/PROP", dict(common, price_mode="Pack: one general total", pdf=False, project_title="Pack film"))
        t = table_of(os.path.join(docs, r["file"]))
        cell = t.rows[1].cells[-1]
        paras = [p.text for p in cell.paragraphs if p.text.strip()]
        check("in the one-total mode the cell shows subtotal, discount in red and the big total in green", len(paras) == 3 and "230.00" in paras[0] and paras[1].strip().startswith("Bundle discount") and "-" in paras[1] and "207.00" in paras[2], paras)
        check("the colours are the same: discount red, total green", color(cell, "23.00") == "FF0000" and color(cell, "207.00") == "2E9E5B", (color(cell, "23.00"), color(cell, "207.00")))
        # ---- no discount: unchanged look
        c, r = rq("/api/doc/PROP", {"client": "Hotel Bellevue SA", "project_title": "Plain", "language": "English", "currency": "EUR", "price_mode": "Itemized: price per line and a total",
                                    "pack": [{"name": "Film", "qty": "1", "price": "1500"}]})
        t = table_of(os.path.join(docs, r["file"]))
        check("without any discount the table has no discount rows and the total is green", len(t.rows) == 3 and "1,500.00" in t.rows[-1].cells[-1].text and color(t.rows[-1].cells[-1], "1,500.00") == "2E9E5B", [[x.text for x in row.cells] for row in t.rows])
        # ---- the form
        asyncio.run(ui(base, check))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base, check):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 900})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        # price list: the language names follow the main name until you write them differently
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"settings\"]').dataset.view='price'; document.querySelector('#legacy_nav button[data-tab=\"settings\"]').click()")
        await pg.wait_for_timeout(1500)
        await pg.click("button[data-add='Monthly pack']"); await pg.wait_for_timeout(300)
        # the new row is the one whose name is empty and has no price: type the name in it and open its details
        idx = await pg.evaluate("""(() => { const rows = [...document.querySelectorAll('#pl_sections input[data-k=name]')]; const e = rows.find(i => !i.value); if (!e) return -1;
            e.focus(); e.value = 'Starter'; e.dispatchEvent(new Event('input', {bubbles: true})); return e.dataset.i; })()""")
        check("a new pack row was added", str(idx) != "-1", idx)
        await pg.evaluate("document.querySelector('#pl_sections button[data-more=\"%s\"]').click()" % idx); await pg.wait_for_timeout(300)
        sel = lambda k: "#pl_sections input[data-i=\"%s\"][data-k=%s]" % (idx, k)
        ph = await pg.evaluate("document.querySelector('%s').placeholder" % sel("name_pt"))
        check("an empty language name shows the main name as its placeholder", ph == "Starter", ph)
        for k, v in (("name_pt", "Starter"), ("name_fr", "Lancement")):
            await pg.evaluate("(() => { const i = document.querySelector('%s'); i.value = '%s'; i.dispatchEvent(new Event('input', {bubbles: true})); })()" % (sel(k), v))
        await pg.evaluate("(() => { const i = document.querySelector('%s'); i.value = 'Starter pack'; i.dispatchEvent(new Event('input', {bubbles: true})); })()" % sel("name"))
        v = await pg.evaluate("['name_pt', 'name_fr', 'name_es'].map(k => document.querySelector('#pl_sections input[data-i=\"%s\"][data-k=' + k + ']').value)" % idx)
        check("a language name equal to the main name follows it, one you wrote differently stays", v == ["Starter pack", "Lancement", ""], v)
        ph = await pg.evaluate("document.querySelector('%s').placeholder" % sel("name_es"))
        check("the placeholder of an empty language name follows the main name too", ph == "Starter pack", ph)
        # proposal form: discount fields and the live total
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"docs\"]') && document.querySelector('#legacy_nav button[data-tab=\"docs\"]').click()")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("void openDoc('PROP')"); await pg.wait_for_timeout(2500)
        await pg.evaluate("""(() => { form.map.currency.set('EUR'); form.map.proj_disc_type.set('Percent'); form.map.proj_disc.set('10');
            form.map.pack.set([{name: 'Brand film', detail: '', qty: '2', price: '100', disc: '10'}, {name: 'Photos', detail: '', qty: '1', price: '50', disc: ''}]); })()""")
        await pg.wait_for_timeout(500)
        txt = await pg.evaluate("document.querySelector('#doc_form .total').innerText")
        check("the live total shows the 230.00 subtotal, the red discount 23.00 and 207.00 to pay", "230" in txt and "23" in txt and "207" in txt, txt)
        col = await pg.evaluate("[...document.querySelectorAll('#doc_form .total span')].find(s => s.textContent.includes('207')).parentElement.style.color")
        check("the amount to pay is green in the form", "46, 158, 91" in col or "2e9e5b" in col.lower(), col)
        await pg.evaluate("(() => { form.map.proj_disc_type.set('None'); form.map.proj_disc_type.input.dispatchEvent(new Event('change', {bubbles: true})); })()"); await pg.wait_for_timeout(300)
        txt = await pg.evaluate("document.querySelector('#doc_form .total').innerText")
        check("with no project discount the form shows only the sum", "207" not in txt and "230" in txt, txt)
        check("no script errors", not errs, errs[:2])
        await br.close()


main()
