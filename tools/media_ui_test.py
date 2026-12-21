"""Media tab on screen: opens every sub tab, registers and scans a drive with the form, finds duplicates, checks layout and script errors.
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
    os.makedirs(os.path.join(A, "Old")); os.makedirs(os.path.join(B, "Bak"))
    blob = os.urandom(1500000)
    open(os.path.join(A, "Old", "a.mov"), "wb").write(blob); open(os.path.join(B, "Bak", "a.mov"), "wb").write(blob)
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for w, h in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                pg.evaluate("goTo({tab:'media', view:'drives'})"); pg.wait_for_timeout(800)
                check("Media tab opens with the five sub tabs (%dx%d)" % (w, h), pg.evaluate("[...document.querySelectorAll('#sbar button')].map(b=>b.textContent.trim().toLowerCase()).join('|')") .startswith("drives|project media|duplicates|single copy|resolve"), pg.evaluate("document.getElementById('sbar').textContent"))
                if w == 1366:
                    for path, label in ((A, "EV-A"), (B, "EV-B")):
                        pg.fill("#md_path", path); pg.fill("#md_label", label); pg.click("#md_add"); pg.wait_for_timeout(700)
                    check("both drives show on the list", pg.evaluate("document.querySelectorAll('#md_dlist tbody tr').length") == 2)
                    for i in range(2):
                        pg.locator("#md_dlist [data-scan]").nth(i).click(); pg.wait_for_timeout(1800)
                    check("scanned drives show their file count", "1 files" in pg.inner_text("#md_dlist"), pg.inner_text("#md_dlist")[:200])
                    pg.locator("#md_dlist [data-browse]").first.click(); pg.wait_for_timeout(600)
                    check("browsing shows folders", "Old" in pg.inner_text("#md_btable"))
                    if shots: pg.screenshot(path=os.path.join(shots, "media-drives.png"), full_page=True)
                    pg.evaluate("goTo({tab:'media', view:'dups'})"); pg.wait_for_timeout(500)
                    pg.click("#du_find"); pg.wait_for_timeout(800)
                    check("duplicates are listed with their copies", "a.mov" in pg.inner_text("#du_list") and "Not checked yet" in pg.inner_text("#du_list"), pg.inner_text("#du_list")[:200])
                    pg.click("[data-chk]"); pg.wait_for_timeout(2500)
                    check("after the content check the group is verified and can be acted on", "Same content" in pg.inner_text("#du_list") and pg.locator("[data-act=delete]").count() == 1, pg.inner_text("#du_list")[:300])
                    if shots: pg.screenshot(path=os.path.join(shots, "media-dups.png"), full_page=True)
                    pg.evaluate("goTo({tab:'media', view:'single'})"); pg.wait_for_timeout(400)
                    pg.click("#si_go"); pg.wait_for_timeout(800)
                    check("single copy report answers", "files" in pg.inner_text("#si_sum"), pg.inner_text("#si_sum"))
                pg.evaluate("goTo({tab:'media', view:'projects'})"); pg.wait_for_timeout(1200)
                check("project tab lists the project and the connected drives (%dx%d)" % (w, h), pg.evaluate("document.getElementById('mp_proj').options.length") == 1 and pg.evaluate("document.getElementById('mp_drive').options.length") >= 1, "")
                if w == 1366:
                    pg.select_option("#mp_drive", index=0); pg.click("#mp_make"); pg.wait_for_timeout(1200)
                    check("creating the folders from the screen works", "Done" in pg.inner_text("#mp_msg"), pg.inner_text("#mp_msg"))
                    check("the project shows its media folder", "Media folder" in pg.inner_text("#mp_state"), pg.inner_text("#mp_state"))
                pg.evaluate("goTo({tab:'media', view:'resolve'})"); pg.wait_for_timeout(1200)
                check("Resolve tab explains when Resolve is not there (%dx%d)" % (w, h), len(pg.inner_text("#rs_msg")) > 10, pg.inner_text("#rs_msg"))
                if shots: pg.screenshot(path=os.path.join(shots, "media-%d.png" % w), full_page=True)
                # nothing sticks out of its box
                over = pg.evaluate("""()=>{const bad=[];document.querySelectorAll('#tab-media .card').forEach(c=>{if(!c.offsetParent)return;const r=c.getBoundingClientRect();c.querySelectorAll('input,select,button,table').forEach(e=>{if(!e.offsetParent)return;const q=e.getBoundingClientRect();if(q.right>r.right+2)bad.push((e.id||e.tagName)+' '+Math.round(q.right-r.right))})});return bad.slice(0,5)}""")
                check("nothing sticks out of its card (%dx%d)" % (w, h), not over, over)
                pg.close()
            check("no script errors", not errs, errs)
            br.close()
    finally:
        srv.terminate()
    print("all media screens passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
