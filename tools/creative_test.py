"""V4.6.0: director's pitch, storyboard, pictures in forms, shotlist from storyboard.
Usage: python3 -u tools/creative_test.py"""
import asyncio, base64, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, zipfile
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
    tmp = tempfile.mkdtemp(prefix="cr_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home"); os.makedirs(home)
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist", "Templates", "helper", "docimages"))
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

    def rq(path, body=None):
        r = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        c, r = rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        c, r = rq("/api/docimg", {"data": base64.b64encode(png_bytes((200, 60, 40))).decode()}); check("picture upload", c == 200 and r.get("id"), r)
        i1 = r.get("id")
        c, r = rq("/api/docimg", {"data": base64.b64encode(b"not a picture").decode()}); check("a bad file is refused", c == 400, r)
        with urllib.request.urlopen(base + "/api/docimg/" + i1) as f: check("picture served", f.read(3) == b"\xff\xd8\xff")
        c, r = rq("/api/doc/PITCH", {"title": "", "lang": "en"}); check("an empty pitch takes no number", c == 400, r)
        c, r = rq("/api/deck/layout", {"defaults": True, "lang": "fr", "title": "Hands of Time", "tagline": "Le temps", "director": "Jett Silva", "date": "2026-12-31"})
        check("default deck has 10 slides", c == 200 and len(r.get("slides", [])) == 10, r)
        sl = r["slides"]
        for e in sl[0]["els"]:
            if e["t"] == "img": e["id"] = i1
        sl[6]["els"][1]["id"] = i1; sl[6]["els"][2]["id"] = i1          # visual reference: two filled slots, two empty
        sl[1]["els"].append({"t": "text", "x": 100, "y": 100, "w": 800, "h": 100, "txt": "Texte accentué é à", "size": 40, "c": "FFFFFF", "font": "DejaVu Sans", "b": True, "al": "l", "ls": 1.2, "a": 1})
        c, r = rq("/api/doc/PITCH", {"title": ""}); check("an empty pitch takes no number", c == 400, r)
        c, r = rq("/api/doc/PITCH", {"title": "Hands of Time", "lang": "fr", "tagline": "Le temps", "director": "Jett Silva", "date": "2026-12-31", "slides": sl})
        check("pitch is made as pptx and pdf", c == 200 and r.get("file", "").endswith(".pptx") and any(f.endswith(".pdf") for f in r.get("files", [])), r)
        pf = os.path.join(app, "documents", r.get("file", "x"))
        from pptx import Presentation
        pr = Presentation(pf)
        check("pptx opens with 10 slides at 16:9", len(pr.slides) == 10 and pr.slide_width * 9 == pr.slide_height * 16, len(pr.slides))
        pics = sum(1 for sd in pr.slides for sh in sd.shapes if sh.shape_type == 13)
        check("pptx holds the pictures as editable objects", pics >= 3, pics)
        txt = " ".join(sh.text_frame.text for sd in pr.slides for sh in sd.shapes if sh.has_text_frame)
        check("pptx text is editable and holds the title", "HANDS OF TIME" in txt and "accentué" in txt, txt[:200])
        pdfp = os.path.join(app, "documents", [f for f in r["files"] if f.endswith(".pdf")][0])
        out = subprocess.run(["pdfinfo", pdfp], capture_output=True, text=True).stdout
        check("pdf has 10 pages", "Pages:           10" in out, out)
        outd = os.path.join(tmp, "so"); os.makedirs(outd, exist_ok=True)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outd, pf], capture_output=True, timeout=110)
        lp = os.path.join(outd, os.path.splitext(os.path.basename(pf))[0] + ".pdf")
        check("pptx renders in LibreOffice with 10 pages", os.path.exists(lp) and "Pages:           10" in subprocess.run(["pdfinfo", lp], capture_output=True, text=True).stdout)
        shutil.copy(pdfp, "/tmp/deck_ps.pdf")
        if os.path.exists(lp): shutil.copy(lp, "/tmp/deck_lo.pdf")
        c, r = rq("/api/fonts/system"); check("system fonts listed", c == 200 and len(r.get("families", [])) > 0, r)
        c, r = rq("/api/doc/STORY", {"title": "Hands of Time", "lang": "en", "per_row": "3", "acts": [{"title": "Act one", "scenes": [{"title": "S", "location": "L", "shots": [{"img": [i1], "desc": "Close on hands", "size": "CloseUp", "move": "Stationary", "sound": "Tick"}, {"desc": "no picture"}]}]}]})
        check("storyboard is made", c == 200, r)
        z = zipfile.ZipFile(os.path.join(app, "documents", r["file"])); x = z.read("word/document.xml").decode()
        check("storyboard has act, scene and panel numbers", "ACT 1" in x and "Scene 1.1" in x and "1.1.2" in x)
        c, r = rq("/api/doc/SHTLST", {"production_title": "P", "rows": [{"scene": "1.1", "shot": "1", "size": "CloseUp", "move": "Stationary", "intext": "INT", "sound": "YES", "img": i1, "notes": "n"}], "blank_rows": 0})
        check("shotlist with a frame column is made", c == 200, r)
        z = zipfile.ZipFile(os.path.join(app, "documents", r["file"]))
        check("shotlist holds the frame", any(n.startswith("word/media/") and n != "word/media/image1.png" for n in z.namelist()) and "Frame" in z.read("word/document.xml").decode(), z.namelist())
        asyncio.run(ui(base, tmp))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def touch_test(br, base, tmp):
    ctx = await br.new_context(viewport={"width": 1100, "height": 900}, has_touch=True, is_mobile=False)
    pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
    await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"PITCH\"]').click()"); await pg.wait_for_timeout(2000)
    await pg.evaluate("document.querySelector('#doc_form .dk .stage').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
    box = await pg.evaluate("(()=>{const r=[...document.querySelectorAll('#doc_form .dk .stage .it.txt')][0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    # a finger drags an object (pointer events carry touch too)
    cdp = await ctx.new_cdp_session(pg); before = await pg.evaluate("form.get().slides[0].els.filter(e=>e.t=='text')[0].x")
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box[0], "y": box[1]}]})
    for i in range(1, 7):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": box[0] + i * 12, "y": box[1] + i * 4}]})
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); await pg.wait_for_timeout(300)
    after = await pg.evaluate("form.get().slides[0].els.filter(e=>e.t=='text')[0].x")
    check("a finger drags an object", after > before + 40, [before, after])
    # double tap edits the text (the big title, which nothing sits on)
    box = await pg.evaluate("(()=>{const r=[...document.querySelectorAll('#doc_form .dk .stage .it.txt')][1].getBoundingClientRect();return [r.x+r.width/2-72,r.y+r.height/2-24]})()")
    for _ in range(2):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box[0] + 72, "y": box[1] + 24}]})
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); await pg.wait_for_timeout(120)
    check("double tap starts typing in a text", await pg.evaluate("document.querySelector('#doc_form .dk .it.txt[contenteditable=true]') !== null"))
    # press and hold gives the right click menu
    await pg.evaluate("document.activeElement && document.activeElement.blur()")
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box[0] + 72, "y": box[1] + 24}]}); await pg.wait_for_timeout(900)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); await pg.wait_for_timeout(300)
    check("press and hold opens the object menu", await pg.evaluate("document.getElementById('mm_ctx').style.display") == "block")
    check("no page errors on touch", not errs, errs)
    await ctx.close()


