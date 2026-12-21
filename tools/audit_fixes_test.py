"""Audit fixes: issued invoice read as income, payment proof matched to its invoice, recibo verde, duplicates by content and 0 MB,
empty documents refused, numbering defaults, generated documents not advancing the stage.
Usage: python3 tools/audit_fixes_test.py"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c:
        fails.append(n)


CHILD = r'''
import sys, threading, time, json
sys.path.insert(0, %(app)r)
import studio, arc_core, arc_app, arc_readers, docs_schema
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
con = arc_core.db(); cid = arc_core.first_company_id(con)
con.execute("UPDATE companies SET name='Eiger Visuals', short='Eiger Visuals', tax_id='509999999' WHERE id=?", (cid,)); con.commit()
comps = arc_core.companies(con)
out = {}
issued = "Eiger Visuals, Unipessoal Lda\nNIF 509999999\nRua Jornal Riomaiorense 23\nFatura FT 2026/12\nCliente: Hotel Bellevue SA\nNIF 500100200\nTotal 1230,00 EUR\nIVA 230,00"
f = arc_readers.parse_text(issued); s = arc_app.suggestion(f, comps, con)
out["issued"] = {"kind": s["kind"], "party": s["party_name"]}
received = "Hotel Bellevue SA\nNIF 500100200\nFatura FT 77\nCliente: Eiger Visuals\nNIF 509999999\nTotal 123,00 EUR"
f = arc_readers.parse_text(received); s = arc_app.suggestion(f, comps, con)
out["received"] = {"kind": s["kind"]}
from reportlab.pdfgen import canvas
cv = canvas.Canvas(%(tmp)r + "/i.pdf"); cv.drawString(60, 800, "FT 2026/12"); cv.save()
arc_core.file_document(%(tmp)r + "/i.pdf", {"family": "invoice", "doc_type": "invoice", "company_id": cid, "kind": "income", "party_name": "Hotel Bellevue SA", "number": "FT 2026/12", "doc_date": "2026-12-01", "total": "1230.00", "currency": "EUR"}, force=True)
proof = "Comprovativo de transferencia\nOrdenante: Hotel Bellevue SA\nMontante 1230,00 EUR\nDescricao: FT 2026/12"
sug = {"party_tax": "", "party_short": ""}
arc_app.transfer_suggestion(sug, proof, con)
out["proof"] = {"dir": sug.get("pay_dir"), "auto": bool(sug.get("pays_auto")), "has": bool(sug.get("pays_id"))}
rv = "Recibo Verde Eletronico\nEmitente: Jett Silva\nNIF 123456789\nRecibo n 12\nHonorarios 1000,00 EUR\nRetencao IRS 250,00\nValor a receber 750,00 EUR"
f = arc_readers.parse_text(rv)
out["recibo"] = {"type": f.get("doc_type"), "total": f.get("total")}
D = docs_schema.DEFAULT_NUMBERING
out["numbering"] = {"prop": D["PROP"], "inv": D["INV"], "rls": D["RLS"], "render": studio.render_number(D["PROP"]["pattern"], D["PROP"]["next"])}
print("RESULT " + json.dumps(out, default=str), flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def main():
    tmp = tempfile.mkdtemp(prefix="af_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "tmp": tmp})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    res = None; t0 = time.time()
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("RESULT"):
            res = json.loads(l[7:]); break
        if not l and srv.poll() is not None:
            break
        if l.strip(): print("  child:", l.strip()[:200])
    if not res:
        print("FAIL  child did not finish"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(p, body=None, expect=200):
        r = urllib.request.Request(base + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        check("an invoice you issued is read as income", res["issued"]["kind"] == "income", res["issued"])
        check("the client of an issued invoice is read from the Client line", "bellevue" in (res["issued"]["party"] or "").lower(), res["issued"])
        check("an invoice addressed to you is still an expense", res["received"]["kind"] == "expense", res["received"])
        check("a payment proof with the invoice number is matched to that invoice", res["proof"]["has"] and res["proof"]["auto"], res["proof"])
        check("the proof of a client paying is an incoming payment", res["proof"]["dir"] == "in", res["proof"])
        check("a recibo verde is read as a receipt with the amount to receive", res["recibo"]["type"] == "receipt" and str(res["recibo"]["total"]).replace(",", ".").startswith("1000"), res["recibo"])
        N = res["numbering"]
        check("numbering default is EV-CODE-YEAR-NNNN, next proposal 52, next invoice 6, others 1", N["render"].startswith("EV-PROP-20") and N["render"].endswith("-0052") and N["inv"]["next"] == 6 and N["rls"]["next"] == 1 and N["rls"]["pattern"] == "EV-RLS-{YYYY}-{NNNN}", N)
        rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "509999999", "iban": "PT50000201231234567890154"})
        for code in ("PROP", "CLSHT", "SHTLST", "PRPT", "RLS", "AUD"):
            c, r = rq("/api/doc/" + code, {})
            check("empty %s is refused with the missing fields" % code, c == 400 and "Fill in" in json.dumps(r), (c, r))
        c, cfg = rq("/api/settings")
        check("a fresh install settings carry the EV numbering", "EV-PROP" in json.dumps(cfg) and "52" in json.dumps(cfg), str(cfg)[:300])
        # a document made here is a plan: it does not move the project to a later stage
        c, r = rq("/api/doc/PROP", {"client": "Hotel Bellevue SA", "project_title": "Brand film", "language": "English", "currency": "EUR", "total": "1500",
                                    "pack": [{"name": "Film", "detail": "", "qty": "1", "price": "1500", "line": "1500"}]})
        check("a proposal with lines is generated and starts its project", c == 200 and str(r.get("project_id", "")).startswith("a"), (c, r))
        pid = int(str(r.get("project_id", "a0"))[1:])
        ab = "http://127.0.0.1:%d" % rq("/api/arc")[1]["port"]

        def stage():
            return json.loads(urllib.request.urlopen(ab + "/api/properties/%d" % pid).read())["property"]["stage"]
        s0 = stage()
        for code, body in (("CLSHT", {"project_title": "Brand film", "days": [{"date": "2026-12-20", "location": "Geneva"}]}),
                           ("SHTLST", {"production_title": "Brand film", "rows": [{"scene": "1", "shot": "Wide"}]}),
                           ("RLS", {"client": "Hotel Bellevue SA"})):
            body["project_id"] = "a%d" % pid
            c, r = rq("/api/doc/" + code, body)
            check("%s is generated for the project" % code, c == 200, (c, r))
        check("generated plan documents leave the stage where it was", stage() == s0, (s0, stage()))
        # V3.11.0 proposal: validity, PDF, lead link, revision, project autofill
        def arc(path, body=None):
            r = urllib.request.Request(ab + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
        lid = arc("/api/leads/save", {"company": "Hotel Lumiere SA", "language": "fr", "status": "contacted"}).get("id") or 0
        pk = {"client": "Hotel Lumiere SA", "project_title": "Lumiere film", "lang": "fr", "currency": "CHF", "date": "2026-12-01", "valid_days": "30", "pdf": True, "total": "4000",
              "pack": [{"name": "Film", "detail": "", "qty": "1", "price": "4000", "line": "4000"}]}
        c, r = rq("/api/doc/PROP", pk)
        check("a proposal with validity and PDF is generated", c == 200 and any(f.endswith(".pdf") for f in r.get("files", [])), (c, r))
        pj2 = int(str(r.get("project_id", "a0"))[1:])
        pdf = os.path.join(app, "documents", [f for f in r.get("files", []) if f.endswith(".pdf")][0]) if r.get("files") else ""
        check("the PDF exists and is not empty", bool(pdf) and os.path.exists(pdf) and os.path.getsize(pdf) > 1500, pdf)
        det = arc("/api/properties/%d" % pj2)
        check("the validity date is saved on the project (2026-12-31)", (det.get("studio", {}).get("acceptance", {}) or {}).get("valid_until") == "2026-12-31" or "2026-12-31" in json.dumps(det.get("studio", {})), det.get("studio"))
        lk = arc("/api/leads/%d" % lid) if lid else {}
        check("the lead of the same company is linked to the proposal's project", pj2 and ("%d" % pj2) in json.dumps(lk), lk)
        c, r2 = rq("/api/doc/PROP", dict(pk, number=r["number"], revision=True, pdf=False))
        check("a revision keeps the old file and adds -R2", c == 200 and r2["file"].endswith("_R2.docx") and os.path.exists(os.path.join(app, "documents", r["file"])), (c, r2))
        c, fl = rq("/api/docfill/CLSHT/a%d" % pj2)
        check("the call sheet fill answers for a project", c == 200 and "fill" in fl, (c, fl))
        # duplicates: same content under another name, and 0 MB meaning every size
        A, B = os.path.join(tmp, "DA"), os.path.join(tmp, "DB")
        for d in (A, B):
            os.makedirs(d)
        blob, small = os.urandom(300000), os.urandom(2000)
        open(os.path.join(A, "clip_001.mov"), "wb").write(blob); open(os.path.join(B, "CLIP_final_copy.mov"), "wb").write(blob)
        open(os.path.join(A, "note.txt"), "wb").write(small); open(os.path.join(B, "note.txt"), "wb").write(small)
        open(os.path.join(A, "other.mov"), "wb").write(os.urandom(777)); open(os.path.join(B, "another.mov"), "wb").write(os.urandom(777))
        ids = [rq("/api/media/drive/add", {"path": d, "label": n, "kind": "ssd"})[1].get("id") for d, n in ((A, "DA"), (B, "DB"))]
        for i in ids:
            rq("/api/media/drive/scan", {"id": i})
            for _ in range(100):
                if rq("/api/media/job")[1].get("status") != "working": break
                time.sleep(0.3)
        du = rq("/api/media/dups", {"min_mb": 0})[1]
        gs = du.get("groups", [])
        check("0 MB lists small duplicates too", any(g["name"] == "note.txt" for g in gs), [g["name"] for g in gs])
        ren = [g for g in gs if g.get("renamed")]
        check("same size under different names is listed and flagged as renamed", len(ren) >= 1, [(g["name"], g.get("renamed")) for g in gs])
        rq("/api/media/dups/verify", {"keys": [g["key"] for g in gs], "all": True})
        for _ in range(100):
            if rq("/api/media/job")[1].get("status") != "working": break
            time.sleep(0.3)
        gs2 = rq("/api/media/dups", {"min_mb": 0})[1].get("groups", [])
        both = [g for g in gs2 if g.get("renamed") and g.get("verified")]
        check("the content check confirms the renamed copy of the clip and drops the different files", len(both) == 1 and len(both[0]["files"]) == 2, [(g["name"], g.get("renamed"), g.get("verified"), len(g["files"])) for g in gs2])
    finally:
        srv.terminate()
    print("\n%d failed" % len(fails) if fails else "\nall ok")
    sys.exit(1 if fails else 0)


main()
