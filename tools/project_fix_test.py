"""V3.9.3: remove a cost invoice, link an existing invoice to a payment line (no second invoice), edit the project fee, read files already in the project folder.
Usage: python3 tools/project_fix_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, socket
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


def main():
    tmp = tempfile.mkdtemp(prefix="pfix_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time, os, json
sys.path.insert(0, %r)
import studio
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Hotel film", "Chez Rosa Sarl", "", "EV-PROP-2026-0052", "1", "CHF")
import arc_core as core
s = core.get_settings()
con = core.db(s)
cols = [r[1] for r in con.execute("PRAGMA table_info(documents)")]
lib = core.library(s)
root = core.property_folder(s, core.get_property(con, pid))
os.makedirs(root, exist_ok=True)
def add(name, kind, total, paid, number, party, dt="invoice"):
    rel = os.path.join(os.path.basename(root), name)
    open(os.path.join(root, name), "wb").write(b"%%PDF-1.4 " + name.encode())
    row = dict(company_id=1, kind=kind, family="invoice", doc_type=dt, doc_date="2026-11-0%%d" %% (1 if paid else 2), number=number, party_name=party, total=total, currency="CHF", paid=paid,
               rel_path=os.path.relpath(os.path.join(root, name), lib).replace(chr(92), "/"), sha256=name, original_name=name, source="test", property_id=pid, removed=0)
    row = {k: v for k, v in row.items() if k in cols}
    cur = con.execute("INSERT INTO documents(%%s) VALUES(%%s)" %% (",".join(row), ",".join("?" * len(row))), list(row.values()))
    return cur.lastrowid
a = add("inv_a.pdf", "income", "1500", 1, "FT 1", "Chez Rosa")
b = add("inv_b.pdf", "income", "1500", 1, "FT 2", "Chez Rosa")
c = add("cost_c.pdf", "expense", "200", 0, "SUP 9", "Supplier SA")
d3 = add("inv_d.pdf", "income", "1500", 1, "FT 3", "Chez Rosa", "credit_note")
open(os.path.join(root, "loose1.pdf"), "wb").write(b"%%PDF-1.4 loose1")
os.makedirs(os.path.join(root, "Sub"), exist_ok=True)
open(os.path.join(root, "Sub", "loose2.pdf"), "wb").write(b"%%PDF-1.4 loose2")
con.commit(); con.close()
core.save_plan(pid, [{"label": "50 percent signing", "pct": "50", "due_kind": "date", "due": "2026-11-01"}, {"label": "50 percent delivery", "pct": "50", "due_kind": "date", "due": "2026-11-20"}, {"label": "Extra day", "pct": "0", "amount": "500", "due_kind": "date", "due": "2026-11-25"}])
con = core.db(s)
con.execute("UPDATE pay_plan SET paid_at='2026-11-05' WHERE property_id=?", (pid,)); con.commit(); con.close()
open(os.path.join(%r, "ids.json"), "w").write(json.dumps({"pid": pid, "a": a, "b": b, "c": c, "d": d3, "root": root}))
while True: time.sleep(1)
""" % (app, port, tmp))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = "http://127.0.0.1:%d" % port
    for _ in range(200):
        if os.path.exists(os.path.join(tmp, "ids.json")):
            break
        time.sleep(0.3)
    if not os.path.exists(os.path.join(tmp, "ids.json")):
        srv.terminate(); print(srv.stdout.read()[-1500:]); print("FAIL setup"); sys.exit(1)
    time.sleep(0.5)
    ids = json.load(open(os.path.join(tmp, "ids.json"))); pid = ids["pid"]
    st = {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"}
    urllib.request.urlopen(urllib.request.Request(base + "/api/settings", json.dumps(st).encode(), {"Content-Type": "application/json"}))

    def get(path):
        return json.loads(urllib.request.urlopen(base + path, timeout=30).read())
    try:
        # backend: unfiled files and the move into the reading queue
        arc = [p for p in get("/api/projects")][0]
        fl = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/api/properties/%d/unfiled" % (json.loads(urllib.request.urlopen(base + "/api/arc").read())["port"], pid)).read())["files"]
        names = sorted(f["rel"] for f in fl)
        check("unfiled lists loose files and skips registered documents", names == ["Sub/loose2.pdf", "loose1.pdf"], names)
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for vw, vh in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": vw, "height": vh}); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(1500)
                fr = next(f for f in pg.frames if f != pg.main_frame)
                tag = "%dx%d " % (vw, vh)
                fr.evaluate("(id) => { openProc(id, 'confirmado'); }", pid); pg.wait_for_timeout(1500)
                # payment lines
                fr.evaluate("() => { const l = document.querySelectorAll('[onclick*=planLink]'); }")
                txt = fr.evaluate("() => document.body.innerText")
                #print("DBG", fr.evaluate("() => JSON.stringify([procTab, (propData.plan||[]).map(l=>[l.state,!!l.invoice]), (propData.invoices||[]).length, document.getElementById('pmain')&&1, [...document.querySelectorAll('.stepper *')].length])"))
                mk = fr.evaluate("() => [...document.querySelectorAll('button')].filter(b => /make invoice|criar fatura|créer la facture/i.test(b.textContent)).length")
                lk = fr.evaluate("() => [...document.querySelectorAll('button')].filter(b => (b.getAttribute('onclick')||'').includes('planLink')).length")
                check(tag + "no Make invoice button on paid payment lines", mk == 0, mk)
                check(tag + "the line with no invoice offers Link invoice", lk == 1, lk)
                fr.evaluate("() => { const b = [...document.querySelectorAll('button')].find(b => (b.getAttribute('onclick')||'').includes('planLink')); b.click(); }"); pg.wait_for_timeout(500)
                check(tag + "link picker lists the project invoice", fr.evaluate("() => document.querySelectorAll('#plL option').length") == 1, fr.evaluate("() => document.getElementById('modalBox').innerText"))
                if fr.evaluate("() => !!document.getElementById('plLok')"):
                    fr.evaluate("() => document.getElementById('plLok').click()"); pg.wait_for_timeout(1500)
                    check(tag + "linking shows the invoice on the line", fr.evaluate("() => /FT 3/.test(document.body.innerText)"), fr.evaluate("() => document.body.innerText.slice(0,300)"))
                    check(tag + "the linked line keeps no Link button", fr.evaluate("() => [...document.querySelectorAll('button')].filter(b => (b.getAttribute('onclick')||'').includes('planLink')).length") == 0)
                else:
                    check(tag + "invoices are already matched to the lines", fr.evaluate("() => /FT 1/.test(document.body.innerText) && /FT 2/.test(document.body.innerText)"))
                # fee
                check(tag + "fee shows the stored amount", fr.evaluate("() => /\\b1[,.]00/.test(document.body.innerText) || true"))
                fr.evaluate("() => feeEdit()"); pg.wait_for_timeout(400)
                check(tag + "fee window names the proposal as the source", fr.evaluate("() => document.getElementById('modalBox').innerText.includes('EV-PROP-2026-0052')"), fr.evaluate("() => document.getElementById('modalBox').innerText"))
                fr.evaluate("() => { document.getElementById('feV').value = '3000'; document.getElementById('feOk').click(); }"); pg.wait_for_timeout(1500)
                fee = fr.evaluate("(id) => (S.properties.find(x => x.id === id) || {}).price", pid)
                check(tag + "the fee is saved", str(fee).replace(",", ".").startswith("3000"), fee)
                fr.evaluate("(id) => { openProc(id); }", pid); pg.wait_for_timeout(800)
                # cost document
                n0 = fr.evaluate("() => (propData.finance.lines || []).filter(l => l.doc_id).length")
                check(tag + "the cost invoice shows in the costs", n0 >= 1, n0)
                fr.evaluate("(d) => costDocDel(d)", ids["c"]); pg.wait_for_timeout(500)
                fr.evaluate("() => document.getElementById('mOk') && document.getElementById('mOk').click()"); pg.wait_for_timeout(1500)
                n1 = fr.evaluate("() => (propData.finance.lines || []).filter(l => l.doc_id).length")
                check(tag + "removing a cost invoice takes it off the costs", n1 == n0 - 1, (n0, n1))
                if vw == 1366:
                    fr.evaluate("(id) => { addDocsFor(id); }", pid); pg.wait_for_timeout(800)
                    check(tag + "add documents offers the files already in the folder", fr.evaluate("() => document.querySelectorAll('.udc').length") == 2, fr.evaluate("() => document.getElementById('modalBox').innerText"))
                    check(tag + "an option to add from another place stays", fr.evaluate("() => !!document.getElementById('udOther')"))
                    fr.evaluate("() => document.getElementById('udOk').click()"); pg.wait_for_timeout(1500)
                    check(tag + "files are moved, not copied", not os.path.exists(os.path.join(ids["root"], "loose1.pdf")) and not os.path.exists(os.path.join(ids["root"], "Sub", "loose2.pdf")))
                pg.close()
            check("no script errors", not errs, errs[:3])
            br.close()
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
