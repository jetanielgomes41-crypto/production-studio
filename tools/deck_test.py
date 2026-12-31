"""V4.7.2: the pitch canvas with a real mouse: menus, font picker, keyboard, background.
Usage: python3 -u tools/deck_test.py"""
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


def png_bytes(color):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (1200, 700), color).save(b, "PNG"); return b.getvalue()


def main():
    tmp = tempfile.mkdtemp(prefix="dk_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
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
        return json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
    try:
        rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        fam = rq("/api/fonts/system").get("families", [])
        check("system fonts listed", len(fam) > 0, fam)
        f0 = fam[0]
        with urllib.request.urlopen(base + "/api/fonts/file?f=" + urllib.parse.quote(f0)) as r:
            check("a font file is served for the preview", r.status == 200 and len(r.read(8)) == 8)
        try:
            urllib.request.urlopen(base + "/api/fonts/file?f=" + urllib.parse.quote("../../etc/passwd")); check("an unknown font is refused", False)
        except urllib.error.HTTPError as e:
            check("an unknown font is refused", e.code == 404)
        asyncio.run(ui(base, tmp, f0))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base, tmp, f0):
    from playwright.async_api import async_playwright
    pic = os.path.join(tmp, "p.png"); open(pic, "wb").write(png_bytes((40, 90, 150)))
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 800})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"PITCH\"]').click()"); await pg.wait_for_timeout(2000)
        await pg.evaluate("document.querySelector('#doc_form .dk .stage').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        # real mouse clicks on the toolbar menus
        for name, want in (("Slide", "Duplicate slide"), ("Insert", "Add text")):
            bx = await pg.evaluate("(n=>{const b=[...document.querySelectorAll('#doc_form .dk .bar button')].find(b=>b.textContent.trim().toLowerCase().startsWith(n));const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})('%s'.toLowerCase())" % name)
            await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(300)
            vis = await pg.evaluate("(()=>{const c=document.getElementById('mm_ctx');const r=c.getBoundingClientRect();return c.style.display=='block'&&r.width>50&&r.bottom<=innerHeight+1&&r.top>=0})()")
            check(name + " menu opens on a real click and fits the screen", vis and want in await pg.inner_text("#mm_ctx"))
            await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(250)
            check(name + " menu closes when its button is clicked again", await pg.evaluate("document.getElementById('mm_ctx').style.display") == "none")
            await pg.mouse.click(bx[0], bx[1]); await pg.wait_for_timeout(250); await pg.mouse.click(5, 5); await pg.wait_for_timeout(150)
        # the font picker overlays the page and previews real fonts
        await pg.evaluate("form.map.deck_title_font.input.scrollIntoView({block:'end'})"); await pg.wait_for_timeout(200)
        fi = await pg.evaluate("(()=>{const r=form.map.deck_title_font.input.getBoundingClientRect();return [r.x+30,r.y+r.height/2]})()")
        await pg.mouse.click(fi[0], fi[1]); await pg.wait_for_timeout(500)
        pop = await pg.evaluate("(()=>{const p=document.querySelector('.fpop');if(!p)return null;const r=p.getBoundingClientRect();return {n:p.querySelectorAll('div').length,top:r.top,bottom:r.bottom,h:r.height,pos:getComputedStyle(p).position,fam:p.querySelector('div').style.fontFamily}})()")
        check("the font list opens as an overlay", pop and pop["pos"] == "fixed" and pop["n"] > 0 and pop["top"] >= 0 and pop["bottom"] <= 800, pop)
        check("each font is shown in its own face", pop and pop["fam"], pop)
        await pg.mouse.click(fi[0], fi[1]); await pg.wait_for_timeout(500)
        check("clicking the font field again hides the list", await pg.evaluate("document.querySelector('.fpop')") is None)
        await pg.mouse.click(fi[0], fi[1]); await pg.wait_for_timeout(500)
        await pg.keyboard.type(f0[:3]); await pg.wait_for_timeout(300)
        check("typing filters the list", await pg.evaluate("document.querySelectorAll('.fpop div').length") >= 1)
        await pg.evaluate("document.querySelector('.fpop div').dispatchEvent(new MouseEvent('mousedown',{bubbles:true}))"); await pg.wait_for_timeout(300)
        check("picking a font fills the field", (await pg.evaluate("form.map.deck_title_font.get()")) != "")
        await pg.evaluate("document.querySelector('#doc_form .dk .stage').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        # arrow keys move between slides when a slide button has the focus
        tb = await pg.evaluate("(()=>{const r=document.querySelectorAll('#doc_form .dk .tabs button')[0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        await pg.mouse.click(tb[0], tb[1]); await pg.wait_for_timeout(200)
        await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(200); await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(200)
        check("right arrow goes to the next slide", await pg.evaluate("document.querySelector('#doc_form .dk .tabs button.on').textContent") == "3")
        await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(200)
        check("left arrow goes back", await pg.evaluate("document.querySelector('#doc_form .dk .tabs button.on').textContent") == "2")
        # background: double click on empty canvas, and the menu
        await pg.evaluate("document.querySelectorAll('#doc_form .dk .tabs button')[9].click()"); await pg.wait_for_timeout(300)
        sb = await pg.evaluate("(()=>{const r=document.querySelector('#doc_form .dk .stage').getBoundingClientRect();return [r.x+r.width*0.1,r.y+r.height*0.9]})()")
        await pg.mouse.dblclick(sb[0], sb[1]); await pg.wait_for_timeout(400)
        check("double click on the background opens the background choices", await pg.evaluate("document.getElementById('mm_ctx').style.display") == "block" and "colour" in (await pg.inner_text("#mm_ctx")).lower())
        await pg.evaluate("[...document.querySelectorAll('#mm_ctx div')].find(d=>/picture/i.test(d.textContent)).click()"); await pg.wait_for_timeout(200)
        await pg.evaluate("0")
        fin = pg.locator("#doc_form .dk .dk_file"); check("a file chooser exists inside the canvas", await fin.count() >= 1)
        await fin.first.set_input_files(pic); await pg.wait_for_timeout(1500)
        check("the background picture is the first, full size object", await pg.evaluate("(()=>{const e=form.get().slides[9].els[0];return e.t=='img'&&e.id&&e.w==1920&&e.h==1080})()"))
        await pg.mouse.dblclick(sb[0], sb[1]); await pg.wait_for_timeout(300)
        await pg.evaluate("[...document.querySelectorAll('#mm_ctx div')].find(d=>/colour/i.test(d.textContent)).click()"); await pg.wait_for_timeout(200)
        await pg.evaluate("(()=>{const i=document.querySelector('#doc_form .dk .dk_col'); i.value='#112233'; i.dispatchEvent(new Event('input',{bubbles:true}));})()"); await pg.wait_for_timeout(300)
        check("the background colour can be set", await pg.evaluate("form.get().slides[9].bg") == "112233")
        check("no page errors", not errs, errs)
        await br.close()

main()
