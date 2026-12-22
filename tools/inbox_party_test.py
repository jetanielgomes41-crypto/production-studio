"""Inbox: choosing a known supplier fills its NIF and category and closes the list, the same supplier filed twice is listed once,
a new name typed and a NIF typed right after it are both kept (the form redraw no longer eats the next click), Enter files,
the Invoices list opens the same single editor. Usage: python3 tools/inbox_party_test.py"""
import asyncio, json, os, shutil, subprocess, sys, tempfile, urllib.request
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:300]))
    if not c: fails.append(n)
CHILD = r'''
import sys, threading, time, shutil
sys.path.insert(0, %(app)r)
import studio, arc_core
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
from reportlab.pdfgen import canvas
con = arc_core.db(); cid = arc_core.first_company_id(con); con.close()
T = %(tmp)r
def mk(name, lines):
    c = canvas.Canvas(T + "/" + name + ".pdf"); y = 800
    for l in lines: c.drawString(60, y, l); y -= 20
    c.save(); return T + "/" + name + ".pdf"
base = {"family": "invoice", "doc_type": "invoice", "company_id": cid, "currency": "EUR", "kind": "expense", "doc_date": "2026-03-01"}
arc_core.file_document(mk("a", ["Hotel Bellevue 1"]), dict(base, party_name="Hotel Bellevue SA", party_tax="509123456", number="A1", total="10.00", category="Travel and accommodation"), force=True)
arc_core.file_document(mk("b", ["Hotel Bellevue 2"]), dict(base, party_name="Hotel Bellevue SA", number="A2", total="11.00"), force=True)
shutil.copy(mk("inbox_one", ["Fatura 99", "Total 50.00 EUR", "Data 2026-04-03"]), arc_core.inbox_dir())
print("READY", flush=True)
time.sleep(900)
'''
DUMP = "[...document.querySelectorAll('#qSup,#qTax,#qNum,#qCat2')].map(i=>i.id+'='+i.value).join('|')"
async def run(ab):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await (await br.new_context(viewport={"width": 1366, "height": 900}, locale="en-GB")).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(ab + "/?embed=1&lang=en&view=queue"); await pg.wait_for_selector("#qSup", timeout=20000); await pg.wait_for_timeout(800)
        check("the same supplier is listed once", await pg.evaluate("allParties().filter(p => p.name === 'Hotel Bellevue SA').length") == 1)
        await pg.click("#qSup"); await pg.keyboard.type("Hot"); await pg.wait_for_timeout(400)
        check("typing shows the matching supplier", await pg.locator(".ppi:visible").count() == 1)
        await pg.locator(".ppi:visible").first.click(); await pg.wait_for_timeout(900)
        v = await pg.evaluate(DUMP)
        check("choosing it fills the NIF", "qTax=509123456" in v, v)
        check("choosing it fills the category", "Travel and accommodation" in v, v)
        check("the list is closed after the choice", await pg.locator(".ppbox:visible").count() == 0)
        await pg.click("#qTax"); await pg.wait_for_timeout(400)
        check("clicking the NIF does not open the whole list again", await pg.locator(".ppbox:visible").count() == 0)
        await pg.click("#qSup"); await pg.keyboard.type("Novo Cliente Lda")
        await pg.click("#qTax"); await pg.wait_for_timeout(700)
        check("a new name drops the NIF that came with the old choice", (await pg.evaluate("document.getElementById('qTax').value")) == "", await pg.evaluate(DUMP))
        check("the field clicked after the name has focus", await pg.evaluate("document.activeElement.id") == "qTax")
        await pg.keyboard.type("999888777"); await pg.click("#qNum"); await pg.keyboard.type("N1"); await pg.wait_for_timeout(500)
        v = await pg.evaluate(DUMP)
        check("the new name, its NIF and the number are all kept", "qSup=Novo Cliente Lda" in v and "qTax=999888777" in v and "qNum=N1" in v, v)
        await pg.keyboard.press("Enter"); await pg.wait_for_timeout(3500)
        docs = json.loads(urllib.request.urlopen(ab + "/api/docs").read())
        docs = docs if isinstance(docs, list) else docs.get("docs", [])
        mine = [d for d in docs if d.get("party_name") == "Novo Cliente Lda"]
        check("Enter in a field files the document with the typed supplier", len(mine) == 1 and "999888777" in (mine[0].get("party_tax") or ""), mine[:1])
        parties = json.loads(urllib.request.urlopen(ab + "/api/state").read()).get("parties", []) if False else await pg.evaluate("(async()=>{await loadState(); return allParties().map(p=>p.name)})()")
        check("the new supplier is now in the list of suppliers", "Novo Cliente Lda" in parties, parties)
        await pg.evaluate("show('invoices')"); await pg.wait_for_timeout(1200)
        await pg.locator("button.btn.link", has_text="Edit").first.click(); await pg.wait_for_selector("#dfM", timeout=10000)
        check("the Invoices list opens the one editor with a preview", await pg.locator("#dfPrev").count() == 1 and await pg.locator("#dfM option").count() == 5)
        await pg.click("#dfNo"); await pg.wait_for_timeout(500)
        check("no script errors", not errs, errs[:2])
        await br.close()
def main():
    tmp = tempfile.mkdtemp(); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "*.zip"))
    port = 5600 + os.getpid() % 300
    ch = subprocess.Popen([sys.executable, "-c", CHILD % {"app": app, "port": port, "tmp": tmp}], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=app)
    try:
        for line in ch.stdout:
            if line.startswith("READY"): break
        arcp = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/arc").read())["port"]
        asyncio.run(run(f"http://127.0.0.1:{arcp}"))
    finally:
        ch.kill(); shutil.rmtree(tmp, ignore_errors=True)
    print("all ok" if not fails else "FAILED: " + ", ".join(fails)); sys.exit(1 if fails else 0)
main()