async def ui(base, tmp):
    from playwright.async_api import async_playwright
    pic = os.path.join(tmp, "p.png"); open(pic, "wb").write(png_bytes((40, 90, 150)))
    async with async_playwright() as p:
        br = await p.chromium.launch()
        await touch_test(br, base, tmp)
        pg = await (await br.new_context(viewport={"width": 1366, "height": 900})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"STORY\"]').click()"); await pg.wait_for_timeout(1500)
        check("storyboard form opens", "storyboard" in (await pg.inner_text("#doc_title_h")).lower())
        check("make shotlist button visible", await pg.evaluate("document.getElementById('sb_to_sl').offsetParent !== null"))
        inputs = pg.locator("#doc_form input[type=file]")
        n = await inputs.count(); check("a picture field exists in the shot", n >= 1, n)
        await inputs.nth(0).set_input_files(pic); await pg.wait_for_timeout(1200)
        check("picture shows as a thumbnail", await pg.evaluate("document.querySelectorAll('#doc_form .imgc img').length") == 1)
        await pg.evaluate("(()=>{const a=[...document.querySelectorAll('#doc_form textarea')]; a[a.length-1].value='Wide on the bench'; a[a.length-1].dispatchEvent(new Event('input',{bubbles:true}));})()")
        await pg.fill("#doc_form input", "") if False else None
        await pg.evaluate("sb_to_sl_test = 1")
        await pg.evaluate("form.map.title.set('Hands of Time')")
        await pg.click("#sb_to_sl"); await pg.wait_for_timeout(2500)
        check("shotlist opens", "shotlist" in (await pg.inner_text("#doc_title_h")).lower())
        rows = await pg.evaluate("form.get().rows")
        check("shotlist got the shot with its frame", len(rows) == 1 and rows[0]["scene"] == "1.1" and rows[0]["notes"] == "Wide on the bench" and rows[0]["img"], rows)
        check("shotlist title follows", await pg.evaluate("form.get().production_title") == "Hands of Time")
        await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"PITCH\"]').click()"); await pg.wait_for_timeout(2000)
        check("pitch form opens", "pitch" in (await pg.inner_text("#doc_title_h")).lower())
        check("canvas shows 10 slide tabs", await pg.evaluate("document.querySelectorAll('#doc_form .dk .tabs button').length") == 10)
        n0 = await pg.evaluate("document.querySelectorAll('#doc_form .dk .stage .it').length")
        check("slide 1 shows objects", n0 >= 4, n0)
        await pg.evaluate("document.querySelector('#doc_form .dk .stage').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        box = await pg.evaluate("(()=>{const r=[...document.querySelectorAll('#doc_form .dk .stage .it.txt')][0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        before = await pg.evaluate("form.get().slides[0].els.filter(e=>e.t=='text')[0].x")
        await pg.mouse.move(box[0], box[1]); await pg.mouse.down(); await pg.mouse.move(box[0] + 80, box[1] + 40, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(300)
        after = await pg.evaluate("form.get().slides[0].els.filter(e=>e.t=='text')[0].x")
        check("dragging an object moves it", after > before + 50, [before, after])
        sb = await pg.evaluate("(()=>{const r=document.querySelector('#doc_form .dk .stage').getBoundingClientRect();return [r.x+r.width*0.8,r.y+r.height*0.2]})()")
        await pg.mouse.click(sb[0], sb[1], button="right"); await pg.wait_for_timeout(300)
        check("right click on the canvas opens a menu with Insert and Slide", await pg.evaluate("document.querySelectorAll('#mm_ctx .sub').length") >= 1)
        await pg.evaluate("[...document.querySelectorAll('#mm_ctx .sub')][0].click()"); await pg.wait_for_timeout(200)
        check("a submenu opens in place", await pg.evaluate("[...document.querySelectorAll('#mm_ctx .subbox')][0].style.display") == "block")
        await pg.evaluate("[...document.querySelectorAll('#mm_ctx .subbox div')].find(d=>d.textContent=='Add text').click()"); await pg.wait_for_timeout(300)
        check("insert from the menu adds an object", await pg.evaluate("form.get().slides[0].els.length") == n0 + 1)
        await pg.keyboard.press("Control+z"); await pg.wait_for_timeout(300)
        check("undo takes it back", await pg.evaluate("form.get().slides[0].els.length") == n0)
        await pg.evaluate("[...document.querySelectorAll('#doc_form .dk .bar button')].find(b=>b.textContent.trim().startsWith('Slide')).click()"); await pg.wait_for_timeout(200)
        check("toolbar is two menus and undo, not a pile of buttons", await pg.evaluate("document.querySelectorAll('#doc_form .dk > .bar:first-of-type button, #doc_form .dk .bar button').length") <= 12)
        await pg.mouse.click(5, 5)
        eb = await pg.evaluate("(()=>{const r=[...document.querySelectorAll('#doc_form .dk .stage .it.txt')][0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        await pg.mouse.click(eb[0], eb[1], button="right"); await pg.wait_for_timeout(300)
        check("right click on an object lists its actions", "Duplicate" in await pg.inner_text("#mm_ctx") and "Delete" in await pg.inner_text("#mm_ctx"))
        await pg.mouse.click(5, 5)
        await pg.evaluate("[...document.querySelectorAll('#doc_form .dk .tabs button')][3].click()"); await pg.wait_for_timeout(300)
        check("slide 4 is an act", await pg.evaluate("form.get().slides[3].els.some(e=>e.t=='text'&&/ACT 1/.test(e.txt))"))
        await pg.evaluate("document.querySelector('#doc_form .dk').scrollIntoView()"); await pg.screenshot(path="/tmp/deck_ui.png")
        await pg.evaluate("form.map.title.set('Canvas test')"); await pg.evaluate("form.map.deck_title_font.set('DejaVu Sans')")
        await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"settings\"]').click(); stView('clients')"); await pg.wait_for_timeout(500)
        await pg.evaluate("clients=[{id:'c1',name:'Test Client',uid:'',city:'X',country:'CH',lang:'en'}]; renderClients()")
        rb = await pg.evaluate("(()=>{const r=document.querySelector('#c_list tr td').getBoundingClientRect();return [r.x+10,r.y+r.height/2]})()")
        await pg.mouse.click(rb[0], rb[1], button="right"); await pg.wait_for_timeout(300)
        t = await pg.inner_text("#mm_ctx") if await pg.evaluate("document.getElementById('mm_ctx').style.display") == "block" else ""
        check("right click on a client row offers Edit and Delete", "Edit" in t and "Delete" in t, t)
        # storyboard and shotlist recognise each other
        await pg.evaluate("DOCS = null; J('/api/docs').then(d => { DOCS = d; })"); await pg.wait_for_timeout(600)
        d = await pg.evaluate("DOCS.filter(x=>x.code=='STORY').map(x=>!!x.form)")
        check("saved documents keep their form for linking", d and all(d), d)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-type=\"SHTLST\"]').click()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("form.map.production_title.set('Hands of Time'); form.map.production_title.input.dispatchEvent(new Event('input',{bubbles:true}))"); await pg.wait_for_timeout(700)
        check("the shotlist offers to pull from the storyboard", await pg.evaluate("document.getElementById('doc_link').style.display") == "flex" and "storyboard" in (await pg.inner_text("#doc_link")).lower())
        await pg.click("#doc_link_b"); await pg.wait_for_timeout(500)
        rows = await pg.evaluate("form.get().rows.filter(r=>r.scene||r.notes||r.img)")
        check("shots came across with their frame and notes", len(rows) >= 2 and any(r.get("img") for r in rows) and any("Close on hands" in (r.get("notes") or "") for r in rows), rows)
        await pg.evaluate("form.map.rows.get().forEach(()=>0); (()=>{const r=form.map.rows.get(); r[0].take='T7'; form.map.rows.set(r)})()")
        await pg.click("#doc_link_b"); await pg.wait_for_timeout(400)
        check("pulling again keeps what was typed in the shotlist", await pg.evaluate("form.get().rows.some(r=>r.take=='T7')") and await pg.evaluate("form.get().rows.filter(r=>r.scene||r.notes||r.img).length") == len(rows))
        check("no page errors", not errs, errs)
        await br.close()

main()
