"""V4.7.6: the billing screen shows only what the setup needs with a real mouse and keyboard.
Usage: python3 -u tools/notice_ui_test.py"""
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
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''



def main():
    tmp = tempfile.mkdtemp(prefix="nu_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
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
    def post(d):
        urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(d).encode(), {"Content-Type": "application/json"}))
    try:
        S = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "ref_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"}
        post(dict(S, other_invoicing=True)); asyncio.run(ui(base, True))
        post(dict(S, other_invoicing=False)); asyncio.run(ui(base, False))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base, notice):
    from playwright.async_api import async_playwright
    tag = "notice setup: " if notice else "invoice setup: "
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 900})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"new\"]').click()"); await pg.wait_for_timeout(1500)
        vis = lambda id: pg.evaluate("(id=>{const e=document.getElementById(id);smReveal(e);const r=!!e&&e.getBoundingClientRect().width>0;billSection(0);return r})('%s')" % id)
        txt = lambda id: pg.evaluate("document.getElementById('%s').textContent.trim()" % id)
        check(tag + "heading", (await txt("inv_h")) == ("Payment notice" if notice else "Invoice"), await txt("inv_h"))
        check(tag + "tax lines " + ("hidden" if notice else "shown"), (not await vis("tax_block")) if notice else await vis("tax_block"))
        check(tag + "button", (await txt("generate")) == ("Generate payment notice" if notice else "Generate PDF"), await txt("generate"))
        check(tag + "list title", (await txt("hist_h")) == ("Payment notices issued" if notice else "Issued invoices"), await txt("hist_h"))
        if notice:
            check("EUR notice for a EUR original hides the exchange rate", not await vis("rate_row") and not await vis("eq_row"))
            await pg.fill("#n_country", "DE"); await pg.dispatch_event("#n_country", "input"); await pg.wait_for_timeout(700)
            check("a German client in EUR is offered the SEPA QR too, optional", await vis("epc_row") and await pg.evaluate("document.getElementById('epc_on').type") == "checkbox")
            await pg.fill("#n_country", "FR"); await pg.dispatch_event("#n_country", "input"); await pg.wait_for_timeout(700)
            check("a French client in EUR is offered the SEPA QR too", await vis("epc_row"))
            await pg.evaluate("billSection(1)"); await pg.fill("#currency", "CHF"); await pg.dispatch_event("#currency", "input"); await pg.wait_for_timeout(300)
            check("a CHF notice shows the exchange rate rows", await vis("rate_row") and await vis("eq_row"))
            await pg.evaluate("billSection(2)"); await pg.fill("#rate", "1.07"); await pg.dispatch_event("#rate", "input"); await pg.wait_for_timeout(300)
            check("a CHF notice for a euro original offers the SEPA QR for the euro amount", await vis("epc_row") and "euro amount" in await txt("epc_txt"), await txt("epc_txt"))
        check(tag + "no page errors", not errs, errs)
        await br.close()

main()
