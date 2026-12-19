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
                      ("transferencia.pdf", ["Comprovativo de transferencia SEPA", "Ordenante: EIGER VISUALS UNIPESSOAL LDA", "Beneficiario: RUI CANALIZACOES UNIPESSOAL LDA", "Montante: 450,00 EUR", "Data: 14/03/2026"]),
                      ("orcamento.pdf", ["Orcamento", "Proposta de producao de video", "Total: 4500,00 EUR"])):
        c = canvas.Canvas(os.path.join(app, "inbox", fn)); y = 800
        for l in lines:
            c.drawString(60, y, l); y -= 18
        c.save()
    try:                       # a scanned invoice: one big picture with the AT QR code, no text
        import zxingcpp, numpy as np
        from PIL import Image
        qt = "A:509123456*B:999999990*C:PT*D:FT*E:N*F:20260312*G:FT 2026/77*H:JJ2R4TGB-77*I1:PT*I7:50.00*I8:11.50*N:11.50*O:61.50*Q:AbCd*R:1234"
        qi = Image.fromarray(np.array(zxingcpp.create_barcode(qt, zxingcpp.BarcodeFormat.QRCode).to_image(scale=6))).convert("L")
        pgim = Image.new("L", (1240, 1754), 255); pgim.paste(qi, (800, 1300)); pgim.save(os.path.join(app, "inbox", "scan-qr.pdf"))
        HAS_QR = True
    except Exception:
        HAS_QR = False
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
            if HAS_QR:
                import time as _t
                sg = {}
                for _ in range(40):
                    sg = next((f.get("suggest") or {} for f in call("/api/inbox")["files"] if f["name"] == "scan-qr.pdf"), {})
                    if sg.get("atcud"): break
                    _t.sleep(1)
                check("a scanned invoice with the AT QR code fills the ATCUD, number and date", sg.get("atcud") == "JJ2R4TGB-77" and sg.get("number") == "FT 2026/77" and sg.get("date") == "2026-03-12", sg)
            # --- a bank transfer receipt is linked to the invoice it pays
            inv = call("/api/records", {"direction": "expense", "party": "Rui Canalizacoes", "party_tax": "509000111", "number": "FT 5/9", "date": "2026-03-01", "amount": "450.00", "currency": "EUR", "force": True})
            tfl = {}
            for _ in range(40):
                tfl = next((f.get("suggest") or {} for f in call("/api/inbox")["files"] if f["name"] == "transferencia.pdf"), {})
                if tfl.get("kind"): break
                time.sleep(1)
            check("a transfer receipt is read as a payment with the saved supplier and the amount", tfl.get("kind") == "payment" and tfl.get("party") == "Rui Canalizacoes" and str(tfl.get("amount")) in ("450.00", "450"), tfl)
            cand = call("/api/payment-candidates?amount=450&party=Rui%20Canalizacoes&date=2026-03-14")
            check("the unpaid invoice with the same amount comes first", isinstance(cand, list) and bool(cand) and cand[0].get("number") == "FT 5/9", cand[:1] if isinstance(cand, list) else cand)
            # --- Archive sub tabs: Invoices and Documents are the same list with a preset
            pg.evaluate("document.querySelectorAll('#gnav button')[2].click()"); pg.wait_for_timeout(500)
            subs = pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.replace(/\\d+|\\(|\\)/g,'').trim())")
            check("Archive sub tabs are Inbox, Invoices, Documents, Contracts, New invoice, then the lists", subs[:5] == ["Inbox", "Invoices", "Documents", "Contracts", "New invoice"], subs)
            pg.evaluate("[...document.querySelectorAll('#sbar button')].find(b=>b.textContent.trim()==='Documents').click()"); pg.wait_for_timeout(1200)
            check("Documents sub tab shows the documents filter and is highlighted", pg.evaluate("document.getElementById('sr_type').value") == "documents" and pg.evaluate("document.querySelector('#sbar button.on').textContent.trim()") == "Documents", pg.evaluate("[document.getElementById('sr_type').value, document.querySelector('#sbar button.on')?.textContent]"))
            pg.evaluate("[...document.querySelectorAll('#sbar button')].find(b=>b.textContent.trim()==='Invoices').click()"); pg.wait_for_timeout(1200)
            check("Invoices sub tab shows the invoices filter and is highlighted", pg.evaluate("document.getElementById('sr_type').value") == "invoices" and pg.evaluate("document.querySelector('#sbar button.on').textContent.trim()") == "Invoices", pg.evaluate("[document.getElementById('sr_type').value, document.querySelector('#sbar button.on')?.textContent]"))
            pg.evaluate("[...document.querySelectorAll('#sbar button')].find(b=>b.textContent.trim()==='Contracts').click()"); pg.wait_for_timeout(1200)
            st = pg.evaluate("[document.getElementById('ar_ttl').textContent, document.getElementById('sr_type').value, document.querySelector('#sbar button.on')?.textContent.trim(), getComputedStyle(document.getElementById('ar_kpi')).display, getComputedStyle(document.getElementById('ar_toggle')).display, document.getElementById('ar_mkdoc').textContent]")
            check("Contracts sub tab lists agreements, no invoice totals or buttons", st == ["Contracts", "LSA", "Contracts", "none", "none", "Write a contract"], st)
            pg.evaluate("document.getElementById('ar_mkdoc').click()"); pg.wait_for_timeout(800)
            check("Write a contract opens the Agreement document", pg.evaluate("document.querySelector('#legacy_nav button.on')?.dataset.type") == "LSA", "")
            pg.evaluate("document.querySelectorAll('#gnav button')[2].click()"); pg.wait_for_timeout(400)
            pg.evaluate("[...document.querySelectorAll('#sbar button')].find(b=>b.textContent.trim()==='Documents').click()"); pg.wait_for_timeout(1200)
            st = pg.evaluate("[document.getElementById('ar_ttl').textContent, getComputedStyle(document.getElementById('ar_kpi')).display, getComputedStyle(document.getElementById('ar_zip')).display]")
            check("Documents sub tab has its own title and no invoice totals", st == ["Documents", "none", "none"], st)
            pg.evaluate("[...document.querySelectorAll('#sbar button')].find(b=>b.textContent.trim()==='Invoices').click()"); pg.wait_for_timeout(1200)
            st = pg.evaluate("[document.getElementById('ar_ttl').textContent, getComputedStyle(document.getElementById('ar_kpi')).display, document.querySelectorAll('#ar_kpi .k').length]")
            check("Invoices sub tab shows title, four total cards", st == ["Invoices", "grid", 4], st)
            # --- the program's own suggestion list
            nav(2, 0); pg.wait_for_timeout(2500)
            pg.evaluate("[...document.querySelectorAll('#ib_rows .qth')].find(c=>c.innerText.includes('fatura-galp')).click()"); pg.wait_for_timeout(1200)
            pg.evaluate("loadMeta()"); pg.wait_for_timeout(1200)
            pg.click("#ib_party"); pg.wait_for_timeout(300)
            check("clicking the supplier box opens the program's own list", pg.evaluate("document.querySelectorAll('.pick div').length") > 0 and pg.evaluate("!document.getElementById('ib_party').getAttribute('list')"), pg.evaluate("document.querySelectorAll('.pick div').length"))
            first3 = pg.evaluate("document.querySelector('.pick div').textContent").strip()[:3].lower()
            pg.fill("#ib_party", ""); pg.keyboard.type(first3, delay=20); pg.wait_for_timeout(200)
            check("typing filters the list", pg.evaluate("(f)=>{const d=[...document.querySelectorAll('.pick div')];return d.length>=1&&d.every(x=>x.textContent.toLowerCase().includes(f))}", first3), pg.evaluate("[...document.querySelectorAll('.pick div')].map(d=>d.textContent)"))
            pg.evaluate("document.querySelector('.pick div').dispatchEvent(new MouseEvent('mousedown',{bubbles:true}))"); pg.wait_for_timeout(200)
            check("choosing a name puts it in the box", pg.evaluate("document.getElementById('ib_party').value").lower().startswith(first3), pg.evaluate("document.getElementById('ib_party').value"))
            pg.fill("#ib_party", ""); pg.evaluate("INB.edit = {}; ibDrawRows()")
            # --- several documents together
            nav(2, 0); pg.wait_for_timeout(2500)
            pg.evaluate("INB.tick = new Set(); ibDrawRows()"); pg.wait_for_timeout(500)
            rr = pg.evaluate("[...document.querySelectorAll('#ib_rows [data-n]')].slice(0,3).map(c=>{const r=c.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})")
            if len(rr) >= 3:
                pg.mouse.move(rr[0][2] - 6, rr[0][1] + 4); pg.mouse.down(); pg.mouse.move(rr[1][2] - 6, rr[1][1] + 30, steps=6); pg.mouse.move(rr[2][2] - 6, rr[2][1] + 10, steps=6); pg.mouse.up(); pg.wait_for_timeout(600)
                check("dragging a box over the list ticks the files under it", pg.evaluate("INB.tick.size") == 3, pg.evaluate("[...INB.tick]"))
            # --- discard and undo
            nm = pg.evaluate("INB.files.filter(f=>!f.filed)[INB.files.filter(f=>!f.filed).length-1].name")
            r1 = call("/api/inbox/discard", {"file": nm})
            check("discard gives an undo token and the file leaves the inbox", bool(r1.get("undo")) and not any(f["name"] == nm for f in r1["files"]), r1.get("undo"))
            r2 = call("/api/inbox/restore", {"tokens": [r1.get("undo")]})
            check("undo brings the file back with its own name", nm in r2.get("restored", []) and any(f["name"] == nm for f in r2["files"]), r2.get("restored"))
            check("undo refuses a path that is not a removed file", call("/api/inbox/restore", {"tokens": ["../../x.pdf"]}).get("restored") == [], "")
            pg.evaluate("loadInbox(true)"); pg.wait_for_timeout(1500)
            pg.evaluate("INB.multi = true; INB.tick = new Set(INB.files.filter(f=>!f.filed).slice(0,3).map(f=>f.name)); ibDrawRows()"); pg.wait_for_timeout(800)
            check("several ticked documents show one table to edit each", pg.evaluate("(()=>{const m=document.getElementById('ib_multi');return !!(m&&m.offsetParent&&m.querySelectorAll('tr[data-n]').length>=2)})()"), "")
            check("the single document form is hidden while several are selected", not pg.evaluate("(()=>{const e=document.getElementById('ib_info');return !!(e&&e.offsetParent)})()"), "")
            pg.wait_for_timeout(1500)       # let any reading still running in the background finish, as a person would see it
            pg.click("#ib_multi tr[data-n] input[data-k=party]"); pg.fill("#ib_multi tr[data-n] input[data-k=party]", "")
            pg.keyboard.type("Multi Supplier", delay=10); pg.wait_for_timeout(300)
            check("typing in the table row stores the supplier", pg.evaluate("Object.values(INB.edit).some(e=>e.party==='Multi Supplier')"), "")
            pg.evaluate("document.querySelector('#ib_multi tr[data-n] input[data-k=date]').focus()"); pg.keyboard.press("Control+A"); pg.keyboard.type("01022026", delay=10)
            check("the date in the table row takes typed digits", pg.evaluate("Object.values(INB.edit).some(e=>e.date==='2026-02-01')"), pg.evaluate("JSON.stringify(Object.values(INB.edit))"))
            pg.evaluate("INB.tick = new Set(); ibDrawRows()"); pg.wait_for_timeout(500)
            check("the table goes away when fewer than two are selected", not pg.evaluate("(()=>{const m=document.getElementById('ib_multi');return !!(m&&m.offsetParent)})()"), "")
            pg.evaluate("INB.edit = {}; ibDrawRows()")
            # --- file from the Inbox
            nav(2, 0); pg.wait_for_timeout(2500)
            pg.evaluate("[...document.querySelectorAll('#ib_rows .qth')].find(c=>c.innerText.includes('fatura-galp')).click()"); pg.wait_for_timeout(1500)
            check("inbox file selected shows a form with supplier first", pg.evaluate("[...document.querySelectorAll('#ib_f_inv label')].filter(l=>l.offsetParent).map(l=>l.textContent)[0]") in ("Supplier", "Client", "Fornecedor", "Fournisseur"), "")
            pg.fill("#ib_party", "Galp Test"); pg.fill("#ib_number", "FT 2026/41"); pg.fill("#ib_amount", "61,50")
            pg.click("#ib_date"); pg.keyboard.press("Control+A"); pg.keyboard.type("12032026", delay=20)
            check("inbox date mask", val("#ib_date") == "12/03/2026", val("#ib_date"))
            pg.evaluate("INB.tick = new Set(); ibDrawRows()"); pg.wait_for_timeout(300)
            check("the several-documents panel is not shown for one file", not pg.evaluate("(()=>{const b=document.getElementById('ib_bulk');return !!(b&&b.offsetParent)})()"), pg.evaluate("document.getElementById('ib_nsel').textContent"))
            check("everyday cost box is in the form", pg.evaluate("(()=>{const e=document.getElementById('ib_every1');return !!(e&&e.offsetParent)})()"), "")
            pg.check("#ib_every1")
            pg.click("#ib_file_one"); pg.wait_for_timeout(2500)
            got = [i for i in call("/api/search?q=Galp%20Test") if i["kind"] == "invoice"]
            check("filing from the inbox creates the invoice with the typed date", bool(got) and got[0]["date"] == "2026-03-12", got[:1])
            check("everyday cost set in the form is stored", bool(got) and bool(got[0].get("everyday")), got[:1])
            check("the file left the inbox", not os.path.exists(os.path.join(app, "inbox", "fatura-galp.pdf")))
            # --- accountant status
            ids0 = [i["id"] for i in call("/api/search?q=Test") if i["kind"] == "invoice"]
            check("invoices start as not sent to the accountant", len(call("/api/search?q=Test&sent=unsent")) >= 1 and not call("/api/search?q=Test&sent=sent"), "")
            call("/api/accountant/mark", {"ids": ids0[:1], "sent": True})
            check("marking an invoice as sent moves it to the sent filter", [i["id"] for i in call("/api/search?q=Test&sent=sent")] == ids0[:1], call("/api/search?q=Test&sent=sent"))
            check("the sent date is stored", bool(call("/api/search?q=Test&sent=sent")[0].get("sent")), "")
            call("/api/accountant/mark", {"ids": ids0[:1], "sent": False})
            check("marking as not sent puts it back", not call("/api/search?q=Test&sent=sent"), "")
            nav(2, 1); pg.wait_for_timeout(1500)
            check("the list shows no sent mark on unsent invoices", pg.evaluate("![...document.querySelectorAll('#sr_rows tr')].some(r=>/sent/.test(r.innerText))"), "")
            # --- Excel export keeps real dates
            ids = [i["id"] for i in call("/api/search?q=Test") if i["kind"] == "invoice"]
            r = call("/api/records/excel", {"ids": ids})
            if r.get("path"):
                from openpyxl import load_workbook
                ws = load_workbook(r["path"]).active
                c = ws.cell(5, 1)
                check("Excel date is a real date in the chosen format", hasattr(c.value, "year") and c.number_format == "dd/mm/yyyy", (c.value, c.number_format))
                check("Excel has the company and the title on top, then a black header band", ws["A2"].value == "Invoices" and ws.cell(4, 1).value == "Date" and str(ws.cell(4, 1).fill.fgColor.rgb).endswith("000000") and ws.sheet_view.showGridLines is False, (ws["A1"].value, ws["A2"].value, ws.cell(4, 1).value))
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
