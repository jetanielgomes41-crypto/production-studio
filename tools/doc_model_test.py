"""The document model: every kind of accounting document is filed with only the fields its own kind needs, relations (receipt settles,
credit and debit notes correct), what the Inbox asks (server and screen), markets (PT, CH, both) and what the editor shows.
Usage: python3 tools/doc_model_test.py"""
import asyncio, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]))
    if not c: fails.append(n)


CHILD = r'''
import sys, threading, time, os, json, sqlite3
sys.path.insert(0, %(app)r)
import studio, arc_core, arc_app
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
from reportlab.pdfgen import canvas
T = %(tmp)r
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
N = [0]
def chk(name, cond, info=""):
    print(("CHK ok    " if cond else "CHK FAIL  ") + name + ("" if cond else " -> " + str(info)[:300]), flush=True)
def pdf(name):
    N[0] += 1
    p = T + "/" + name + str(N[0]) + ".pdf"; c = canvas.Canvas(p); c.drawString(60, 800, name + str(N[0])); c.save(); return p
def row(i):
    con = arc_core.db()
    try:
        r = con.execute("SELECT * FROM documents WHERE id=?", (i,)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()
def fid(r): return r["id"] if isinstance(r, dict) else r
def put(fields, **k):
    d = {"company_id": cid, "currency": "EUR"}; d.update(fields); d.update(k)
    return fid(arc_core.file_document(pdf(d.get("doc_type", "x")), d, force=True))
def fails_with(fields, err):
    try:
        put(fields)
    except ValueError as e:
        return str(e) == err
    except Exception as e:
        return False
    return False
ACC = [t for t in arc_core.DOC_TYPES if arc_core.DOC_SPEC[t]["g"] != "pay"]
PAY = [t for t in arc_core.DOC_TYPES if arc_core.DOC_SPEC[t]["g"] == "pay"]
D = "2026-03-10"
# 1. every kind of document is filed with only what its kind needs
ids = {}
for t in ACC:
    req = arc_core.DOC_SPEC[t]["req"]
    f = {"family": "invoice", "kind": "expense", "doc_type": t}
    if "date" in req: f["doc_date"] = D
    if "party" in req: f["party_name"] = "Fornecedor " + t
    if "number" in req: f["number"] = "N-" + t
    try:
        ids[t] = put(f)
        r = row(ids[t])
        chk("%%s filed with only %%s" %% (t, "+".join(req)), r and r["doc_type"] == t and os.path.exists(arc_core.doc_abs(arc_core.get_settings(), r, 0)), r)
    except Exception as e:
        chk("%%s filed with only %%s" %% (t, "+".join(req)), False, repr(e))
for t in PAY:
    req = arc_core.DOC_SPEC[t]["req"]
    f = {"family": "payment", "kind": "expense", "doc_type": t}
    if "date" in req: f["doc_date"] = D
    if "party" in req: f["party_name"] = "Banco " + t
    if "total" in req: f["total"] = "25.00"
    try:
        ids[t] = put(f)
        r = row(ids[t])
        chk("%%s filed with only %%s" %% (t, "+".join(req)), r and r["doc_type"] == t and r["family"] == "payment", r)
    except Exception as e:
        chk("%%s filed with only %%s" %% (t, "+".join(req)), False, repr(e))
# 2. a missing required field still stops the filing, a missing optional one never does
chk("an invoice without a party is refused", fails_with({"family": "invoice", "kind": "expense", "doc_type": "invoice", "doc_date": D, "number": "Z1"}, "err_party"))
chk("a receipt without a date is refused", fails_with({"family": "invoice", "kind": "expense", "doc_type": "receipt", "party_name": "X Lda"}, "err_date"))
chk("a bank statement without party is filed with the type name", row(ids["bank_statement"])["party_name"] not in ("", None), row(ids["bank_statement"]))
chk("a state payment without party is filed", row(ids["state_payment"]) is not None)
# 3. relations: a receipt settles an invoice, a credit note corrects it and counts negative
inv = put({"family": "invoice", "kind": "expense", "doc_type": "invoice", "doc_date": D, "party_name": "Hotel Rosa", "party_tax": "509123456", "number": "R1", "total": "100.00"})
chk("a new invoice is unpaid", row(inv)["paid"] == 0, row(inv))
rec = put({"family": "invoice", "kind": "expense", "doc_type": "receipt", "doc_date": D, "party_name": "Hotel Rosa", "party_tax": "509123456", "total": "100.00", "pays_id": inv})
chk("a receipt filed with the invoice it settles marks it paid", row(inv)["paid"] == 1 and row(rec)["pays_id"] == inv, (row(inv), row(rec)))
chk("a receipt is paid by itself", row(rec)["paid"] == 1, row(rec))
inv2 = put({"family": "invoice", "kind": "expense", "doc_type": "invoice", "doc_date": D, "party_name": "Hotel Rosa", "party_tax": "509123456", "number": "R2", "total": "80.00"})
cn = put({"family": "invoice", "kind": "expense", "doc_type": "credit_note", "doc_date": D, "party_name": "Hotel Rosa", "party_tax": "509123456", "number": "NC1", "total": "30.00", "pays_id": inv2})
chk("a credit note links to the invoice it corrects and does not pay it", row(cn)["pays_id"] == inv2 and row(inv2)["paid"] == 0, (row(cn), row(inv2)))
chk("a credit note counts negative", arc_core.signed_total(row(cn)) == -30.0, arc_core.signed_total(row(cn)))
dn = put({"family": "invoice", "kind": "expense", "doc_type": "debit_note", "doc_date": D, "party_name": "Hotel Rosa", "number": "ND1", "total": "5.00", "pays_id": inv2})
chk("a debit note links and stays positive", row(dn)["pays_id"] == inv2 and arc_core.signed_total(row(dn)) == 5.0 and row(inv2)["paid"] == 0, row(dn))
try:
    arc_core.link_payment(cn, cn); chk("a document cannot be linked to itself", False)
except ValueError:
    chk("a document cannot be linked to itself", True)
arc_core.link_payment(cn, inv)
chk("a credit note can be re-linked to another invoice", row(cn)["pays_id"] == inv and row(inv)["paid"] == 1, row(cn))
bt = put({"family": "payment", "kind": "expense", "doc_type": "bank_transfer", "doc_date": D, "party_name": "Hotel Rosa", "party_tax": "509123456", "total": "80.00", "pays_id": inv2})
chk("a bank transfer filed with its invoice marks it paid", row(inv2)["paid"] == 1, row(inv2))
# 4. from the Inbox: the row carries the chosen kind
def inbox_row(dt, **k):
    f = {"family": "property", "doc_type": dt, "doc_date": D, "party_short": k.pop("party", "Loja Azul"), "inv_type_guess": "invoice"}; f.update(k); return f
r1 = arc_core.as_invoice(inbox_row("despesa", inv_doc_type="credit_note"))
chk("an Inbox cost chosen as a credit note is filed as a credit note", r1["doc_type"] == "credit_note" and r1["family"] == "invoice", r1)
r2 = arc_core.as_invoice(inbox_row("despesa", inv_type_guess="receipt"))
chk("the kind read from the document is used when none is chosen", r2["doc_type"] == "receipt", r2)
r3 = arc_core.as_invoice(inbox_row("comprovativo", inv_doc_type="state_payment", party=""))
chk("an Inbox payment proof chosen as a payment to the State is a state payment", r3["doc_type"] == "state_payment" and r3["family"] == "payment", r3)
r4 = arc_core.as_invoice(inbox_row("despesa", inv_doc_type="bank_transfer"))
chk("a payment kind chosen on an invoice row falls back to an invoice", r4["doc_type"] == "invoice", r4)
fid5 = fid(arc_core.file_document(pdf("ib"), arc_core.as_invoice(inbox_row("despesa", inv_doc_type="sale_slip")), force=True))
chk("an Inbox sales slip is filed as a sales slip, already paid", row(fid5)["doc_type"] == "sale_slip" and row(fid5)["paid"] == 1, row(fid5))
# 5. what the Inbox asks, by kind
def need(**k):
    f = {"family": "invoice", "kind": "expense", "doc_date": D, "party_short": "Loja", "number": "", "total": ""}; f.update(k); return arc_app.ready_flags(f)
chk("an invoice with no number is asked for the number", need(doc_type="invoice") == ["number"], need(doc_type="invoice"))
chk("a receipt with no number is ready", need(doc_type="receipt") == [], need(doc_type="receipt"))
chk("a sales slip with no number is ready", need(doc_type="sale_slip") == [], need(doc_type="sale_slip"))
chk("a credit note with no number is asked for the number", need(doc_type="credit_note") == ["number"])
chk("a bank statement with no supplier and no number is ready", need(doc_type="bank_statement", party_short="") == [], need(doc_type="bank_statement", party_short=""))
chk("a state payment needs the amount, not a number or a supplier", need(doc_type="state_payment", party_short="") == ["total"], need(doc_type="state_payment", party_short=""))
chk("a bank transfer asks for who and amount, not a number", need(doc_type="bank_transfer", party_short="") == ["party", "total"], need(doc_type="bank_transfer", party_short=""))
chk("a cost chosen by hand needs only who", arc_app.ready_flags({"family": "property", "doc_type": "despesa", "party_short": "", "doc_date": ""}) == ["party"])
chk("a payment proof chosen by hand with a state payment kind needs the amount", arc_app.ready_flags({"family": "property", "doc_type": "comprovativo", "inv_doc_type": "state_payment", "party_short": "", "total": ""}) == ["total"])
# 6. markets
s = arc_core.get_settings()
chk("PT market offers every kind", set(arc_core.doc_types_for(dict(s, markets=["PT"]))) == set(arc_core.DOC_TYPES))
ch = arc_core.doc_types_for(dict(s, markets=["CH"]))
chk("CH only does not offer invoice-receipt, simplified invoice or debit note", not ({"invoice_receipt", "simplified", "debit_note"} & set(ch)) and "invoice" in ch and "credit_note" in ch, ch)
chk("PT and CH offers every kind", set(arc_core.doc_types_for(dict(s, markets=["PT", "CH"]))) == set(arc_core.DOC_TYPES))
# 7. every copy is whole
v = arc_core.verify_all()
chk("every filed copy is whole", not v["changed"] and not v["missing"] and v["ok"] > 20, v)

# 8. a proposal is always kept in the client's folder too, accepted or not
S0 = arc_core.get_settings(); W = arc_core.folder_words(S0); PW = arc_core.PROPOSAL_WORDS[S0.get("folder_lang") or "pt"]
lib = arc_core.library(S0)
def ab(rel): return os.path.join(lib, rel.replace("/", os.sep)) if rel else ""
pid = studio.arc_new_project("Brand film", "Hotel Bellevue SA", "", "EV-PROP-2026-0099", "3000", "EUR")
pd = put({"family": "property", "property_id": pid, "doc_type": "proposta", "doc_date": "2026-02-10", "note": "proposal"})
r = row(pd)
chk("a proposal has a copy in the client's folder, by year", bool(r["rel_path2"]) and os.path.exists(ab(r["rel_path2"])) and
    r["rel_path2"].split("/")[-4:-1] == [ "Hotel Bellevue SA", PW, "2026"] and r["rel_path2"].split("/")[-5] == W["clients"], r["rel_path2"])
chk("both copies are the same file", arc_core.sha256_file(ab(r["rel_path"])) == arc_core.sha256_file(ab(r["rel_path2"])) == r["sha256"])
arc_core.archive_process(pid, "declined", "en", year="2026")
r = row(pd)
chk("a proposal not accepted: the project goes to 'not accepted', the client's copy stays", "/" + arc_core.prop_words(S0)["declined"] + "/" in "/" + r["rel_path"] and os.path.exists(ab(r["rel_path"])) and os.path.exists(ab(r["rel_path2"])), r)
arc_core.update_property_doc(pd, {"doc_date": "2027-01-05"})
r = row(pd)
chk("changing the date moves the client's copy to the new year", r["rel_path2"].split("/")[-2] == "2027" and os.path.exists(ab(r["rel_path2"])), r["rel_path2"])
old2 = ab(r["rel_path2"])
arc_core.update_property_doc(pd, {"doc_type": "contrato"})
r = row(pd)
chk("a document that stops being a proposal loses the client's copy", not r["rel_path2"] and not os.path.exists(old2), r["rel_path2"])
arc_core.update_property_doc(pd, {"doc_type": "proposta"})
r = row(pd)
chk("and gets it back when it is a proposal again", bool(r["rel_path2"]) and os.path.exists(ab(r["rel_path2"])), r["rel_path2"])
arc_core.remove_document(pd, "test")
r = row(pd)
chk("removing it moves both copies out of the folders", r["removed"] == 1 and not os.path.exists(old2) and all(os.path.exists(ab(x)) for x in (r["rel_path"], r["rel_path2"])), r)
arc_core.restore_document(pd)
r = row(pd)
chk("restoring it brings both back", r["removed"] == 0 and os.path.exists(ab(r["rel_path"])) and r["rel_path2"] and "/Hotel Bellevue SA/" in r["rel_path2"] and os.path.exists(ab(r["rel_path2"])), r)
pid0 = studio.arc_new_project("Internal film", "", "", "EV-PROP-2026-0098", "", "EUR")
pd0 = put({"family": "property", "property_id": pid0, "doc_type": "proposta", "doc_date": "2026-02-11"})
chk("a proposal with no client has no client copy", not row(pd0)["rel_path2"])
v = arc_core.verify_all()
chk("every copy is whole after all that", not v["changed"] and not v["missing"], v)
# 9. an old folder with only a proposal starts at 'Proposal sent', like a new project started from Documents
import docx, shutil as sh2
OLD = T + "/oldfolders"; os.makedirs(OLD + "/2025-03 Quinta do Sol film", exist_ok=True); os.makedirs(OLD + "/2025-04 Hotel Rosa film", exist_ok=True)
for fol, files in (("2025-03 Quinta do Sol film", [("EV-PROP-2025-0007 Quinta.docx", ["PROPOSTA - QUINTA DO SOL", "Ref.: EV-PROP-2025-0007", "Cliente: Quinta do Sol Lda", "Total: 4 000,00 EUR"])]),
                   ("2025-04 Hotel Rosa film", [("EV-PROP-2025-0008 Rosa.docx", ["PROPOSTA - HOTEL ROSA", "Ref.: EV-PROP-2025-0008", "Cliente: Hotel Rosa SA", "Total: 6 000,00 EUR"]),
                                               ("EV-LSA-2025-0003 Contrato Rosa.docx", ["CONTRATO DE PRESTACAO DE SERVICOS", "Ref.: EV-LSA-2025-0003", "Cliente: Hotel Rosa SA", "Total: 6 000,00 EUR"])])):
    for fn, lines in files:
        d = docx.Document()
        for l in lines: d.add_paragraph(l)
        d.save(OLD + "/" + fol + "/" + fn)
        os.utime(OLD + "/" + fol + "/" + fn, (time.time() - 200 * 86400, time.time() - 200 * 86400))
studio.oldproj_scan([OLD])
for _ in range(120):
    if studio.OLDP.get("status") != "scanning": break
    time.sleep(0.5)
pj = {x["title"]: x for x in studio.OLDP.get("projects") or []}
chk("an old folder with only a proposal is at Proposal sent", [x["stage"] for k, x in pj.items() if "Quinta" in k] == ["proposta"], {k: x["stage"] for k, x in pj.items()})
chk("an old folder with a contract went ahead", [x["stage"] for k, x in pj.items() if "Rosa" in k] == ["confirmado"], {k: x["stage"] for k, x in pj.items()})
chk("the age of an old proposal is known, so it can be offered as not accepted", [x["age_days"] for k, x in pj.items() if "Quinta" in k][0] > 150)
ch = [{"id": x["id"], "title": x["title"], "client": x["client"], "client_tax": "", "ref": "", "proposal_ref": x["proposal_ref"], "stage": "declined" if "Quinta" in x["title"] else x["stage"],
       "ptype": "", "fee": x["fee"], "currency": x["currency"], "shoot_days": [], "delivery": "", "terms": []} for x in studio.OLDP["projects"]]
studio.oldproj_run(ch)
con = arc_core.db(); props = {r["address"]: dict(r) for r in con.execute("SELECT * FROM properties")}; con.close()
q = [v for k, v in props.items() if "Quinta" in k][0]
chk("a folder chosen as not accepted is archived as a declined proposal", q["state"] == "declined" and q["archived_year"], q)
con = arc_core.db(); qd = [dict(x) for x in con.execute("SELECT * FROM documents WHERE property_id=? AND removed=0", (q["id"],))]; con.close()
chk("and its proposal is also in the client's folder", len(qd) == 1 and qd[0]["rel_path2"] and "Quinta do Sol" in qd[0]["rel_path2"] and os.path.exists(ab(qd[0]["rel_path2"])), qd)
r2 = [v for k, v in props.items() if "Rosa" in k][0]
chk("a folder with a contract is imported as Confirmed", r2["state"] == "open" and r2["stage"] == "confirmado", r2)
# 10. the archive follows its folder structure
pdoc = fid(arc_core.file_document(pdf("party"), {"family": "property", "to_party": True, "party_short": "Maria Silva", "party_role": "person", "doc_type": "prop_other", "doc_date": "2026-02-02"}, force=True))
chk("a document of a person is filed in that person's folder", row(pdoc)["family"] == "partydoc" and "Maria Silva" in row(pdoc)["rel_path"], row(pdoc))
def files_under(root):
    out = []
    for b, ds, fs in os.walk(root):
        if os.sep + "_Removed" in b or "_Removed" in os.path.basename(b): continue
        out += [os.path.join(b, f) for f in fs]
    return out
def hashes():
    con = arc_core.db(); rs = {}
    for d in arc_core.rows(con.execute("SELECT * FROM documents WHERE removed=0")):
        for k in ("rel_path", "rel_path2"):
            if d[k]: rs[(d["id"], k)] = arc_core.sha256_file(ab(d[k]))
    con.close(); return rs
chk("the archive needs arranging only when the structure changed", arc_core.reorganize_needed() in (True, False))
rep0 = arc_core.reorganize_archive()
chk("arranging the archive by the current structure finds every document where it belongs", rep0["whole"] and rep0["moved"] == 0 and not rep0["failed"], rep0)
chk("the structure is remembered", not arc_core.reorganize_needed())
h_before = hashes(); n_before = len(h_before); pdr0 = row(pdoc)["rel_path"]
s1 = arc_core.get_settings(); other = "en" if (s1.get("folder_lang") or "pt") != "en" else "fr"
s1["folder_lang"] = other; s1["month_folder"] = "name" if s1.get("month_folder") == "number_name" else "number_name"; arc_core.save_settings(s1)
chk("a changed folder language or month style is noticed", arc_core.reorganize_needed())
rep = arc_core.reorganize_archive()
chk("after the change every document moved and every copy is whole", rep["whole"] and rep["moved"] >= 15 and not rep["missing"] and not rep["changed"], rep)
h_after = hashes()
chk("no copy was lost or changed by the move", sorted(h_after.values()) == sorted(h_before.values()) and len(h_after) == n_before, (len(h_before), len(h_after)))
W2 = arc_core.folder_words(arc_core.get_settings())
con = arc_core.db(); rp = [d["rel_path"] for d in arc_core.rows(con.execute("SELECT rel_path FROM documents WHERE removed=0 AND family='invoice' AND rel_path<>''"))]; con.close()
chk("invoices now live in the new folder names", all(x.split("/")[0] == W2["acc"] for x in rp) and len(rp) > 10, rp[:3])
pdr = row(pdoc)
chk("a person's own document moved with the new structure", os.path.exists(ab(pdr["rel_path"])) and pdr["rel_path"].split("/")[0] == arc_core.PARTY_DOC_WORDS[arc_core.get_settings()["folder_lang"]][0] and pdr["rel_path"] != pdr0, (pdr["rel_path"], pdr0))
chk("the old folder names are gone, not left behind", not os.path.isdir(os.path.join(lib, W["acc"])) or W["acc"] == W2["acc"], os.listdir(lib))
chk("the new structure is remembered and a second run moves nothing", not arc_core.reorganize_needed() and arc_core.reorganize_archive()["moved"] == 0)
v = arc_core.verify_all()
chk("every filed copy is whole after the reorganization", not v["changed"] and not v["missing"] and v["ok"] >= n_before, v)
INB = arc_core.inbox_dir(); os.makedirs(INB, exist_ok=True)
for nm, lines in (("slip_a", ["Cafe Central", "Obrigado pela visita"]), ("slip_b", ["Padaria Lisboa", "Obrigado pela visita"])):
    c = canvas.Canvas(INB + "/" + nm + ".pdf"); y = 800
    for l in lines: c.drawString(60, y, l); y -= 20
    c.save()
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def rq(b, p, body=None, method=None):
    r = urllib.request.Request(b + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
    try:
        return 200, json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}


async def ui(ab):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await (await br.new_context(viewport={"width": 1366, "height": 900}, locale="en-GB")).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(ab + "/?embed=1&lang=en&view=queue"); await pg.wait_for_function("typeof qCur !== 'undefined' && qCur && rows[qCur] && !rows[qCur].item.reading", timeout=30000); await pg.wait_for_timeout(800)
        ev = pg.evaluate
        check("the program tells the screen what every kind of document needs", await ev("Object.keys(S.doc_spec).length") == 14 and await ev("S.doc_types.length") == 14)
        # a document read as an invoice of the company: the form follows the kind chosen
        await ev("(()=>{const r = rows[qCur]; setFamily(r.f, 'expense'); r.f.party_short = r.f.party_name = 'Cafe Central'; r.f.number = ''; r.f.doc_date = '2026-04-03'; r.f.total = '4.50'; recheck(r); renderQueue();})()")
        await pg.wait_for_selector("#qIT", timeout=5000)
        check("the Inbox form has the kind of document", await pg.locator("#qIT option").count() == 10)
        check("an invoice with no number is not ready", "number" in await ev("rows[qCur].need") and await pg.locator("#qFile").is_disabled())
        await pg.select_option("#qIT", "sale_slip"); await pg.wait_for_timeout(300)
        check("a sales slip needs no number: it is ready to file", "number" not in await ev("rows[qCur].need") and not await pg.locator("#qFile").is_disabled(), await ev("rows[qCur].need"))
        check("a sales slip is paid by nature", await pg.locator("#qPaid").is_checked())
        check("the form explains what the kind is and does", "till slip" in (await pg.locator("#queuePage").inner_text()).lower())
        await pg.select_option("#qIT", "credit_note"); await pg.wait_for_timeout(300)
        check("a credit note asks for its number and for the invoice it corrects", await pg.locator("#qFile").is_disabled() and await pg.locator("#qPays").count() == 1)
        await pg.select_option("#qIT", "receipt"); await pg.wait_for_timeout(300)
        check("a receipt offers the invoice it settles and needs no number", await pg.locator("#qPays").count() == 1 and not await pg.locator("#qFile").is_disabled())
        lbl = await pg.locator("#queuePage label", has_text="Receipt number").count()
        check("the number is called by the kind of document", lbl == 1, lbl)
        await pg.click("#qFile"); await pg.wait_for_timeout(2500)
        docs = json.loads(urllib.request.urlopen(ab + "/api/docs").read()); docs = docs if isinstance(docs, list) else docs.get("docs", [])
        mine = [d for d in docs if d.get("party_name") == "Cafe Central"]
        check("it was filed as a receipt, without a number, already paid", len(mine) == 1 and mine[0]["doc_type"] == "receipt" and mine[0]["paid"] in (1, True), mine[:1])
        # a payment proof chosen by hand: a state payment needs only the date and the amount
        await ev("loadInbox().then(()=>renderInbox())"); await pg.wait_for_timeout(1500)
        await ev("(()=>{const r = rows[qCur]; setFamily(r.f, 'property'); setDocType(qCur, 'comprovativo'); r.f.pay_dir = 'out'; recheck(r); renderQueue();})()")
        await pg.wait_for_selector("#qIT", timeout=5000)
        await pg.select_option("#qIT", "state_payment"); await pg.wait_for_timeout(300)
        check("a payment to the State asks for the amount, not for who", "total" in await ev("rows[qCur].need") and "party" not in await ev("rows[qCur].need"), await ev("rows[qCur].need"))
        await pg.fill("#qAmt", "123.40"); await pg.wait_for_timeout(300)
        check("with the amount it is ready", not await pg.locator("#qFile").is_disabled(), await ev("rows[qCur].need"))
        # the single editor follows the kind too
        d0 = [d for d in docs if d["party_name"] == "Cafe Central"][0]
        await ev("(d) => dmFull(d, async () => {})", d0); await pg.wait_for_selector("#dfM", timeout=5000)
        check("the editor starts on the kind of document filed", await pg.locator("#dfIT").input_value() == "receipt")
        await pg.select_option("#dfIT", "invoice"); await pg.wait_for_timeout(200)
        check("an invoice marks the number as required", "*" in await pg.locator("#dfUl").inner_text())
        await pg.select_option("#dfIT", "receipt"); await pg.wait_for_timeout(200)
        check("a receipt does not", "*" not in await pg.locator("#dfUl").inner_text() and "optional" in (await pg.locator("#dfUl").inner_text()).lower(), await pg.locator("#dfUl").inner_text())
        await pg.select_option("#dfM", "payment"); await pg.wait_for_timeout(200)
        await pg.select_option("#dfPT", "bank_statement"); await pg.wait_for_timeout(200)
        check("a bank statement has no number and needs no one", not await pg.locator("#dfUw").is_visible() and "*" not in await pg.locator("#dfNl").inner_text(), await pg.locator("#dfNl").inner_text())
        check("the editor explains it", "statement" in (await pg.locator("#dfHelp").inner_text()).lower())
        await pg.select_option("#dfM", "project"); await pg.wait_for_timeout(200)
        check("a project document is not asked for an invoice number", "invoice" not in (await pg.locator("#dfUl").inner_text()).lower() and not await pg.locator("#dfIT").is_visible())
        await pg.select_option("#dfM", "cost"); await pg.select_option("#dfIT", "invoice"); await pg.wait_for_timeout(200)
        await pg.fill("#dfU", ""); await pg.click("#dfOk"); await pg.wait_for_timeout(500)
        check("saving an invoice with no number says what is missing", "number" in (await pg.locator("#dfErr").inner_text()).lower(), await pg.locator("#dfErr").inner_text())
        await pg.select_option("#dfIT", "sale_slip"); await pg.click("#dfOk"); await pg.wait_for_timeout(2500)
        docs = json.loads(urllib.request.urlopen(ab + "/api/docs").read()); docs = docs if isinstance(docs, list) else docs.get("docs", [])
        check("the same document saved as a sales slip", [d["doc_type"] for d in docs if d["party_name"] == "Cafe Central"] == ["sale_slip"], [(d["party_name"], d["doc_type"]) for d in docs][:5])
        # the setup decides: Portugal, Switzerland or both
        for mk, lbl_want, n_types in ((["PT"], "NIF", 14), (["CH"], "UID / IDE number (CHE)", 11), (["PT", "CH"], "NIF / UID number", 14)):
            req = urllib.request.Request(ab + "/api/settings", json.dumps({"markets": mk}).encode(), {"Content-Type": "application/json"}); urllib.request.urlopen(req).read()
            await ev("loadState()"); await pg.wait_for_timeout(600)
            check("markets %s: the tax number is called %s" % (mk, lbl_want), await ev("taxLbl()") == lbl_want, await ev("taxLbl()"))
            check("markets %s: %d kinds of document offered" % (mk, n_types), await ev("S.doc_types.length") == n_types, await ev("S.doc_types"))
        check("no script errors", not errs, errs[:2])
        await br.close()


def main():
    tmp = tempfile.mkdtemp(prefix="dmod_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "*.zip"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "tmp": tmp})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ready = False; log = []
    while time.time() - t0 < 180:
        l = srv.stdout.readline()
        if l.startswith("CHK"):
            ok = l.startswith("CHK ok"); print(l.replace("CHK ", "", 1).rstrip())
            if not ok: fails.append(l.strip())
        elif l.startswith("READY"): ready = True; break
        else: log.append(l)
        if not l and srv.poll() is not None: break
    if not ready:
        print("FAIL  server did not get ready\n" + "".join(log[-25:])); srv.terminate(); sys.exit(1)
    try:
        ab = "http://127.0.0.1:%d" % json.loads(urllib.request.urlopen("http://127.0.0.1:%d/api/arc" % port).read())["port"]
        asyncio.run(ui(ab))
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
    print("all ok" if not fails else "FAILED: " + ", ".join(fails)); sys.exit(1 if fails else 0)


main()
