"""V3.11.0 features through the archive API: leads, acceptance and signed copies, time and mileage, templates, crew and gear, call sheet fill,
overdue invoices and reminders, recurring billing, bank statement, cash view and profit report.
Usage: python3 tools/features_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket
from datetime import date, timedelta
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:500]))
    if not c:
        fails.append(n)


CHILD = r'''
import sys, threading, time
sys.path.insert(0, %(app)r)
import studio, arc_core
from decimal import Decimal
arc_core.FX_FETCH = lambda cur, day: (Decimal({"CHF": "0.9300"}[cur]), day)
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
pid = studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0051", "3000", "EUR")
pid2 = studio.arc_new_project("Podcast", "Cafe Rosa", "", "EV-PROP-2026-0052", "1000", "EUR")
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
from reportlab.pdfgen import canvas
T = %(tmp)r
def doc(name, **k):
    c = canvas.Canvas(T + "/" + name + ".pdf"); c.drawString(60, 800, name); c.save()
    d = {"family": "invoice", "doc_type": "invoice", "company_id": cid, "currency": "EUR"}; d.update(k)
    return arc_core.file_document(T + "/" + name + ".pdf", d, force=True)
old = (__import__("datetime").date.today() - __import__("datetime").timedelta(days=60)).isoformat()
doc("inv1", kind="income", property_id=pid, party_name="Hotel Bellevue SA", number="FT 2026/1", doc_date=old, total="1230.00")
doc("inv2", kind="income", property_id=pid2, party_name="Cafe Rosa", number="FT 2026/2", doc_date=__import__("datetime").date.today().isoformat(), total="500.00")
doc("cost1", kind="expense", property_id=pid, party_name="Rent a Camera", number="R1", doc_date=old, total="200.00")
print("READY", pid, pid2, flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="ft_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "tmp": tmp})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pid = pid2 = None; t0 = time.time()
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            pid, pid2 = int(l.split()[1]), int(l.split()[2]); break
        if not l and srv.poll() is not None:
            break
        if "Traceback" in l or "Error" in l: print("  child:", l.strip()[:200])
    if not pid:
        print("FAIL  server did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(b, p, body=None, method=None):
        r = urllib.request.Request(b + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        rq(base, "/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"})
        ab = "http://127.0.0.1:%d" % rq(base, "/api/arc")[1]["port"]
        A = lambda p, b=None, m=None: rq(ab, p, b, m)
        today = date.today()
        # ---- leads
        c, r = A("/api/leads/save", {"company": ""})
        check("a lead needs a company", c == 400, (c, r))
        c, r = A("/api/leads/save", {"company": "Hotel Bellevue SA", "contact": "Anne Morel", "email": "anne@bellevue.ch", "language": "fr", "market": "CH", "source": "visual audit", "value": "3000"})
        lid = r.get("id")
        check("a lead is saved as New", c == 200 and lid, (c, r))
        A("/api/leads/%d/log" % lid, {"kind": "email", "text": "First email sent"})
        L = A("/api/leads/%d" % lid)[1]
        check("an email moves a new lead to Contacted and sets a follow-up in 7 days", L["status"] == "contacted" and L["next_follow"] == (today + timedelta(days=7)).isoformat() and L["last_contact"] == today.isoformat(), L)
        A("/api/leads/save", dict(L, next_follow=(today - timedelta(days=1)).isoformat()))
        ls = A("/api/leads")[1]["leads"]
        check("a follow-up in the past is marked due", ls and ls[0]["due"], ls)
        al = [a for a in A("/api/state")[1].get("alerts", []) if a["kind"] == "followup"]
        check("the follow-up shows in the alerts", al and al[0]["count"] == 1, al)
        d = A("/api/leads/%d/draft" % lid)[1]
        check("the follow-up draft is written in the lead's language, with the name and no placeholder", "Bonjour Anne Morel" in d["body"] and "{" not in d["body"] and d["to"] == "anne@bellevue.ch" and "—" not in d["body"], d)
        A("/api/leads/%d/log" % lid, {"kind": "reply", "text": "They answered"})
        check("a reply moves the lead to Replied", A("/api/leads/%d" % lid)[1]["status"] == "replied")
        A("/api/leads/%d/link" % lid, {"property_id": pid})
        check("linking a proposal sets the lead to Proposal and clears the follow-up", A("/api/leads/%d" % lid)[1]["status"] == "proposal" and not A("/api/leads/%d" % lid)[1]["next_follow"])
        # ---- acceptance
        c, a0 = A("/api/properties/%d/acceptance" % pid)
        check("before acceptance nothing is accepted and the agreement and plan are still to make", not a0["accepted_at"] and a0["need"]["agreement"] and a0["need"]["plan"], a0)
        A("/api/properties/%d/valid" % pid, {"day": (today - timedelta(days=2)).isoformat()})
        check("a proposal past its validity is expired and alerts", A("/api/properties/%d/acceptance" % pid)[1]["expired"] and [a for a in A("/api/state")[1]["alerts"] if a["kind"] == "proposal"])
        a1 = A("/api/properties/%d/accept" % pid, {})[1]
        P = A("/api/properties/%d" % pid)[1]["property"]
        check("accepting confirms the project and writes the date", a1["accepted_at"] == today.isoformat() and P["stage"] == "confirmado", (a1, P.get("stage")))
        check("an accepted proposal is no longer expired", not a1["expired"])
        check("the linked lead is won", A("/api/leads/%d" % lid)[1]["status"] == "won")
        A("/api/properties/%d/accept" % pid, {"undo": True})
        check("the acceptance can be undone", not A("/api/properties/%d/acceptance" % pid)[1]["accepted_at"])
        # signed copy
        docs = A("/api/properties/%d" % pid)[1]
        # ---- time and mileage
        A("/api/settings", {"hourly_rate": "40", "km_rate": "0.40"})
        c, r = A("/api/properties/%d/time" % pid, {"day": today.isoformat(), "hours": "0"})
        check("zero hours are refused", c == 400, (c, r))
        A("/api/properties/%d/time" % pid, {"day": today.isoformat(), "hours": "2,5", "kind": "edit", "note": "rough cut"})
        A("/api/properties/%d/time" % pid, {"day": today.isoformat(), "hours": "5"})
        A("/api/trips/save", {"property_id": pid, "day": today.isoformat(), "from_place": "Geneva", "to_place": "Lausanne", "km": "65", "round_trip": True})
        F = A("/api/properties/%d" % pid)[1]["finance"]
        check("time is counted in hours and value (7.5 h x 40)", F["time"]["hours"] == 7.5 and F["time"]["value"] == 300, F["time"])
        check("a round trip counts twice at the km rate (130 km x 0.40)", F["trips"]["km"] == 130 and F["trips"]["value"] == 52, F["trips"])
        check("the margin after time and mileage is the margin minus both", abs(F["margin_net"] - (F["margin"] - 300 - 52)) < 0.01, F)
        tl = A("/api/trips?year=%d" % today.year)[1]
        check("the mileage list totals the km and the value", tl["km"] == 130 and tl["value"] == 52 and tl["trips"][0]["ref"], tl)
        csvr = urllib.request.urlopen(ab + "/api/trips.csv?year=%d" % today.year).read().decode("utf-8")
        check("the mileage CSV has the trip and the total", "Geneva" in csvr and "130" in csvr and csvr.count("\n") >= 3, csvr)
        c, r = A("/api/trips/save", {"day": today.isoformat(), "km": "-3"})
        check("a trip without distance is refused", c == 400)
        # ---- crew, gear, template, call sheet fill
        A("/api/crew/save", {"name": "Marc Dupont", "role": "Sound", "phone": "+41 79 000 00 00", "kit": "Zoom F6"})
        A("/api/gear/save", {"name": "FX6 body", "kit": "Interview kit", "qty": 1})
        A("/api/gear/save", {"name": "Sennheiser MKH", "kit": "Interview kit", "qty": 2})
        check("crew and gear are saved", len(A("/api/crew")[1]["crew"]) == 1 and len(A("/api/gear")[1]["gear"]) == 2)
        A("/api/properties/%d/days" % pid, {"day": (today + timedelta(days=10)).isoformat(), "location": "Hotel Bellevue, Geneva", "call_time": "08:00", "crew": [{"name": "Marc Dupont", "role": "Sound"}]})
        A("/api/properties/%d/deliverables" % pid, {"name": "Hero film 90s", "rounds_incl": 2})
        A("/api/properties/%d/plan" % pid, {"preset": "50_50"})
        A("/api/properties/%d/tasks" % pid if False else "/api/tasks", {"property_id": pid, "stage": "preproducao", "title": "Scout the location"})
        c, r = A("/api/properties/%d/template" % pid, {"save_as": "Hotel film"})
        tpl = A("/api/templates")[1]["templates"]
        check("a project is saved as a template with its plan, deliverables, tasks and crew", c == 200 and tpl and len(tpl[0]["plan"]) == 2 and tpl[0]["deliverables"][0]["name"] == "Hero film 90s" and tpl[0]["tasks"] and tpl[0]["crew"][0]["name"] == "Marc Dupont", tpl)
        A("/api/properties/%d/template" % pid2, {"template_id": tpl[0]["id"]})
        P2 = A("/api/properties/%d" % pid2)[1]
        check("a template fills a new project (plan, deliverable, task)", len(P2.get("plan") or P2.get("plan_lines") or []) == 2 and any(d["name"] == "Hero film 90s" for d in P2["deliverables"]) and any(t["title"] == "Scout the location" for t in P2["tasks"]), {k: (v if k in ("plan", "plan_lines") else "") for k, v in P2.items() if k in ("plan", "plan_lines")} or list(P2))
        A("/api/properties/%d/template" % pid2, {"template_id": tpl[0]["id"]})
        P2b = A("/api/properties/%d" % pid2)[1]
        check("applying it twice adds nothing twice", len(P2b["deliverables"]) == 1 and len([t for t in P2b["tasks"] if t["title"] == "Scout the location"]) == 1)
        A("/api/properties/%d/template" % pid, {"template_id": tpl[0]["id"]})
        fill = A("/api/properties/%d/docfill/CLSHT" % pid)[1]
        dy = fill["days"][0]
        check("the call sheet is filled from the shoot day: date, call, location, crew with contact and kit", dy["shoot_call"] == "08:00" and "Geneva" in dy["location"] and dy["crew"][0]["name"] == "Marc Dupont" and "+41 79" in dy["crew"][0]["contact"] and dy["crew"][0]["kit"] == "Zoom F6" and dy["date_text"], dy)
        check("the delivery tracker comes from the deliverables", fill["tracker"] and fill["tracker"][0]["what"] == "Hero film 90s", fill.get("tracker"))
        sl = A("/api/properties/%d/docfill/SHTLST" % pid)[1]
        check("the shotlist is filled with title, locations and the deliverables to link the shots to", sl["production_title"] == "Brand film" and "Geneva" in sl["locations"] and sl["deliverables"] == "Hero film 90s", sl)
        # delivery step: where, to whom
        dv = A("/api/properties/%d" % pid)[1]["deliverables"][0]
        A("/api/properties/%d/deliverables" % pid, dict(dv, delivered=today.isoformat(), link="https://we.tl/x", sent_to="anne@bellevue.ch"))
        dv = A("/api/properties/%d" % pid)[1]["deliverables"][0]
        check("a delivery keeps where it was sent and to whom", dv["link"] == "https://we.tl/x" and dv["sent_to"] == "anne@bellevue.ch" and dv["delivered"] == today.isoformat(), dv)
        # ---- money
        M = A("/api/money")[1]
        rc = {r["number"]: r for r in M["receivables"]}
        check("an unpaid invoice 60 days old is overdue with its due date", rc["FT 2026/1"]["late"] >= 29 and rc["FT 2026/1"]["due"], rc)
        check("a fresh invoice is not overdue", rc["FT 2026/2"]["late"] == 0)
        check("the cash view counts the overdue amount", M["cash"]["overdue_in"] >= 1230, M["cash"])
        dr = A("/api/receivables/%d/draft?lang=pt" % rc["FT 2026/1"]["id"])[1]
        check("the first reminder is in Portuguese, friendly, with number and amount", "Lembrete" in dr["subject"] and "FT 2026/1" in dr["body"] and "1230,00" in dr["body"] and dr["level"] == 1 and "{" not in dr["body"], dr)
        A("/api/receivables/%d/sent" % rc["FT 2026/1"]["id"], {})
        dr2 = A("/api/receivables/%d/draft?lang=en" % rc["FT 2026/1"]["id"])[1]
        check("after a reminder the next one is firmer and quotes the last date", dr2["level"] == 2 and "Second reminder" in dr2["subject"] and today.strftime("%d/%m/%Y") in dr2["body"], dr2)
        W = A("/api/waiting")[1]
        check("the waiting list has the delivered deliverable not yet approved, with the recipient", any(x["name"] == dv["name"] and x["sent_to"] == "anne@bellevue.ch" for x in W["deliverables"]), W["deliverables"])
        check("the waiting list has the late invoice", any(x["number"] == "FT 2026/1" for x in W["invoices"]), W["invoices"])
        check("the waiting list counts everything it lists", W["count"] == len(W["proposals"]) + len(W["signatures"]) + len(W["deliverables"]) + len(W["invoices"]), W["count"])
        # recurring
        st = (today.replace(day=1) - timedelta(days=65)).replace(day=1).isoformat()
        c, r = A("/api/recurring/save", {"client": "Cafe Rosa", "label": "Monthly content", "amount": "450", "currency": "EUR", "every": "monthly", "day": 1, "start": st, "lang": "fr"})
        rid = r["id"]
        due = A("/api/money")[1]["due"]
        check("a monthly retainer started 2 months ago has its periods due", len(due) >= 3 and due[0]["desc"].startswith("Monthly content") and due[-1]["amount"] == "450", due)
        A("/api/recurring/%d/done" % rid, {"period": due[-1]["period"]})
        check("marking the latest period invoiced clears all earlier ones too", not A("/api/money")[1]["due"])
        c, r = A("/api/recurring/save", {"client": "X", "amount": "0", "start": st})
        check("a retainer needs a real amount", c == 400)
        # bank statement
        csvt = "Data;Descrição;Valor\n%s;TRF FT 2026/1 HOTEL BELLEVUE;1.230,00\n%s;PAGAMENTO CAFE ROSA;500,00\n%s;COMPRA RENT A CAMERA R1;-200,00\n%s;MBWAY JOAO;12,00\n" % (
            today.strftime("%d-%m-%Y"), today.strftime("%d-%m-%Y"), today.strftime("%d-%m-%Y"), today.strftime("%d-%m-%Y"))
        c, sr = A("/api/statement/read", {"text": csvt})
        ln = sr["lines"]
        check("the statement is read with decimal commas and 4 lines", c == 200 and len(ln) == 4 and ln[0]["amount"] == 1230.0 and ln[2]["amount"] == -200.0, sr)
        check("a credit with the invoice number is matched to that invoice", ln[0]["invoice"] and ln[0]["invoice"]["number"] == "FT 2026/1" and ln[0]["how"] == "number", ln[0])
        check("a credit with one invoice of the same amount is matched by amount", ln[1]["invoice"] and ln[1]["invoice"]["number"] == "FT 2026/2" and ln[1]["how"] == "amount", ln[1])
        check("a debit is matched to the cost invoice", ln[2]["invoice"] and ln[2]["invoice"]["number"] == "R1", ln[2])
        check("a line with nothing to match stays unmatched", ln[3]["invoice"] is None)
        n = A("/api/statement/apply", {"ids": [x["invoice"]["id"] for x in ln if x["invoice"]]})[1]["paid"]
        M2 = A("/api/money")[1]
        check("the matched invoices are marked paid", n == 3 and not M2["receivables"], (n, M2["receivables"]))
        c, r = A("/api/statement/read", {"text": "nonsense"})
        check("a file that is not a statement is refused", c == 400)
        # cash view
        A("/api/properties/%d/plan" % pid2, {"lines": [{"label": "Deposit", "pct": "50", "due_kind": "date", "due": (today + timedelta(days=40)).isoformat()}]})
        cv = A("/api/money")[1]["cash"]
        check("the cash view has 6 months, with planned money in the right month", len(cv["months"]) == 6 and cv["total_in"] > 0 and any(m["in"] > 0 for m in cv["months"]), cv["months"])
        # ---- profit report
        pr = A("/api/profit?year=%d" % today.year)[1]
        bc = {}                       # the test data is dated around today, so around New Year it falls in two years: add them up
        for y in {today.year, (today - timedelta(days=70)).year}:
            for x in A("/api/profit?year=%d" % y)[1]["by_client"]:
                o = bc.setdefault(x["name"], {"income": 0, "costs": 0, "hours": 0, "margin": 0, "margin_net": 0})
                for k in o:
                    o[k] += x[k]
        check("the profit report groups income and costs by client", "Hotel Bellevue SA" in bc and bc["Hotel Bellevue SA"]["income"] == 1230 and bc["Hotel Bellevue SA"]["costs"] >= 200, bc)
        check("the report has the hours of the year and the margin after time", bc["Hotel Bellevue SA"]["hours"] == 7.5 and bc["Hotel Bellevue SA"]["margin_net"] < bc["Hotel Bellevue SA"]["margin"], bc)
        check("the totals add up", abs(pr["totals"]["income"] - sum(x["income"] for x in pr["by_client"])) < 0.01 and pr["projects"])
        check("another year is empty", A("/api/profit?year=1999")[1]["totals"]["income"] == 0)
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
