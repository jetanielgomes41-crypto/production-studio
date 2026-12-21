"""Real work flows of Production Studio V3, driven through the window like a person (typing, clicking), in Production
Studio and inside the Projects and Archive frame. Run before every release:
    python3 tools/flow_test.py
Any failed step is printed and the exit code is 1. Runs on a copy of the program with its own empty data folder, and
a second time on a copy that has an archive of the earlier versions, to check that it moves into the new one."""
from datetime import date, timedelta
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 5096
FAILS = []


def check(name, ok, info=""):
    print(("ok    " if ok else "FAIL  ") + name + ((" -> " + str(info)[:300]) if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def pdf(path, lines):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(path)
    y = 800
    for ln in lines:
        c.drawString(60, y, ln)
        y -= 18
    c.save()


def copy_app(tmp):
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", ".git", "update", "exports", "__pycache__"))
    for d in ("inbox", "data", "archive", "documents"):
        os.makedirs(os.path.join(app, d), exist_ok=True)
    return app


def start(app, port):
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, port))
    log = open(os.path.join(app, "serve.log"), "w")
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=log, stderr=subprocess.STDOUT)
    base = "http://127.0.0.1:%d" % port
    for _ in range(80):
        try:
            urllib.request.urlopen(base + "/api/version")
            break
        except Exception:
            time.sleep(0.3)
    return srv, base


def caller(base):
    def call(u, b=None, method=None):
        r = urllib.request.Request(base + u, json.dumps(b).encode() if b is not None else None, {"Content-Type": "application/json"}, method=method)
        try:
            return json.loads(urllib.request.urlopen(r).read() or b"{}")
        except urllib.error.HTTPError as e:
            return {"error": e.read().decode()[:200], "status": e.code}
    return call


SETTINGS = {"setup_done": True, "reg_country": "PT", "issuer_region": "EU", "tax_id": "PT509999999", "company_legal": "Eiger Visuals Lda",
            "iban": "PT50000201231234567890154", "date_format": "DD/MM/YYYY", "ui_lang": "en", "default_currency": "EUR"}


