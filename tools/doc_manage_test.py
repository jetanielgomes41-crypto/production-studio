"""Documents inside a project: right-click menu, edit, change classification, move, take out, remove as duplicate, bulk remove, undo.
API checks and the real menus in a browser. Usage: python3 tools/doc_manage_test.py"""
import asyncio, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c: fails.append(n)


CHILD = r'''
import sys, threading, time
sys.path.insert(0, %(app)r)
import studio, arc_core
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0051", "3000", "EUR")
pid2 = studio.arc_new_project("Podcast", "Cafe Rosa", "", "EV-PROP-2026-0052", "1000", "EUR")
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
from reportlab.pdfgen import canvas
T = %(tmp)r
ids = []
def pdoc(name, **k):
    c = canvas.Canvas(T + "/" + name + ".pdf"); c.drawString(60, 800, name); c.save()
    d = {"family": "property", "doc_type": "prop_other", "property_id": pid, "doc_date": "2026-01-05"}; d.update(k)
    r = arc_core.file_document(T + "/" + name + ".pdf", d, force=True); ids.append(r["id"] if isinstance(r, dict) else r)
def idoc(name, **k):
    c = canvas.Canvas(T + "/" + name + ".pdf"); c.drawString(60, 800, name); c.save()
    d = {"family": "invoice", "doc_type": "invoice", "company_id": cid, "currency": "EUR", "kind": "expense", "property_id": pid}; d.update(k)
    r = arc_core.file_document(T + "/" + name + ".pdf", d, force=True); ids.append(r["id"] if isinstance(r, dict) else r)
pdoc("mystery1", note="mystery one"); pdoc("mystery2", note="mystery two"); pdoc("dupe", note="same twice"); pdoc("dupe2", note="same twice again")
for i in range(1, 5): pdoc("ui" + str(i), note="ui doc " + str(i))
idoc("cost9", party_name="Rent a Camera", number="R9", doc_date="2026-01-06", total="99.00")
pdoc("gone", note="to be deleted for good")
print("READY", pid, pid2, ",".join(str(i) for i in ids), flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def rq(b, p, body=None, method=None):
    r = urllib.request.Request(b + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
    try:
        return 200, json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}


DMODES = ('cost', 'income', 'payment', 'project', 'party')


async def ui(ab, pid, ids):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 800}, locale="en-GB")).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(ab + "/?embed=1&lang=en&view=board"); await pg.wait_for_timeout(1800)
        await pg.evaluate(f"projFiles({pid}, '', 'new')"); await pg.wait_for_timeout(1200)
        rows = await pg.query_selector_all("#modalBox tbody tr")
        check("the unclassified list shows the documents", len(rows) >= 4, len(rows))
        await rows[0].click(button="right"); await pg.wait_for_timeout(300)
        menu = (await pg.evaluate("document.getElementById('ctxm').innerText")).lower()
        for w in ("open", "edit, classify and read", "change classification", "move to another project", "remove as duplicate", "remove from archive", "folder"):
            check(f"the right-click menu on the unclassified list offers: {w}", w in menu, menu)
        # change classification through the menu
        await pg.evaluate("[...document.querySelectorAll('#ctxm button')].find(b => b.innerText.toLowerCase().includes('change classification')).click()"); await pg.wait_for_timeout(500)
        check("the classification window opens", await pg.query_selector("#dcT") is not None)
        await pg.select_option("#dcT", "contrato"); await pg.click("#dcOk"); await pg.wait_for_timeout(1500)
        left = await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length")
        check("a classified document leaves the unclassified list", left == len(rows) - 1, (left, len(rows)))
        # edit with the Edit button
        await pg.evaluate("document.querySelector('#modalBox tbody tr button[onclick^=pfEdit]').click()"); await pg.wait_for_timeout(500)
        check("the edit window has every field", all([await pg.query_selector(s) for s in ("#dfT", "#dfD", "#dfN", "#dfU", "#dfE", "#dfP", "#dfO")]))
        await pg.fill("#dfN", "Edited Party"); await pg.fill("#dfU", "N-77"); await pg.click("#dfOk"); await pg.wait_for_timeout(1500)
        # remove as duplicate via menu with undo-able bulk
        rows = await pg.query_selector_all("#modalBox tbody tr"); n0 = len(rows)
        await rows[-1].click(button="right"); await pg.wait_for_timeout(300)
        await pg.evaluate("[...document.querySelectorAll('#ctxm button')].find(b => b.innerText.toLowerCase().includes('duplicate')).click()"); await pg.wait_for_timeout(400)
        await pg.click("#mOk"); await pg.wait_for_timeout(1500)
        check("a document removed as duplicate leaves the list", await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length") == n0 - 1)
        # bulk
        await pg.evaluate("document.querySelectorAll('.pfck').forEach(c => { c.checked = true; c.dispatchEvent(new Event('change')); })")
        await pg.click("#pfRemSel"); await pg.wait_for_timeout(400); await pg.click("#mOk"); await pg.wait_for_timeout(1500)
        check("remove selected empties the list", "no documents" in (await pg.evaluate("document.getElementById('modalBox').innerText")).lower() or await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length") == 0)
        # project page menu
        await pg.evaluate("closeModal()"); row = None
        for stg in ("proposta", "confirmado", "preproducao", "rodagem", "posproducao", "entrega", "pagamento", "contracts", "expenses"):
            await pg.evaluate(f"openProc({pid}, '{stg}')"); await pg.wait_for_timeout(1200)
            row = await pg.query_selector("tr[oncontextmenu^='docCtx']")
            if row: break
        check("the project page has document rows", row is not None)
        if row:
            await row.click(button="right"); await pg.wait_for_timeout(300)
            menu = (await pg.evaluate("document.getElementById('ctxm').innerText")).lower()
            check("the project page menu has edit, classify, move and remove", all(w in menu for w in ("edit, classify and read", "change classification", "move to another project", "remove from archive")), menu)
        # archive panel: the full edit
        await pg.evaluate("show('archive')"); await pg.wait_for_timeout(1500)
        r1 = await pg.evaluate("docs.length")
        if r1:
            await pg.evaluate("pickDoc(docs[0].id)"); await pg.wait_for_timeout(1000)
            btn = await pg.query_selector("#docInfo button[onclick^='dmFull']")
            check("the archive panel has the full edit button", btn is not None)
            if btn:
                await btn.click(); await pg.wait_for_timeout(500)
                opts = await pg.evaluate("[...document.querySelectorAll('#dfM option')].map(o => o.value).join(',')")
                check("the full edit offers every kind of document", opts == "cost,income,payment,project,party", opts)
                for m in DMODES:
                    await pg.select_option("#dfM", m); await pg.wait_for_timeout(150)
                    vis = await pg.evaluate("[...document.querySelectorAll('#modalBox .grid2 > div')].filter(e => e.offsetParent !== null).length")
                    check(f"the {m} form shows fields", vis >= 3, vis)
            await pg.evaluate("closeModal()")
            await pg.click("#dvT"); await pg.wait_for_timeout(800)
            nt = await pg.evaluate("document.querySelectorAll('#docThumbs .pft img').length")
            check("the archive shows a thumbnail for every document", nt == r1, (nt, r1))
            await pg.click("#docThumbs .pft .pfi"); await pg.wait_for_timeout(500)
            check("clicking a thumbnail opens the document panel", await pg.evaluate("document.getElementById('docSide').style.display") == "flex")
            await pg.click("#dvL"); await pg.wait_for_timeout(500)
            await pg.evaluate("document.querySelector('#docRows tr.r').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: 300, clientY: 300}))"); await pg.wait_for_timeout(300)
            cm = (await pg.evaluate("(document.getElementById('ctxm') || {innerText: ''}).innerText")).lower()
            check("right-click on an archive row gives the edit menu", "edit, classify and read" in cm, cm[:120])
            await pg.keyboard.press("Escape")
            await pg.evaluate("docSel = new Set(docs.slice(0, 2).map(d => d.id)); renderDocSel()")
            bar = (await pg.evaluate("document.getElementById('docSelBar').innerText")).lower()
            check("selecting archive rows offers export, move and remove together", all(w in bar for w in ("move", "remove")) and "export" in bar, bar)
            await pg.evaluate("docSel = new Set(); renderDocSel()")
        else:
            check("the archive lists documents", False)
        # payment plan: both invoices stay linked when the screen saves
        await pg.evaluate(f"openProc({pid}, 'expenses')"); await pg.wait_for_timeout(1500)
        dids = await pg.evaluate("planRaw().map(l => l.doc_id)")
        check("every payment line that shows an invoice keeps it when the plan is saved", len(dids) == 2 and all(dids) and dids[0] != dids[1], dids)
        # removed documents window
        await pg.evaluate("closeModal(); show('archive')"); await pg.wait_for_timeout(1000)
        await pg.evaluate("document.getElementById('subRemoved').click()"); await pg.wait_for_timeout(1000)
        txt = (await pg.evaluate("document.getElementById('modalBox').innerText")).lower()
        check("the archive has a Removed documents window with Restore", "removed documents" in txt and "restore" in txt, txt[:200])
        await pg.evaluate("closeModal()")
        # the cost list of a project
        await pg.evaluate("closeModal()"); await pg.evaluate(f"openProc({pid}, 'expenses')"); await pg.wait_for_timeout(1500)
        btns = await pg.evaluate("[...document.querySelectorAll('#procPage button[onclick*=costDocEdit]')].length")
        if btns:
            check("a cost line that is a document has an Edit button", True)
            await pg.evaluate("document.querySelector('#procPage button[onclick*=costDocEdit]').click()"); await pg.wait_for_timeout(500)
            check("it opens the edit window with the amounts", await pg.query_selector("#dfA") is not None)
            await pg.evaluate("closeModal()")
            await pg.evaluate("document.querySelector('#procPage tr[oncontextmenu^=costCtx]').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: 300, clientY: 300}))"); await pg.wait_for_timeout(300)
            menu = (await pg.evaluate("document.getElementById('ctxm').innerText")).lower()
            check("the cost menu has edit, change what it is, mark paid and remove", all(w in menu for w in ("edit, classify and read", "paid", "remove from archive", "duplicate")), menu)
        else:
            check("the project has cost lines that are documents", False)
        # all documents of the project in one place
        await pg.evaluate("closeModal()"); await pg.evaluate(f"projFiles({pid}, '', 'all')"); await pg.wait_for_timeout(1500)
        n_th = await pg.evaluate("document.querySelectorAll('#modalBox .pft').length")
        check("the project shows every paper as a thumbnail with a picture", n_th >= 4 and await pg.evaluate("document.querySelectorAll('#modalBox .pft img').length") == n_th, n_th)
        check("the thumbnail view does not say nothing was found", "nothing found" not in (await pg.evaluate("document.getElementById('modalBox').innerText")).lower())
        await pg.click("#pfVl"); await pg.wait_for_timeout(500)
        n_all = await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length")
        check("the project has an All documents list with every paper, cost and income", n_all >= 4, n_all)
        await pg.select_option("#pfAty", "income"); await pg.wait_for_timeout(300)
        n_inc = await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length")
        check("it filters by kind", 0 < n_inc < n_all, (n_inc, n_all))
        await pg.evaluate("document.querySelector('#modalBox tbody tr').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: 300, clientY: 300}))"); await pg.wait_for_timeout(300)
        check("the right-click menu works on the All documents list", "edit, classify and read" in (await pg.evaluate("document.getElementById('ctxm').innerText")).lower())
        await pg.evaluate("document.querySelector('#ctxm button:nth-child(3)').click()"); await pg.wait_for_timeout(1200)
        check("the editor shows the file beside the fields", await pg.evaluate("!!document.querySelector('#dfPrev') && document.querySelector('#dfPrev').children.length > 0"))
        lab = (await pg.evaluate("document.getElementById('dfNl').innerText + '|' + document.getElementById('dfCl').innerText")).lower()
        check("an income invoice asks for the client and shows our company as the issuer", "client" in lab and "issued by" in lab, lab)
        await pg.select_option("#dfM", "cost"); await pg.wait_for_timeout(200)
        lab = (await pg.evaluate("document.getElementById('dfNl').innerText + '|' + document.getElementById('dfCl').innerText")).lower()
        check("a cost asks for the supplier and shows our company as billed", "supplier" in lab and "billed to" in lab, lab)
        await pg.click("#dfRead"); await pg.wait_for_timeout(2500)
        check("Read the file again answers without an error", "could not" not in (await pg.evaluate("document.getElementById('dfErr').innerText")).lower())
        await pg.evaluate("closeModal()")
        await pg.evaluate(f"openProc({pid}, 'pagamento')"); await pg.wait_for_timeout(1200)
        check("the stage page has an All documents button", await pg.evaluate("[...document.querySelectorAll('#procPage button')].some(b => b.innerText.toLowerCase().includes('all documents'))"))
        check("no script errors", not errs, errs[:2])
        await br.close()


def main():
    tmp = tempfile.mkdtemp(prefix="dm_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "tmp": tmp})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pid = None; t0 = time.time()
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            parts = l.split(); pid, pid2 = int(parts[1]), int(parts[2]); ids = [int(x) for x in parts[3].split(",")]; break
        if not l and srv.poll() is not None: break
    if not pid:
        print("FAIL  server did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port
    try:
        rq(base, "/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"})
        ab = "http://127.0.0.1:%d" % rq(base, "/api/arc")[1]["port"]
        A = lambda p, b=None, m=None: rq(ab, p, b, m)
        m1, m2, d1, d2 = ids[:4]; inv = ids[8]
        un = A("/api/properties/%d/files" % pid)[1]["unclassified"]
        check("four property documents and nothing else start unclassified", {x["id"] for x in un} >= {m1, m2, d1, d2}, [x["id"] for x in un])
        c, r = A("/api/docs/%d" % m1, {"doc_type": "contrato", "party_name": "Hotel Bellevue SA", "number": "C-1", "doc_date": "2026-02-01", "note": "signed"})
        check("a filed document can be reclassified and edited", c == 200, (c, r))
        un = A("/api/properties/%d/files" % pid)[1]["unclassified"]
        check("it leaves the unclassified list", m1 not in [x["id"] for x in un])
        c, r = A("/api/docs/%d" % m1, {"doc_type": "brief"})
        check("an already classified document can be classified again", c == 200, (c, r))
        c, r = A("/api/docs/%d" % m2, {"property_id": pid2})
        check("a document can move to another project", c == 200, (c, r))
        check("the other project now holds it", m2 in [x["id"] for x in A("/api/properties/%d" % pid2)[1]["docs"]])
        c, r = A("/api/docs/%d" % m2, {"property_id": 999999})
        check("a move to a project that does not exist is refused", c == 400, (c, r))
        c, r = A("/api/docs/%d" % inv, {"kind": "expense", "total": "120.00", "party_name": "Rent a Camera", "number": "R9b", "property_id": pid})
        check("a cost can be edited with its amount", c == 200, (c, r))
        c, r = A("/api/properties/%d/unlink" % pid, {"doc_id": inv})
        check("a cost can be taken out of the project", c == 200 and inv not in [x["id"] for x in A("/api/properties/%d" % pid)[1]["invoices"]], (c, r))
        c, r = A("/api/docs/bulk-remove", {"ids": [d1, d2], "reason": "duplicate"})
        check("two documents are removed at once", c == 200 and r["n"] == 2, (c, r))
        check("they are gone from the project", not {d1, d2} & {x["id"] for x in A("/api/properties/%d/files" % pid)[1]["unclassified"]})
        c, r = A("/api/docs/bulk-restore", {"ids": r["ids"]})
        check("Undo brings them back", c == 200 and r["n"] == 2 and {d1, d2} <= {x["id"] for x in A("/api/properties/%d/files" % pid)[1]["unclassified"]}, (c, r))
        # ---- change what a document is
        c, r = A("/api/docs/%d/convert" % m1, {"mode": "income", "fields": {"party_name": "Hotel Bellevue SA", "doc_date": "2026-02-02", "number": "FT 1/9", "total": "1500.00", "currency": "EUR", "property_id": pid}})
        nid = r.get("id")
        check("a project paper that was really an income invoice can be turned into one", c == 200 and nid and nid != m1, (c, r))
        P = A("/api/properties/%d" % pid)[1]
        mine = [x for x in P["invoices"] if x["id"] == nid]
        check("it is now an income invoice of the project with its amount", mine and mine[0]["kind"] == "income" and str(mine[0]["total"]).startswith("1500"), mine)
        check("the old record is gone", m1 not in [x["id"] for x in P["docs"]] and m1 not in [x["id"] for x in P["invoices"]])
        A("/api/properties/%d/plan" % pid, {"lines": [{"label": "L1", "pct": "100", "due_kind": "date", "due": "2027-01-01", "doc_id": inv}]})
        c, r = A("/api/docs/%d/convert" % inv, {"mode": "project", "fields": {"party_name": "Rent a Camera", "doc_date": "2026-03-01", "doc_type": "contrato", "property_id": pid}})
        n2 = r.get("id")
        check("a cost can become a project document", c == 200 and n2, (c, r))
        pl = A("/api/properties/%d" % pid)[1].get("plan") or []
        check("the payment plan line follows the document to its new record", pl and pl[0].get("doc_id") in (n2, None) and pl[0].get("doc_id") != inv, pl)
        c, r = A("/api/docs/%d/convert" % n2, {"mode": "party", "fields": {"party_name": "Rent a Camera", "doc_date": "2026-03-01", "doc_type": "contrato", "party_role": "supplier"}})
        check("a project document can become a supplier's document", c == 200 and r.get("id"), (c, r))
        c, r = A("/api/docs/%d/convert" % r.get("id", 0), {"mode": "cost", "fields": {"party_name": "Rent a Camera", "doc_date": "2026-03-01", "total": "10.00", "currency": "EUR"}})
        check("a supplier's document can become a cost invoice", c == 200 and r.get("id"), (c, r))
        A("/api/properties/%d/plan" % pid, {"lines": [{"label": "Deposit 50%", "pct": "50", "due_kind": "date", "due": "2027-02-01", "doc_id": nid}, {"label": "Balance 50%", "pct": "50", "due_kind": "date", "due": "2027-03-01"}]})
        pl = A("/api/properties/%d" % pid)[1]["plan"]
        check("an issued invoice linked to a 50/50 line shows on the line as invoiced", pl[0]["state"] == "invoiced" and pl[0]["invoice"]["id"] == nid and pl[1]["state"] in ("planned", "late"), [(x["state"], x.get("invoice")) for x in pl])
        A("/api/paid", {"kind": "doc", "id": nid, "paid": True})
        pl = A("/api/properties/%d" % pid)[1]["plan"]
        check("when that invoice is paid the line is paid", pl[0]["state"] == "paid", pl[0]["state"])
        c, r = A("/api/docs/%d/convert" % ids[6], {"mode": "income", "fields": {"party_name": "Hotel Bellevue SA", "doc_date": "2026-03-05", "number": "FT 1/10", "total": "1500.00", "currency": "EUR", "property_id": pid}})
        n3 = r.get("id")
        A("/api/properties/%d/plan" % pid, {"lines": [{"label": "Deposit 50%", "pct": "50", "due_kind": "date", "due": "2027-02-01", "doc_id": n3}, {"label": "Balance 50%", "pct": "50", "due_kind": "date", "due": "2027-03-01", "doc_id": nid}]})
        pl = A("/api/properties/%d" % pid)[1]["plan"]
        check("two issued invoices link one to each payment line", [x["invoice"] and x["invoice"]["id"] for x in pl] == [n3, nid], [x["invoice"] for x in pl])
        A("/api/properties/%d/plan" % pid, {"lines": [{"label": "Deposit 50%", "pct": "50", "due_kind": "date", "due": "2027-02-01"}, {"label": "Balance 50%", "pct": "50", "due_kind": "date", "due": "2027-03-01"}]})
        pl = A("/api/properties/%d" % pid)[1]["plan"]
        check("without a manual link the two invoices go to the two lines in date order", [x["invoice"] and x["invoice"]["id"] for x in pl] == [nid, n3], [x["invoice"] for x in pl])
        c, r = A("/api/docs/%d/read" % nid)
        check("the filed file can be read again", c == 200 and "found" in r, (c, r))
        c, r = A("/api/docs/%d/convert" % (nid or 0), {"mode": "nonsense", "fields": {}})
        check("an unknown kind is refused", c == 400)
        c, r = A("/api/docs/%d/convert" % ids[7], {"mode": "cost", "fields": {"party_name": "Rent a Lens", "doc_date": "2026-03-02", "total": "50.00", "currency": "EUR", "property_id": pid}})
        check("a cost for the project list is made", c == 200, (c, r))
        # ---- the removed list and the way back
        A("/api/docs/bulk-remove", {"ids": [ids[9]], "reason": "duplicate"})
        rv = A("/api/docs/removed")[1]["docs"]
        check("the removed list shows what was removed, with a reason", rv and any(x["reason"] for x in rv), rv[:2])
        mine = A("/api/docs/removed?property_id=%d" % pid)[1]["docs"]
        check("it can be limited to one project", mine and all(x["property_id"] == pid for x in mine), mine[:1])
        check("it can be searched", A("/api/docs/removed?q=zzzznothing")[1]["docs"] == [])
        did = rv[0]["id"]
        c, r = A("/api/docs/%d/restore" % did, {})
        check("a removed document is restored from the list", c == 200 and did not in [x["id"] for x in A("/api/docs/removed")[1]["docs"]], (c, r))
        # delete for good: only what was removed first
        c, r = A("/api/docs/%d/purge" % ids[9], {})
        check("a document that is still filed cannot be purged", c == 404, (c, r))
        A("/api/docs/bulk-remove", {"ids": [ids[9]], "reason": "wrong project"})
        c, r = A("/api/docs/%d/purge" % ids[9], {})
        check("a removed document is deleted for good", c == 200 and ids[9] not in [x["id"] for x in A("/api/docs/removed")[1]["docs"]] and A("/api/docs/%d" % ids[9])[0] == 404, (c, r))
        check("one document can be read back", A("/api/docs/%d" % ids[4])[1].get("id") == ids[4])
        c, r = A("/api/inbox/discarded")
        check("the discarded inbox files are listed", c == 200 and "files" in r, (c, r))
        c, r = A("/api/docs/purge-all", {"inbox": False})
        check("empty the removed list works", c == 200 and r.get("ok"), (c, r))
        # two invoices, two payment lines, no explicit link: the screen keeps both matches when it saves
        c, r = A("/api/docs/%d/convert" % ids[6], {"mode": "income", "fields": {"party_name": "Hotel Bellevue SA", "doc_date": "2026-04-01", "number": "FT 2/2", "total": "1500.00", "currency": "EUR", "property_id": pid}})
        A("/api/properties/%d/plan" % pid, {"lines": [{"label": "50%", "pct": "50", "due_kind": "date", "due": "2027-02-01"}, {"label": "50%", "pct": "50", "due_kind": "date", "due": "2027-03-01"}]})
        asyncio.run(ui(ab, pid, ids))
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
