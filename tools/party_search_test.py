"""Search and prefill of clients and suppliers: the shell boxes list saved names, filter by name or tax number and fill the tax number; the old-project review pulls the tax number of a saved client.
Usage: python3 tools/party_search_test.py"""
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
    tmp = tempfile.mkdtemp(prefix="party_"); app = os.path.join(tmp, "app")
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

    def post(path, body):
        return json.loads(urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=30).read())

    post("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154"})
    post("/api/clients", {"name": "Maison Oberson SA", "city": "Geneva", "country": "CH", "uid": "CHE-123.456.789", "street": "Rue du Rhone", "house_num": "4", "pcode": "1204", "lang": "fr"})
    post("/api/clients", {"name": "Hotel Aurora Lda", "city": "Lisboa", "country": "PT", "vat": "PT508111222"})
    post("/api/parties/import/apply", {"rows": [{"include": True, "kind": "supplier", "name": "Foto Pro Lda", "tax": "PT500123456"}]})
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(); errs = []
            for w, h in ((1366, 768), (1920, 1080)):
                pg = br.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.goto(base + "/"); pg.wait_for_timeout(2500)
                # invoice tab: company name search fills the client
                pg.evaluate("goTo({tab:'new'})"); pg.wait_for_timeout(600)
                pg.click("#n_name"); pg.wait_for_timeout(300)
                check("clicking the name opens the saved clients (%dx%d)" % (w, h), pg.locator(".psp").is_visible() and "Maison Oberson SA" in pg.inner_text(".psp") and "Hotel Aurora Lda" in pg.inner_text(".psp"), pg.inner_text("body")[:50])
                pg.fill("#n_name", "aurora"); pg.wait_for_timeout(300)
                check("typing narrows the list", pg.locator(".psp [data-i]").count() == 1)
                pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
                check("choosing a client fills the name, the VAT number and the city", pg.input_value("#n_name") == "Hotel Aurora Lda" and pg.input_value("#n_vat") == "PT508111222" and pg.input_value("#n_city") == "Lisboa", [pg.input_value("#n_name"), pg.input_value("#n_vat"), pg.input_value("#n_city")])
                check("the saved client is linked for the save step", bool(pg.input_value("#client_id")))
                pg.fill("#n_name", ""); pg.click("#n_name"); pg.fill("#n_name", "obers"); pg.wait_for_timeout(300); pg.locator(".psp [data-i]").first.dispatch_event("mousedown"); pg.wait_for_timeout(400)
                check("a click on the list does the same", pg.input_value("#n_uid") == "CHE-123.456.789" and pg.input_value("#n_street") == "Rue du Rhone", [pg.input_value("#n_uid"), pg.input_value("#n_street")])
                # project page: client search, no dropdown
                pg.evaluate("goTo({tab:'projects'})"); pg.wait_for_timeout(500)
                pg.evaluate("fillProjectPage(null)"); pg.wait_for_timeout(200)
                check("the project client is a search box, not a dropdown", pg.evaluate("document.getElementById('pjp_client').tagName") == "INPUT")
                pg.click("#pjp_client"); pg.wait_for_timeout(300)
                check("it lists the saved clients", "Maison Oberson SA" in pg.inner_text(".psp"))
                pg.keyboard.press("Escape")
                # archive form: supplier search fills the tax number, tax search fills the name
                pg.evaluate("goTo({tab:'inbox', view:'arch'})"); pg.wait_for_timeout(500)
                pg.evaluate("arShow(true); clearArchiveForm()"); pg.wait_for_timeout(300)
                pg.select_option("#ar_dir", "expense"); pg.wait_for_timeout(200)
                pg.click("#ar_party"); pg.wait_for_timeout(300)
                check("suppliers are listed for an expense", "Foto Pro Lda" in pg.inner_text(".psp") and "Maison Oberson SA" not in pg.inner_text(".psp"), pg.inner_text(".psp")[:120])
                pg.locator(".psp [data-i]", has_text="Foto Pro").dispatch_event("mousedown"); pg.wait_for_timeout(300)
                check("picking a supplier fills its tax number", pg.input_value("#ar_party") == "Foto Pro Lda" and pg.input_value("#ar_tax") == "PT500123456", [pg.input_value("#ar_party"), pg.input_value("#ar_tax")])
                pg.fill("#ar_party", ""); pg.fill("#ar_tax", ""); pg.click("#ar_tax"); pg.fill("#ar_tax", "500123"); pg.wait_for_timeout(300)
                pg.locator(".psp [data-i]").first.dispatch_event("mousedown"); pg.wait_for_timeout(300)
                check("searching by tax number fills the name", pg.input_value("#ar_party") == "Foto Pro Lda", pg.input_value("#ar_party"))
                pg.select_option("#ar_dir", "income"); pg.wait_for_timeout(200); pg.click("#ar_party"); pg.wait_for_timeout(300)
                check("clients are listed for an income", "Hotel Aurora Lda" in pg.inner_text(".psp") and "Foto Pro Lda" not in pg.inner_text(".psp"), pg.inner_text(".psp")[:120])
                pg.keyboard.press("Escape")
                check("the list does not open the browser's own suggestion box", pg.evaluate("!document.getElementById('ar_party').getAttribute('list')"))
                # archive engine: the old-project review pulls the tax number of a saved client
                pg.evaluate("goTo({tab:'arc', view:'board'})"); pg.wait_for_timeout(2500)
                fr = next(f for f in pg.frames if f != pg.main_frame)
                fr.evaluate("loadState()"); pg.wait_for_timeout(1500)
                fr.evaluate("""() => { oldReview([{id: 1, name: "Old shoot", title: "Old shoot", client: "Maison Oberson SA", client_tax: "", ref: "", proposal_ref: "", stage: "closed", ptype: "", fee: 0, currency: "CHF", shoot_days: [], delivery: "", terms: [], files: [], n_docs: 1, n_inv: 0, n_photos: 0, footage_n: 0, footage_size: 0, skipped_known: 0}, {id: 2, name: "Other", title: "Other", client: "", client_tax: "", ref: "", proposal_ref: "", stage: "closed", ptype: "", fee: 0, currency: "EUR", shoot_days: [], delivery: "", terms: [], files: [], n_docs: 1, n_inv: 0, n_photos: 0, footage_n: 0, footage_size: 0, skipped_known: 0}], false); }""")
                pg.wait_for_timeout(600)
                tax = fr.evaluate("document.querySelectorAll('.oprow')[0].querySelector('.op_tax').value")
                check("the review shows the tax number of the saved client (%dx%d)" % (w, h), "123.456.789" in tax, tax)
                fr.fill(".oprow:nth-child(2) .op_client", "Hotel Aurora"); pg.wait_for_timeout(300)
                fr.locator(".ppbox .ppi", has_text="Hotel Aurora Lda").first.dispatch_event("mousedown"); pg.wait_for_timeout(400)
                tax2 = fr.evaluate("document.querySelectorAll('.oprow')[1].querySelector('.op_tax').value")
                check("choosing a client in the review fills its tax number", "508111222" in tax2, tax2)
                fr.fill(".oprow:nth-child(2) .op_client", ""); fr.fill(".oprow:nth-child(2) .op_tax", "PT500123456"); fr.evaluate("document.querySelectorAll('.oprow')[1].querySelector('.op_tax').dispatchEvent(new Event('change', {bubbles: true}))"); pg.wait_for_timeout(300)
                nm = fr.evaluate("document.querySelectorAll('.oprow')[1].querySelector('.op_client').value")
                check("a known tax number fills the name", nm == "Foto Pro Lda", nm)
                pg.close()
            check("no script errors", not errs, errs)
            br.close()
    finally:
        srv.terminate()
    print("all party search checks passed" if not fails else "FAILED: %s" % fails)
    sys.exit(0 if not fails else 1)


main()
