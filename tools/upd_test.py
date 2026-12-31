"""V4.7.4: update zip found on opening with a real mouse and keyboard.
Usage: python3 -u tools/upd_test.py"""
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
    tmp = tempfile.mkdtemp(prefix="up_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(os.path.join(home, "Downloads"))
    import zipfile as z
    for n in ("ProductionStudio-V9.9.8-UPDATE.zip", "ProductionStudio-V9.9.9-UPDATE (1).zip", "ProductionStudio-V0.0.1-UPDATE.zip", "notes.zip"):
        z.ZipFile(os.path.join(home, "Downloads", n), "w").writestr("x.txt", "x")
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
    try:
        r = json.loads(urllib.request.urlopen(base + "/api/update/found").read())
        check("the newest zip is found, older and other files are not", [x["version"] for x in r["found"]] == ["9.9.9", "9.9.8"], r)
        check("the folders looked in are listed", any(d.endswith("Downloads") for d in r["looked"]), r)
        req = urllib.request.Request(base + "/api/settings", json.dumps({"setup_done": True, "other_invoicing": True, "ref_currency": "EUR", "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"}).encode(), {"Content-Type": "application/json"}); urllib.request.urlopen(req)
        asyncio.run(ui(base))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 800})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(6500)
        vis = await pg.evaluate("(()=>{const m=document.getElementById('upd_modal');const r=m.getBoundingClientRect();return {d:getComputedStyle(m).display,w:r.width,t:document.getElementById('upd_text').textContent,b:[...document.querySelectorAll('#upd_actions button')].map(b=>b.textContent)}})()")
        check("opening the program shows the waiting update", vis["d"] != "none" and vis["w"] > 200 and "9.9.9" in vis["t"] and len(vis["b"]) == 2, vis)
        bx = await pg.evaluate("(()=>{const b=[...document.querySelectorAll('#upd_actions button')].find(b=>/later/i.test(b.textContent));const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(300)
        check("Later hides it", await pg.evaluate("getComputedStyle(document.getElementById('upd_modal')).display") == "none")
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"settings\"]').click(); stView('help')"); await pg.wait_for_timeout(500); await pg.evaluate("document.getElementById('upd_check').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(200)
        bx = await pg.evaluate("(()=>{const r=document.getElementById('upd_check').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]})()")
        check("the Check for updates button exists", bx[2] > 20, bx)
        await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(600)
        check("the button offers the update again", await pg.evaluate("getComputedStyle(document.getElementById('upd_modal')).display") != "none" and "9.9.9" in await pg.inner_text("#upd_text"))
        # a program that only makes payment notices shows notice words and no tax lines
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"new\"]').click()"); await pg.wait_for_timeout(1500)
        v = await pg.evaluate("(()=>{const vis=id=>{const e=document.getElementById(id);return !!e&&e.getBoundingClientRect().width>0};return {h:document.getElementById('inv_h').textContent,l:document.getElementById('lines_h').textContent,g:document.getElementById('generate').textContent,tax:vis('tax_block'),more:vis('addline'),items:document.getElementById('items').children.length,rate:vis('rate_row')}})()")
        check("notice program: headings say payment notice", "notice" in v["h"].lower() and "amount" in v["l"].lower() and "notice" in v["g"].lower(), v)
        check("notice program: no tax lines and one amount line", not v["tax"] and not v["more"] and v["items"] == 1, v)
        check("notice program: no exchange rate fields while the notice is in euro", not v["rate"], v)
        check("no page errors", not errs, errs)
        await br.close()

main()
