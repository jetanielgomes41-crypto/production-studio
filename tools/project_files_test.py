"""V3.10.0: project page. Costs can be removed or unlinked, existing files are linked instead of copied, unclassified papers are found and classified,
the fee shows where it comes from, and no second invoice is offered once the whole fee is invoiced.
Usage: python3 tools/project_files_test.py"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(name, cond, info=""):
    print(("ok    " if cond else "FAIL  ") + name + ("" if cond else " -> " + str(info)[:300]))
    if not cond:
        fails.append(name)


def main():
    from PIL import Image, ImageDraw
    tmp = tempfile.mkdtemp(prefix="projfiles_")
    app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    foot = os.path.join(tmp, "OldFolder"); os.makedirs(os.path.join(foot, "Invoices"))
    def img(path, text):
        im = Image.new("RGB", (600, 800), "white"); ImageDraw.Draw(im).text((40, 40), text * 3, fill="black"); im.save(path)
    img(os.path.join(foot, "Invoices", "already.jpg"), "ALREADY IN ARCHIVE")      # same content as an archive document made below
    img(os.path.join(foot, "Invoices", "brand_new.jpg"), "BRAND NEW FILE")
    shutil.copy(os.path.join(foot, "Invoices", "already.jpg"), os.path.join(tmp, "src_income.jpg"))
    img(os.path.join(tmp, "src_unclass.jpg"), "UNCLASSIFIED"); img(os.path.join(tmp, "src_cost.jpg"), "COST ONE"); img(os.path.join(tmp, "src_cost2.jpg"), "COST TWO")
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time, json
sys.path.insert(0, %r)
import studio, arc_core
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Hotel film", "Chez Rosa Sarl", "", "EV-PROP-2026-0051", "1", "CHF")
con = arc_core.db(); cid = arc_core.first_company_id(con)
con.execute("UPDATE properties SET footage=? WHERE id=?", (%r, pid)); con.commit(); con.close()
T = %r
arc_core.file_document(T + "/src_unclass.jpg", {"family": "property", "property_id": pid, "doc_type": "prop_other", "doc_date": "2026-01-05", "note": "mystery"}, force=True)
arc_core.file_document(T + "/src_cost.jpg", {"family": "invoice", "kind": "expense", "doc_type": "invoice", "company_id": cid, "property_id": pid, "doc_date": "2026-01-06", "party_name": "Rent a Camera", "party_short": "Rent a Camera", "total": "120", "currency": "CHF", "number": "C1"}, force=True)
arc_core.file_document(T + "/src_cost2.jpg", {"family": "invoice", "kind": "expense", "doc_type": "invoice", "company_id": cid, "property_id": pid, "doc_date": "2026-01-07", "party_name": "Fuel Co", "party_short": "Fuel Co", "total": "60", "currency": "CHF", "number": "C2"}, force=True)
arc_core.file_document(T + "/src_income.jpg", {"family": "invoice", "kind": "income", "doc_type": "invoice", "company_id": cid, "doc_date": "2026-01-08", "party_name": "Chez Rosa Sarl", "party_short": "Chez Rosa Sarl", "total": "500", "currency": "CHF", "number": "INV1"}, force=True)
print("READY", pid, flush=True)
while True: time.sleep(1)
""" % (app, port, foot, tmp))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = "http://127.0.0.1:%d" % port
    pid = None
    t0 = time.time()
    while time.time() - t0 < 90:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            pid = int(l.split()[1]); break
    if not pid:
        print("FAIL  server did not start", srv.poll(), (srv.stdout.read() if srv.poll() is not None else "")[-1500:]); srv.terminate(); sys.exit(1)
    st = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"}
    urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(st).encode(), {"Content-Type": "application/json"}))
    aport = json.loads(urllib.request.urlopen(base + "/api/arc").read())["port"]
    A = "http://127.0.0.1:%d" % aport

    def api(path, body=None):
        r = urllib.request.urlopen(urllib.request.Request(A + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}), timeout=60)
        return json.loads(r.read())

    def apie(path, body=None):
        try:
            return 200, api(path, body)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def count_docs():
        con = sqlite3.connect(os.path.join(app, "data", "arc", "archive.db")) if False else None
    try:
        r = api("/api/properties/%d/files" % pid)
        names = {f["name"]: f for f in r["files"]}
        check("the project folder is scanned", set(names) == {"already.jpg", "brand_new.jpg"}, list(names))
        check("a file already in the archive is recognised by its content", names["already.jpg"]["doc"] and names["already.jpg"]["doc"]["party_name"] == "Chez Rosa Sarl", names["already.jpg"])
        check("a new file is shown as not in the archive", names["brand_new.jpg"]["doc"] is None)
        check("the unclassified paper is found", len(r["unclassified"]) == 1 and r["unclassified"][0]["note"] == "mystery", r["unclassified"])
        al = [a for a in api("/api/state").get("alerts", []) if a.get("kind") == "unclassified"] if True else []
        check("the Archive alerts mention the unclassified paper", len(al) == 1 and al[0]["n"] == 1, al)
        n_before = len(api("/api/docs?q=")["docs"] if isinstance(api("/api/docs?q="), dict) else api("/api/docs?q="))
        code, j = apie("/api/properties/%d/file-path" % pid, {"path": names["already.jpg"]["path"], "as": "income"})
        n_after = len(api("/api/docs?q=")["docs"] if isinstance(api("/api/docs?q="), dict) else api("/api/docs?q="))
        check("a file already in the archive is linked, not copied", code == 200 and j.get("linked") and n_after == n_before, (code, j, n_before, n_after))
        r = api("/api/properties/%d/files" % pid)
        check("the linked file now shows as linked", [f for f in r["files"] if f["name"] == "already.jpg"][0]["linked"])
        code, j = apie("/api/properties/%d/file-path" % pid, {"path": names["brand_new.jpg"]["path"], "as": "doc", "doc_type": "prop_other"})
        n3 = len(api("/api/docs?q=")["docs"] if isinstance(api("/api/docs?q="), dict) else api("/api/docs?q="))
        check("a new file is filed once", code == 200 and not j.get("linked") and n3 == n_after + 1, (code, j, n_after, n3))
        code, j = apie("/api/properties/%d/file-path" % pid, {"path": "/etc/passwd", "as": "doc"})
        check("a path outside the project folders is refused", code == 400, (code, j))
        un = api("/api/properties/%d/files" % pid)["unclassified"]
        types = api("/api/properties/%d/files" % pid)["types"]
        tk = [t["key"] for t in types if t["key"] not in ("prop_other",)][0]
        r = api("/api/properties/%d/classify" % pid, {"items": [{"doc_id": un[0]["id"], "doc_type": tk}]})
        check("classifying changes the type", r["n"] == 1 and not [u for u in api("/api/properties/%d/files" % pid)["unclassified"] if u["id"] == un[0]["id"] and not u.get("incomplete")], r)
        # unlink a cost keeps it in the archive
        d = api("/api/properties/%d" % pid) if False else None

        def mine():
            out = []
            for q in ("C1", "C2"):
                g = api("/api/docs?q=" + q); g = g["docs"] if isinstance(g, dict) else g
                out += [d for d in g if d.get("number") == q]
            return out

        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for w, h in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                tag = " (%dx%d)" % (w, h)
                pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(2500)
                fr = next(f for f in pg.frames if f != pg.main_frame)
                fr.evaluate("openProc(%d)" % pid); fr.wait_for_timeout(1800)
                txt = fr.inner_text("#procPage")
                check("the fee shows where it comes from" + tag, "EV-PROP-2026-0051" in txt, txt[:200])
                check("a fee lower than the invoices raises a notice" + tag, "probably wrong" in txt.lower() or "provavelmente" in txt.lower(), "")
                check("no second invoice is offered when the fee is fully invoiced" + tag, fr.locator("button", has_text="Make invoice").count() == 0 and fr.locator("button", has_text="Correct the fee").count() == 1, "")
                check("the header has a Files and links button" + tag, fr.locator("button", has_text="Files and links").count() == 1)
                # fee editor: clear
                fr.evaluate("feeEdit()"); fr.wait_for_timeout(500)
                check("the fee editor names the source" + tag, "EV-PROP-2026-0051" in fr.inner_text("#modalBox"), fr.inner_text("#modalBox")[:200])
                check("the fee editor can clear the fee" + tag, fr.locator("#modalBox button", has_text="Clear the fee").count() == 1)
                fr.evaluate("closeModal()")
                # costs: remove button is visible and offers unlink
                fr.evaluate("procTab = 'expenses'; renderProc()") if fr.evaluate("typeof procTab !== 'undefined'") else None
                fr.wait_for_timeout(400)
                rm = fr.locator("#procPage button[onclick*=costDocEdit]")
                for i in range(7):
                    if rm.count() >= 2: break
                    fr.evaluate("(()=>{const b=document.querySelectorAll('#procPage .step')[%d]; if(b) b.click();})()" % i); fr.wait_for_timeout(400)
                    rm = fr.locator("#procPage button[onclick*=costDocEdit]")
                check("every cost line has a visible Edit button" + tag, rm.count() >= 2, rm.count())
                unl = "C1"
                if w == 1366:
                    fr.evaluate("document.querySelector('#procPage tr[oncontextmenu^=costCtx]').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: 300, clientY: 300}))"); fr.wait_for_timeout(400)
                    menu = fr.inner_text("#ctxm").lower()
                    check("a cost line menu offers take out and remove" + tag, "take out of this project" in menu and "remove from archive" in menu, menu)
                    before = mine()
                    fr.evaluate("[...document.querySelectorAll('#ctxm button')].find(b => b.innerText.toLowerCase().includes('take out')).click()"); fr.wait_for_timeout(900)
                    after = mine()
                    gone = [d for d in before if d.get("property_id") == pid and [x for x in after if x["id"] == d["id"] and not x.get("property_id")]]
                    check("unlinking keeps the invoice in the archive but out of the project" + tag, len(after) == len(before) and len(gone) == 1, (before, after))
                    unl = gone[0]["number"] if gone else "C1"
                # link modal
                fr.evaluate("projFiles(%d, 'cost')" % pid); fr.wait_for_timeout(1200)
                check("Link an existing file opens on the archive search" + tag, fr.locator("#pfQ").count() == 1)
                fr.fill("#pfQ", unl if w == 1366 else "C1"); fr.evaluate("pfSearch()"); fr.wait_for_timeout(900)
                check("the search finds the archive invoice" + tag, w != 1366 or fr.locator("#modalBox table tbody tr").count() >= 1, fr.inner_text("#modalBox")[:200])
                if w == 1366:
                    fr.evaluate("pfLink(0)"); fr.wait_for_timeout(1000)
                    after2 = mine()
                    check("Link puts it back in the project without a copy" + tag, len(after2) == len(before) and all(d.get("property_id") == pid for d in after2 if d["number"] == unl), after2)
                fr.evaluate("document.getElementById('mNo').click()"); fr.wait_for_timeout(500)
                # task form: link an existing file to a task without a copy
                c2 = [d for d in mine() if d["number"] == "C2"][0]
                api("/api/properties/%d/unlink" % pid, {"doc_id": c2["id"]})
                fr.evaluate("loadProc()"); fr.wait_for_timeout(800)
                fr.evaluate("taskForm()"); fr.wait_for_timeout(500)
                check("the task form offers Link an existing file" + tag, fr.locator("#tkFileB").count() == 1)
                fr.fill("#tkT", "Check the receipt")
                fr.evaluate("document.getElementById('tkFileB').click()"); fr.wait_for_timeout(1200)
                fr.fill("#pfQ", "C2"); fr.evaluate("pfSearch()"); fr.wait_for_timeout(900)
                nd = len(mine())
                fr.evaluate("pfLink(0)"); fr.wait_for_timeout(1500)
                check("after linking, the task form returns with the file chosen" + tag, fr.locator("#tkK").count() == 1 and fr.evaluate("document.getElementById('tkK').value") == "doc" and fr.evaluate("document.getElementById('tkT').value") == "Check the receipt", "")
                fr.evaluate("document.getElementById('tkSave').click()"); fr.wait_for_timeout(1200)
                tk = api("/api/properties/%d" % pid)["tasks"]
                check("the task is saved linked to that file, no copy made" + tag, any(x["title"] == "Check the receipt" and x["link_kind"] == "doc" and x["link_id"] for x in tk) and len(mine()) == nd, tk[-1:] )
                pg.close()
            check("no script errors", not errs, errs[:3])
            br.close()
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
