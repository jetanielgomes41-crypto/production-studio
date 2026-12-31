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
        c, r = rq("/api/doc/PITCH", {"title": "Hands of Time", "lang": "fr", "logline": "Une phrase.", "txt_concept": "Texte.", "img_board": [i1, i1], "cover_img": [i1], "inc_look": False, "txt_look": "caché", "doc_style": "Black"})
        check("pitch is made", c == 200 and r.get("file", "").endswith(".docx"), r)
        pf = os.path.join(app, "documents", r.get("file", "x")); z = zipfile.ZipFile(pf)
        names = z.namelist(); media = [n for n in names if n.startswith("word/media/")]
        check("pitch holds the pictures", len([n for n in media]) >= 3, media)
        x = z.read("word/document.xml").decode()
        check("excluded section is not in the pitch", "caché" not in x and "Texte." in x)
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


async def ui(base, tmp):
    from playwright.async_api import async_playwright
    pic = os.path.join(tmp, "p.png"); open(pic, "wb").write(png_bytes((40, 90, 150)))
    async with async_playwright() as p:
        br = await p.chromium.launch()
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
        check("no page errors", not errs, errs)
        await br.close()

main()
