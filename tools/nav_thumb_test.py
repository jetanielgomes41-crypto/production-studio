"""V3.9.0: thumbnails, open file / show in folder, duplicate folder pair panels, preview, global Back arrow, close buttons and Escape.
Usage: python3 tools/nav_thumb_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.parse
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(name, cond, info=""):
    print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)[:300]))
    if not cond:
        fails.append(name)


def main():
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="navthumb_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    bindir = os.path.join(tmp, "bin"); os.makedirs(bindir)
    log = os.path.join(tmp, "open.log")
    open(os.path.join(bindir, "xdg-open"), "w").write("#!/bin/sh\necho \"$@\" >> %s\n" % log); os.chmod(os.path.join(bindir, "xdg-open"), 0o755)
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time
sys.path.insert(0, %r)
import studio
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
studio.arc_new_project("Hotel film", "Chez Rosa Sarl")
while True: time.sleep(1)
""" % (app, port))
    env = dict(os.environ); env["PATH"] = bindir + os.pathsep + env["PATH"]
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/api/version", timeout=2); break
        except Exception:
            time.sleep(0.3)
    st = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"}
    urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(st).encode(), {"Content-Type": "application/json"}))
    A, B = os.path.join(tmp, "EV-A"), os.path.join(tmp, "EV-B")
    for d in (os.path.join(A, "Photos"), os.path.join(B, "Backup")):
        os.makedirs(d)
    for d in (A, B):
        sub = "Photos" if d == A else "Backup"
        for i, col in enumerate(("red", "blue")):
            Image.new("RGB", (640, 480), col).save(os.path.join(d, sub, "img%d.jpg" % i), quality=90)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=10", "-pix_fmt", "yuv420p", os.path.join(A, "Photos", "v.mp4")], check=True)
    shutil.copy(os.path.join(A, "Photos", "v.mp4"), os.path.join(B, "Backup", "v.mp4"))
    open(os.path.join(A, "Photos", "note.wav"), "wb").write(os.urandom(5000))

    def api(path, body=None):
        r = urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}), timeout=60)
        return json.loads(r.read())

    def wait_job():
        for _ in range(120):
            j = api("/api/media/job")
            if j.get("status") != "working":
                return j
            time.sleep(0.4)

    def get(path):
        try:
            r = urllib.request.urlopen(base + path, timeout=60); return r.status, r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e:
            return e.code, "", b""

    try:
        ids = {}
        for path, label in ((A, "EV-A"), (B, "EV-B")):
            api("/api/media/drive/add", {"path": path, "label": label})
        for d in api("/api/media/drives")["drives"]:
            ids[d["label"]] = d["id"]; api("/api/media/drive/scan", {"id": d["id"]}); wait_job()
        q = lambda drive, rel, w=96: "/api/media/thumb?drive=%s&rel=%s&w=%d" % (ids[drive], urllib.parse.quote(rel), w)
        c, t, b = get(q("EV-A", "Photos/img0.jpg"))
        check("thumbnail of a photo is a JPEG", c == 200 and t == "image/jpeg" and b[:2] == b"\xff\xd8", (c, t))
        im = Image.open(__import__("io").BytesIO(b)); check("thumbnail respects the width", max(im.size) <= 96, im.size)
        c, t, b = get(q("EV-A", "Photos/v.mp4", 160)); check("thumbnail of a video is a JPEG", c == 200 and b[:2] == b"\xff\xd8", (c, t))
        check("no thumbnail for audio", get(q("EV-A", "Photos/note.wav"))[0] == 404)
        check("thumbnail path stays inside the drive", get(q("EV-A", "../../etc/passwd"))[0] in (400, 404))
        check("thumbnail of an unknown drive is refused", get("/api/media/thumb?drive=zzz&rel=a.jpg")[0] == 404)
        check("thumbnails are cached on disk", os.path.isdir(os.path.join(app, "data", "thumbs")) and len(os.listdir(os.path.join(app, "data", "thumbs"))) >= 2)
        open(log, "w").close()
        r = api("/api/media/fs/open", {"drive": ids["EV-A"], "rel": "Photos/img0.jpg", "mode": "folder"}); time.sleep(0.5)
        lg = open(log).read().strip()
        check("show in folder opens the folder of a file", r.get("ok") and lg.endswith(os.path.join("EV-A", "Photos")), (r, lg))
        open(log, "w").close()
        r = api("/api/media/fs/open", {"drive": ids["EV-A"], "rel": "Photos/img0.jpg", "mode": "file"}); time.sleep(0.5)
        lg = open(log).read().strip()
        check("open file opens the file itself", r.get("ok") and lg.endswith("img0.jpg"), (r, lg))
        try:
            api("/api/media/fs/open", {"drive": ids["EV-A"], "rel": "Photos/gone.jpg", "mode": "file"}); ok = False
        except urllib.error.HTTPError as e:
            ok = e.code == 404
        check("opening a missing file reports it", ok)

        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for w, h in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                tag = " (%dx%d)" % (w, h)
                check("Back arrow stays hidden in the header (still works by keyboard and code)" + tag, not pg.locator("#gback").is_visible())
                pg.evaluate("goTo({tab:'media', view:'drives'})"); pg.wait_for_timeout(700)
                pg.locator("#md_dlist .mm-drv", has_text="EV-A").click(); pg.wait_for_timeout(700)
                row = pg.locator("#mm_body tr.mr", has=pg.locator("td.nm .t", has_text="Photos")); row.dblclick(); pg.wait_for_timeout(900)
                n_img = pg.locator("#mm_body img.mm-th").count()
                loaded = pg.evaluate("[...document.querySelectorAll('#mm_body img.mm-th')].filter(i=>i.complete&&i.naturalWidth>0).length")
                check("Library shows thumbnails for photos and videos" + tag, n_img >= 3 and loaded >= 3, (n_img, loaded))
                pg.evaluate("goTo({tab:'media', view:'dups'})"); pg.wait_for_timeout(500)
                pg.fill("#du_min", "0"); pg.click("#du_find"); pg.wait_for_timeout(1500)
                check("by folder: each side has its own keep button" + tag, pg.locator(".mm-pair .mm-sd").count() == 2 and pg.locator(".mm-pair .mm-sd").nth(0).locator("[data-pk]").count() == 1 and pg.locator(".mm-pair .mm-sd").nth(1).locator("[data-pk]").count() == 1, pg.inner_text("#du_list")[:200])
                check("by folder: buttons are under their own side" + tag, pg.evaluate("(()=>{const s=[...document.querySelectorAll('.mm-pair .mm-sd')];return s.every(x=>{const b=x.querySelector('[data-pk]').getBoundingClientRect(),r=x.getBoundingClientRect();return b.left>=r.left-1&&b.right<=r.right+1&&b.bottom<=r.bottom+1})})()"))
                check("by folder: side previews load" + tag, pg.evaluate("[...document.querySelectorAll('.mm-sd img')].filter(i=>i.complete&&i.naturalWidth>0).length") >= 2)
                np0 = pg.locator(".mm-pair").count()
                pg.locator(".mm-sd").nth(0).locator("[data-pk]").click(); pg.wait_for_timeout(500)
                check("by folder: a pair disappears once a side is kept" + tag, pg.locator(".mm-pair").count() == np0 - 1 and "decided" in pg.inner_text("#du_hb"), (np0, pg.locator(".mm-pair").count(), pg.inner_text("#du_hb")))
                pg.click("#du_hbt"); pg.wait_for_timeout(300); pg.click("#du_clear"); pg.evaluate("MED.dhide = true; duDraw()"); pg.wait_for_timeout(300)
                check("by folder: pair is back after clearing the marks" + tag, pg.locator(".mm-pair").count() == np0)
                open(log, "w").close()
                lab = pg.locator(".mm-sd").nth(1).locator(".hd span").inner_text()
                pg.locator(".mm-sd").nth(1).locator("[data-pf]").click(); pg.wait_for_timeout(700)
                want = "Backup" if "EV-B" in lab else "Photos"
                check("Open this folder opens that side's folder" + tag, want in open(log).read(), (lab, open(log).read()))
                pg.locator("#du_view button[data-v=files]").click(); pg.wait_for_timeout(500)
                check("by file: thumbnails and open buttons are shown" + tag, pg.locator(".mm-fr a.pv img").count() >= 4 and pg.locator("[data-of]").count() >= 4 and pg.locator("[data-od]").count() >= 4)
                open(log, "w").close(); pg.locator("[data-od]").first.click(); pg.wait_for_timeout(600)
                check("Show in folder works from a copy" + tag, open(log).read().strip() != "")
                open(log, "w").close(); pg.locator("[data-of]").first.click(); pg.wait_for_timeout(600)
                check("Open file works from a copy" + tag, open(log).read().strip().split(".")[-1] in ("jpg", "mp4"), open(log).read())
                n0 = pg.locator("#du_list .mm-g").count()
                pg.locator("#du_list .mm-cpy").first.click(); pg.wait_for_timeout(400)
                n1 = pg.locator("#du_list .mm-g").count()
                check("a group disappears from the list once a choice is made" + tag, n1 == n0 - 1 and "already decided" in pg.inner_text("#du_hb"), (n0, n1, pg.inner_text("#du_hb")))
                pg.click("#du_hbt"); pg.wait_for_timeout(300)
                check("Show them brings the decided groups back" + tag, pg.locator("#du_list .mm-g").count() == n0)
                pg.click("#du_hbt"); pg.wait_for_timeout(300)
                for _ in range(6):
                    if not pg.locator("#du_list .mm-cpy").count(): break
                    pg.locator("#du_list .mm-cpy").first.click(); pg.wait_for_timeout(250)
                check("when every group is decided the list says so" + tag, "Every group has a choice" in pg.inner_text("#du_list"), pg.inner_text("#du_list")[:100])
                pg.click("#du_un"); pg.wait_for_timeout(300)
                check("clearing the marks brings every group back" + tag, pg.locator("#du_list .mm-g").count() == n0)
                pg.locator("a.pv").first.click(); pg.wait_for_timeout(700)
                check("click on the picture opens a large preview" + tag, pg.locator("#mm_mdl").is_visible() and pg.locator("#mm_box img").count() == 1)
                check("a close button shows over a window" + tag, pg.locator("#xclose").is_visible())
                pg.click("#xclose"); pg.wait_for_timeout(300)
                check("the close button closes the window" + tag, not pg.locator("#mm_mdl").is_visible() and not pg.locator("#xclose").is_visible())
                pg.locator("a.pv").first.click(); pg.wait_for_timeout(500); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
                check("Escape closes a window" + tag, not pg.locator("#mm_mdl").is_visible())
                pg.locator("a.pv").first.click(); pg.wait_for_timeout(500); pg.evaluate("document.getElementById('gback').click()"); pg.wait_for_timeout(300)
                check("Back closes a window first" + tag, not pg.locator("#mm_mdl").is_visible() and pg.locator("#du_list").is_visible())
                # sub tab -> first sub tab of the tab
                pg.evaluate("goTo({tab:'media', view:'dups'})"); pg.wait_for_timeout(600)
                check("Back is active inside a sub tab and names its target" + tag, not pg.locator("#gback").is_disabled() and "Library" in (pg.get_attribute("#gback", "title") or ""), pg.get_attribute("#gback", "title"))
                pg.evaluate("document.getElementById('gback').click()"); pg.wait_for_timeout(700)
                check("Back goes up to the first sub tab of the tab" + tag, pg.evaluate("curState().view") == "drives", pg.evaluate("curState().view"))
                check("Back is idle on the main sub tab" + tag, pg.locator("#gback").is_disabled())
                # project detail page
                pg.evaluate("goTo({tab:'projects'})"); pg.wait_for_timeout(1200)
                pg.evaluate("$('pj_list_view').style.display='none'; $('pj_page').style.display='block'"); pg.wait_for_timeout(400)
                check("Back is active on a project page" + tag, not pg.locator("#gback").is_disabled(), pg.get_attribute("#gback", "title"))
                pg.evaluate("document.getElementById('gback').click()"); pg.wait_for_timeout(600)
                check("Back leaves a project page for the list" + tag, pg.evaluate("$('pj_page').style.display==='none'"))
                # archive frame
                pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(2500)
                fr = next((f for f in pg.frames if f != pg.main_frame), None)
                if fr:
                    fr.evaluate("openProc((S.properties||S.projects)[0].id)"); fr.wait_for_timeout(1200); pg.wait_for_timeout(300)
                    check("Back is active on a project page and names the list" + tag, not pg.locator("#gback").is_disabled() and "Projects" in (pg.get_attribute("#gback", "title") or ""), (pg.get_attribute("#gback", "title"), fr.evaluate("curView")))
                    pg.evaluate("document.getElementById('gback').click()"); pg.wait_for_timeout(800)
                    check("Back leaves the project page for the project list" + tag, fr.evaluate("curView") == "board", fr.evaluate("curView"))
                    check("Back is idle on the project list" + tag, pg.locator("#gback").is_disabled())
                    fr.evaluate("modal('<h2>Test</h2><div class=actions><button class=ghost id=tNo>Cancel</button></div>')"); fr.wait_for_timeout(300)
                    check("archive windows have a close button" + tag, fr.locator("#mx").is_visible())
                    fr.evaluate("document.getElementById('mx').click()"); fr.wait_for_timeout(300)
                    check("archive close button closes the window" + tag, not fr.locator("#modal").is_visible())
                    fr.evaluate("modal('<h2>Test</h2>')"); fr.wait_for_timeout(300); pg.evaluate("document.getElementById('gback').click()"); pg.wait_for_timeout(500)
                    check("shell Back closes an archive window first" + tag, not fr.locator("#modal").is_visible() and fr.evaluate("curView") == "board")
                    fr.evaluate("modal('<h2>Test</h2>')"); fr.wait_for_timeout(300); fr.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))"); fr.wait_for_timeout(300)
                    check("Escape closes an archive window" + tag, not fr.locator("#modal").is_visible())
                else:
                    check("archive frame present" + tag, False)
                pg.close()
            check("no script errors", not errs, errs[:3])
            br.close()
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
