"""Buttons of every tab and sub tab of the Production Studio shell (not the Projects/Archive frame). Report only.  python3 tools/ux_shell_inventory.py [--touch]"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ux_inventory import INV_JS
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 5111


def main():
    touch = "--touch" in sys.argv
    tmp = tempfile.mkdtemp(prefix="uxs_"); app = os.path.join(tmp, "app")
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", ".git", "update"))
    open(os.path.join(app, "_serve.py"), "w").write("import sys; sys.path.insert(0, %r)\nimport studio; studio.serve(%d)\n" % (app, PORT))
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % PORT
    post = lambda u, b: json.load(urllib.request.urlopen(urllib.request.Request(base + u, json.dumps(b).encode(), {"Content-Type": "application/json"})))
    try:
        for _ in range(60):
            try: urllib.request.urlopen(base + "/api/version"); break
            except Exception: time.sleep(0.3)
        post("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "date_format": "DD.MM.YYYY", "issuer_region": "EU", "tax_id": "PT509999999", "iban": "PT50000201231234567890154", "bills_swiss": True, "swiss_iban": "CH9300762011623852957", "creditor_pcode": "2040", "creditor_city": "Rio Maior"})
        post("/api/clients", {"name": "Chez Rosa Sàrl", "uid": "509999999", "city": "Genève", "country": "CH", "lang": "en", "street": "Rue", "pcode": "1", "house_num": "1"})
        with sync_playwright() as p:
            b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 820, "height": 1180} if touch else {"width": 1366, "height": 768}, has_touch=touch)
            pg = ctx.new_page(); pg.on("dialog", lambda d: d.accept())
            pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const st=document.createElement('style');st.textContent='#cln_modal{display:none!important}';document.head.appendChild(st)})")
            pg.goto(base + "/"); pg.wait_for_timeout(2500)
            ng = len(pg.query_selector_all("#gnav button"))
            for gi in range(ng):
                pg.query_selector_all("#gnav button")[gi].evaluate("e=>e.click()"); pg.wait_for_timeout(700)
                ns = len(pg.query_selector_all("#sbar button"))
                for si in [None] + list(range(ns)):
                    if si is not None:
                        bs = pg.query_selector_all("#sbar button")
                        if si >= len(bs): break
                        bs[si].evaluate("e=>e.click()"); pg.wait_for_timeout(600)
                    lab = pg.query_selector_all("#gnav button")[gi].inner_text().split("\n")[0] + ("/" + pg.query_selector_all("#sbar button")[si].inner_text().strip() if si is not None else "")
                    r = pg.evaluate(INV_JS)
                    print("\n== %s | %d buttons, small: %s, small inputs %d, tiny checks %d" % (lab, r["n"], ", ".join(r["small"]) or "-", r["smallInputs"], r["tinyChecks"]))
                    print("   " + " | ".join(l + (" x%d" % c if c > 1 else "") for l, c in r["labels"]))
            b.close()
    finally:
        srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)


main()