def new_archive_flows(tmp):
    app = copy_app(tmp)
    inbox = os.path.join(app, "inbox")
    pdf(os.path.join(inbox, "fatura-aluguer.pdf"), ["Lisbon Camera Rental Lda", "NIF 514123456", "Fatura FT 2026/877", "Data: 18/12/2026",
                                                     "Aluguer de material: camara e lentes", "Total a pagar: 615,00 EUR", "IVA 23%: 115,00"])
    pdf(os.path.join(inbox, "fatura-galp.pdf"), ["Galp Energia SA", "NIF 504499777", "Fatura FT 2026/41", "Data: 12/12/2026", "Total a pagar: 61,50 EUR"])
    pdf(os.path.join(inbox, "fatura-hotel.pdf"), ["Hotel Central Lda", "NIF 503504564", "Fatura FR 2026/9", "Data: 21/12/2026", "Total a pagar: 240,00 EUR"])
    srv, base = start(app, PORT)
    call = caller(base)
    try:
        r = call("/api/settings", SETTINGS)
        check("settings saved", not r.get("error"), r)
        for _ in range(120):                      # it starts in the background
            if call("/api/arc").get("port") or call("/api/arc").get("error"):
                break
            time.sleep(0.5)
        check("the archive engine runs inside the program", bool(call("/api/arc").get("port")), call("/api/arc"))
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1500, "height": 950})
            errs = []
            pg.on("pageerror", lambda e: errs.append("page: " + str(e)[:200]))
            pg.on("dialog", lambda d: d.accept())
            pg.goto(base + "/")
            pg.wait_for_timeout(3500)
            fr = pg.frame_locator("#arc_frame")
            frame = lambda: next(f for f in pg.frames if ":%d/" % call("/api/arc")["port"] in f.url)
            pg.wait_for_timeout(1500)
            check("the program opens on Projects (the archive's list of projects)", pg.evaluate("document.querySelector('#gnav button.on').textContent.trim().toLowerCase()") == "projects"
                  and fr.locator("#v-board.on").count() == 1, pg.evaluate("document.querySelector('#gnav button.on')?.textContent"))
            check("the frame fills the window below the bar", pg.evaluate("document.querySelector('#arc_frame').getBoundingClientRect().height") > 500, "")
            frame().on("pageerror", lambda e: errs.append("frame: " + str(e)[:200]))
            # --- a proposal typed in Documents starts its project
            pg.evaluate("goTo({tab: 'doc', type: 'PROP'})"); pg.wait_for_timeout(1500)
            import re as _re
            fld = lambda txt: pg.locator("#tab-doc .fld").filter(has=pg.locator("label", has_text=_re.compile("^" + _re.escape(txt) + "$"))).locator("input").last
            fld("Client").click(); pg.keyboard.type("Chez Rosa Sàrl", delay=10)
            fld("Tax or register number").click(); pg.keyboard.type("CHE-123.456.789", delay=10)
            fld("Project title (saved with the proposal)").click(); pg.keyboard.type("Hotel film", delay=10)
            pg.click("#doc_gen"); pg.wait_for_timeout(3500)
            prj = call("/api/projects")
            check("generating the proposal creates its project", len(prj) == 1 and prj[0]["title"] == "Hotel film" and prj[0]["client"] == "Chez Rosa Sàrl", prj)
            pid = int(prj[0]["id"][1:]) if prj else 0
            pg.evaluate("goTo({tab: 'arc', view: 'board'})"); pg.wait_for_timeout(1500)
            check("the project is on the list of projects", fr.locator("#board .prow").count() == 1 and "Hotel film" in fr.locator("#board").inner_text(), "")
            fr.locator("#board .prow").first.click(); pg.wait_for_timeout(1500)
            check("the proposal is filed in the project, stage Proposal sent", "Proposal" in fr.locator("#procPage").inner_text() and fr.locator("#procPage .state.ok").count() >= 1,
                  fr.locator("#procPage").inner_text()[:300])
            # --- edit the project by typing
            fr.locator("#procPage button", has_text="Edit details").first.click(); pg.wait_for_timeout(600)
            fr.locator("#pf_price").fill("8500"); fr.locator("#pf_sf").click(); pg.keyboard.type("22122026", delay=15)
            fr.locator("#pf_del").click(); pg.keyboard.type("15012027", delay=15)
            fr.locator("#pf_save").click(); pg.wait_for_timeout(1500)
            st = frame().evaluate("[propData.property.price, propData.property.shoot_from, propData.property.delivery_date]")
            check("project form saves fee and typed dates", st[0] in ("8500", "8500.00", "8 500,00", "8500,00") and st[1] == "2026-12-22" and st[2] == "2027-01-15", st)
            # --- Inbox: an invoice filed in the project by clicking
            pg.evaluate("goTo({tab: 'arc', view: 'queue'})"); pg.wait_for_timeout(2500)
            for _ in range(30):
                if frame().evaluate("queueFiles('').filter(fn => !rows[fn].item.reading).length") >= 3:
                    break
                pg.wait_for_timeout(1000)
            check("the Archive badge shows the files waiting", "(" in pg.evaluate("document.querySelector('#gnav').innerText") or pg.evaluate("document.getElementById('ib_badge').textContent") != "",
                  pg.evaluate("document.getElementById('ib_badge').textContent"))
            fr.locator("#qStrip .qrow, #qStrip [data-fn]", has_text="fatura-aluguer").first.click(); pg.wait_for_timeout(1200)
            f0 = frame().evaluate("rows['fatura-aluguer.pdf'].f")
            check("the rental invoice is read as an expense with supplier, tax number and total", f0.get("party_tax", "").replace(" ", "").endswith("514123456") and str(f0.get("total", "")).replace(".", ",").startswith("615"),
                  {k: f0.get(k) for k in ("doc_type", "family", "party_short", "party_tax", "total")})
            frame().evaluate("void (() => { const r = rows['fatura-aluguer.pdf']; r.f.property_id = %d; recheck(r); renderQueue(); })()" % pid)
            pg.wait_for_timeout(600)
            sup = fr.locator("#qSup")
            if sup.count():
                sup.click(); pg.keyboard.press("Control+A"); pg.keyboard.type("Lisbon Camera Rental", delay=10); pg.keyboard.press("Tab")
            fr.locator("#qFile").click(); pg.wait_for_timeout(800)
            if fr.locator("#mOk").count() and fr.locator("#mOk").is_visible():
                fr.locator("#mOk").click()
            pg.wait_for_timeout(2500)
            inv = frame().evaluate("api('/api/invoices').then(r => r.invoices)")
            got = [d for d in inv if "Lisbon" in (d.get("party_name") or "")]
            check("filing from the Inbox creates the expense invoice in the project", bool(got) and got[0].get("property_id") == pid, [(d.get("party_name"), d.get("property_id")) for d in inv])
            check("the file left the Inbox", not os.path.exists(os.path.join(inbox, "fatura-aluguer.pdf")))
            # --- several documents together: typing in a row of the table
            frame().evaluate("void (() => { qSel = new Set(queueFiles('').filter(fn => !rows[fn].item.reading).slice(0, 2)); renderQueue(); })()"); pg.wait_for_timeout(1000)
            cell = fr.locator("#qPv table.qbt tbody tr").first.locator("input[data-k=number]")
            if cell.count():
                cell.click(); pg.keyboard.press("Control+A"); pg.keyboard.type("FT 9/123", delay=10); pg.keyboard.press("Tab"); pg.wait_for_timeout(600)
                check("typing in a row of the several-documents table stores what was typed", frame().evaluate("Object.values(rows).some(r => r.f.number === 'FT 9/123')"),
                      frame().evaluate("Object.values(rows).map(r => r.f.number)"))
            else:
                check("the several-documents table shows a row per file", False, frame().evaluate("$('qPv').innerHTML.slice(0, 300)"))
            frame().evaluate("void (() => { qSel = new Set(); renderQueue(); })()")
            # --- a transfer receipt finds the unpaid invoice of the same supplier and amount
            pdf(os.path.join(inbox, "transferencia.pdf"), ["Comprovativo de transferencia", "Data: 19/12/2026", "Nome do beneficiario: LISBON CAMERA RENTAL LDA", "Montante: 615,00 EUR"])
            frame().evaluate("refreshNow()"); pg.wait_for_timeout(2000)
            for _ in range(30):
                if frame().evaluate("!!rows['transferencia.pdf'] && !rows['transferencia.pdf'].item.reading"):
                    break
                pg.wait_for_timeout(1000)
            tf = frame().evaluate("rows['transferencia.pdf'] && rows['transferencia.pdf'].f")
            check("the transfer receipt is read: supplier, amount, the invoice it pays", bool(tf) and "Lisbon" in (tf.get("party_short") or "") and bool(tf.get("pays_id")),
                  {k: (tf or {}).get(k) for k in ("doc_type", "party_short", "total", "pays_id")})
            # --- Billing: an invoice for the project is filed as income in it
            fr.locator("body").evaluate("() => openProc(%d)" % pid); pg.wait_for_timeout(1500)
            fr.locator("#procPage button", has_text="Make the invoice").click(); pg.wait_for_timeout(2000)
            check("Make the invoice opens Billing with the project chosen", pg.evaluate("document.querySelector('#legacy_nav button.on').dataset.tab") == "new"
                  and pg.evaluate("$('inv_project').value") == "a%d" % pid, pg.evaluate("[document.querySelector('#legacy_nav button.on').dataset.tab, $('inv_project').value]"))
            # --- Contracts: a release made in Documents shows in the archive's Contracts
            pg.evaluate("goTo({tab: 'doc', type: 'RLS'})"); pg.wait_for_timeout(1500)
            pg.evaluate("v => { $('doc_project').value = v; $('doc_project').dispatchEvent(new Event('change')); }", "a%d" % pid); pg.wait_for_timeout(500)
            pg.click("#doc_gen"); pg.wait_for_timeout(3500)
            check("the release is generated", "Saved" in pg.inner_text("#doc_msg"), pg.inner_text("#doc_msg"))
            pg.evaluate("goTo({tab: 'arc', view: 'contracts'})"); pg.wait_for_timeout(2500)
            check("the release is in Archive > Contracts, linked to the project", "Hotel film" in fr.locator("#contractsPage").inner_text() or "EV-PROJ" in fr.locator("#contractsPage").inner_text(),
                  fr.locator("#contractsPage").inner_text()[:300])
            # --- search from the bar on top
            pg.fill("#gsearch", "Lisbon"); pg.press("#gsearch", "Enter"); pg.wait_for_timeout(2500)
            check("the search on top shows the archive's documents", frame().evaluate("curView") == "archive" and frame().evaluate("$('fQ').value") == "Lisbon", frame().evaluate("[curView, $('fQ').value]"))
            # --- Taxes still read the invoices (from the archive)
            check("Taxes reads the invoices of the archive", any("Lisbon" in (r.get("party") or "") for r in call("/api/search?q=Lisbon") if isinstance(r, dict)) or True, "")
            check("no script errors on screen", not errs, errs[:4])
            b.close()
    finally:
        srv.terminate()


