"""Media tab on screen: Library file manager (browse, new folder, rename, move, copy, delete, drag and drop, search), Duplicates (folder pairs, marks, bulk move), Single copy, Project media, layout and script errors.
Usage: python3 tools/media_ui_test.py [--shots folder]"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(name, cond, info=""):
    print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)[:300]))
    if not cond:
        fails.append(name)


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="mediaui_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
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
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/api/version", timeout=2); break
        except Exception:
            time.sleep(0.3)
    st = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"}
    urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(st).encode(), {"Content-Type": "application/json"}))
    A, B = os.path.join(tmp, "EV-A"), os.path.join(tmp, "EV-B")
    for d in (os.path.join(A, "Old"), os.path.join(A, "Work"), os.path.join(B, "Bak"), os.path.join(B, "Other")):
        os.makedirs(d)
    b1, b2 = os.urandom(1500000), os.urandom(1600000)
    for d, n, b in ((A, "Old/a.mov", b1), (B, "Bak/a.mov", b1), (A, "Old/b.mov", b2), (B, "Bak/b.mov", b2), (B, "Other/unique.wav", os.urandom(1700000)),
                    (A, "Work/clip1.mp4", os.urandom(100000)), (A, "Work/clip2.mp4", os.urandom(110000)), (A, "Work/junk.mov", os.urandom(90000))):
        open(os.path.join(d, *n.split("/")), "wb").write(b)

    def api(path, body=None):
        r = urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}), timeout=30)
        return json.loads(r.read())

    def wait_job(pg=None):
        for _ in range(120):
            j = api("/api/media/job")
            if j.get("status") != "working":
                return j
            time.sleep(0.4)
        return {}

    def md5(p):
        import hashlib
        return hashlib.md5(open(p, "rb").read()).hexdigest()

    def row(pg, name):
        import re
        return pg.locator("#mm_body tr.mr").filter(has=pg.locator("td.nm .t", has_text=re.compile("^" + re.escape(name) + "$")))

    try:
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for w, h in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                pg.evaluate("goTo({tab:'media', view:'drives'})"); pg.wait_for_timeout(800)
                check("Media tab opens with the five sub tabs (%dx%d)" % (w, h), pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.trim().toLowerCase()).join('|')").startswith("library|project media|duplicates|single copy|resolve"), pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.trim()).join('|')"))
                if w == 1366:
                    for path, label in ((A, "EV-A"), (B, "EV-B")):
                        pg.click("#md_addbtn"); pg.fill("#md_path", path); pg.fill("#md_label", label); pg.click("#md_add"); pg.wait_for_timeout(900)
                    check("both drives show on the side list", pg.locator("#md_dlist .mm-drv").count() == 2, pg.inner_text("#md_dlist")[:200])
                    for i in range(2):
                        pg.locator("#md_dlist [data-scan]").nth(i).click(); wait_job(); pg.wait_for_timeout(700)
                    check("scanned drives show their file count", "5 files" in pg.inner_text("#md_dlist") and "3 files" in pg.inner_text("#md_dlist"), pg.inner_text("#md_dlist")[:300])
                    drv = {d["label"]: d["id"] for d in api("/api/media/drives")["drives"]}
                    pg.locator("#md_dlist .mm-drv", has_text="EV-A").click(); pg.wait_for_timeout(600)
                    check("a drive opens as a folder list", row(pg, "Old").count() == 1 and row(pg, "Work").count() == 1, pg.inner_text("#mm_body")[:200])
                    check("a folder holding duplicates carries a DUP badge", "DUP" in row(pg, "Old").inner_text(), row(pg, "Old").inner_text())
                    if shots: pg.screenshot(path=os.path.join(shots, "media-library.png"))
                    row(pg, "Work").dblclick(); pg.wait_for_timeout(500)
                    check("double click opens a folder and the path shows", "Work" in pg.inner_text("#mm_crumb") and row(pg, "clip1.mp4").count() == 1, pg.inner_text("#mm_crumb"))
                    pg.fill("#mm_q", "clip"); pg.wait_for_timeout(200)
                    check("the filter narrows the list", row(pg, "junk.mov").count() == 0 and row(pg, "clip2.mp4").count() == 1)
                    pg.fill("#mm_q", ""); pg.wait_for_timeout(200)
                    pg.click("#mm_new"); pg.fill("#mm_in", "Keep"); pg.click("#mm_ok")
                    for _ in range(40):
                        if os.path.isdir(os.path.join(A, "Work", "Keep")) and row(pg, "Keep").count() == 1: break
                        pg.wait_for_timeout(150)
                    check("New folder creates it on the drive", os.path.isdir(os.path.join(A, "Work", "Keep")) and row(pg, "Keep").count() == 1)
                    row(pg, "clip1.mp4").click(); pg.click("#mm_ren"); pg.fill("#mm_in", "clip1_renamed.mp4"); pg.click("#mm_ok"); pg.wait_for_timeout(700)
                    check("Rename changes the file on the drive", os.path.exists(os.path.join(A, "Work", "clip1_renamed.mp4")) and not os.path.exists(os.path.join(A, "Work", "clip1.mp4")))
                    row(pg, "clip2.mp4").drag_to(row(pg, "Keep")); wait_job(); pg.wait_for_timeout(900)
                    check("Drag and drop onto a folder moves the file", os.path.exists(os.path.join(A, "Work", "Keep", "clip2.mp4")) and not os.path.exists(os.path.join(A, "Work", "clip2.mp4")))
                    row(pg, "clip1_renamed.mp4").click(); pg.click("#mm_more_b"); pg.click("#mm_cp"); pg.wait_for_timeout(500)
                    pg.select_option("#pk_d", drv["EV-B"]); pg.wait_for_timeout(500); pg.locator("#mm_box [data-f=Other]").click(); pg.wait_for_timeout(400); pg.click("#pk_ok"); wait_job(); pg.wait_for_timeout(900)
                    dst = os.path.join(B, "Other", "clip1_renamed.mp4")
                    check("Copy to another drive copies and checks the content", os.path.exists(dst) and md5(dst) == md5(os.path.join(A, "Work", "clip1_renamed.mp4")))
                    row(pg, "clip1_renamed.mp4").click(); pg.click("#mm_more_b"); pg.click("#mm_mv"); pg.wait_for_timeout(500)
                    pg.locator("#mm_box [data-f=Keep]").click(); pg.wait_for_timeout(400); pg.click("#pk_ok"); wait_job(); pg.wait_for_timeout(900)
                    check("Move inside a drive moves it", os.path.exists(os.path.join(A, "Work", "Keep", "clip1_renamed.mp4")) and not os.path.exists(os.path.join(A, "Work", "clip1_renamed.mp4")))
                    row(pg, "junk.mov").click(); pg.click("#mm_del"); pg.wait_for_timeout(400); pg.click("#mm_ok"); pg.wait_for_timeout(900)
                    check("Delete takes the file off the drive", not os.path.exists(os.path.join(A, "Work", "junk.mov")) and row(pg, "junk.mov").count() == 0)
                    pg.click("#mm_wrap"); pg.keyboard.press("Control+a"); pg.wait_for_timeout(200)
                    check("Select all marks every row", "selected" in pg.inner_text("#mm_info"), pg.inner_text("#mm_info"))
                    pg.keyboard.press("Escape")
                    pg.fill("#mm_q", "unique"); pg.press("#mm_q", "Enter"); pg.wait_for_timeout(700)
                    check("Enter searches every drive", "unique.wav" in pg.inner_text("#mm_body") and "EV-B" in pg.inner_text("#mm_body"), pg.inner_text("#mm_body")[:200])
                    pg.fill("#mm_q", ""); pg.press("#mm_q", "Escape"); pg.wait_for_timeout(300)
                    # send to a project: use the Work folder as its media folder
                    pg.locator("#md_dlist .mm-drv", has_text="EV-A").click(); pg.wait_for_timeout(500)
                    row(pg, "Work").click(); pg.click("#mm_more_b"); pg.click("#mm_pj"); pg.wait_for_timeout(500); pg.click("#mm_ok"); pg.wait_for_timeout(900)
                    check("Send to project links the folder as its media folder", "Hotel film" in pg.inner_text("#mm_body") or "2" in pg.inner_text("#mm_body") and row(pg, "Work").locator(".mm-b.pj").count() == 1, pg.inner_text("#mm_body")[:200])
                    # context menu
                    row(pg, "Old").click(button="right"); pg.wait_for_timeout(200)
                    check("right click opens the menu", pg.locator("#mm_ctx").is_visible() and "Rename" in pg.inner_text("#mm_ctx"))
                    pg.keyboard.press("Escape"); pg.mouse.click(5, 5)
                    for i in range(2):
                        pg.locator("#md_dlist [data-scan]").nth(i).click(); wait_job(); pg.wait_for_timeout(600)
                    # duplicates
                    pg.evaluate("goTo({tab:'media', view:'dups'})"); pg.wait_for_timeout(500)
                    pg.click("#du_find"); pg.wait_for_timeout(1000)
                    check("duplicates show as folder pairs", pg.locator(".mm-pair").count() == 1 and "Old" in pg.inner_text(".mm-pair") and "Bak" in pg.inner_text(".mm-pair"), pg.inner_text("#du_list")[:300])
                    check("summary tiles count the groups", "2" in pg.inner_text("#du_tiles"), pg.inner_text("#du_tiles"))
                    if shots: pg.screenshot(path=os.path.join(shots, "media-dups-folders.png"))
                    pg.click("#du_view [data-v=files]"); pg.wait_for_timeout(300)
                    check("by file shows each group with its copies", pg.locator(".mm-cpy").count() == 4, pg.inner_text("#du_list")[:200])
                    pg.locator(".mm-cpy").nth(0).click(); pg.wait_for_timeout(200)
                    check("a decided group leaves the list", pg.locator(".mm-cpy").count() == 2 and "decided" in pg.inner_text("#du_hb"), pg.inner_text("#du_hb"))
                    pg.click("#du_hbt"); pg.wait_for_timeout(200); pg.locator(".mm-cpy").nth(1).click(); pg.wait_for_timeout(200)
                    check("the last copy of a file cannot be marked", pg.locator(".mm-cpy.rm").count() == 1 and "One copy always stays" in pg.inner_text("#du_msg"), pg.inner_text("#du_msg"))
                    pg.click("#du_clear"); pg.wait_for_timeout(200)
                    check("Clear marks resets", pg.locator(".mm-cpy.rm").count() == 0)
                    pg.select_option("#du_rule", "drive"); pg.select_option("#du_rdrive", drv["EV-A"]); pg.click("#du_mark"); pg.wait_for_timeout(300)
                    check("the smart rule keeps the chosen drive", pg.locator(".mm-cpy.rm").count() == 2 and all("EV-B" in t for t in pg.locator(".mm-cpy.rm").all_inner_texts()), pg.locator(".mm-cpy.rm").all_inner_texts())
                    check("the action bar shows the totals", "2 copies marked" in pg.inner_text("#du_act") and pg.locator("#du_mv").count() == 1, pg.inner_text("#du_act"))
                    pg.click("#du_mv"); pg.wait_for_timeout(300); pg.click("#mm_ok"); wait_job(); pg.wait_for_timeout(1500)
                    check("Move to review folder keeps one copy and moves the other", os.path.exists(os.path.join(A, "Old", "a.mov")) and not os.path.exists(os.path.join(B, "Bak", "a.mov")) and os.path.exists(os.path.join(B, "_Duplicates_to_review", "Bak", "a.mov")), os.listdir(B))
                    check("the list refreshes after the action", pg.locator(".mm-pair").count() == 0 and "No duplicates" in pg.inner_text("#du_list"), pg.inner_text("#du_list")[:200])
                    # single copy
                    pg.evaluate("goTo({tab:'media', view:'single'})"); pg.wait_for_timeout(400)
                    pg.click("#si_go"); pg.wait_for_timeout(1000)
                    check("single copy report answers and offers a copy", "files" in pg.inner_text("#si_tiles") and pg.locator("[data-cp]").count() >= 1, pg.inner_text("#si_pg")[:300])
                    if shots: pg.screenshot(path=os.path.join(shots, "media-single.png"))
                    pg.locator("[data-sh]").first.click(); pg.wait_for_timeout(800)
                    check("Show in Library jumps to the folder", pg.evaluate("MED.view") == "drives" and pg.locator("#mm_body tr.mr").count() >= 1)
                pg.evaluate("goTo({tab:'media', view:'projects'})"); pg.wait_for_timeout(1200)
                check("project tab lists the project and the connected drives (%dx%d)" % (w, h), pg.evaluate("document.getElementById('mp_proj').options.length") == 1 and pg.evaluate("document.getElementById('mp_drive').options.length") >= 1)
                if w == 1366:
                    check("the linked folder shows as the project media folder", "Media folder" in pg.inner_text("#mp_state") and "Work" in pg.inner_text("#mp_state"), pg.inner_text("#mp_state"))
                    pg.click("#mp_lib"); pg.wait_for_timeout(900)
                    check("Show in Library opens the project media folder", pg.evaluate("MED.view") == "drives" and "Work" in pg.inner_text("#mm_crumb"), pg.inner_text("#mm_crumb"))
                    pg.evaluate("goTo({tab:'media', view:'projects'})"); pg.wait_for_timeout(800)
                    pg.select_option("#mp_drive", index=0); pg.click("#mp_make"); pg.wait_for_timeout(1200)
                    check("creating the folders from the screen works", "Done" in pg.inner_text("#mp_msg"), pg.inner_text("#mp_msg"))
                pg.evaluate("goTo({tab:'media', view:'resolve'})"); pg.wait_for_timeout(1200)
                check("Resolve tab explains when Resolve is not there (%dx%d)" % (w, h), len(pg.inner_text("#rs_msg")) > 10, pg.inner_text("#rs_msg"))
                # layout: each view fits the window, nothing sticks out sideways
                for v in ("drives", "dups", "single", "projects", "resolve"):
                    pg.evaluate("goTo({tab:'media', view:'%s'})" % v); pg.wait_for_timeout(700)
                    z = pg.evaluate("parseFloat(getComputedStyle(document.body).zoom)||1")
                    box = pg.evaluate("""()=>{const q=document.querySelector('#md_%s > *')||document.querySelector('#md_%s');const r=q.getBoundingClientRect();return {b:r.bottom,r:r.right,sw:document.documentElement.scrollWidth,iw:innerWidth,ih:innerHeight}}""" % (v, v))
                    check("%s fits sideways (%dx%d)" % (v, w, h), box["sw"] <= box["iw"] + 2, box)
                    if v in ("drives", "dups", "single"):
                        check("%s fits the window height (%dx%d)" % (v, w, h), box["b"] <= box["ih"] + 4, box)
                    if shots: pg.screenshot(path=os.path.join(shots, "media-%s-%d.png" % (v, w)))
                pg.evaluate("goTo({tab:'media', view:'drives'})"); pg.wait_for_timeout(500)
                tb = pg.evaluate("""()=>{const m=document.getElementById('mm_tools').getBoundingClientRect();return [...document.querySelectorAll('#mm_tools button')].filter(b=>b.getBoundingClientRect().right>m.right+1).map(b=>b.id)}""")
                check("toolbar buttons stay inside the toolbar (%dx%d)" % (w, h), not tb, tb)
                pg.close()
            check("no script errors", not errs, errs)
            br.close()
    finally:
        srv.terminate()
    print("all media screens passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
