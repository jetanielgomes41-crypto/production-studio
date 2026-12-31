"""V4.7.12: the side menus (rail for Documents, Media and Settings; sections for Taxes and Billing; the More menus), every button clicked with the real mouse.
Usage: python3 -u tools/menu_test.py"""
import asyncio, json, os, shutil, socket, subprocess, sys, tempfile, urllib.request
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def main():
    tmp = tempfile.mkdtemp(prefix="mn_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    while True:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            break
        if not l and srv.poll() is not None:
            print("FAIL  child did not start"); sys.exit(1)
    base = "http://127.0.0.1:%d" % port
    try:
        urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps({"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "other_invoicing": True,
                                                                                         "iban": "PT50000201231234567890154", "tax_id": "509999999"}).encode(), {"Content-Type": "application/json"}))
        asyncio.run(ui(base))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 850})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(3000)

        async def click(sel):
            c = await pg.evaluate("(s=>{const e=document.querySelector(s);if(!e)return null;e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return r.width?[r.x+r.width/2,r.y+r.height/2]:null})(%s)" % json.dumps(sel))
            if not c:
                return False
            await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(500); return True

        async def top(name):
            ok = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#gnav button')].find(x=>x.textContent.trim().toLowerCase().startsWith(n));if(!b)return false;b.scrollIntoView();return true})(%s)" % json.dumps(name.lower()))
            c = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#gnav button')].find(x=>x.textContent.trim().toLowerCase().startsWith(n));const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%s)" % json.dumps(name.lower()))
            await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(1500)

        vis = lambda sel: pg.evaluate("(s=>{const e=document.querySelector(s);return !!e&&e.getBoundingClientRect().width>0&&getComputedStyle(e).visibility!=='hidden'})(%s)" % json.dumps(sel))
        side = lambda: pg.evaluate("document.body.classList.contains('sidemode')")

        # Projects keeps the top row
        await top("projects"); check("Projects keeps its sub tabs in the top row", not await side())

        # Documents: the rail
        await top("documents")
        check("Documents shows its types as a rail on the left", await side() and await vis("#sbar"))
        r = await pg.evaluate("(()=>{const b=document.querySelector('#sbar').getBoundingClientRect();const m=document.querySelector('main').getBoundingClientRect();return [b.x,b.width,m.x]})()")
        check("the rail sits left of the page and the page starts after it", r[0] <= 1 and r[1] > 150 and r[2] >= r[1] - 2, r)
        labels = await pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.trim())")
        check("the rail lists the nine document types", len(labels) == 9 and "Proposal" in labels and "Audio" in labels, labels)
        for lab in labels:
            ok = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#sbar button')].find(x=>x.textContent.trim()===n);const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%s)" % json.dumps(lab))
            await pg.mouse.click(ok[0], ok[1]); await pg.wait_for_timeout(700)
            h = await pg.evaluate("document.getElementById('doc_title_h').textContent.trim()")
            on = await pg.evaluate("[...document.querySelectorAll('#sbar button.on')].map(b=>b.textContent.trim())")
            check("rail click opens " + lab, on == [lab] and h != "" and await vis("#doc_gen"), (on, h))
        # More menu on a document
        await pg.evaluate("[...document.querySelectorAll('#sbar button')].find(x=>x.textContent.trim()==='Release').click()"); await pg.wait_for_timeout(800)
        check("Generate and Preview stay on the surface", await vis("#doc_gen") and await vis("#doc_prev"))
        check("Reset, folder and price list are in the More menu", not await vis("#doc_reset") and not await vis("#doc_folder") and not await vis("#doc_price"))
        check("More opens the rest", await click("#doc_more_b") and await vis("#doc_reset") and await vis("#doc_folder") and await vis("#doc_price"))
        check("a button in More works (Reset all fields)", await click("#doc_reset") and not errs, errs)
        await click("#doc_more_b"); check("More closes again", not await vis("#doc_reset"))

        # Media: rail and More
        await top("media")
        check("Media shows its views as a rail", await side() and len(await pg.evaluate("[...document.querySelectorAll('#sbar button')]")) == 5)
        for n in range(5):
            c = await pg.evaluate("(n=>{const b=document.querySelectorAll('#sbar button')[n];const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%d)" % n)
            await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(600)
            on = await pg.evaluate("[...document.querySelectorAll('#sbar button.on')].length")
            check("media rail button %d opens a view" % (n + 1), on == 1)
        await pg.evaluate("document.querySelectorAll('#sbar button')[0].click()"); await pg.wait_for_timeout(600)
        check("the library toolbar keeps Up, New folder, Rename, Delete", all([await vis(x) for x in ("#mm_up", "#mm_new", "#mm_ren", "#mm_del")]))
        check("Move, Copy, Send, file manager and Refresh are in More", not await vis("#mm_mv") and not await vis("#mm_ref"))
        check("More opens the rest", await click("#mm_more_b") and await vis("#mm_mv") and await vis("#mm_cp") and await vis("#mm_pj") and await vis("#mm_open") and await vis("#mm_ref"))
        await pg.mouse.click(700, 600); await pg.wait_for_timeout(300)
        check("a click elsewhere closes More", not await vis("#mm_mv"))

        # Settings: rail
        await top("settings")
        labs = await pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.trim())")
        check("Settings shows its eight views as a rail", await side() and len(labs) == 8, labs)
        for n in (0, 1, 2, 3, 4, 5, 6, 7):
            c = await pg.evaluate("(n=>{const b=document.querySelectorAll('#sbar button')[n];const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})(%d)" % n)
            await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(900)
            check("settings rail button %s opens" % labs[n], await pg.evaluate("document.querySelectorAll('#sbar button.on').length") == 1)
        await pg.evaluate("document.querySelectorAll('#sbar button')[0].click()"); await pg.wait_for_timeout(700)
        check("the Settings sections menu still works", await click('#setnav button:nth-child(3)') and await vis("#s_form"))

        # Taxes: sections
        await top("taxes"); check("Taxes has its own section menu and no rail", not await side() and await vis("#tx_nav"))
        want = [("Deadlines", ["#tx_year"], ["#vw_from", "#ab_month", "#mk_csv", "#vi_number"]), ("Reports and exports", ["#vw_from", "#ab_month"], ["#tx_year", "#mk_csv"]),
                ("Mileage log", ["#mk_csv"], ["#tx_year", "#vw_from"]), ("Check a VAT number", ["#vi_number"], ["#tx_year", "#mk_csv"])]
        for i, (lab, shown, hidden) in enumerate(want):
            await click("#tx_nav button:nth-child(%d)" % (i + 1))
            check("Taxes: " + lab, all([await vis(x) for x in shown]) and not any([await vis(x) for x in hidden]), (shown, hidden))

        # Billing: sections
        await top("billing"); check("Billing has its section menu and no rail", not await side() and await vis("#bl_nav"))
        want = [("Client", ["#n_name", "#generate", "#prev_btn"], ["#currency", "#original_no"]), ("Document and lines", ["#currency", "#items .amt", "#generate"], ["#n_name", "#original_no"]),
                ("Original invoice and rate", ["#original_no", "#generate"], ["#n_name", "#currency"]), ("Issued invoices", ["#hist_h"], ["#n_name", "#currency", "#original_no", "#generate"])]
        for i, (lab, shown, hidden) in enumerate(want):
            await click("#bl_nav button:nth-child(%d)" % (i + 1))
            check("Billing: " + lab, all([await vis(x) for x in shown]) and not any([await vis(x) for x in hidden]), (shown, hidden))
        await click("#bl_nav button:nth-child(1)")
        await click("#generate"); await pg.wait_for_timeout(800)
        gm = await pg.evaluate("[document.getElementById('gen_msg').className, document.getElementById('gen_msg').textContent]")
        check("Generate with an empty form shows a clear error", "err" in gm[0] and len(gm[1]) > 5, gm)
        # Archive, Documents: the document types are a left menu; Inbox has no double Refresh
        await pg.evaluate("goTo({tab:'arc',view:'archive'})"); await pg.wait_for_timeout(3500)
        fr = next((f for f in pg.frames if "embed=1" in f.url), None)
        check("the Archive app is open", fr is not None)
        if fr:
            n = await fr.evaluate("document.querySelectorAll('#fChips button').length")
            check("the document types are listed in the left menu", n >= 8 and await fr.evaluate("getComputedStyle(document.querySelector('#fChips')).flexDirection") == "column", n)
            check("the type menu sits on the left of the list", await fr.evaluate("document.querySelector('#fChips').getBoundingClientRect().right <= document.querySelector('#docTblWrap').getBoundingClientRect().left + 2"))
            await fr.evaluate("document.querySelectorAll('#fChips button')[1].click()"); await pg.wait_for_timeout(700)
            kind = await fr.evaluate("document.getElementById('fKind').value"); on = await fr.evaluate("[...document.querySelectorAll('#fChips button.on')].map(b=>b.dataset.k)")
            check("a click on a type filters the list", kind != "" and on == [kind], (kind, on))
            await fr.evaluate("document.querySelectorAll('#fChips button')[0].click()"); await pg.wait_for_timeout(700)
            check("the first entry shows all types again", await fr.evaluate("document.getElementById('fKind').value") == "")
            await pg.evaluate("goTo({tab:'arc',view:'queue'})"); await pg.wait_for_timeout(1500)
            check("the Inbox has only the Refresh of the top bar", not await fr.evaluate("(()=>{const e=document.getElementById('refreshBtn');return !!e&&e.getBoundingClientRect().width>0})()") and await fr.evaluate("(()=>{const e=document.getElementById('subRefresh');return !!e&&e.getBoundingClientRect().width>0})()"))
        check("no page errors", not errs, errs)
        await br.close()


main()