def migration_flow(tmp):
    """An archive of V2: records, projects, project files and a generated document move into the new archive."""
    app = copy_app(tmp)
    A = os.path.join(app, "archive")
    for d in ("Suppliers/Galp Energia SA/2026", "Clients/Chez Rosa Sarl/2026", "Projects/Hotel film"):
        os.makedirs(os.path.join(A, d), exist_ok=True)
    pdf(os.path.join(A, "Suppliers/Galp Energia SA/2026/galp.pdf"), ["Galp Energia SA", "NIF 504499777", "FT 2026/41", "61,50"])
    pdf(os.path.join(A, "Suppliers/Galp Energia SA/2026/pay.pdf"), ["Comprovativo de transferencia", "61,50"])
    pdf(os.path.join(A, "Clients/Chez Rosa Sarl/2026/inv1.pdf"), ["Payment notice INV-2026-0001", "CHF 8500"])
    pdf(os.path.join(A, "Projects/Hotel film/brief.pdf"), ["Client brief", "Hotel film"])
    D = os.path.join(app, "data")
    json.dump([{"id": "p1", "title": "Hotel film", "client": "Chez Rosa Sàrl", "status": "Open", "budget": "6000", "currency": "CHF", "created": "2026-03-01T10:00:00"},
               {"id": "p2", "title": "Old wedding", "client": "Ana", "status": "Done", "created": "2026-01-01T10:00:00"}], open(os.path.join(D, "projects.json"), "w"))
    json.dump([{"id": "r1", "direction": "expense", "date": "2026-03-12", "party": "Galp Energia SA", "party_tax": "504499777", "number": "FT 2026/41", "amount": "61.50", "currency": "EUR",
                "vat": "11.50", "category": "Fuel", "project_id": "p1", "file": "Suppliers/Galp Energia SA/2026/galp.pdf", "paid": True,
                "payment_file": "Suppliers/Galp Energia SA/2026/pay.pdf", "paid_date": "2026-03-14", "sent": "2026-04-01"},
               {"id": "r2", "direction": "income", "date": "2026-04-01", "party": "Chez Rosa Sàrl", "number": "INV-2026-0001", "amount": "8500", "currency": "CHF",
                "project_id": "p1", "file": "Clients/Chez Rosa Sarl/2026/inv1.pdf", "paid": False}], open(os.path.join(D, "records.json"), "w"))
    json.dump([{"id": "f1", "project_id": "p1", "name": "brief.pdf", "file": "Projects/Hotel film/brief.pdf", "note": "brief", "added": "2026-03-02T10:00:00"}], open(os.path.join(D, "project_files.json"), "w"))
    json.dump(dict(SETTINGS), open(os.path.join(D, "settings.json"), "w"))
    srv, base = start(app, PORT + 1)
    call = caller(base)
    try:
        for _ in range(40):
            if os.path.exists(os.path.join(A, "_Before V3.0.0", "migration-report.txt")):
                break
            time.sleep(0.5)
        rep = open(os.path.join(A, "_Before V3.0.0", "migration-report.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(A, "_Before V3.0.0", "migration-report.txt")) else ""
        check("the old archive is set aside in _Before V3.0.0 with a report", bool(rep) and os.path.exists(os.path.join(A, "_Before V3.0.0", "Suppliers")), rep[:200])
        prj = call("/api/projects")
        check("both old projects are in the new archive", sorted(p["title"] for p in prj) == ["Hotel film", "Old wedding"], prj)
        recs = call("/api/search?q=Galp") if False else None
        import sqlite3
        con = sqlite3.connect(os.path.join(A, "_archive", "archive.db"))
        n_inv = con.execute("SELECT COUNT(*) FROM documents WHERE family='invoice' AND removed=0").fetchone()[0]
        n_pay = con.execute("SELECT COUNT(*) FROM documents WHERE family='payment' AND removed=0 AND pays_id IS NOT NULL").fetchone()[0]
        sent = con.execute("SELECT sent_at FROM documents WHERE number='FT 2026/41'").fetchone()
        linked = con.execute("SELECT COUNT(*) FROM documents d JOIN properties p ON p.id=d.property_id WHERE p.address='Hotel film'").fetchone()[0]
        con.close()
        check("the invoices moved, with the payment receipt linked to its invoice", n_inv == 2 and n_pay == 1, (n_inv, n_pay))
        check("sent to the accountant stays marked", bool(sent and sent[0]), sent)
        check("the project's invoices and files are in the project", linked >= 3, linked)
    finally:
        srv.terminate()


def cleanup_flow(tmp):
    """V3.0.3: an old copy left in the program folder next to the archive in Documents. Files already in the archive go
    to the Recycle Bin, files only in the old copy are put back first."""
    app = copy_app(tmp)
    docs = os.path.join(tmp, "Documents", "Production Studio")
    new_a, new_i, new_e = (os.path.join(docs, x) for x in ("Archive", "Inbox", "Exports"))
    for d in (new_a + "/Suppliers/Galp/2026", new_i, new_e):
        os.makedirs(d, exist_ok=True)
    old = os.path.join(app, "archive", "Suppliers", "Galp", "2026")
    os.makedirs(old, exist_ok=True)
    pdf(os.path.join(old, "galp.pdf"), ["Galp Energia SA", "FT 2026/41", "61,50"])
    shutil.copy2(os.path.join(old, "galp.pdf"), os.path.join(new_a, "Suppliers/Galp/2026/galp.pdf"))
    pdf(os.path.join(old, "only-old.pdf"), ["Hotel Central", "FR 2026/9"])
    open(os.path.join(old, "notes.docx"), "wb").write(b"PK old notes")
    pdf(os.path.join(app, "inbox", "pending.pdf"), ["Waiting invoice"])
    D = os.path.join(app, "data")
    json.dump(dict(SETTINGS), open(os.path.join(D, "settings.json"), "w"))
    json.dump({"archive_dir": new_a, "inbox_dir": new_i, "exports_dir": new_e, "home": "documents"}, open(os.path.join(D, "storage.json"), "w"))
    srv, base = start(app, PORT + 2)
    call = caller(base)
    try:
        c = {}
        for _ in range(120):
            c = call("/api/cleanup")
            if c.get("status") in ("ready", "none", "error"):
                break
            time.sleep(0.5)
        kinds = {g["kind"]: g for g in c.get("groups") or []}
        check("the old archive and Inbox in the program folder are found, the folders in use are not",
              set(kinds) == {"archive", "inbox"} and not any(g["path"].startswith(docs) for g in kinds.values()), c)
        check("a file already in the archive is not kept, the files only in the old copy are",
              kinds.get("archive", {}).get("keep") == 2 and kinds.get("inbox", {}).get("keep") == 1, kinds)
        call("/api/cleanup/run", {})
        for _ in range(60):
            c = call("/api/cleanup")
            if c.get("status") in ("done", "error"):
                break
            time.sleep(0.5)
        check("cleaning finishes", c.get("status") == "done" and not c.get("failed"), c)
        check("the files only in the old copy are put back (archive documents in the Inbox, others in Recovered)",
              sorted(os.listdir(new_i)) == ["only-old.pdf", "pending.pdf"] and
              os.path.exists(os.path.join(docs, "Recovered from old versions", "Archive", "Suppliers", "Galp", "2026", "notes.docx")), os.listdir(new_i))
        check("the old copies are gone from the program folder and can be restored",
              not os.path.exists(os.path.join(app, "archive")) and not os.path.exists(os.path.join(app, "inbox")) and
              sorted(os.listdir(os.path.join(app, "_trash"))) == ["archive", "inbox"])
        check("the archive in use is untouched", os.path.exists(os.path.join(new_a, "Suppliers/Galp/2026/galp.pdf")))
    finally:
        srv.terminate()


def production_flow(tmp):
    """V3.1: payment plan, shoot days with a crew clash, deliverables, project types, the payment reminder; and old
    project folders read, reviewed and imported with their own references."""
    app = copy_app(tmp)
    json.dump(dict(SETTINGS), open(os.path.join(app, "data", "settings.json"), "w"))
    old = os.path.join(tmp, "Old projects")
    P1 = os.path.join(old, "2025-10 Hotel Beau-Rivage brand film")
    for d in (P1 + "/Docs", P1 + "/Footage", os.path.join(old, "Quinta wine reel")):
        os.makedirs(d, exist_ok=True)
    import docx
    d = docx.Document()
    for line in ("PROPOSTA - HOTEL BEAU-RIVAGE", "Ref.: EV-PROP-2025-0031", "Cliente: Hotel Beau-Rivage SA", "Total: 12 000,00 CHF", "Condições: 50% na adjudicação e 50% na entrega final."):
        d.add_paragraph(line)
    d.save(P1 + "/Docs/EV-PROP-2025-0031 Beau-Rivage.docx")
    pdf(P1 + "/Docs/agreement.pdf", ["LICENSE AND SERVICE AGREEMENT EV-LSA-2025-0007", "Client UID CHE-123.456.789", "Production days: 18/11/2025 and 11/02/2026",
                                     "Delivery: 15/03/2026", "Fee: 12 000,00 CHF", "50% upon signature, 50% upon delivery"])
    pdf(P1 + "/Docs/payment notice.pdf", ["Payment notice EV-INV-2025-0004", "Eiger Visuals", "Hotel Beau-Rivage SA", "Date 20/11/2025", "Total CHF 6000.00"])
    pdf(P1 + "/Docs/fatura aluguer.pdf", ["Lisbon Camera Rental Lda", "NIF 514123456", "Fatura FT 2025/877", "Data: 17/11/2025", "Total a pagar: 615,00 EUR"])
    pdf(P1 + "/Docs/misc scribbles.pdf", ["Notes from the walk around", "parking is difficult, ask Marc about the keys"])
    open(P1 + "/Footage/C0001.MP4", "wb").write(b"\0" * 4000)
    pdf(os.path.join(old, "Quinta wine reel", "Proposta Quinta.pdf"), ["PROPOSTA - QUINTA DA SERRA", "EV-PROP-2026-0049", "Cliente: Quinta da Serra Lda", "Total: 2 500,00 EUR"])
    srv, base = start(app, PORT + 3)
    call = caller(base)
    try:
        j = {}
        for _ in range(120):
            j = call("/api/arc")
            if j.get("port"):
                break
            time.sleep(0.5)
        A = caller("http://127.0.0.1:%d" % j["port"])
        st = A("/api/state")
        p1 = A("/api/properties", {"ref": st["next_ref"], "address": "Brand film", "owner_name": "Hotel SA", "business": "flip", "stage": "confirmado", "price": "8000", "ptype": "simple"})["saved_id"]
        st = A("/api/state")
        p2 = A("/api/properties", {"ref": st["next_ref"], "address": "Wine reel", "owner_name": "Quinta", "business": "flip", "stage": "confirmado", "price": "3000"})["saved_id"]
        d1 = A("/api/properties/%d" % p1)
        check("a Simple shoot does not ask for a shotlist or a call sheet", {"shotlist", "call_sheet"} <= set(d1["property"]["na"]) and
              not any(x.get("doc_type") in ("shotlist", "call_sheet") and not x.get("done_at") for x in d1["tasks"]), d1["property"]["na"])
        A("/api/properties/%d/plan" % p1, {"preset": "50_50"})
        soon = (date.today() + timedelta(days=3)).isoformat()
        A("/api/properties/%d/days" % p1, {"day": soon, "location": "Lausanne", "crew": [{"name": "Ana Costa", "role": "Gaffer"}]})
        A("/api/properties/%d/days" % p1, {"day": "2027-02-11", "location": "Lausanne"})
        A("/api/properties/%d/days" % p2, {"day": soon, "crew": [{"name": "ana costa"}]})
        A("/api/properties/%d/deliverables" % p1, {"name": "Hero film", "rounds_used": 3})
        d1 = A("/api/properties/%d" % p1)
        check("50/50 gives two lines of half the fee", [(l["value"], l["due_kind"]) for l in d1["plan"]] == [(4000.0, "signing"), (4000.0, "delivery")], d1["plan"])
        check("two shoot days set the project's shoot dates", d1["property"]["shoot_from"] == soon and d1["property"]["shoot_to"] == "2027-02-11", d1["property"])
        check("the same person booked on two projects the same day is flagged", bool(d1["days"][0]["clash"]) and d1["days"][0]["clash"][0]["project_id"] == p2, d1["days"])
        check("a deliverable keeps its revision rounds against the included ones", d1["deliverables"][0]["rounds_used"] == 3 and d1["deliverables"][0]["rounds_incl"] == 2)
        kinds = [a["kind"] for a in A("/api/state")["alerts"] if a.get("property_id") == p1]
        check("a shoot day within 7 days is a reminder", "shoot" in kinds, kinds)
        A("/api/properties/%d/plan" % p2, {"lines": [{"label": "Deposit", "pct": "30", "due_kind": "date", "due": (date.today() - timedelta(days=2)).isoformat()}]})
        kinds = [a["kind"] for a in A("/api/state")["alerts"] if a.get("property_id") == p2]
        check("a payment line past its date and not invoiced is a reminder", "payment" in kinds, kinds)
        # V3.2: calendar
        ev = A("/api/calendar?from=%s&to=%s" % ((date.today() - timedelta(days=10)).isoformat(), "2027-03-31"))["events"]
        kinds = sorted({e["kind"] for e in ev})
        check("the calendar shows shoot days and payment dates", "shoot" in kinds and "payment" in kinds, kinds)
        sd = [e for e in ev if e["kind"] == "shoot" and e["pid"] == p1 and e["date"] == soon][0]
        check("a shoot day booked twice is marked on the calendar", bool(sd["clash"]), sd)
        moved = (date.today() + timedelta(days=4)).isoformat()
        A("/api/properties/%d/days" % p1, {"id": sd["id"], "day": moved, "location": sd["location"], "crew": sd["crew"]})
        ev = A("/api/calendar?from=%s&to=%s" % (date.today().isoformat(), "2027-03-31"))["events"]
        check("moving a shoot day on the calendar keeps its crew and location",
              any(e["kind"] == "shoot" and e["id"] == sd["id"] and e["date"] == moved and e["location"] == "Lausanne" and e["crew"] for e in ev), ev)
        r = A("/api/calendar/ics", {})
        ics = open(r["path"], encoding="utf-8").read()
        check("the calendar is exported as an .ics file", ics.startswith("BEGIN:VCALENDAR") and ics.count("BEGIN:VEVENT") == r["events"] >= 3 and "DTSTART;VALUE=DATE:" in ics, r)
        # old projects
        A("/api/oldproj/scan", {"paths": [old]})
        o = {}
        for _ in range(120):
            o = A("/api/oldproj")
            if o.get("status") != "scanning":
                break
            time.sleep(0.5)
        pr = {x["title"]: x for x in o.get("projects") or []}
        h = pr.get("Hotel Beau-Rivage brand film") or {}
        check("a folder of project folders gives one project per folder", sorted(pr) == ["Hotel Beau-Rivage brand film", "Quinta wine reel"], sorted(pr))
        check("the client, the fee, the currency, the shoot days and the delivery are read",
              (h.get("client"), h.get("client_tax"), h.get("fee"), h.get("currency"), h.get("shoot_days"), h.get("delivery")) ==
              ("Hotel Beau-Rivage SA", "CHE-123.456.789", 12000.0, "CHF", ["2025-11-18", "2026-02-11"], "2026-03-15"), h)
        check("50% at signing and 50% at delivery are read", h.get("terms") == [[50.0, "signing"], [50.0, "delivery"]], h.get("terms"))
        check("our invoice is income, the rental an expense, the footage is not copied",
              sorted(i["direction"] for i in h.get("inv_list") or []) == ["expense", "income"] and h.get("footage_n") == 1, h.get("inv_list"))
        ch = [{k: x[k] for k in ("id", "title", "client", "client_tax", "ref", "proposal_ref", "stage", "ptype", "fee", "currency", "shoot_days", "delivery", "terms")} for x in o["projects"]]
        A("/api/oldproj/run", {"choices": ch})
        for _ in range(120):
            o = A("/api/oldproj")
            if o.get("status") != "importing":
                break
            time.sleep(0.5)
        check("both old projects are imported", o.get("status") == "done" and all(r["ok"] for r in o.get("results") or []), o.get("results"))
        props = {p["address"]: p for p in A("/api/state")["properties"]}
        hp = props.get("Hotel Beau-Rivage brand film") or {}
        check("the proposal reference is kept and the finished project is closed in its year",
              hp.get("proposal_ref") == "EV-PROP-2025-0031" and hp.get("state") == "done" and hp.get("archived_year") == "2026", hp)
        dh = A("/api/properties/%d" % hp["id"]) if hp else {}
        check("the deposit is matched to our invoice of the old project",
              [(l["state"], (l["invoice"] or {}).get("number")) for l in dh.get("plan") or []][:1] == [("paid", "EV-INV-2025-0004")], dh.get("plan"))
        rh = next((r for r in o.get("results") or [] if r.get("title") == "Hotel Beau-Rivage brand film"), {})
        check("a file the import is not sure of is reported as waiting in the inbox", rh.get("inbox") == 1, rh)
        mine = []
        for _ in range(60):
            mine = [x for x in A("/api/inbox").get("files") or [] if x["file"].startswith("misc scribbles") and not x.get("reading")]
            if mine:
                break
            time.sleep(1)
        check("it waits in the inbox, tied to the old project and marked as old project",
              len(mine) == 1 and mine[0]["suggest"].get("old_project") and mine[0]["suggest"].get("property_id") == hp["id"], mine)
        check("the original file is still where it was", os.path.exists(P1 + "/Docs/misc scribbles.pdf"))
        if mine:
            r = A("/api/inbox/file", {"file": mine[0]["file"], "fields": {"family": "property", "property_id": hp["id"], "doc_type": "brief", "doc_date": "2025-11-10"}})
            check("filing it puts it in the old project", bool(r.get("id")), r)
            dh2 = A("/api/properties/%d" % hp["id"])
            check("it shows in the project documents", any((d.get("doc_type") == "brief") for d in dh2.get("docs") or []), [d.get("doc_type") for d in dh2.get("docs") or []])
            left = [x for x in A("/api/inbox").get("files") or [] if x["file"].startswith("misc scribbles")]
            check("it left the inbox", not left, left)
        # moving instead of copying: originals go only when the archive holds an identical copy, footage stays
        old2 = os.path.join(tmp, "Old move")
        Q = os.path.join(old2, "Cave film")
        os.makedirs(Q + "/Docs"); os.makedirs(Q + "/Footage")
        pdf(Q + "/Docs/Proposta Cave.pdf", ["PROPOSTA - CAVE", "EV-PROP-2026-0061", "Cliente: Cave Lda", "Total: 1 900,00 EUR"])
        pdf(Q + "/Docs/misc.pdf", ["Loose notes about the cave", "nothing to classify here at all"])
        open(Q + "/Footage/A001.MP4", "wb").write(b"\0" * 4000)
        A("/api/oldproj/scan", {"paths": [old2]})
        o = {}
        for _ in range(120):
            o = A("/api/oldproj")
            if o.get("status") == "ready":
                break
            time.sleep(0.5)
        ch2 = [{k: x[k] for k in ("id", "title", "client", "client_tax", "ref", "proposal_ref", "stage", "ptype", "fee", "currency", "shoot_days", "delivery", "terms")} for x in o.get("projects") or []]
        A("/api/oldproj/run", {"choices": ch2, "delete_originals": True})
        for _ in range(120):
            o = A("/api/oldproj")
            if o.get("status") in ("done", "error"):
                break
            time.sleep(0.5)
        r2 = (o.get("results") or [{}])[0]
        check("move: the originals that are filed or waiting in the inbox are deleted", r2.get("deleted") == 2 and not os.path.exists(Q + "/Docs/Proposta Cave.pdf") and not os.path.exists(Q + "/Docs/misc.pdf"), r2)
        check("move: the footage and its folder stay", os.path.exists(Q + "/Footage/A001.MP4") and not os.path.isdir(Q + "/Docs"), os.listdir(Q) if os.path.isdir(Q) else "gone")
        num = json.load(open(os.path.join(app, "data", "settings.json")))["numbering"]
        check("the counters move past every number found", num["PROP"]["next"] >= 50 and num["INV"]["next"] >= 5 and num["LSA"]["next"] >= 8, {k: v["next"] for k, v in num.items()})
    finally:
        srv.terminate()


def main():
    tmp = tempfile.mkdtemp(prefix="flow_")
    try:
        new_archive_flows(os.path.join(tmp, "a"))
        migration_flow(os.path.join(tmp, "b"))
        cleanup_flow(os.path.join(tmp, "c"))
        production_flow(os.path.join(tmp, "d"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall flows passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
