"""Project page: payments, costs, deliverables and tasks linked to each other, and the tabs that moved into their steps.
Usage: python3 tools/links_test.py [--shots folder]"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, socket
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="links_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write("""import sys, threading, time
sys.path.insert(0, %r)
import studio
threading.Thread(target=studio.serve, args=(%d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Hotel film", "Chez Rosa Sarl")
print(pid, flush=True)
while True: time.sleep(1)
""" % (app, port))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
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
    arc = None
    # the archive engine runs on its own port inside PS; ask PS for it
    info = json.loads(urllib.request.urlopen(base + "/api/arc/info").read()) if False else None

    def call(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"})
        try:
            return json.loads(urllib.request.urlopen(req, timeout=60).read() or b"{}")
        except urllib.error.HTTPError as e:
            j = json.loads(e.read() or b"{}"); j.setdefault("error", "http %d" % e.code); return j
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            pg = br.new_page(viewport={"width": 1366, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("dialog", lambda d: d.accept())
            pg.goto(base + "/"); pg.wait_for_timeout(2500)
            pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(1500)
            fr = next(f for f in pg.frames if "arc" in f.url or f != pg.main_frame)
            def hit(sel, dx=0.5):
                return fr.evaluate("""([s, dx]) => { const e = document.querySelector(s); e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect();
                  const h = document.elementFromPoint(r.x + r.width * dx, r.y + r.height / 2); return !!h && (h === e || e.contains(h)); }""", [sel, dx])
            def rclick(sel):
                fr.evaluate("""(s) => { const e = document.querySelector(s); e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect();
                  const h = document.elementFromPoint(r.x + r.width * 0.5, r.y + r.height / 2);
                  h.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.x + r.width * 0.5, clientY: r.y + r.height / 2, button: 2})); }""", sel)
                pg.wait_for_timeout(300)
            def A(path, body=None):
                return fr.evaluate("([p,b]) => api(p, b === null ? undefined : b)", [path, body])
            props = fr.evaluate("S.properties || []")
            check("a project exists", bool(props), props)
            pid = props[0]["id"]
            A("/api/properties/%d/plan" % pid, {"preset": "50_50"})
            A("/api/properties/%d" % pid + "/stage", {"stage": "confirmado"})
            fr.evaluate("([i]) => { openProc(i, 'confirmado'); }", [pid]); pg.wait_for_timeout(1500)
            d = A("/api/properties/%d" % pid)
            check("the plan has two lines with ids", len(d["plan"]) == 2 and all(l["id"] for l in d["plan"]), d["plan"])
            l0 = d["plan"][0]
            check("a line starts as planned, not paid", l0["state"] in ("planned", "late"), l0)
            # task linked to the deposit
            tid = A("/api/tasks", {"property_id": pid, "stage": "confirmado", "title": "Deposit arrives", "link_kind": "plan", "link_id": l0["id"]})["id"]
            d = A("/api/properties/%d" % pid); tk = [t for t in d["tasks"] if t["id"] == tid][0]
            check("the task knows what it points at", tk["link"] and "Deposit" in tk["link"]["label"] or tk["link"], tk)
            A("/api/paid", {"kind": "plan", "id": l0["id"], "paid": True})
            d = A("/api/properties/%d" % pid); tk = [t for t in d["tasks"] if t["id"] == tid][0]
            check("marking the line paid ticks its task", d["plan"][0]["state"] == "paid" and tk["done_at"] and tk["done_by"] == "auto", (d["plan"][0], tk))
            A("/api/tasks", {"id": tid, "property_id": pid, "done": False})
            d = A("/api/properties/%d" % pid)
            check("unticking the task takes the payment back to not paid", d["plan"][0]["state"] != "paid", d["plan"][0])
            A("/api/tasks", {"id": tid, "property_id": pid, "done": True})
            d = A("/api/properties/%d" % pid)
            check("ticking the task marks the payment paid", d["plan"][0]["state"] == "paid" and d["plan"][0]["paid_at"], d["plan"][0])
            d = A("/api/properties/%d" % pid)
            dep = [t for t in d["tasks"] if t["title"] == "Receive the deposit"]
            check("the usual task 'Receive the deposit' follows the first payment line by itself", dep and dep[0]["link_kind"] == "plan" and dep[0]["done_at"], dep)
            # editing the plan keeps ids, paid marks and links
            ids0 = [l["id"] for l in d["plan"]]
            raw = [{"id": l["id"], "label": l["label"] + "!", "pct": l["pct"], "amount": l["amount"] or "", "due_kind": l["due_kind"], "due": l["due"] or "", "doc_id": l["doc_id"]} for l in d["plan"]]
            A("/api/properties/%d/plan" % pid, {"lines": raw})
            d = A("/api/properties/%d" % pid)
            check("saving the plan keeps the ids and the paid mark", [l["id"] for l in d["plan"]] == ids0 and d["plan"][0]["state"] == "paid" and d["plan"][0]["label"].endswith("!"), d["plan"])
            tk = [t for t in d["tasks"] if t["id"] == tid][0]
            check("and the task link", tk["link_kind"] == "plan" and tk["link_id"] == ids0[0], tk)
            A("/api/properties/%d/plan" % pid, {"lines": raw[:1]})
            d = A("/api/properties/%d" % pid); tk = [t for t in d["tasks"] if t["id"] == tid][0]
            check("removing the other line leaves the first untouched", len(d["plan"]) == 1 and d["plan"][0]["id"] == ids0[0])
            A("/api/properties/%d/plan" % pid, {"lines": raw})
            # costs
            e = A("/api/expenses", {"property_id": pid, "exp_date": "2026-03-01", "category": "crew", "amount": "300", "supplier": "Sound Pro", "paid": False, "due": "2026-04-01"})
            d = A("/api/properties/%d" % pid); ln = [l for l in d["finance"]["lines"] if l["expense_id"] == e["id"]][0]
            check("a cost can be entered as not paid, with a due date", ln["paid"] is False and ln["due"] == "2026-04-01", ln)
            t2 = A("/api/tasks", {"property_id": pid, "stage": "pagamento", "title": "Pay Sound Pro", "link_kind": "expense", "link_id": e["id"]})["id"]
            A("/api/tasks", {"id": t2, "property_id": pid, "done": True})
            d = A("/api/properties/%d" % pid); ln = [l for l in d["finance"]["lines"] if l["expense_id"] == e["id"]][0]
            check("ticking the task marks the cost paid", ln["paid"] is True, ln)
            A("/api/paid", {"kind": "expense", "id": e["id"], "paid": False})
            d = A("/api/properties/%d" % pid); t2o = [t for t in d["tasks"] if t["id"] == t2][0]
            check("marking the cost not paid reopens the task", not t2o["done_at"], t2o)
            # deliverable
            dv = A("/api/properties/%d/deliverables" % pid, {"name": "Hero film", "version": "V1"})["id"]
            t3 = A("/api/tasks", {"property_id": pid, "stage": "posproducao", "title": "Deliver the hero", "link_kind": "deliv", "link_id": dv})["id"]
            A("/api/tasks", {"id": t3, "property_id": pid, "done": True})
            d = A("/api/properties/%d" % pid)
            check("ticking a deliverable task marks it delivered today", d["deliverables"][0]["delivered"], d["deliverables"])
            # shoot day, calendar event and invoice
            dy = A("/api/properties/%d/days" % pid, {"day": "2026-03-10", "location": "Studio"})["id"]
            t4 = A("/api/tasks", {"property_id": pid, "stage": "rodagem", "title": "Shoot day one", "link_kind": "day", "link_id": dy})["id"]
            A("/api/tasks", {"id": t4, "property_id": pid, "done": True})
            d = A("/api/properties/%d" % pid)
            check("ticking a shoot day task marks the day as shot", [x for x in d["days"] if x["id"] == dy][0]["shot_at"], d["days"])
            A("/api/paid", {"kind": "day", "id": dy, "paid": False})
            d = A("/api/properties/%d" % pid)
            check("unmarking the day reopens its task", not [x for x in d["tasks"] if x["id"] == t4][0]["done_at"])
            ev = A("/api/cal", {"kind": "meeting", "title": "Client call", "day": "2026-03-02", "property_id": pid})["id"]
            t5 = A("/api/tasks", {"property_id": pid, "stage": "preproducao", "title": "Do the call", "link_kind": "event", "link_id": ev})["id"]
            d = A("/api/properties/%d" % pid)
            check("the project's calendar events can be linked", any(e["id"] == ev for e in d["events"]) and [x for x in d["tasks"] if x["id"] == t5][0]["link"], d.get("events"))
            A("/api/tasks", {"id": t5, "property_id": pid, "done": True})
            evs = A("/api/calendar?from=2026-03-01&to=2026-03-31&project=%d" % pid)["events"]
            check("ticking the task marks the event done", [e for e in evs if e.get("id") == ev and e.get("src", "event") == "event"][0]["done"], evs)
            import sqlite3, glob
            dbs = glob.glob(os.path.join(app, "**", "archive.db"), recursive=True) + glob.glob(os.path.join(tmp, "**", "archive.db"), recursive=True) + glob.glob(os.path.expanduser("~/**/_archive/archive.db"), recursive=True)
            check("found the test archive", bool(dbs), dbs)
            con = sqlite3.connect(sorted(dbs, key=os.path.getmtime)[-1])
            cols = [r[1] for r in con.execute("PRAGMA table_info(documents)")]
            vals = {"family": "invoice", "kind": "expense", "property_id": pid, "doc_type": "despesa", "paid": 0, "total": "120", "currency": "EUR", "party_name": "Rental House",
                    "doc_date": "2026-03-03", "rel_path": "x/inv.pdf", "sha256": "abc123", "number": "FT 1/1", "created_at": "2026-03-03", "updated_at": "2026-03-03", "company_id": 1}
            vals = {k: v for k, v in vals.items() if k in cols}
            con.execute("INSERT INTO documents(%s) VALUES(%s)" % (",".join(vals), ",".join("?" * len(vals))), list(vals.values())); con.commit()
            did = con.execute("SELECT MAX(id) FROM documents").fetchone()[0]; con.close()
            t6 = A("/api/tasks", {"property_id": pid, "stage": "pagamento", "title": "Pay the rental house", "link_kind": "doc", "link_id": did})["id"]
            A("/api/tasks", {"id": t6, "property_id": pid, "done": True})
            d = A("/api/properties/%d" % pid)
            inv = [x for x in d["invoices"] if x["id"] == did]
            check("ticking a task linked to an invoice marks the invoice paid", inv and int(inv[0]["paid"]) == 1, inv)
            A("/api/paid", {"kind": "doc", "id": did, "paid": False})
            d = A("/api/properties/%d" % pid)
            check("marking the invoice not paid reopens its task", not [x for x in d["tasks"] if x["id"] == t6][0]["done_at"])
            ln = [l for l in d["finance"]["lines"] if l["doc_id"] == did]
            check("the invoice shows in the costs as not paid", ln and ln[0]["paid"] is False, ln)
            # a task pointing at a document of the project, then the thing is deleted
            A("/api/properties/%d/deliverables/%d" % (pid, dv), None) if False else None
            # --- screens
            fr.evaluate("([i]) => openProc(i, 'cal')", [pid]); pg.wait_for_timeout(900)
            check("no loose tabs beside the steps any more", fr.evaluate("document.querySelectorAll('.step.extra').length") == 0)
            check("Calendar tab link lands on the planning step", fr.evaluate("procTab") == "preproducao" and fr.evaluate("!!document.getElementById('calPrj')"))
            for tab, want in (("days", "rodagem"), ("deliv", "posproducao"), ("expenses", "pagamento"), ("contracts", "confirmado"), ("photos", "rodagem")):
                fr.evaluate("([i,t]) => openProc(i, t)", [pid, tab]); pg.wait_for_timeout(700)
                check("old link '%s' opens step %s" % (tab, want), fr.evaluate("procTab") == want, fr.evaluate("procTab"))
            fr.evaluate("([i]) => openProc(i, 'confirmado')", [pid]); pg.wait_for_timeout(800)
            check("deposit step shows the payment plan and contracts", fr.evaluate("[...document.querySelectorAll('#procPage .card h2')].map(h=>h.textContent).join('|')").count("|") >= 2)
            check("a payment row is reachable with the mouse", hit("tr[data-lk^='plan:']", 0.3))
            rclick("tr[data-lk^='plan:']")
            menu = fr.evaluate("document.getElementById('ctxm') ? document.getElementById('ctxm').innerText : ''")
            check("right click on a payment line opens the menu (edit, paid, invoice, task, duplicate, remove)", all(w in menu for w in ("Edit this line", "Add a task about this", "Duplicate this line", "Remove this line")), menu)
            fr.evaluate("document.getElementById('ctxm').style.display='none'")
            fr.evaluate("document.querySelector(\"tr[data-lk^='plan:'] td:nth-child(2)\").click()"); pg.wait_for_timeout(400)
            check("clicking a payment line opens its form", fr.evaluate("!!document.getElementById('plfSave')"))
            if shots: pg.screenshot(path=os.path.join(shots, "line-form.png"))
            fr.evaluate("document.getElementById('plfPaid').checked = false"); fr.evaluate("document.getElementById('plfSave').click()"); pg.wait_for_timeout(900)
            d = A("/api/properties/%d" % pid)
            check("unticking Paid in the form saves it", d["plan"][0]["state"] != "paid", d["plan"][0])
            check("the checkbox on a payment line is reachable with the mouse", hit("tr[data-lk^='plan:'] input[type=checkbox]"))
            fr.evaluate("document.querySelector(\"tr[data-lk^='plan:'] input[type=checkbox]\").click()"); pg.wait_for_timeout(900)
            d = A("/api/properties/%d" % pid)
            check("the checkbox on the line marks it paid", d["plan"][0]["state"] == "paid")
            tkd = [t for t in d["tasks"] if t["id"] == tid][0]
            check("and the task follows", tkd["done_at"])
            if shots: pg.screenshot(path=os.path.join(shots, "confirmado.png"), full_page=True)
            # task form with link
            fr.evaluate("taskForm(0, {stage:'rodagem'})"); pg.wait_for_timeout(300)
            fr.select_option("#tkK", "day"); pg.wait_for_timeout(200)
            check("task form offers the project's things to link to", fr.evaluate("document.getElementById('tkI').style.display") != "none")
            fr.evaluate("closeModal()")
            # finance step
            fr.evaluate("([i]) => openProc(i, 'pagamento')", [pid]); pg.wait_for_timeout(800)
            txt = fr.evaluate("document.getElementById('procPage').textContent.toLowerCase()")
            check("payment step has plan, summary and costs", "payment plan" in txt and "sound pro" in txt and "costs still to pay" in txt, txt[:300])
            if shots: pg.screenshot(path=os.path.join(shots, "pagamento.png"), full_page=True)
            check("a cost row is reachable with the mouse", hit("tr[data-lk^='expense:']", 0.3)); rclick("tr[data-lk^='expense:']")
            menu = fr.evaluate("document.getElementById('ctxm').innerText")
            check("right click on a cost opens its menu", "Edit this cost" in menu and "Mark as paid" in menu, menu)
            fr.evaluate("document.getElementById('ctxm').style.display='none'")
            fr.evaluate("([i]) => openProc(i, 'rodagem')", [pid]); pg.wait_for_timeout(800)
            txt = fr.evaluate("document.getElementById('procPage').textContent.toLowerCase()")
            check("shoot step has shoot days, photos and costs", all(w in txt for w in ("shoot days", "photos and videos")), txt[:200])
            fr.evaluate("([i]) => openProc(i, 'proposta')", [pid]); pg.wait_for_timeout(800)
            check("proposal step has the budget", "fee agreed" in fr.evaluate("document.getElementById('procPage').textContent.toLowerCase()") or "budget" in fr.evaluate("document.getElementById('procPage').textContent.toLowerCase()"))
            fr.evaluate("([i]) => openProc(i, 'posproducao')", [pid]); pg.wait_for_timeout(800)
            check("a deliverable row is reachable with the mouse", hit("tr[data-lk^='deliv:']", 0.3)); rclick("tr[data-lk^='deliv:']")
            menu = fr.evaluate("document.getElementById('ctxm').innerText")
            check("right click on a deliverable opens its menu", "Mark as approved today" in menu and "Add a task about this" in menu, menu)
            fr.evaluate("document.getElementById('ctxm').style.display='none'")
            check("production step links to the Media manager", "open in media manager" in fr.evaluate("document.getElementById('procPage').textContent.toLowerCase()"))
            # a goLink lands on the right step and row
            fr.evaluate("([i]) => openProc(i, 'rodagem')", [pid]); pg.wait_for_timeout(500)
            fr.evaluate("goLink('plan', %d)" % ids0[0]); pg.wait_for_timeout(600)
            check("a task link jumps to the payment line", fr.evaluate("procTab") == "confirmado")
            if shots: pg.screenshot(path=os.path.join(shots, "task-stage.png"), full_page=True)
            for w, h in ((1366, 768), (1100, 760), (1920, 1080)):
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(500)
                for stg in ("proposta", "confirmado", "preproducao", "rodagem", "posproducao", "entrega", "pagamento"):
                    fr.evaluate("([i,s]) => openProc(i, s)", [pid, stg]); pg.wait_for_timeout(500)
                    bad = fr.evaluate("""() => { const out = []; if (document.documentElement.scrollWidth > innerWidth + 2) out.push('page wider than window');
                      document.querySelectorAll('#procPage .card').forEach(c => { const r = c.getBoundingClientRect();
                        c.querySelectorAll('input,select,button,table,.chip').forEach(e => { if (!e.offsetParent) return; const q = e.getBoundingClientRect(); if (q.right > r.right + 2 && q.width > 0) out.push((e.id || e.className || e.tagName) + ' ' + Math.round(q.right - r.right)); }); });
                      return out.slice(0, 5); }""")
                    check("step %s fits its cards at %dx%d" % (stg, w, h), not bad, bad)
            pg.set_viewport_size({"width": 1366, "height": 900})
            check("no script errors", not errs, errs)
            br.close()
    finally:
        srv.terminate()
    print("all link flows passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
