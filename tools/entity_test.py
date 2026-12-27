"""V4.4.0: own productions (type, stages, budget, revenue), entities with optional starting funds, owner money movements, change of type.
Usage: python3 tools/entity_test.py"""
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
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="et_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    ok = False; t0 = time.time()
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            ok = True; break
        if not l and srv.poll() is not None:
            break
    if not ok:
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
        today = date.today().isoformat()
        st = A("/api/state")[1]
        check("the state offers the own production type with four stages and its own reference code", st["stages"].get("own") == ["preproducao", "rodagem", "posproducao", "entrega"]
              and any(b["key"] == "own" and b["code"] == "OWN" for b in st["businesses"]) and "OWN" in (st["next_refs"].get("own") or ""), (st.get("stages"), st.get("next_refs")))
        c, r = A("/api/properties", {"ref": st["next_refs"]["own"], "address": "Spec ad", "business": "own", "stage": "preproducao", "price": "2000", "currency": "EUR"})
        pid = r.get("saved_id")
        check("an own production is saved", c == 200 and pid, (c, str(r)[:200]))
        D = A("/api/properties/%d" % pid)[1]
        check("it has no client and the budget summary is empty", D["property"]["business"] == "own" and D["own"]["budget"] == 2000 and D["own"]["invested"] == 0, D.get("own"))
        c, r = A("/api/expenses", {"property_id": pid, "exp_date": today, "category": "other", "supplier": "Rent a Lens", "amount": "300", "paid": True})
        c2, r2 = A("/api/own-revenue", {"property_id": pid, "day": today, "source": "YouTube", "amount": "100"})
        check("revenue needs an amount", A("/api/own-revenue", {"property_id": pid, "day": today, "source": "x", "amount": ""})[0] == 400)
        D = A("/api/properties/%d" % pid)[1]
        o = D["own"]
        check("invested 300, earned back 100, still open 200, 1700 of the budget left", (o["invested"], o["earned"], o["open"], o["left"]) == (300, 100, 200, 1700), o)
        check("the revenue is listed with its source", D["own_revenue"] and D["own_revenue"][0]["source"] == "YouTube", D.get("own_revenue"))
        # ---- books and entities
        B = A("/api/books")[1]
        check("with no entity saved there is one independent entity and no funds line", B["entity"]["kind"] == "independent" and B["funds"] is None and len(B["entities"]) == 1, B["entity"])
        check("the own production shows in the own list with invested and earned", B["own"] and B["own"][0]["invested"] == 300 and B["own_total"]["earned"] == 100, B.get("own"))
        check("the cost counts in the result and the revenue in the income", B["costs"] == 300 and B["income"] == 100 and B["result"] == -200, (B["costs"], B["income"], B["result"]))
        c, r = A("/api/entities/open", {"kind": "company", "name": "Eiger Visuals Unip. Lda", "start": "x"})
        check("a bad date is refused", c == 400, (c, r))
        nxt = (date.today() + timedelta(days=30)).isoformat()
        c, r = A("/api/entities/open", {"kind": "company", "name": "Eiger Visuals Unip. Lda", "tax": "519999999", "country": "pt", "start": nxt, "funds": "10000"})
        es = r.get("entities") or []
        check("opening a company ends the independent entity the day before", c == 200 and len(es) == 2 and es[0]["end"] == (date.fromisoformat(nxt) - timedelta(days=1)).isoformat() and es[1]["kind"] == "company" and es[1]["country"] == "PT", es)
        check("a second start before the first is refused", A("/api/entities/open", {"kind": "company", "name": "x", "start": today})[0] == 400)
        B0 = A("/api/books?entity=" + es[0]["id"])[1]
        check("the old entity keeps its costs and has no funds line", B0["costs"] == 300 and B0["funds"] is None, B0["costs"])
        B1 = A("/api/books?entity=" + es[1]["id"])[1]
        check("the company starts at 10000 with no income or costs yet", B1["funds"] and B1["funds"]["start"] == 10000 and B1["funds"]["left"] == 10000 and B1["costs"] == 0, B1.get("funds"))
        c, r = A("/api/owner-moves", {"entity": es[1]["id"], "day": nxt, "kind": "capital", "amount": "5000", "note": "extra"})
        c2, r2 = A("/api/owner-moves", {"entity": es[1]["id"], "day": nxt, "kind": "withdrawal", "amount": "1000"})
        B1 = A("/api/books?entity=" + es[1]["id"])[1]
        check("capital in and a withdrawal change the funds left: 10000 + 5000 - 1000", B1["funds"]["left"] == 14000 and len(B1["moves"]) == 2, B1["funds"])
        check("a movement of an unknown kind is refused", A("/api/owner-moves", {"entity": es[1]["id"], "day": nxt, "kind": "gift", "amount": "5"})[0] == 400)
        A("/api/owner-moves/%d" % r2["id"], None, "DELETE")
        B1 = A("/api/books?entity=" + es[1]["id"])[1]
        check("removing the withdrawal brings the funds back to 15000", B1["funds"]["left"] == 15000, B1["funds"])
        c, r = A("/api/entities/save", dict(es[1], funds=""))
        B1 = A("/api/books?entity=" + es[1]["id"])[1]
        check("an entity with the funds field emptied has no funds line", c == 200 and B1["funds"] is None, B1.get("funds"))
        c, r = A("/api/entities/save", dict(es[0], funds="2500"))
        B0 = A("/api/books?entity=" + es[0]["id"])[1]
        check("an independent entity can have funds too", B0["funds"] and B0["funds"]["start"] == 2500 and B0["funds"]["left"] == 2500 + 100 - 300, B0.get("funds"))
        check("funds with letters are refused", A("/api/entities/save", dict(es[0], funds="lots"))[0] == 400)
        # ---- change of type
        c, r = A("/api/properties", dict(D["property"], business="flip", stage="entrega"))
        check("an own production can become a client project", c == 200 and A("/api/properties/%d" % pid)[1]["property"]["business"] == "flip", (c, str(r)[:200]))
        c, r = A("/api/properties", dict(A("/api/properties/%d" % pid)[1]["property"], business="own", stage="pagamento"))
        P = A("/api/properties/%d" % pid)[1]["property"]
        check("and back: a stage that own productions do not have is moved to one they have", c == 200 and P["business"] == "own" and P["stage"] in st["stages"]["own"], (P["business"], P["stage"]))
        check("nothing was lost: costs and revenue are still there", A("/api/properties/%d" % pid)[1]["own"]["invested"] == 300)
    finally:
        srv.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + ("all ok" if not fails else "%d FAILED: %s" % (len(fails), "; ".join(fails))))
    sys.exit(1 if fails else 0)


main()
