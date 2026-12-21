"""A proposal that was not accepted: leaves the active list, keeps its folder and client, can be reopened.
Usage: python3 tools/declined_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, socket
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


def dirs_named(root, part):
    out = []
    for r, ds, _ in os.walk(root):
        for d in ds:
            if part in d:
                out.append(os.path.join(r, d))
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="decl_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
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
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
    base = "http://127.0.0.1:%d" % port
    for _ in range(150):
        try:
            urllib.request.urlopen(base + "/api/version", timeout=2); break
        except Exception:
            time.sleep(0.3)
    st = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"}
    urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(st).encode(), {"Content-Type": "application/json"}))
    pid = None
    for _ in range(100):
        ps = json.loads(urllib.request.urlopen(base + "/api/projects").read())
        if ps:
            pid = int(str(ps[0]["id"]).lstrip("a")); break
        time.sleep(0.3)
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for vw, vh in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": vw, "height": vh}); pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(1500)
                fr = next(f for f in pg.frames if f != pg.main_frame)
                fr.evaluate("(id) => { openProc(id); }", pid); pg.wait_for_timeout(1200)
                tag = "%dx%d " % (vw, vh)
                btn = fr.evaluate("""() => { const b = [...document.querySelectorAll("button")].find(x => (x.getAttribute("onclick") || "").includes("'declined'"));
                  if (!b) return null; b.scrollIntoView({block: "center"}); const r = b.getBoundingClientRect(); const h = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
                  return {text: b.textContent.trim(), hit: h === b || b.contains(h), inside: r.right <= innerWidth && r.left >= 0}; }""")
                check(tag + "button on a proposal", bool(btn) and btn["hit"] and btn["inside"], btn)
                fr.evaluate("(id) => { closeProc(id, 'declined'); }", pid); pg.wait_for_timeout(500)
                check(tag + "dialog has the reason field", fr.evaluate("() => !!document.getElementById('mWhy')"))
                fr.evaluate("() => { document.getElementById('mWhy').value = 'Budget too high'; document.getElementById('mOk').click(); }"); pg.wait_for_timeout(2500)
                pr = fr.evaluate("(id) => { const q = S.properties.find(x => x.id === id); return {state: q.state, year: q.archived_year}; }", pid)
                check(tag + "state declined and archived", pr["state"] == "declined" and bool(pr["year"]), pr)
                ds = dirs_named(app, "Propostas não aceites") + dirs_named(app, "Proposals not accepted")
                check(tag + "folder under the archive, proposals not accepted", any(os.path.isdir(os.path.join(d, x)) for d in ds for x in os.listdir(d)) or bool(ds), ds)
                note = fr.evaluate("() => (propData.notes || []).map(n => n.text).join('|')")
                check(tag + "reason saved as a note", "Budget too high" in note, note)
                fr.evaluate("() => { boardClosed = false; boardDeclined = false; show('board'); }"); pg.wait_for_timeout(600)
                rows = lambda: fr.evaluate("() => document.querySelectorAll('#board .prow').length")
                check(tag + "gone from the active list", rows() == 0, rows())
                fr.evaluate("() => document.getElementById('bClosed').click()"); pg.wait_for_timeout(300)
                check(tag + "not in the closed list", rows() == 0, rows())
                fr.evaluate("() => document.getElementById('bDeclined').click()"); pg.wait_for_timeout(300)
                row = fr.evaluate("() => { const r = document.querySelector('#board .prow'); return r ? r.textContent.toLowerCase() : ''; }")
                check(tag + "in the not accepted list, with its client", "chez rosa" in row and ("não aceite" in row or "not accepted" in row), row)
                shell = json.loads(urllib.request.urlopen(base + "/api/projects").read())
                check(tag + "shell project list status", shell and shell[0]["status"] == "Declined" and "Chez Rosa" in shell[0]["client"], shell)
                fr.evaluate("(id) => openProc(id)", pid); pg.wait_for_timeout(1000)
                chip = fr.evaluate("() => { const c = document.querySelector('.chip.st-closed'); return c ? c.textContent.toLowerCase() : ''; }")
                check(tag + "project page chip", "not accepted" in chip or "não aceite" in chip, chip)
                fr.evaluate("(id) => { api('/api/properties/' + id + '/reopen', {}).then(async () => { await loadState(); await loadProc(); }); }", pid); pg.wait_for_timeout(2000)
                pr = fr.evaluate("(id) => { const q = S.properties.find(x => x.id === id); return {state: q.state, year: q.archived_year}; }", pid)
                check(tag + "reopened as an active project", pr["state"] == "open" and not pr["year"], pr)
                left = [d for d in dirs_named(app, "Propostas não aceites") + dirs_named(app, "Proposals not accepted") if os.path.isdir(d) and os.listdir(d)]
                check(tag + "archive folder emptied after reopen", not left, left)
                if vw == 1366:
                    # an old project already cancelled, then reclassified
                    fr.evaluate("(id) => { api('/api/properties/' + id + '/archive', {state: 'withdrawn', lang: 'pt'}).then(async () => { await loadState(); await loadProc(); }); }", pid); pg.wait_for_timeout(2500)
                    fr.evaluate("(id) => openProc(id)", pid); pg.wait_for_timeout(1000)
                    check(tag + "button also on a cancelled project", fr.evaluate("() => [...document.querySelectorAll('button')].some(b => (b.getAttribute('onclick') || '').includes(\"'declined'\"))"))
                    fr.evaluate("(id) => { closeProc(id, 'declined'); }", pid); pg.wait_for_timeout(400)
                    fr.evaluate("() => document.getElementById('mOk').click()"); pg.wait_for_timeout(2500)
                    pr = fr.evaluate("(id) => { const q = S.properties.find(x => x.id === id); return q.state + '/' + q.archived_year; }", pid)
                    check(tag + "cancelled project reclassified", pr.startswith("declined/") , pr)
                    check(tag + "its folder moved to not accepted", any(os.listdir(d) for d in dirs_named(app, "Propostas não aceites") + dirs_named(app, "Proposals not accepted") if os.path.isdir(d)))
                    fr.evaluate("(id) => { api('/api/properties/' + id + '/reopen', {}).then(async () => { await loadState(); await loadProc(); }); }", pid); pg.wait_for_timeout(2000)
                    fr.evaluate("(id) => { closeProc(id, 'declined'); }", pid); pg.wait_for_timeout(400)
                    fr.evaluate("() => document.getElementById('mOk').click()"); pg.wait_for_timeout(2500)
                    pr = fr.evaluate("(id) => S.properties.find(x => x.id === id).state", pid)
                    check(tag + "declined without a reason works", pr == "declined", pr)
                    fr.evaluate("(id) => { api('/api/properties/' + id + '/reopen', {}).then(async () => { await loadState(); await loadProc(); }); }", pid); pg.wait_for_timeout(2000)
                pg.close()
            check("no page errors", not errs, errs)
            br.close()
    finally:
        srv.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print("all declined flows passed" if not fails else "FAILED: " + ", ".join(fails))
    sys.exit(1 if fails else 0)


main()
