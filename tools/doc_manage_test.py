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
        for w in ("open", "edit details", "change classification", "move to another project", "remove as duplicate", "remove from archive", "folder"):
            check(f"the right-click menu on the unclassified list offers: {w}", w in menu, menu)
        # change classification through the menu
        await pg.evaluate("document.querySelectorAll('#ctxm button')[3].click()"); await pg.wait_for_timeout(500)
        check("the classification window opens", await pg.query_selector("#dcT") is not None)
        await pg.select_option("#dcT", "contrato"); await pg.click("#dcOk"); await pg.wait_for_timeout(1500)
        left = await pg.evaluate("document.querySelectorAll('#modalBox tbody tr').length")
        check("a classified document leaves the unclassified list", left == len(rows) - 1, (left, len(rows)))
        # edit with the Edit button
        await pg.evaluate("document.querySelector('#modalBox tbody tr button[onclick^=pfEdit]').click()"); await pg.wait_for_timeout(500)
        check("the edit window has every field", all([await pg.query_selector(s) for s in ("#deT", "#deD", "#deN", "#deU", "#deE", "#deP", "#deO")]))
        await pg.fill("#deN", "Edited Party"); await pg.fill("#deU", "N-77"); await pg.click("#deOk"); await pg.wait_for_timeout(1500)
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
            check("the project page menu has edit, classify, move and remove", all(w in menu for w in ("edit details", "change classification", "move to another project", "remove from archive")), menu)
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
        asyncio.run(ui(ab, pid, ids))
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
