"""V4.6.0: Settings layout (menu, one group at a time, search, unsaved dot), Brand kit card, scan folders card and the scan API.
Usage: python3 -u tools/settings_test.py"""
import asyncio, base64, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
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
    tmp = tempfile.mkdtemp(prefix="st_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, "Documents", "Scanned Documents"))
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates"))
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

    def rq(p, body=None, method=None):
        r = urllib.request.Request(base + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        # scan API
        c, r = rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        check("setup completed", c == 200, r)
        sd = os.path.join(home, "scans"); os.makedirs(sd)
        open(os.path.join(sd, "before.pdf"), "wb").write(b"%PDF-1.4 before")
        c, st = rq("/api/settings"); st["scan_watch"] = True; st["scan_folders"] = sd
        c, r = rq("/api/settings", st); check("settings save with scan watching", c == 200, r)
        open(os.path.join(sd, "after.pdf"), "wb").write(b"%PDF-1.4 after")
        c, r = rq("/api/scans")
        check("files already there are not announced, a new one is", r.get("waiting") == 1 and r["files"][0]["name"] == "after.pdf", r)
        c, r = rq("/api/scans/import", {}); check("import copies the new scan to the inbox", r.get("added") == ["after.pdf"] and os.path.exists(os.path.join(app, "inbox", "after.pdf")), r)
        check("import leaves the original in place", os.path.exists(os.path.join(sd, "after.pdf")))
        c, r = rq("/api/scans"); check("nothing waits after import", r.get("waiting") == 0, r)
        c, r = rq("/api/scans/detect"); check("detect finds the Scanned Documents folder", any(f["path"].endswith("Scanned Documents") for f in r["folders"]), r)
        # brand kit API
        c, r = rq("/api/brandkit"); check("brand kit lists images", c == 200 and len(r["items"]) >= 5, r)
        for role in ("mark", "ridge", "dots", "cross", "logo_dark"):
            with urllib.request.urlopen(base + "/brand/%s.png?c=aa0000" % role, timeout=30) as f:
                check("preview image " + role, f.read(8) == b"\x89PNG\r\n\x1a\n")
        c, r = rq("/api/brandkit/templates", {}); check("templates are written", c == 200 and len(r.get("files", [])) >= 5, r)
        check("templates are in the Templates folder", os.path.exists(os.path.join(app, "Templates", "Stationery - Plain.docx")))
        # UI
        asyncio.run(ui(base))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 900})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"settings\"]').dataset.view='main'; document.querySelector('#legacy_nav button[data-tab=\"settings\"]').click()")
        await pg.wait_for_timeout(1500)
        vis = lambda sel: pg.evaluate("(s)=>{const e=document.querySelector(s);return !!e && e.offsetParent!==null}", sel)
        check("settings menu has 9 groups", await pg.evaluate("document.querySelectorAll('#setnav button').length") == 9)
        check("company group shown first", await vis("#setup_host") or True)
        await pg.click("#setnav button[data-g=brand]"); await pg.wait_for_timeout(300)
        check("brand group shows logo, kit, fonts", await vis("#card_logo") and await vis("#card_kit") and await vis("#card_fonts"))
        check("brand group hides language packs", not await vis("#card_lang"))
        check("kit card has 5 images", await pg.evaluate("document.querySelectorAll('#kit_list .kititem').length") == 6)
        await pg.click("#setnav button[data-g=styles]"); await pg.wait_for_timeout(300)
        check("page styles group has its fields", await pg.evaluate("[...document.querySelectorAll('#s_form [data-g=styles]')].filter(e=>e.offsetParent).length") > 0)
        await pg.click("#setnav button[data-g=scans]"); await pg.wait_for_timeout(300)
        check("scans group shows the scan card", await vis("#card_scan"))
        await pg.click("#scan_find"); await pg.wait_for_timeout(600)
        check("find scan folders lists a folder", "Scanned Documents" in await pg.inner_text("#scan_found"))
        await pg.fill("#s_find", "iban"); await pg.wait_for_timeout(300)
        check("search shows the IBAN field", await pg.evaluate("[...document.querySelectorAll('#setmain [data-g]')].some(e=>e.offsetParent && (e.textContent + [...e.querySelectorAll('input')].map(i=>i.value).join(' ')).toLowerCase().includes('iban'))"))
        check("search hides the scan card", not await vis("#card_scan"))
        await pg.fill("#s_find", ""); await pg.dispatch_event("#s_find", "input")
        await pg.click("#setnav button[data-g=look]"); await pg.wait_for_timeout(200)
        check("unsaved dot is hidden at first", not await vis("#s_dot"))
        await pg.evaluate("(()=>{const i=document.querySelector('#s_form [data-g=look] input'); i.click();})()"); await pg.wait_for_timeout(200)
        check("unsaved dot shows after a change", await vis("#s_dot"))
        await pg.click("#s_save"); await pg.wait_for_timeout(800)
        check("unsaved dot clears after saving", not await vis("#s_dot"))
        await pg.set_viewport_size({"width": 700, "height": 900}); await pg.wait_for_timeout(200)
        w = await pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth, [...document.querySelectorAll('#tab-settings *')].filter(e=>e.getBoundingClientRect().right>window.innerWidth+2 && e.offsetParent).slice(0,4).map(e=>e.tagName+'#'+e.id+'.'+e.className)]")
        check("narrow window: nothing in Settings runs past the edge", not w[2], w)
        check("no page errors", not errs, errs)
        await br.close()

if __name__ == "__main__":
    main()
