"""V4.5.0: markets in the price list, the new price list page, import of a foreign Excel file with column mapping,
pack contents, crew picked from the price list, and the Entities page under Settings.
Usage: python3 -u tools/pricelist_test.py"""
import asyncio, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error, uuid
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(n, c, i=""):
    print(("ok    " if c else "FAIL  ") + n + ("" if c else " -> " + str(i)[:400]), flush=True)
    if not c:
        fails.append(n)


CHILD = r'''
import sys, threading, time, os
sys.path.insert(0, %(app)r)
os.environ["HOME"] = %(home)r; os.environ["USERPROFILE"] = %(home)r
import studio
threading.Thread(target=studio.serve, args=(%(port)d,), daemon=True).start()
for _ in range(100):
    if studio.ARC.get("port"): break
    time.sleep(0.2)
print("READY", flush=True)
import http.server
http.server.HTTPServer(("127.0.0.1", %(hold)d), http.server.SimpleHTTPRequestHandler).serve_forever()
'''


def multipart(path, name, data):
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    return urllib.request.Request(path, body, {"Content-Type": "multipart/form-data; boundary=" + b})


def main():
    from openpyxl import Workbook, load_workbook
    tmp = tempfile.mkdtemp(prefix="pl_"); app = os.path.join(tmp, "app"); home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, "Downloads"))
    shutil.copytree(HERE, app, ignore=shutil.ignore_patterns("data", "archive", "inbox", "documents", "exports", ".git", "update", "invoices_pdf", "__pycache__", "pricelist"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    open(os.path.join(app, "_serve.py"), "w").write(CHILD % {"app": app, "port": port, "hold": port + 1, "home": home})
    srv = subprocess.Popen([sys.executable, os.path.join(app, "_serve.py")], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time(); ok = False
    while time.time() - t0 < 120:
        l = srv.stdout.readline()
        if l.startswith("READY"):
            ok = True; break
        if not l and srv.poll() is not None:
            break
    if not ok:
        print("FAIL  child did not start"); srv.terminate(); sys.exit(1)
    base = "http://127.0.0.1:%d" % port

    def rq(p, body=None):
        r = urllib.request.Request(base + p, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
        try:
            return 200, json.loads(urllib.request.urlopen(r, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b"{}")
            except Exception: return e.code, {}
    try:
        c, r = rq("/api/settings", {"setup_done": True, "reg_country": "PT", "company_legal": "Eiger Visuals", "default_currency": "EUR", "issuer_region": "EU", "iban": "PT50000201231234567890154", "tax_id": "509999999"})
        check("the test company (Portugal) is set up", c == 200 and r.get("reg_country") == "PT", (c, r))
        # ---- first start: Portugal and Switzerland
        c, r = rq("/api/pricelist")
        check("the first list has the markets Portugal (EUR) and Switzerland (CHF)", c == 200 and [(m["name"], m["currency"]) for m in r["markets"]] == [("Portugal", "EUR"), ("Switzerland", "CHF")], r.get("markets"))
        check("flat rows carry their market and currency", all(x.get("market") and x.get("currency") for x in r["rows"]) and {x["currency"] for x in r["rows"]} == {"EUR", "CHF"})
        # ---- add a market with a currency another market already uses, rename, save, read back
        L = r["lists"]
        L["Spain"] = {"currency": "EUR", "rows": [dict(x, price_2=111) for x in L["Portugal"]["rows"]]}
        L["UK"] = {"currency": "gbp", "rows": []}
        c, r2 = rq("/api/pricelist/save", {"lists": L})
        check("two markets can share a currency, and a lower-case code is accepted", c == 200 and "Spain" in r2["markets"], (c, r2))
        c, r = rq("/api/pricelist")
        check("saved markets come back in order with their own prices", [m["name"] for m in r["markets"]] == ["Portugal", "Switzerland", "Spain", "UK"] and r["lists"]["Spain"]["rows"][0]["price_2"] == 111 and r["lists"]["UK"]["currency"] == "GBP", r.get("markets"))
        c, r3 = rq("/api/pricelist/save", {"lists": {"Bad:name": {"currency": "EUR", "rows": []}}})
        check("a market name with a forbidden character is refused", c == 400, (c, r3))
        c, r3 = rq("/api/pricelist/save", {"lists": {"X": {"currency": "EU", "rows": []}}})
        check("a currency code that is not three letters is refused", c == 400, (c, r3))
        c, r3 = rq("/api/pricelist/save", {"lists": {"X": {"currency": "EUR", "rows": []}, "x": {"currency": "EUR", "rows": []}}})
        check("two markets with the same name are refused", c == 400, (c, r3))
        # the xlsx on disk
        wb = load_workbook(os.path.join(app, "pricelist", "pricelist.xlsx"))
        check("the Excel file has one sheet per market and the currency in a column", wb.sheetnames[:4] == ["Portugal", "Switzerland", "Spain", "UK"] and "currency" in [c.value for c in wb["Spain"][1]], wb.sheetnames)
        # ---- old file: sheets named EUR and CHF
        wb = Workbook(); wb.remove(wb.active)
        for cur, price in (("EUR", 100), ("CHF", 150)):
            ws = wb.create_sheet(cur); ws.append(["category", "name", "price"]); ws.append(["Service", "Day " + cur, price])
        wb.save(os.path.join(app, "pricelist", "pricelist.xlsx"))
        c, r = rq("/api/pricelist")
        check("a Portuguese company's old EUR and CHF sheets become Portugal and Switzerland", [(m["name"], m["currency"]) for m in r["markets"]] == [("Portugal", "EUR"), ("Switzerland", "CHF")], r.get("markets"))
        check("the old single price column fills the three levels", r["lists"]["Switzerland"]["rows"][0]["price_1"] == 150 == r["lists"]["Switzerland"]["rows"][0]["price_3"])
        # ---- pack contents
        rows = [{"category": "Service", "name": "Shoot day", "price_1": 250, "price_2": 420, "price_3": 670}, {"category": "Service", "name": "Social reel", "price_1": 188, "price_2": 315, "price_3": 503}]
        c, r = rq("/api/pricelist/suggest", {"rows": rows, "contents": "2 x Shoot day; 6 x Social reel\n1 x Drone"})
        check("a pack's price is added up from its contents, missing lines are named", r["price_1"] == 2 * 250 + 6 * 188 and r["price_2"] == 2 * 420 + 6 * 315 and r["missing"] == ["Drone"], r)
        # ---- import a foreign file: French headers, an own category column
        wb = Workbook(); ws = wb.active; ws.title = "Tarifs"
        ws.append(["Tarifs 2027"]); ws.append(["Prestation", "Tarif bas", "Tarif normal", "Tarif haut", "Famille", "Unité"])
        ws.append(["Journée de tournage", 500, 800, 1200, "Prestations", "jour"]); ws.append(["Chauffeur", 100, 150, 200, "Equipe externe", "jour"])
        buf = io.BytesIO(); wb.save(buf); data = buf.getvalue()
        req = multipart(base + "/api/pricelist/inspect", "tarifs.xlsx", data)
        info = json.loads(urllib.request.urlopen(req, timeout=60).read())
        sh = info["sheets"][0]
        check("the mapping screen gets the headers, a sample and what was recognised (a title row above the table is skipped)", sh["headers"][0] == "Prestation" and sh["found"].get("name") == "Prestation" and sh["found"].get("unit") == "Unité" and sh["rows"] == 2, info)
        cols = {"name": "Prestation", "price_1": "Tarif bas", "price_2": "Tarif normal", "price_3": "Tarif haut", "category": "Famille", "unit": "Unité"}
        c, r = rq("/api/pricelist/import", {"token": info["token"], "columns": cols, "mode": "add", "sheets": [{"name": "Tarifs", "use": True, "market": "France", "currency": "EUR"}]})
        check("the import is accepted", c == 200 and "France" in [m["name"] for m in r["markets"]], (c, r))
        fr = r["lists"]["France"]["rows"]
        check("its rows land in the program's own types and prices", [(x["name"], x["category"], x["price_2"]) for x in fr] == [("Journée de tournage", "Service", 800), ("Chauffeur", "Third party", 150)], fr)
        check("'add' kept the markets that were there", {"Portugal", "Switzerland", "France"} <= set(r["lists"]), list(r["lists"]))
        bk = os.path.join(app, "data", "pricelist_backups")
        check("the original file is kept next to the backups", any(f.startswith("import_") and f.endswith("tarifs.xlsx") for f in os.listdir(bk)), os.listdir(bk) if os.path.isdir(bk) else "no folder")
        wb = load_workbook(os.path.join(app, "pricelist", "pricelist.xlsx"))
        check("the Excel file was rewritten in the program's layout", "France" in wb.sheetnames and [c.value for c in wb["France"][1]][:3] == ["id", "category", "name"], wb.sheetnames)
        # replace mode, project layout (market column, only translated names)
        wb = Workbook(); ws = wb.active; ws.title = "Prices"
        ws.append(["id", "market", "category", "name_pt", "name_en", "unit", "minimum", "regular", "ceiling", "currency"])
        ws.append(["S1", "PT", "Service", "Dia de rodagem", "Shoot day", "day", 250, 420, 670, "EUR"])
        ws.append(["S1", "CH", "Service", "Dia de rodagem", "Shoot day", "day", 700, 1400, 2240, "CHF"])
        buf = io.BytesIO(); wb.save(buf)
        info = json.loads(urllib.request.urlopen(multipart(base + "/api/pricelist/inspect", "master.xlsx", buf.getvalue()), timeout=60).read())
        c, r = rq("/api/pricelist/import", {"token": info["token"], "columns": {k: v for k, v in info["sheets"][0]["found"].items()}, "mode": "replace", "sheets": [{"name": "Prices", "use": True, "market": "", "currency": "EUR"}]})
        check("a file with a market column is split into Portugal and Switzerland, each with its own currency", c == 200 and [(m["name"], m["currency"]) for m in r["markets"]] == [("Portugal", "EUR"), ("Switzerland", "CHF")], (c, r.get("markets") if isinstance(r, dict) else r))
        check("replace removed the markets that were not in the file", "France" not in r["lists"])
        check("with only translated names, the English name is used and prices are per market", r["lists"]["Switzerland"]["rows"][0]["name"] == "Shoot day" and r["lists"]["Switzerland"]["rows"][0]["price_2"] == 1400 and r["lists"]["Portugal"]["rows"][0]["price_2"] == 420)
        # ---- crew roles from the price list
        L = r["lists"]
        L["Portugal"]["rows"].append({"id": "X-001", "category": "Third party", "name": "Drone pilot", "unit": "job", "price_1": 200, "price_2": 350, "price_3": 450, "internal": "yes"})
        rq("/api/pricelist/save", {"lists": L})
        ab = "http://127.0.0.1:%d" % rq("/api/arc")[1]["port"]
        roles = json.loads(urllib.request.urlopen(ab + "/api/pricelist/roles", timeout=30).read())
        check("Crew and gear can pick roles from the price list", [x["name"] for x in roles["roles"]] == ["Drone pilot"] and roles["roles"][0]["currency"] == "EUR" and roles["roles"][0]["price_2"] == 350, roles)
        # ---- the page, like a person
        asyncio.run(ui(base, ab, check, tmp))
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(fails) if fails else "all ok")
    sys.exit(1 if fails else 0)


async def ui(base, ab, check, tmp):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await (await br.new_context(viewport={"width": 1366, "height": 800})).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(base + "/"); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.querySelector('#legacy_nav button[data-tab=\"settings\"]').dataset.view='price'; document.querySelector('#legacy_nav button[data-tab=\"settings\"]').click()")
        await pg.wait_for_timeout(1500)
        txt = await pg.evaluate("document.getElementById('st_price').innerText")
        check("the price list page shows the markets as buttons with their currency", "Portugal" in txt and "EUR" in txt and "Switzerland" in txt and "CHF" in txt, txt[:300])
        heads = await pg.evaluate("[...document.querySelectorAll('#pl_sections h3')].map(h => h.innerText.replace(/\\s+/g,' ').trim())")
        check("services, packs and crew are separate sections", any("Services" in h for h in heads) and any("Crew and third party" in h for h in heads) and any("Monthly packs" in h for h in heads), heads)
        await pg.click("#pl_markets button:has-text('Switzerland')")
        await pg.wait_for_timeout(300)
        first = await pg.evaluate("document.querySelector('#pl_sections tr input[data-k=price_2]').value")
        check("switching market shows that market's own prices", first and float(first) > 0, first)
        if os.environ.get("SHOT"):
            await pg.screenshot(path=os.environ["SHOT"] + "/price.png", full_page=False)
            await pg.evaluate("document.querySelector('#pl_sections button[data-more]').click()"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.environ["SHOT"] + "/price_open.png", full_page=False)
        # add a service in the services section and save
        await pg.click("button[data-add='Service']"); await pg.wait_for_timeout(200)
        await pg.keyboard.type("Test day"); await pg.wait_for_timeout(100)
        dot = await pg.evaluate("getComputedStyle(document.getElementById('pl_dot')).visibility")
        check("the not-saved dot shows after a change", dot == "visible", dot)
        await pg.click("#pl_save"); await pg.wait_for_timeout(800)
        dot = await pg.evaluate("getComputedStyle(document.getElementById('pl_dot')).visibility")
        saved = json.loads(urllib.request.urlopen(base + "/api/pricelist").read())
        check("saving clears the dot and the row reaches the Excel list", dot == "hidden" and any(r["name"] == "Test day" for r in saved["lists"]["Switzerland"]["rows"]), dot)
        # new market
        await pg.click("#pl_addmk"); await pg.fill("#mk_name", "USA"); await pg.fill("#mk_cur", "usd"); await pg.click("#mk_ok"); await pg.wait_for_timeout(300)
        check("a new market with its own currency appears in the switch", await pg.evaluate("document.getElementById('pl_markets').innerText.includes('USA')"))
        await pg.click("#pl_save"); await pg.wait_for_timeout(600)
        saved = json.loads(urllib.request.urlopen(base + "/api/pricelist").read())
        check("the new market is saved with USD", saved["lists"].get("USA", {}).get("currency") == "USD", list(saved["lists"]))
        # search
        await pg.click("#pl_markets button:has-text('Switzerland')"); await pg.fill("#pl_search", "Test day"); await pg.wait_for_timeout(300)
        n = await pg.evaluate("document.querySelectorAll('#pl_sections tbody tr').length")
        check("search shows only the matching rows", n == 1, n)
        await pg.fill("#pl_search", "")
        check("no script errors on the price page", not errs, errs[:2])
        # entities: the Settings menu has its own item, which opens the Entities tab
        subs = await pg.evaluate("[...document.querySelectorAll('nav *')].map(e => e.innerText).join('|')")
        await pg.goto(base + "/"); await pg.wait_for_timeout(2000)
        await pg.evaluate("goTo({tab: 'arc', view: 'entities'})"); await pg.wait_for_timeout(5000)
        fr = [f for f in pg.frames if "embed=1" in f.url]
        check("Settings, Entities opens the archive's Entities tab", bool(fr), [f.url for f in pg.frames])
        if fr:
            f = fr[0]
            on = await pg.evaluate("[...document.querySelectorAll('#sbar button.on')].map(b => b.innerText.trim().toLowerCase()).join('|')")
            check("only the Entities item of the Settings menu is lit", on == "entities", on)
            if os.environ.get("SHOT"):
                await pg.wait_for_timeout(800); await pg.screenshot(path=os.environ["SHOT"] + "/entities.png")
            body = (await f.evaluate("document.getElementById('settingsPage') ? document.getElementById('settingsPage').innerText : ''"))
            check("the Entities card is shown with its New entity button", "entities" in body.lower() and "new entity from a date" in body.lower(), body[:300])
            await pg.evaluate("goTo({tab: 'arc', view: 'settings'})"); await pg.wait_for_timeout(1500)
            on = await f.evaluate("[...document.querySelectorAll('#stabs button.on')].map(b => b.innerText).join('|')")
            check("Settings, Archive still opens the Projects tab (not Entities)", on.lower().startswith("projects"), on)
            # crew form from the price list
            await f.evaluate("show('studio')"); await pg.wait_for_timeout(1200)
            await f.evaluate("void crewForm(0)"); await pg.wait_for_timeout(1500)
            opts = await f.evaluate("[...document.querySelectorAll('#sf_pick option')].map(o => o.innerText)")
            check("the crew form offers the price list roles", any("Drone pilot" in o for o in opts), opts)
            await f.select_option("#sf_pick", index=1); await pg.wait_for_timeout(200)
            role = await f.evaluate("document.getElementById('sf_role').value + '|' + document.getElementById('sf_rate').value")
            check("choosing a role fills the role and the regular rate with its currency", role.startswith("Drone pilot|350") and "EUR" in role, role)
        await br.close()


main()
