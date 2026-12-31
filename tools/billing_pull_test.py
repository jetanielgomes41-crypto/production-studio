"""V4.7.7: the proposal's euro equivalent (ECB rate when empty) and billing taking amount, currency and rate from the project.
Usage: python3 -u tools/billing_pull_test.py"""
import asyncio, base64, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, urllib.parse, zipfile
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
from decimal import Decimal
studio.ecb_per_eur = lambda cur, d: (Decimal("0.93"), d)
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''



def main():
    tmp = tempfile.mkdtemp(prefix="bp_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper", "docimages"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ok = False
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"): ok = True; break
        if not l and srv.poll() is not None: break
    if not ok:
        print("FAIL  child did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port
    def rq(path, body=None):
        r = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
    try:
        rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "ref_currency": "EUR", "issuer_region": "EU", "other_invoicing": True, "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        c, r = rq("/api/doc/PROP", {"client": "Chez Rosa Sàrl", "project_title": "Menu shoot", "language": "English", "currency": "CHF", "date": "2026-12-31",
                                    "pack": [{"name": "1 day shoot", "detail": "", "qty": "1", "price": "850", "line": "850"}]})
        check("a CHF proposal with no rate typed is made (the rate comes from the ECB)", c == 200, (c, r))
        c, docs = rq("/api/docs"); f = next((d["form"] for d in docs if d["code"] == "PROP"), {})
        check("the proposal keeps the rate and its date", f.get("eur_rate") == "1.075269" and f.get("eur_rate_date") == "2026-12-31", f)
        c, pj = rq("/api/projects"); p = next((x for x in pj if x["title"] == "Menu shoot"), None)
        check("the project carries the quoted fee and currency", p and str(p.get("fee")) in ("850", "850.0", "850.00") and p.get("currency") == "CHF", p)
        asyncio.run(ui(base, p["id"] if p else ""))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base, pid):
    global _b
    _b = base
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 900})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"new\"]').click()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("billSection(1)")
        c = await pg.evaluate("(()=>{const e=document.getElementById('inv_project_ss');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        await pg.mouse.click(c[0], c[1]); await pg.wait_for_timeout(250); await pg.keyboard.type("menu"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(900)
        v = await pg.evaluate("({cur: currency.value, rate: rate.value, date: rate_date.value, amt: document.querySelector('#items .amt').value, desc: document.querySelector('#items .desc').value, eq: eq.value, epc: getComputedStyle(epc_row).display})")
        check("billing takes currency, amount and description from the project", v["cur"] == "CHF" and v["amt"] == "850.00" and "Menu" in v["desc"], v)
        check("billing takes the rate the proposal was quoted with", v["rate"] == "1.075269" and v["date"] == "2026-12-31", v)
        check("the euro amount of the original is worked out", "913.98" in v["eq"], v)
        check("the SEPA QR option is offered for the euro amount", v["epc"] != "none", v)
        # preview with a real click: nothing is filed, the number stays
        from reportlab.pdfgen import canvas
        op = os.path.join(tempfile.mkdtemp(), "orig.pdf"); cv = canvas.Canvas(op); cv.drawString(72, 700, "FT 2026/12 original"); cv.save()
        await pg.evaluate("billSection(0)")
        await pg.fill("#n_name", "Chez Rosa Sarl"); await pg.fill("#n_city", "Geneve"); await pg.fill("#n_country", "CH"); await pg.fill("#n_pcode", "1200")
        await pg.evaluate("billSection(2)")
        await pg.fill("#original_no", "FT 2026/12"); await pg.set_input_files("#orig_pdf", op); await pg.wait_for_timeout(600)
        await pg.evaluate("billSection(0)")
        n0 = await pg.evaluate("document.getElementById('number').value")
        bx = await pg.evaluate("(()=>{const e=document.getElementById('prev_btn');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]})()")
        check("the Preview button is there", bx[2] > 30, bx)
        await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(2500)
        m = await pg.evaluate("[document.getElementById('gen_msg').textContent, document.getElementById('preview').getAttribute('src'), document.getElementById('number').value]")
        check("a click on Preview shows the notice in the preview pane", "/preview/notice" in (m[1] or "") and "Preview only" in m[0], m)
        check("the number is not used by a preview", m[2] == n0, (n0, m[2]))
        hist = json.loads(urllib.request.urlopen(base + "/api/invoices").read())
        check("nothing is filed by a preview", len(hist) == 0, len(hist))
        # V4.7.9: Preview on a document tab (real click), the page opens in a window
        await pg.evaluate("goTo({tab: 'doc', type: 'RLS'})"); await pg.wait_for_timeout(1500)
        bx = await pg.evaluate("(()=>{const e=document.getElementById('doc_prev');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]})()")
        check("a document tab has a Preview button", bx[2] > 30, bx)
        await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(9000)
        m = await pg.evaluate("[document.getElementById('doc_msg').textContent, (document.getElementById('dp_modal')||{style:{}}).style.display, (document.getElementById('dp_if')||{}).src||'']")
        check("the document preview window opens", ("Preview only" in m[0] and m[1] == "flex" and "/preview/doc" in m[2]) or "LibreOffice" in m[0], m)
        check("no page errors", not errs, errs)
        await br.close()

main()
